import json
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests

from config import BTC_API_URL, ETH_RPC_URL, SOL_RPC_URL, REQUEST_TIMEOUT

_session = requests.Session()


def _get(url: str, json_body: dict | None = None) -> dict | None:
    try:
        if json_body:
            resp = _session.post(url, json=json_body, timeout=REQUEST_TIMEOUT)
        else:
            resp = _session.get(url, timeout=REQUEST_TIMEOUT)
        resp.raise_for_status()
        return resp.json()
    except requests.RequestException:
        return None


def check_btc(address: str) -> float:
    data = _get(f"{BTC_API_URL}/address/{address}")
    if not data:
        return 0.0
    chain = data.get("chain_stats", {})
    mempool = data.get("mempool_stats", {})
    balance = (
        chain.get("funded_txo_sum", 0)
        - chain.get("spent_txo_sum", 0)
        + mempool.get("funded_txo_sum", 0)
        - mempool.get("spent_txo_sum", 0)
    )
    return balance / 1e8


def check_eth(address: str) -> float:
    data = _get(ETH_RPC_URL, {
        "jsonrpc": "2.0",
        "method": "eth_getBalance",
        "params": [address, "latest"],
        "id": 1
    })
    if not data or "result" not in data:
        return 0.0
    try:
        wei = int(data["result"], 16)
        return wei / 1e18
    except (ValueError, TypeError):
        return 0.0


def check_sol(address: str) -> float:
    data = _get(SOL_RPC_URL, {
        "jsonrpc": "2.0",
        "method": "getBalance",
        "params": [address],
        "id": 1
    })
    if not data or "result" not in data:
        return 0.0
    try:
        lamports = data["result"]["value"]
        return lamports / 1e9
    except (KeyError, TypeError):
        return 0.0


def check_all(addresses: dict) -> dict:
    checks = {
        "btc": (check_btc, addresses["btc"]),
        "eth": (check_eth, addresses["eth"]),
        "sol": (check_sol, addresses["sol"]),
    }

    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {pool.submit(fn, addr): key for key, (fn, addr) in checks.items()}
        results = {}
        for fut in as_completed(futures):
            key = futures[fut]
            try:
                results[key] = fut.result()
            except Exception:
                results[key] = 0.0
    return results


def check_balances_batch(keys_with_addresses: list[dict]) -> list[dict]:
    with ThreadPoolExecutor(max_workers=10) as pool:
        futures = {
            pool.submit(check_all, k["addresses"]): k
            for k in keys_with_addresses
        }
        results = []
        for fut in as_completed(futures):
            key_data = futures[fut]
            try:
                balances = fut.result()
                key_data["balances"] = balances
            except Exception:
                key_data["balances"] = {"btc": 0.0, "eth": 0.0, "sol": 0.0}
            results.append(key_data)
    return results
