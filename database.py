import sqlite3
from datetime import datetime, timezone


class Database:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        with self._conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS scan_state (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    last_index INTEGER NOT NULL DEFAULT 0,
                    total_scanned INTEGER NOT NULL DEFAULT 0,
                    updated_at TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS found_keys (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    private_key_hex TEXT NOT NULL UNIQUE,
                    btc_address TEXT,
                    eth_address TEXT,
                    sol_address TEXT,
                    btc_balance REAL NOT NULL DEFAULT 0,
                    eth_balance REAL NOT NULL DEFAULT 0,
                    sol_balance REAL NOT NULL DEFAULT 0,
                    found_at TEXT NOT NULL
                )
            """)
            conn.execute("""
                INSERT OR IGNORE INTO scan_state (id, last_index, total_scanned, updated_at)
                VALUES (1, 0, 0, ?)
            """, (datetime.now(timezone.utc).isoformat(),))

    def _conn(self):
        return sqlite3.connect(self.db_path)

    def get_state(self) -> tuple[int, int]:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT last_index, total_scanned FROM scan_state WHERE id = 1"
            ).fetchone()
            return (row[0], row[1]) if row else (0, 0)

    def update_state(self, last_index: int, total_scanned: int):
        with self._conn() as conn:
            conn.execute(
                "UPDATE scan_state SET last_index = ?, total_scanned = ?, updated_at = ? WHERE id = 1",
                (last_index, total_scanned, datetime.now(timezone.utc).isoformat())
            )

    def save_found_key(self, key_data: dict):
        with self._conn() as conn:
            conn.execute("""
                INSERT OR IGNORE INTO found_keys
                    (private_key_hex, btc_address, eth_address, sol_address,
                     btc_balance, eth_balance, sol_balance, found_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                key_data["private_key_hex"],
                key_data.get("btc_address"),
                key_data.get("eth_address"),
                key_data.get("sol_address"),
                key_data.get("btc_balance", 0),
                key_data.get("eth_balance", 0),
                key_data.get("sol_balance", 0),
                datetime.now(timezone.utc).isoformat()
            ))

    def key_exists(self, private_key_hex: str) -> bool:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT 1 FROM found_keys WHERE private_key_hex = ?",
                (private_key_hex,)
            ).fetchone()
            return row is not None

    def list_found_keys(self):
        with self._conn() as conn:
            return conn.execute(
                "SELECT * FROM found_keys ORDER BY found_at DESC"
            ).fetchall()

    def get_stats(self):
        with self._conn() as conn:
            last_idx, total = conn.execute(
                "SELECT last_index, total_scanned FROM scan_state WHERE id = 1"
            ).fetchone()
            found_count = conn.execute(
                "SELECT COUNT(*) FROM found_keys"
            ).fetchone()[0]
            return {"last_index": last_idx, "total_scanned": total, "found_count": found_count}
