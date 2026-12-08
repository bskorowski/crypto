# System zarządzania cyfrowymi aktywami

Smart kontrakt `AssetRegistry` na sieci testowej Ethereum Sepolia i klient CLI w Pythonie.

## Wymagania

- Python 3.12
- dwa endpointy RPC do Sepolii od różnych dostawców
- testowe ETH na koncie admina

## Instalacja

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

W `.env` wpisać adresy obu RPC.

## Uruchomienie

Wygenerowanie kluczy użytkowników (zapisywane w `keys/`):

```
python new_user.py admin
python new_user.py alice
python new_user.py bob
python new_user.py charlie
```

Po zasileniu konta admina testowym ETH z faucetu rozesłanie środków użytkownikom:

```
python fund.py 0.01
```

Deploy kontraktu (każdy deploy to nowy kontrakt z czystym stanem):

```
python deploy.py
```

## Komendy

| Komenda | Opis |
|---|---|
| `python cli.py users` | użytkownicy i salda |
| `python cli.py issue --to alice --label A1` | utworzenie aktywa |
| `python cli.py show A1` | stan aktywa |
| `python cli.py owner A1` | właściciel aktywa |
| `python cli.py transfer A1 --as alice --to bob` | transfer |
| `python cli.py transfer A1 --as alice --to bob --unsigned` | transfer bez podpisu |
| `python cli.py redeem A1 --as bob` | wykorzystanie aktywa |
| `python cli.py history A1` | historia operacji |
| `python cli.py inspect signed_txs/<hash>.txt` | podpisujący zapisanej transakcji |
| `python cli.py resend signed_txs/<hash>.txt` | ponowne wysłanie zapisanej transakcji |
| `python cli.py conflict A5 --as alice --first bob --second charlie` | dwie transakcje z tym samym nonce przez dwa RPC |
| `python verify.py A1 --rpc 2 [--finalized]` | niezależny odczyt stanu z blockchaina |

Opcja `--rpc 1|2` przed komendą wymusza konkretny endpoint, np. `python cli.py --rpc 2 show A1`. Bez niej używany jest RPC 1, a gdy nie odpowiada, RPC 2.
