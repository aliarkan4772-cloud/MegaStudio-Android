from typing import Optional
import httpx
from pathlib import Path
from . import config
from .database import get_conn, utc_now


async def send_alert(message: str, task_id: Optional[int] = None, db_path=None) -> list[dict]:
    results = []

    if config.TELEGRAM_BOT_TOKEN and config.TELEGRAM_CHAT_ID:
        url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/sendMessage"
        results.append(await _post("telegram", url, {"chat_id": config.TELEGRAM_CHAT_ID, "text": message}, task_id, db_path))

    if config.NTFY_TOPIC:
        url = f"https://ntfy.sh/{config.NTFY_TOPIC}"
        results.append(await _post("ntfy", url, message.encode("utf-8"), task_id, db_path, is_raw=True))

    if config.WEBHOOK_URL:
        results.append(await _post("webhook", config.WEBHOOK_URL, {"text": message, "task_id": task_id}, task_id, db_path))

    if not results:
        with get_conn(db_path or config.DB_PATH) as conn:
            conn.execute(
                "INSERT INTO alerts (task_id, channel, status, message, error, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (task_id, "local_log", "logged", message, None, utc_now()),
            )
        results.append({"channel": "local_log", "status": "logged", "error": None})

    return results


async def _post(channel: str, url: str, payload, task_id: Optional[int], db_path: Path, is_raw: bool = False) -> dict:
    status, err = "sent", None
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await (client.post(url, content=payload) if is_raw else client.post(url, json=payload))
            resp.raise_for_status()
    except Exception as exc:
        status, err = "failed", str(exc)

    with get_conn(db_path or config.DB_PATH) as conn:
        conn.execute(
            "INSERT INTO alerts (task_id, channel, status, message, error, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (task_id, channel, status, payload.decode("utf-8") if is_raw else str(payload), err, utc_now()),
        )
    return {"channel": channel, "status": status, "error": err}
