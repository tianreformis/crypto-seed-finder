import os

DB_PATH = "scanner.db"

BTC_API_URL = os.getenv("BTC_API_URL", "https://blockstream.info/api")
ETH_RPC_URL = os.getenv("ETH_RPC_URL", "https://cloudflare-eth.com")
SOL_RPC_URL = os.getenv("SOL_RPC_URL", "https://api.mainnet-beta.solana.com")

BATCH_SIZE = int(os.getenv("BATCH_SIZE", "20"))
THREADS = int(os.getenv("THREADS", "10"))
REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "30"))
SLEEP_BETWEEN_BATCHES = float(os.getenv("SLEEP", "0.5"))
