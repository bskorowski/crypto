import shutil

import solcx

from chain import DEPLOYMENT_FILE, LABELS_FILE, ROOT, SIGNED_DIR, connect, load_key, write_json

SOLC_VERSION = "0.8.24"

solcx.install_solc(SOLC_VERSION)
compiled = solcx.compile_files(
    [str(ROOT / "contracts" / "AssetRegistry.sol")],
    output_values=["abi", "bin"],
    solc_version=SOLC_VERSION,
)
artifact = next(value for key, value in compiled.items() if key.endswith(":AssetRegistry"))

web3 = connect()
admin = web3.eth.account.from_key(load_key("admin"))
contract = web3.eth.contract(abi=artifact["abi"], bytecode=artifact["bin"])
transaction = contract.constructor().build_transaction({
    "from": admin.address,
    "nonce": web3.eth.get_transaction_count(admin.address),
})
signed = admin.sign_transaction(transaction)
tx_hash = web3.eth.send_raw_transaction(signed.raw_transaction)
print(f"Deploy tx: {tx_hash.to_0x_hex()}")
receipt = web3.eth.wait_for_transaction_receipt(tx_hash, timeout=300)

write_json(DEPLOYMENT_FILE, {
    "address": receipt.contractAddress,
    "chainId": web3.eth.chain_id,
    "blockNumber": receipt.blockNumber,
    "abi": artifact["abi"],
})
LABELS_FILE.unlink(missing_ok=True)
shutil.rmtree(SIGNED_DIR, ignore_errors=True)
print(f"Contract deployed at {receipt.contractAddress}")
