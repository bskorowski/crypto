import argparse
import time

import rlp
from eth_account import Account
from web3.exceptions import TransactionNotFound

from chain import (
    LABELS_FILE,
    SIGNED_DIR,
    STATUS_NAMES,
    asset_text,
    connect,
    describe,
    load_contract,
    load_key,
    load_users,
    new_asset_id,
    read_json,
    resolve_asset,
    user_address,
    write_json,
)


def error_text(error):
    response = getattr(error, "rpc_response", None)
    if response and "error" in response:
        return response["error"].get("message", str(error))
    message = getattr(error, "message", None)
    if message:
        return message
    if error.args and isinstance(error.args[0], dict):
        return error.args[0].get("message", str(error))
    return str(error)


def rejected(error):
    print(f"RESULT: REJECTED ({error_text(error)})")


def save_signed(raw_transaction, tx_hash):
    SIGNED_DIR.mkdir(exist_ok=True)
    path = SIGNED_DIR / f"{tx_hash}.txt"
    path.write_text(raw_transaction.hex())
    print(f"Signed transaction saved to {path}")


last_block = None


def submit(web3, raw_transaction):
    global last_block
    try:
        tx_hash = web3.eth.send_raw_transaction(raw_transaction)
    except Exception as error:
        rejected(error)
        return False
    print(f"Tx hash: {tx_hash.to_0x_hex()}")
    print("Waiting for block...")
    receipt = web3.eth.wait_for_transaction_receipt(tx_hash, timeout=300)
    last_block = receipt.blockNumber
    if receipt.status == 1:
        print(f"RESULT: SUCCESS (block {receipt.blockNumber})")
        return True
    print("RESULT: REJECTED (transaction reverted)")
    return False


def sign_and_send(web3, user, function_call):
    account = Account.from_key(load_key(user))
    print(f"Signing as {user} ({account.address})")
    try:
        transaction = function_call.build_transaction({
            "from": account.address,
            "nonce": web3.eth.get_transaction_count(account.address, "pending"),
        })
    except Exception as error:
        rejected(error)
        return False
    signed = account.sign_transaction(transaction)
    save_signed(signed.raw_transaction, signed.hash.to_0x_hex())
    return submit(web3, signed.raw_transaction)


def send_unsigned(web3, contract, sender, data):
    sender_address = user_address(sender)
    print(f"Sending transaction as {sender} ({sender_address}) without signature")
    fields = [
        web3.eth.get_transaction_count(sender_address),
        web3.eth.gas_price * 2,
        200000,
        bytes.fromhex(contract.address[2:]),
        0,
        bytes.fromhex(data[2:]),
        web3.eth.chain_id * 2 + 35,
        0,
        0,
    ]
    submit(web3, rlp.encode(fields))


def read_asset(contract, asset_id):
    if last_block is None:
        return contract.functions.assets(asset_id).call()
    for attempt in range(15):
        try:
            return contract.functions.assets(asset_id).call(block_identifier=last_block)
        except Exception:
            time.sleep(2)
    return contract.functions.assets(asset_id).call()


def show_state(contract, asset_id):
    owner, status = read_asset(contract, asset_id)
    if STATUS_NAMES[status] == "NONE":
        print(f"Asset {asset_text(asset_id)} does not exist")
        return
    print(f"Asset:  {asset_text(asset_id)}")
    print(f"Owner:  {describe(owner)}")
    print(f"Status: {STATUS_NAMES[status]}")


def command_users(web3, contract, args):
    for name, address in load_users().items():
        balance = web3.from_wei(web3.eth.get_balance(address), "ether")
        print(f"{name:8} {address}  {balance:.5f} ETH")


def command_issue(web3, contract, args):
    asset_id = new_asset_id()
    print(f"New asset id: {asset_text(asset_id)}")
    if args.label:
        labels = read_json(LABELS_FILE, {})
        labels[args.label.upper()] = asset_text(asset_id)
        write_json(LABELS_FILE, labels)
        print(f"Label {args.label.upper()} -> {asset_text(asset_id)}")
    if sign_and_send(web3, "admin", contract.functions.issue(asset_id, user_address(args.to))):
        show_state(contract, asset_id)


def command_show(web3, contract, args):
    show_state(contract, resolve_asset(args.asset))


def command_owner(web3, contract, args):
    owner, status = contract.functions.assets(resolve_asset(args.asset)).call()
    if STATUS_NAMES[status] == "NONE":
        print("Asset does not exist")
        return
    print(f"Owner: {describe(owner)}")


def command_transfer(web3, contract, args):
    asset_id = resolve_asset(args.asset)
    receiver = user_address(args.to)
    if args.unsigned:
        send_unsigned(web3, contract, args.user, contract.encode_abi("transfer", args=[asset_id, receiver]))
    else:
        sign_and_send(web3, args.user, contract.functions.transfer(asset_id, receiver))
    show_state(contract, asset_id)


def command_redeem(web3, contract, args):
    asset_id = resolve_asset(args.asset)
    sign_and_send(web3, args.user, contract.functions.redeem(asset_id))
    show_state(contract, asset_id)


def command_inspect(web3, contract, args):
    raw_transaction = bytes.fromhex(open(args.file).read().strip())
    signer = Account.recover_transaction(raw_transaction)
    print(f"Signature belongs to: {describe(signer)}")


