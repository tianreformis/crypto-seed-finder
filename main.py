import argparse
import signal
import sys
import time

from checkers import check_balances_batch
from config import BATCH_SIZE, SLEEP_BETWEEN_BATCHES
from database import Database
from keygen import (
    bytes_to_hex,
    derive_btc_address,
    derive_eth_address,
    derive_sol_address,
    generate_private_key,
)

db = Database("scanner.db")
running = True


def signal_handler(sig, frame):
    global running
    if running:
        print("\n[!] Interrupted, saving state before exit...")
        running = False


signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)


def process_batch(batch_size: int) -> int:
    batch = []
    for _ in range(batch_size):
        key_bytes = generate_private_key()
        key_hex = bytes_to_hex(key_bytes)
        batch.append({
            "private_key_bytes": key_bytes,
            "private_key_hex": key_hex,
            "addresses": {
                "btc": derive_btc_address(key_bytes),
                "eth": derive_eth_address(key_bytes),
                "sol": derive_sol_address(key_bytes),
            }
        })

    checked = check_balances_batch(batch)

    found = 0
    for item in checked:
        bal = item["balances"]
        has_balance = bal.get("btc", 0) > 0 or bal.get("eth", 0) > 0 or bal.get("sol", 0) > 0
        if has_balance:
            db.save_found_key({
                "private_key_hex": item["private_key_hex"],
                "btc_address": item["addresses"]["btc"],
                "eth_address": item["addresses"]["eth"],
                "sol_address": item["addresses"]["sol"],
                "btc_balance": bal.get("btc", 0),
                "eth_balance": bal.get("eth", 0),
                "sol_balance": bal.get("sol", 0),
            })
            found += 1

    for item in checked:
        addr = item["addresses"]
        bal = item["balances"]
        has = bal.get("btc", 0) > 0 or bal.get("eth", 0) > 0 or bal.get("sol", 0) > 0
        if has:
            print(
                f"  >>> FOUND: PK={item['private_key_hex'][:16]}..."
                f"  BTC={addr['btc']} ({bal.get('btc', 0):.8f})"
                f"  ETH={addr['eth']} ({bal.get('eth', 0):.8f})"
                f"  SOL={addr['sol']} ({bal.get('sol', 0):.8f})"
            )

    return found


def cmd_scan(args):
    global running

    # Start fresh or resume
    if args.reset:
        db.update_state(0, 0)
        last_index, total_scanned = 0, 0
    else:
        last_index, total_scanned = db.get_state()

    print(f"[*] Resuming from index {last_index} (total scanned: {total_scanned})")
    print(f"[*] Scanning {BATCH_SIZE} keys per batch, Ctrl+C to stop\n")

    batch_size = args.batch or BATCH_SIZE

    while running:
        found = process_batch(batch_size)
        total_scanned += batch_size
        last_index += batch_size
        db.update_state(last_index, total_scanned)

        rate = batch_size / SLEEP_BETWEEN_BATCHES if SLEEP_BETWEEN_BATCHES > 0 else float('inf')
        print(
            f"  Scanned: {total_scanned}  |  Found: {db.get_stats()['found_count']}  |  "
            f"Rate: {rate:.0f} keys/s"
        )

        if running and SLEEP_BETWEEN_BATCHES > 0:
            time.sleep(SLEEP_BETWEEN_BATCHES)

    stats = db.get_stats()
    print(f"\n[*] Scan stopped. Total scanned: {stats['total_scanned']}, found: {stats['found_count']}")
    print(f"[*] Resume later with: python main.py scan")


def cmd_list(args):
    rows = db.list_found_keys()
    if not rows:
        print("[-] No keys found yet.")
        return
    for row in rows:
        print(
            f"  PK: {row[1][:16]}..."
            f"  BTC: {row[2] or '-'} ({row[5]:.8f})"
            f"  ETH: {row[3] or '-'} ({row[6]:.8f})"
            f"  SOL: {row[4] or '-'} ({row[7]:.8f})"
            f"  Found: {row[9]}"
        )


def cmd_stats(args):
    stats = db.get_stats()
    print(f"  Total scanned: {stats['total_scanned']}")
    print(f"  Last index:    {stats['last_index']}")
    print(f"  Keys found:    {stats['found_count']}")
    print(f"  Database:      scanner.db")


def main():
    parser = argparse.ArgumentParser(description="Crypto private key scanner (BTC / ETH / SOL)")
    sub = parser.add_subparsers(dest="command", required=True)

    scan = sub.add_parser("scan", help="Start or resume scanning")
    scan.add_argument("--reset", action="store_true", help="Reset scan state and start fresh")
    scan.add_argument("--batch", type=int, default=0, help=f"Keys per batch (default: {BATCH_SIZE})")

    sub.add_parser("list", help="List found keys")
    sub.add_parser("stats", help="Show scan statistics")

    args = parser.parse_args()

    if args.command == "scan":
        cmd_scan(args)
    elif args.command == "list":
        cmd_list(args)
    elif args.command == "stats":
        cmd_stats(args)


if __name__ == "__main__":
    main()
