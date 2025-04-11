"""Lightweight ETL pipeline with retry, checkpointing, logging."""
import sqlite3, logging, time, datetime, functools
from typing import Callable, Any

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

DB_PATH = "etl_checkpoint.db"
conn = sqlite3.connect(DB_PATH)
conn.execute("""CREATE TABLE IF NOT EXISTS checkpoints
    (step TEXT PRIMARY KEY, status TEXT, ts TEXT, error TEXT)""")
conn.commit()

def checkpoint(step: str, status: str, error: str = ""):
    conn.execute("INSERT OR REPLACE INTO checkpoints VALUES (?,?,?,?)",
                 (step, status, datetime.datetime.now().isoformat(), error))
    conn.commit()

def already_done(step: str) -> bool:
    row = conn.execute("SELECT status FROM checkpoints WHERE step=?", (step,)).fetchone()
    return row and row[0] == "SUCCESS"

def with_retry(fn: Callable, step: str, retries: int = 3, delay: float = 2.0) -> Any:
    if already_done(step):
        log.info(f"Skipping {step} — already completed")
        return None
    for attempt in range(retries):
        try:
            log.info(f"Running {step} (attempt {attempt+1})")
            result = fn()
            checkpoint(step, "SUCCESS")
            log.info(f"✓ {step} completed")
            return result
        except Exception as e:
            log.warning(f"✗ {step} failed: {e}")
            if attempt < retries - 1:
                time.sleep(delay * (2 ** attempt))
            else:
                checkpoint(step, "FAILED", str(e))
                raise

class Pipeline:
    def __init__(self, name: str):
        self.name = name
        self.steps = []

    def step(self, name: str, retries: int = 3):
        def decorator(fn):
            self.steps.append((name, fn, retries))
            return fn
        return decorator

    def run(self):
        log.info(f"Pipeline '{self.name}' starting — {len(self.steps)} steps")
        for name, fn, retries in self.steps:
            with_retry(fn, f"{self.name}.{name}", retries)
        log.info(f"Pipeline '{self.name}' complete")
