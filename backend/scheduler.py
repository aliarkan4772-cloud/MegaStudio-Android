import asyncio
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from . import config
from .database import get_conn
from .monitor import run_task


class MarketScheduler:
    def __init__(self, db_path: Path = config.DB_PATH):
        self.db_path = db_path
        self._task: Optional[asyncio.Task] = None
        self.running = False

    def start(self):
        if not self.running:
            self.running = True
            self._task = asyncio.create_task(self._loop())

    def stop(self):
        self.running = False
        if self._task:
            self._task.cancel()

    async def _loop(self):
        while self.running:
            try:
                await self.tick()
            except Exception:
                pass
            await asyncio.sleep(30)

    async def tick(self):
        now = datetime.now(timezone.utc)
        with get_conn(self.db_path) as conn:
            tasks = conn.execute("SELECT id, interval_minutes, last_run_at FROM tasks WHERE enabled = 1").fetchall()
        for t in tasks:
            due = False
            if not t["last_run_at"]:
                due = True
            else:
                last = datetime.fromisoformat(t["last_run_at"])
                if (now - last).total_seconds() >= max(1, t["interval_minutes"]) * 60:
                    due = True
            if due:
                await run_task(t["id"], db_path=self.db_path)
