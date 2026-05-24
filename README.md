# Crypto Seed Finder

Scans randomly generated private keys for non-zero balances across **Bitcoin**, **Ethereum**, and **Solana**.

## Features

- Generates cryptographically secure random 32-byte keys
- Derives addresses for BTC (P2PKH), ETH, and SOL from each key
- Checks balances via free public APIs
- SQLite database tracks every found key and scan progress
- Graceful resume — interrupt anytime, pick up where you left off
- Threaded balance checks for speed

## Quick Start

```bash
pip install -r requirements.txt
python main.py scan
```

## Commands

| Command | Description |
|---|---|
| `python main.py scan` | Start or resume scanning |
| `python main.py scan --reset` | Reset progress and start fresh |
| `python main.py list` | Show all found keys with balances |
| `python main.py stats` | Show scan statistics |

## Configuration

Set via environment variables:

| Variable | Default | Description |
|---|---|---|
| `BTC_API_URL` | `https://blockstream.info/api` | Bitcoin API endpoint |
| `ETH_RPC_URL` | `https://cloudflare-eth.com` | Ethereum JSON-RPC endpoint |
| `SOL_RPC_URL` | `https://api.mainnet-beta.solana.com` | Solana JSON-RPC endpoint |
| `BATCH_SIZE` | `20` | Keys checked per batch |
| `THREADS` | `10` | Concurrent balance check threads |
| `TIMEOUT` | `30` | HTTP request timeout (seconds) |
| `SLEEP` | `0.5` | Seconds between batches |

## Database

The `scanner.db` SQLite file contains two tables:

- **`scan_state`** — `last_index` and `total_scanned` for resume support
- **`found_keys`** — private key hex, all three addresses, balances, and timestamp

## How It Works

1. A random 32-byte master key is generated
2. BTC and ETH addresses are derived via secp256k1 (ECDSA)
3. The Solana address is derived from a SHA-256 hash of the key using Ed25519
4. All three balances are checked in parallel via public RPC/API endpoints
5. If any balance is non-zero, the key and balances are saved to SQLite

## Disclaimer

This tool is for **educational and security research purposes only**. The probability of finding a funded key is astronomically low. Do not use this tool for any illegal activity.
