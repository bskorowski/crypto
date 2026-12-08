import json
import os
import uuid
from pathlib import Path

from dotenv import load_dotenv
from web3 import Web3

ROOT = Path(__file__).parent
KEYS_DIR = ROOT / "keys"
USERS_FILE = ROOT / "users.json"
LABELS_FILE = ROOT / "labels.json"
DEPLOYMENT_FILE = ROOT / "deployment.json"
SIGNED_DIR = ROOT / "signed_txs"
STATUS_NAMES = ["NONE", "ACTIVE", "REDEEMED"]
EMPTY_ADDRESS = "0x0000000000000000000000000000000000000000"

load_dotenv(ROOT / ".env")


def connect(rpc_number=None):
    numbers = [rpc_number] if rpc_number else [1, 2]
    for number in numbers:
        url = os.getenv(f"RPC_{number}_URL")
        if not url:
            print(f"RPC {number}: missing RPC_{number}_URL in .env")
            continue
        web3 = Web3(Web3.HTTPProvider(url, request_kwargs={"timeout": 20}))
        try:
            web3.eth.block_number
        except Exception as error:
            print(f"RPC {number}: unavailable ({type(error).__name__})")
            continue
        print(f"Using RPC {number}")
        return web3
    raise SystemExit("No working RPC")


def read_json(path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text())


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2))


def load_users():
    return read_json(USERS_FILE, {})


def user_address(name):
    users = load_users()
    if name.lower() not in users:
        raise SystemExit(f"Unknown user {name}, known: {', '.join(users)}")
    return users[name.lower()]


def user_name(address):
    for name, user_address in load_users().items():
        if user_address.lower() == address.lower():
            return name
    return address


def load_key(name):
    key_file = KEYS_DIR / f"{name.lower()}.key"
    if not key_file.exists():
        raise SystemExit(f"No private key for {name} in {key_file}")
    return key_file.read_text().strip()


def load_contract(web3):
    deployment = read_json(DEPLOYMENT_FILE, None)
    if not deployment:
        raise SystemExit("Contract not deployed, run deploy.py first")
    return web3.eth.contract(address=deployment["address"], abi=deployment["abi"])


def new_asset_id():
    return uuid.uuid4().bytes


def resolve_asset(text):
    labels = read_json(LABELS_FILE, {})
    text = labels.get(text.upper(), text)
    return uuid.UUID(text).bytes


def asset_text(asset_id):
    return str(uuid.UUID(bytes=bytes(asset_id)))


def describe(address):
    if address == EMPTY_ADDRESS:
        return "-"
    name = user_name(address)
    if name == address:
        return address
    return f"{name} ({address})"
