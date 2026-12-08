import sys

from chain import connect, load_key, load_users

amount = sys.argv[1] if len(sys.argv) > 1 else "0.01"

web3 = connect()
admin = web3.eth.account.from_key(load_key("admin"))
nonce = web3.eth.get_transaction_count(admin.address)

for name, address in load_users().items():
    if name == "admin":
        continue
    transaction = {
        "from": admin.address,
        "to": address,
        "value": web3.to_wei(amount, "ether"),
        "nonce": nonce,
        "chainId": web3.eth.chain_id,
    }
    transaction["gas"] = web3.eth.estimate_gas(transaction)
    transaction["maxPriorityFeePerGas"] = web3.eth.max_priority_fee
    transaction["maxFeePerGas"] = web3.eth.gas_price * 2 + transaction["maxPriorityFeePerGas"]
    signed = admin.sign_transaction(transaction)
    tx_hash = web3.eth.send_raw_transaction(signed.raw_transaction)
    receipt = web3.eth.wait_for_transaction_receipt(tx_hash, timeout=300)
    nonce += 1
    if receipt.status == 1:
        print(f"Sent {amount} ETH to {name}")
    else:
        print(f"Sending to {name} failed, tx {tx_hash.to_0x_hex()}")

for name, address in load_users().items():
    print(f"{name}: {web3.from_wei(web3.eth.get_balance(address), 'ether')} ETH")
