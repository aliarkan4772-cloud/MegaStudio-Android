from pathlib import Path
from . import config
from .database import get_conn, utc_now
from .sources import fetch_source
from .notifier import send_alert


async def run_task(task_id: int, db_path=None) -> dict:
    with get_conn(db_path or config.DB_PATH) as conn:
        task = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        if not task:
            raise ValueError("Task not found")

    now = utc_now()
    try:
        raw_items = await fetch_source(task["source_type"], task["source_url"], task["keyword"])
    except Exception as exc:
        with get_conn(db_path or config.DB_PATH) as conn:
            conn.execute(
                "UPDATE tasks SET last_run_at = ?, last_status = 'error', last_error = ? WHERE id = ?",
                (now, str(exc), task_id),
            )
        return {"task_id": task_id, "status": "error", "error": str(exc), "matched": 0, "new_items": 0}

    kw = (task["keyword"] or "").strip().lower()
    min_p = task["min_price"]
    max_p = task["max_price"]

    matched = 0
    new_count = 0
    price_drops = []

    with get_conn(db_path or config.DB_PATH) as conn:
        for it in raw_items:
            haystack = f"{it['title']} {it.get('summary', '')}".lower()
            if kw and kw != "*" and kw not in haystack:
                continue
            price = it["price"]
            if price is not None:
                if min_p is not None and price < min_p:
                    continue
                if max_p is not None and price > max_p:
                    continue

            matched += 1
            existing = conn.execute(
                "SELECT id, price FROM items WHERE task_id = ? AND external_id = ?",
                (task_id, it["external_id"]),
            ).fetchone()

            if existing:
                item_id = existing["id"]
                old_price = existing["price"]
                conn.execute(
                    "UPDATE items SET title = ?, price = ?, url = ?, last_seen_at = ? WHERE id = ?",
                    (it["title"], price, it["url"], now, item_id),
                )
                if price is not None and old_price is not None and price != old_price:
                    conn.execute(
                        "INSERT INTO price_history (item_id, price, recorded_at) VALUES (?, ?, ?)",
                        (item_id, price, now),
                    )
                    if price < old_price:
                        price_drops.append(f"{it['title']}: {old_price} -> {price}")
            else:
                new_count += 1
                cur = conn.execute(
                    """INSERT INTO items (task_id, external_id, title, price, currency, url, source, summary, first_seen_at, last_seen_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (task_id, it["external_id"], it["title"], price, it["currency"], it["url"], it["source"], it["summary"], now, now),
                )
                if price is not None:
                    conn.execute(
                        "INSERT INTO price_history (item_id, price, recorded_at) VALUES (?, ?, ?)",
                        (cur.lastrowid, price, now),
                    )

        conn.execute(
            "UPDATE tasks SET last_run_at = ?, last_status = 'ok', last_error = NULL WHERE id = ?",
            (now, task_id),
        )

    if new_count > 0 or price_drops:
        msg = f"[MegaStudio MI] تسک «{task['name']}»: {new_count} مورد جدید، {len(price_drops)} کاهش قیمت."
        await send_alert(msg, task_id=task_id, db_path=db_path or config.DB_PATH)

    return {"task_id": task_id, "status": "ok", "matched": matched, "new_items": new_count, "price_drops": len(price_drops)}
