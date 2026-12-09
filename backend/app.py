from contextlib import asynccontextmanager
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from . import config
from .database import init_db, get_conn, utc_now
from .monitor import run_task
from .ai_analyzer import analyze_task
from .notifier import send_alert
from .scheduler import MarketScheduler

scheduler = MarketScheduler()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    scheduler.start()
    yield
    scheduler.stop()


app = FastAPI(title="MegaStudio + Market Intelligence", version="2.0.0", lifespan=lifespan)


class TaskIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    keyword: str = Field(..., min_length=1, max_length=120)
    source_type: str = Field("json_api", description="json_api, rss, or html")
    source_url: str = Field(..., min_length=8)
    min_price: Optional[float] = None
    max_price: Optional[float] = None
    interval_minutes: int = Field(60, ge=1, le=1440)
    enabled: bool = True


class AlertTestIn(BaseModel):
    message: str = "تست اعلان از MegaStudio Market Intelligence"


@app.get("/api/health")
def health():
    with get_conn() as conn:
        t_cnt = conn.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
        i_cnt = conn.execute("SELECT COUNT(*) FROM items").fetchone()[0]
    return {
        "status": "ok",
        "scheduler_running": scheduler.running,
        "tasks_count": t_cnt,
        "items_count": i_cnt,
        "config": config.get_public_status(),
    }


@app.get("/api/tasks")
def list_tasks():
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM tasks ORDER BY id DESC").fetchall()
    return [dict(r) for r in rows]


@app.post("/api/tasks")
def create_task(payload: TaskIn):
    if payload.source_type not in ("json_api", "rss", "html"):
        raise HTTPException(status_code=422, detail="source_type must be json_api, rss, or html")
    now = utc_now()
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO tasks (name, keyword, source_type, source_url, min_price, max_price, interval_minutes, enabled, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (payload.name, payload.keyword, payload.source_type, payload.source_url,
             payload.min_price, payload.max_price, payload.interval_minutes, int(payload.enabled), now),
        )
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (cur.lastrowid,)).fetchone()
    return dict(row)


@app.delete("/api/tasks/{task_id}")
def delete_task(task_id: int):
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Task not found")
    return {"deleted": task_id}


@app.post("/api/tasks/{task_id}/run")
async def trigger_task(task_id: int):
    try:
        return await run_task(task_id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Task not found")


@app.get("/api/items")
def list_items(task_id: Optional[int] = None, limit: int = 50):
    with get_conn() as conn:
        if task_id:
            rows = conn.execute(
                "SELECT * FROM items WHERE task_id = ? ORDER BY last_seen_at DESC LIMIT ?",
                (task_id, limit),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM items ORDER BY last_seen_at DESC LIMIT ?", (limit,)).fetchall()
    return [dict(r) for r in rows]


@app.get("/api/items/{item_id}/history")
def item_history(item_id: int):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT price, recorded_at FROM price_history WHERE item_id = ? ORDER BY id ASC",
            (item_id,),
        ).fetchall()
    return [dict(r) for r in rows]


@app.post("/api/analyze/{task_id}")
async def run_analysis(task_id: int):
    try:
        return await analyze_task(task_id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Task not found")


@app.get("/api/reports")
def list_reports(limit: int = 20):
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM ai_reports ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(r) for r in rows]


@app.get("/api/alerts")
def list_alerts(limit: int = 20):
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM alerts ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(r) for r in rows]


@app.post("/api/alerts/test")
async def test_alert(payload: AlertTestIn):
    return {"results": await send_alert(payload.message)}


if config.WEB_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(config.WEB_DIR)), name="static")


@app.get("/")
def serve_index():
    idx = config.WEB_DIR / "index.html"
    if not idx.exists():
        raise HTTPException(status_code=404, detail="web/index.html not built yet")
    return FileResponse(str(idx))
