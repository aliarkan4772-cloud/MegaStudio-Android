import asyncio
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from backend import app as app_mod
from backend import database, monitor, ai_analyzer, notifier, scheduler, sources


@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    db = tmp_path / "test_mi.db"
    database.init_db(db)
    monkeypatch.setattr(app_mod.config, "DB_PATH", db)
    monkeypatch.setattr(database, "DB_PATH", db)
    monkeypatch.setattr(monitor.config, "DB_PATH", db)
    monkeypatch.setattr(ai_analyzer.config, "DB_PATH", db)
    monkeypatch.setattr(notifier.config, "DB_PATH", db)
    app_mod.scheduler.db_path = db
    return db


def test_megastudio_ui_and_bridge_served(temp_db):
    client = TestClient(app_mod.app)
    r = client.get("/")
    assert r.status_code == 200
    assert "MegaStudio" in r.text
    assert "window.MegaEngine" in r.text
    assert 'id="miRoot"' in r.text
    assert "boating magazine marketplace seller certification" not in r.text

    r_js = client.get("/static/market-intelligence.js")
    assert r_js.status_code == 200
    assert "data-mi-bridge" in r_js.text


def test_health_and_api_key_security(temp_db, monkeypatch):
    monkeypatch.setattr(app_mod.config, "GEMINI_API_KEY", "SECRET_KEY_12345")
    client = TestClient(app_mod.app)
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert "SECRET_KEY_12345" not in r.text
    assert body["config"]["gemini_configured"] is True


def test_full_monitor_price_history_scheduler_ai_alerts(temp_db, monkeypatch):
    # شبیه‌سازی دو مرحله دریافت داده واقعی برای تست تغییر قیمت و تاریخچه قیمت
    batches = [
        [
            {"external_id": "p1", "title": "Pro Phone X", "price": 500.0, "currency": "USD", "url": "https://example.com/1", "source": "json_api", "summary": "flagship phone"},
            {"external_id": "p2", "title": "Cheap Cable", "price": 10.0, "currency": "USD", "url": "https://example.com/2", "source": "json_api", "summary": "accessory"},
        ],
        [
            {"external_id": "p1", "title": "Pro Phone X", "price": 450.0, "currency": "USD", "url": "https://example.com/1", "source": "json_api", "summary": "flagship phone"},
        ],
    ]
    call_idx = {"i": 0}

    async def fake_fetch(source_type, source_url, keyword, timeout=15.0):
        idx = min(call_idx["i"], len(batches) - 1)
        call_idx["i"] += 1
        return batches[idx]

    monkeypatch.setattr(monitor, "fetch_source", fake_fetch)

    client = TestClient(app_mod.app)

    # 1. ساخت تسک با فیلتر کلمه کلیدی و بازه قیمت
    t = client.post("/api/tasks", json={
        "name": "Phone Watch",
        "keyword": "phone",
        "source_type": "json_api",
        "source_url": "https://dummyjson.com/products/search?q=phone",
        "min_price": 100,
        "max_price": 1000,
        "interval_minutes": 30,
        "enabled": True,
    })
    assert t.status_code == 200
    task_id = t.json()["id"]

    # 2. اجرای اول (ذخیره محصول و ثبت اعلان)
    r1 = client.post(f"/api/tasks/{task_id}/run")
    assert r1.status_code == 200
    assert r1.json()["matched"] == 1
    assert r1.json()["new_items"] == 1

    # 3. اجرای دوم (تشخیص کاهش قیمت ۵۰۰ -> ۴۵۰)
    r2 = client.post(f"/api/tasks/{task_id}/run")
    assert r2.status_code == 200
    assert r2.json()["price_drops"] == 1

    # 4. بررسی ذخیره و تاریخچه قیمت
    items = client.get(f"/api/items?task_id={task_id}").json()
    assert len(items) == 1
    assert items[0]["price"] == 450.0
    hist = client.get(f"/api/items/{items[0]['id']}/history").json()
    assert len(hist) == 2
    assert [h["price"] for h in hist] == [500.0, 450.0]

    # 5. بررسی تحلیل و تولید گزارش
    rep = client.post(f"/api/analyze/{task_id}")
    assert rep.status_code == 200
    assert rep.json()["items_count"] == 1
    assert rep.json()["avg_price"] == 450.0

    # 6. بررسی اعلان‌ها
    alerts = client.get("/api/alerts").json()
    assert len(alerts) >= 2


def test_connection_error_handling(temp_db, monkeypatch):
    async def broken_fetch(*args, **kwargs):
        raise RuntimeError("Network unreachable")

    monkeypatch.setattr(monitor, "fetch_source", broken_fetch)
    client = TestClient(app_mod.app)
    t = client.post("/api/tasks", json={
        "name": "Broken Source",
        "keyword": "*",
        "source_type": "json_api",
        "source_url": "https://invalid.local/feed",
        "interval_minutes": 60,
    }).json()
    res = client.post(f"/api/tasks/{t['id']}/run").json()
    assert res["status"] == "error"
    assert "Network unreachable" in res["error"]
