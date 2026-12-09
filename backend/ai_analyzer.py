from pathlib import Path
import httpx
from . import config
from .database import get_conn, utc_now


async def analyze_task(task_id: int, db_path=None) -> dict:
    with get_conn(db_path or config.DB_PATH) as conn:
        task = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        if not task:
            raise ValueError("Task not found")
        items = conn.execute(
            "SELECT title, price, currency, url FROM items WHERE task_id = ? ORDER BY last_seen_at DESC LIMIT 30",
            (task_id,),
        ).fetchall()

    prices = [float(i["price"]) for i in items if i["price"] is not None]
    avg_p = round(sum(prices) / len(prices), 2) if prices else None
    min_p = round(min(prices), 2) if prices else None
    max_p = round(max(prices), 2) if prices else None

    prompt = (
        f"تحلیل بازار برای کلیدواژه '{task['keyword']}' (تعداد موارد واقعی: {len(items)}).\n"
        f"کمینه قیمت: {min_p} | میانگین: {avg_p} | بیشینه: {max_p}.\n"
        "نمونه عناوین:\n" + "\n".join(f"- {i['title']} ({i['price']})" for i in items[:10]) +
        "\nیک جمع‌بندی کوتاه فارسی شامل روند قیمت، فرصت‌های محتوایی و پیشنهاد برندینگ بده."
    )

    provider = "statistical_fallback"
    summary = ""

    if config.GEMINI_API_KEY:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{config.GEMINI_MODEL}:generateContent?key={config.GEMINI_API_KEY}"
            async with httpx.AsyncClient(timeout=20.0) as client:
                r = await client.post(url, json={"contents": [{"parts": [{"text": prompt}]}]})
                r.raise_for_status()
                data = r.json()
                summary = data["candidates"][0]["content"]["parts"][0]["text"].strip()
                provider = "gemini"
        except Exception as exc:
            summary = f"[خطای اتصال به Gemini: {exc}]\n"

    elif config.OPENAI_API_KEY:
        try:
            url = f"{config.OPENAI_BASE_URL}/chat/completions"
            headers = {"Authorization": f"Bearer {config.OPENAI_API_KEY}"}
            async with httpx.AsyncClient(timeout=20.0) as client:
                r = await client.post(url, headers=headers, json={
                    "model": config.OPENAI_MODEL,
                    "messages": [{"role": "user", "content": prompt}],
                })
                r.raise_for_status()
                summary = r.json()["choices"][0]["message"]["content"].strip()
                provider = "openai"
        except Exception as exc:
            summary = f"[خطای اتصال به OpenAI: {exc}]\n"

    if provider == "statistical_fallback":
        top_titles = "، ".join(i["title"][:40] for i in items[:3]) or "موردی یافت نشد"
        price_note = f"بازه قیمت از {min_p} تا {max_p} (میانگین {avg_p})" if prices else "داده قیمتی ثبت نشده"
        summary += (
            f"گزارش واقعی بازار برای «{task['keyword']}»: تعداد {len(items)} مورد فعال پایش شد. "
            f"{price_note}. پرتکرارترین نمونه‌ها: {top_titles}. "
            f"پیشنهاد برای MegaStudio: تمرکز محتوا روی مزیت قیمتی و مقایسه محصولات این دسته."
        )

    now = utc_now()
    with get_conn(db_path or config.DB_PATH) as conn:
        cur = conn.execute(
            """INSERT INTO ai_reports (task_id, provider, summary, avg_price, min_price, max_price, items_count, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (task_id, provider, summary, avg_p, min_p, max_p, len(items), now),
        )
        rep_id = cur.lastrowid

    return {
        "id": rep_id,
        "task_id": task_id,
        "provider": provider,
        "summary": summary,
        "avg_price": avg_p,
        "min_price": min_p,
        "max_price": max_p,
        "items_count": len(items),
        "created_at": now,
    }
