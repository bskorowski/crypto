# Asset registry on Ethereum

Small university project: issue, transfer and redeem digital assets (tickets, vouchers, whatever) with the state kept in a smart contract on the Sepolia testnet. The client is a Python CLI.

An asset has a UUID, an owner and a status (`ACTIVE` or `REDEEMED`). Only the owner can transfer or redeem it, and once redeemed it can't be used again. The contract also keeps the full history of operations for each asset.

Each user is just an Ethereum account with a private key in `keys/<name>.key`. There's no backend or database.

## Setup

You need Python 3.12, an RPC URL for Sepolia (e.g. [Alchemy](https://www.alchemy.com/) or the public [PublicNode](https://ethereum-sepolia-rpc.publicnode.com)) and some test ETH from a [faucet](https://cloud.google.com/application/web3/faucet/ethereum/sepolia).

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Put your RPC URL in `.env` as `RPC_1_URL`. `RPC_2_URL` is optional: if it's set, the CLI falls back to it when the first one is down, and you can compare reads from both. The `conflict` command needs both.

Create users, send test ETH to the admin address, then fund the rest and deploy:

```
python new_user.py admin
python new_user.py alice
python new_user.py bob
python fund.py 0.01
python deploy.py
```

Every `deploy.py` creates a fresh contract with empty state.

## Usage

```
python cli.py issue --to alice --label A1
python cli.py transfer A1 --as alice --to bob
python cli.py redeem A1 --as bob
python cli.py show A1
python cli.py history A1
```

`--as` picks whose key signs the transaction. Assets can be referred to by UUID or by the label given at `issue`. Run `python cli.py --help` for the rest of the commands (`users`, `owner`, `inspect`, `resend`, `conflict`, `--unsigned`).

`verify.py` reads an asset straight from the contract through a chosen RPC, without going through the CLI:

```
python verify.py A1 --rpc 1
python verify.py A1 --rpc 1 --finalized
```

## Notes

- Keys are stored as plain text files. Fine for a demo, not for anything real.
- Public RPCs can lag a few seconds behind.
- `--finalized` lags about 13 minutes behind, since that's how long finality takes on Sepolia.
