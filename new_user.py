import sys

from eth_account import Account

from chain import KEYS_DIR, USERS_FILE, load_users, write_json

if len(sys.argv) != 2:
    raise SystemExit("usage: python new_user.py <name>")

name = sys.argv[1].lower()
KEYS_DIR.mkdir(exist_ok=True)
key_file = KEYS_DIR / f"{name}.key"

if key_file.exists():
    account = Account.from_key(key_file.read_text().strip())
    print(f"{name} already has a key")
else:
    account = Account.create()
    key_file.write_text(account.key.hex())
    print(f"Private key saved to {key_file}")

users = load_users()
users[name] = account.address
write_json(USERS_FILE, users)
print(f"{name}: {account.address}")
