import argparse
import json
import os
import uuid
from pathlib import Path

from dotenv import load_dotenv
from web3 import Web3

root = Path(__file__).parent
load_dotenv(root / ".env")

parser = argparse.ArgumentParser(description="Reads asset state straight from the blockchain")
parser.add_argument("asset", help="uuid or label")
parser.add_argument("--rpc", type=int, choices=[1, 2], required=True, help="RPC endpoint to read from")
parser.add_argument("--finalized", action="store_true", help="read from the latest finalized block")
args = parser.parse_args()

deployment = json.loads((root / "deployment.json").read_text())
labels_file = root / "labels.json"
labels = json.loads(labels_file.read_text()) if labels_file.exists() else {}
users_file = root / "users.json"
names = {address.lower(): name for name, address in json.loads(users_file.read_text()).items()} if users_file.exists() else {}

asset_id = uuid.UUID(labels.get(args.asset.upper(), args.asset))
url = os.getenv(f"RPC_{args.rpc}_URL")
web3 = Web3(Web3.HTTPProvider(url))
contract = web3.eth.contract(address=deployment["address"], abi=deployment["abi"])

block = web3.eth.get_block("finalized" if args.finalized else "latest")
owner, status = contract.functions.assets(asset_id.bytes).call(block_identifier=block.number)

print(f"Source:   {url.split('/v')[0]}")
print(f"Chain id: {web3.eth.chain_id}")
print(f"Contract: {deployment['address']}")
print(f"Block:    {'finalized' if args.finalized else 'latest'} #{block.number} {block.hash.to_0x_hex()}")
print(f"Asset:    {asset_id}")
print(f"Owner:    {names.get(owner.lower(), '?')} ({owner})")
print(f"Status:   {['NONE', 'ACTIVE', 'REDEEMED'][status]}")