def command_resend(web3, contract, args):
    raw_transaction = bytes.fromhex(open(args.file).read().strip())
    print(f"Resending exactly the same signed transaction signed by {describe(Account.recover_transaction(raw_transaction))}")
    submit(web3, raw_transaction)


def command_history(web3, contract, args):
    asset_id = resolve_asset(args.asset)
    operations = contract.functions.getHistory(asset_id).call()
    if not operations:
        print("No history for this asset")
        return
    for operation_id, kind, history_asset, sender, receiver, block_number, timestamp in operations:
        moment = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(timestamp))
        print(f"#{operation_id} {kind:8} asset={asset_text(history_asset)} from={describe(sender)} to={describe(receiver)} block={block_number} time={moment}")
    show_state(contract, asset_id)


def command_conflict(web3, contract, args):
    global last_block
    asset_id = resolve_asset(args.asset)
    account = Account.from_key(load_key(args.user))
    first_web3 = connect(1)
    second_web3 = connect(2)
    nonce = web3.eth.get_transaction_count(account.address, "pending")
    base_fee = web3.eth.get_block("latest").baseFeePerGas
    priority_fee = web3.eth.max_priority_fee
    gas_limit = max(
        contract.functions.transfer(asset_id, user_address(receiver)).estimate_gas({"from": account.address})
        for receiver in [args.first, args.second]
    )
    transaction_settings = {
        "from": account.address,
        "nonce": nonce,
        "gas": gas_limit * 2,
        "maxFeePerGas": base_fee * 2 + priority_fee,
        "maxPriorityFeePerGas": priority_fee,
    }

    prepared = []
    for receiver in [args.first, args.second]:
        transaction = contract.functions.transfer(asset_id, user_address(receiver)).build_transaction(transaction_settings)
        signed = account.sign_transaction(transaction)
        tx_hash = signed.hash.to_0x_hex()
        print(f"Prepared transfer to {receiver}, nonce {nonce}, hash {tx_hash}")
        save_signed(signed.raw_transaction, tx_hash)
        prepared.append((receiver, signed.raw_transaction, tx_hash))

    for (receiver, raw_transaction, tx_hash), node, rpc_number in zip(prepared, [first_web3, second_web3], [1, 2]):
        try:
            node.eth.send_raw_transaction(raw_transaction)
            print(f"Transfer to {receiver} sent through RPC {rpc_number}")
        except Exception as error:
            print(f"Transfer to {receiver} through RPC {rpc_number}: REJECTED ({error_text(error)})")

    print("Waiting until one of them is included in a block...")
    deadline = time.time() + 600
    while time.time() < deadline:
        for receiver, raw_transaction, tx_hash in prepared:
            try:
                receipt = web3.eth.get_transaction_receipt(tx_hash)
            except TransactionNotFound:
                continue
            print(f"Included: transfer to {receiver} ({tx_hash}) in block {receipt.blockNumber}, status {receipt.status}")
            last_block = receipt.blockNumber
            for other_receiver, other_raw, other_hash in prepared:
                if other_hash != tx_hash:
                    print(f"Dropped: transfer to {other_receiver} ({other_hash}), nonce {nonce} already used")
            show_state(contract, asset_id)
            return
        time.sleep(3)
    print("Timeout, none of the transactions was included yet")


parser = argparse.ArgumentParser(description="Digital asset registry on Ethereum Sepolia")
parser.add_argument("--rpc", type=int, choices=[1, 2], help="use only this RPC endpoint")
commands = parser.add_subparsers(dest="command", required=True)

commands.add_parser("users", help="list users and balances")

issue_parser = commands.add_parser("issue", help="create an asset (signed by admin)")
issue_parser.add_argument("--to", required=True, help="owner of the new asset")
issue_parser.add_argument("--label", help="local label, e.g. A1")

for name, description in [("show", "show asset state"), ("owner", "show asset owner"), ("history", "show operation history")]:
    commands.add_parser(name, help=description).add_argument("asset", help="uuid or label")

transfer_parser = commands.add_parser("transfer", help="transfer an asset")
transfer_parser.add_argument("asset", help="uuid or label")
transfer_parser.add_argument("--as", dest="user", required=True, help="user who signs the transaction")
transfer_parser.add_argument("--to", required=True, help="receiver")
transfer_parser.add_argument("--unsigned", action="store_true", help="send the transaction without a signature")

redeem_parser = commands.add_parser("redeem", help="redeem an asset")
redeem_parser.add_argument("asset", help="uuid or label")
redeem_parser.add_argument("--as", dest="user", required=True, help="user who signs the transaction")

commands.add_parser("resend", help="resend a saved signed transaction").add_argument("file")
commands.add_parser("inspect", help="show who signed a saved transaction").add_argument("file")

conflict_parser = commands.add_parser("conflict", help="send two transactions with the same nonce through two RPCs")
conflict_parser.add_argument("asset", help="uuid or label")
conflict_parser.add_argument("--as", dest="user", required=True, help="user who signs both transactions")
conflict_parser.add_argument("--first", required=True, help="receiver of the first transaction")
conflict_parser.add_argument("--second", required=True, help="receiver of the second transaction")

args = parser.parse_args()
web3 = connect(args.rpc)
contract = None if args.command == "users" else load_contract(web3)
globals()[f"command_{args.command}"](web3, contract, args)
