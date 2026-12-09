(function () {
  "use strict";

  const TXT = {
    fa: {
      title: "📊 هوش بازار (Market Intelligence)",
      sub: "پایش واقعی قیمت، کلمات کلیدی، تحلیل هوش مصنوعی و اتصال مستقیم به MegaStudio",
      statusLoading: "در حال بررسی وضعیت سرور…",
      addTask: "افزودن وظیفه پایش",
      presetBtn: "⚡ پرکردن نمونه واقعی (DummyJSON)",
      namePh: "نام وظیفه (مثلاً: پایش گوشی و لوازم دیجیتال)",
      kwPh: "کلمه کلیدی (یا * برای همه)",
      urlPh: "آدرس منبع (JSON API / RSS / HTML)",
      minPh: "حداقل قیمت (اختیاری)",
      maxPh: "حداکثر قیمت (اختیاری)",
      intPh: "بازه زمانی (دقیقه)",
      createBtn: "➕ ثبت وظیفه",
      testAlertBtn: "🔔 تست اعلان",
      refreshBtn: "🔄 بروزرسانی",
      tasksTitle: "وظایف پایش",
      itemsTitle: "محصولات و داده‌های واقعی پایش‌شده",
      reportsTitle: "گزارش‌های تحلیلی",
      runBtn: "▶ اجرا",
      analyzeBtn: "🤖 تحلیل",
      bridgeBtn: "🚀 انتقال به MegaStudio",
      delBtn: "🗑 حذف",
      noTasks: "هنوز وظیفه‌ای ثبت نشده است.",
      noItems: "هنوز داده‌ای دریافت نشده — روی «▶ اجرا» بزنید.",
      noReports: "هنوز گزارشی تولید نشده — روی «🤖 تحلیل» بزنید.",
      bridgedOk: "✅ داده‌های واقعی بازار به فرم MegaStudio منتقل شد و پکیج در حال ساخت است."
    },
    en: {
      title: "📊 Market Intelligence",
      sub: "Real-time price & keyword monitoring, AI analysis, and direct MegaStudio bridge",
      statusLoading: "Checking server status…",
      addTask: "Add Monitoring Task",
      presetBtn: "⚡ Load Real Sample (DummyJSON)",
      namePh: "Task name (e.g., Tech Products Monitor)",
      kwPh: "Keyword (or * for all)",
      urlPh: "Source URL (JSON API / RSS / HTML)",
      minPh: "Min price (optional)",
      maxPh: "Max price (optional)",
      intPh: "Interval (minutes)",
      createBtn: "➕ Create Task",
      testAlertBtn: "🔔 Test Alert",
      refreshBtn: "🔄 Refresh",
      tasksTitle: "Monitoring Tasks",
      itemsTitle: "Monitored Real Items",
      reportsTitle: "Analytical Reports",
      runBtn: "▶ Run",
      analyzeBtn: "🤖 Analyze",
      bridgeBtn: "🚀 Send to MegaStudio",
      delBtn: "🗑 Delete",
      noTasks: "No monitoring tasks yet.",
      noItems: "No items fetched yet — click '▶ Run' on a task.",
      noReports: "No reports yet — click '🤖 Analyze' on a task.",
      bridgedOk: "✅ Real market data sent to MegaStudio form!"
    }
  };

  function getLang() {
    const l = (document.documentElement.lang || "fa").toLowerCase();
    return l === "fa" ? "fa" : "en";
  }

  function t(k) {
    return (TXT[getLang()] || TXT.en)[k] || k;
  }

  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  async function api(path, opts = {}) {
    const res = await fetch(path, {
      headers: { "Content-Type": "application/json" },
      ...opts
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
    return data;
  }

  function notify(msg, isErr = false) {
    const box = document.getElementById("miNotice");
    if (!box) return;
    box.style.display = "block";
    box.style.background = isErr ? "#fef2f2" : "#f0fdfa";
    box.style.color = isErr ? "#b91c1c" : "#0f766e";
    box.style.borderColor = isErr ? "#fecaca" : "#99f6e4";
    box.textContent = msg;
  }

  async function loadAll() {
    try {
      const [health, tasks, items, reports] = await Promise.all([
        api("/api/health"),
        api("/api/tasks"),
        api("/api/items?limit=25"),
        api("/api/reports?limit=10")
      ]);
      renderHealth(health);
      renderTasks(tasks);
      renderItems(items);
      renderReports(reports);
    } catch (e) {
      notify("خطا در اتصال به بک‌اند Market Intelligence: " + e.message, true);
    }
  }

  function renderHealth(h) {
    const el = document.getElementById("miHealth");
    if (!el) return;
    const cfg = h.config || {};
    el.innerHTML =
      `<span class="badge b">Server: ${esc(h.status)}</span> ` +
      `<span class="badge">Scheduler: ${h.scheduler_running ? "ON" : "OFF"}</span> ` +
      `<span class="badge">AI: ${esc(cfg.ai_provider)}</span> ` +
      `<span class="badge">Tasks: ${h.tasks_count}</span> ` +
      `<span class="badge">Items: ${h.items_count}</span> ` +
      `<span class="badge">Telegram: ${cfg.telegram_configured ? "ON" : "OFF"}</span>`;
  }

  function renderTasks(tasks) {
    const el = document.getElementById("miTasks");
    if (!el) return;
    if (!tasks.length) {
      el.innerHTML = `<p class="hint">${esc(t("noTasks"))}</p>`;
      return;
    }
    el.innerHTML = tasks.map(tk => `
      <div class="item">
        <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;align-items:center">
          <div>
            <b>${esc(tk.name)}</b>
            <span class="badge b">${esc(tk.keyword)}</span>
            <span class="badge">${esc(tk.source_type)}</span>
            <span class="badge ${tk.last_status === "error" ? "a" : "b"}">${esc(tk.last_status)}</span>
          </div>
          <div style="display:flex;gap:6px;flex-wrap:wrap">
            <button class="btn btn-primary" style="padding:8px 14px;font-size:13px" data-mi-run="${tk.id}">${esc(t("runBtn"))}</button>
            <button class="btn btn-accent" style="padding:8px 14px;font-size:13px" data-mi-analyze="${tk.id}">${esc(t("analyzeBtn"))}</button>
            <button class="btn btn-ghost" style="padding:8px 14px;font-size:13px" data-mi-bridge="${tk.id}">${esc(t("bridgeBtn"))}</button>
            <button class="btn btn-ghost" style="padding:8px 14px;font-size:13px" data-mi-del="${tk.id}">${esc(t("delBtn"))}</button>
          </div>
        </div>
        <div style="font-size:12.5px;color:#64748b;margin-top:8px;word-break:break-all">
          URL: ${esc(tk.source_url)} | Interval: ${tk.interval_minutes}m
          ${tk.min_price != null ? ` | Min: ${tk.min_price}` : ""}
          ${tk.max_price != null ? ` | Max: ${tk.max_price}` : ""}
          ${tk.last_error ? `<div style="color:#b91c1c;margin-top:4px">Error: ${esc(tk.last_error)}</div>` : ""}
        </div>
      </div>
    `).join("");

    el.querySelectorAll("[data-mi-run]").forEach(b => b.onclick = async () => {
      try {
        notify("در حال اجرای پایش واقعی…");
        const r = await api(`/api/tasks/${b.dataset.miRun}/run`, { method: "POST" });
        notify(`پایش انجام شد: ${r.matched} مورد منطبق، ${r.new_items} مورد جدید.`);
        loadAll();
      } catch (e) { notify(e.message, true); }
    });

    el.querySelectorAll("[data-mi-analyze]").forEach(b => b.onclick = async () => {
      try {
        notify("در حال تولید گزارش تحلیلی…");
        const r = await api(`/api/analyze/${b.dataset.miAnalyze}`, { method: "POST" });
        notify(`گزارش با موتور ${r.provider} تولید شد.`);
        loadAll();
      } catch (e) { notify(e.message, true); }
    });

    el.querySelectorAll("[data-mi-bridge]").forEach(b => b.onclick = async () => {
      const tk = tasks.find(x => String(x.id) === b.dataset.miBridge);
      if (!tk) return;
      try {
        const items = await api(`/api/items?task_id=${tk.id}&limit=10`);
        const prices = items.map(i => i.price).filter(p => p != null);
        const avg = prices.length ? (prices.reduce((a, c) => a + c, 0) / prices.length).toFixed(2) : null;
        const sample = items.slice(0, 3).map(i => i.title).join("، ");
        const ideaEl = document.getElementById("fIdea");
        const indEl = document.getElementById("fIndustry");
        const audEl = document.getElementById("fAudience");
        if (ideaEl) {
          ideaEl.value = `برند و کمپین برای «${tk.keyword}» بر اساس پایش واقعی بازار (${items.length} محصول` +
            (avg ? `، میانگین قیمت ${avg}` : "") + (sample ? `؛ نمونه‌ها: ${sample}` : "") + ")";
        }
        if (indEl && !indEl.value.trim()) indEl.value = tk.name;
        if (audEl && !audEl.value.trim()) audEl.value = "خریداران آنلاین حساس به قیمت و کیفیت";
        notify(t("bridgedOk"));
        if (window.MegaStudioUI && window.MegaStudioUI.generate) {
          window.MegaStudioUI.generate();
        }
      } catch (e) { notify(e.message, true); }
    });

    el.querySelectorAll("[data-mi-del]").forEach(b => b.onclick = async () => {
      try {
        await api(`/api/tasks/${b.dataset.miDel}`, { method: "DELETE" });
        notify("وظیفه حذف شد.");
        loadAll();
      } catch (e) { notify(e.message, true); }
    });
  }

  function renderItems(items) {
    const el = document.getElementById("miItems");
    if (!el) return;
    if (!items.length) {
      el.innerHTML = `<p class="hint">${esc(t("noItems"))}</p>`;
      return;
    }
    el.innerHTML = `<div style="overflow-x:auto"><table class="t">
      <thead><tr><th>عنوان</th><th>قیمت</th><th>منبع</th><th>لینک</th></tr></thead>
      <tbody>${items.map(it => `
        <tr>
          <td class="wrap">${esc(it.title)}</td>
          <td>${it.price != null ? esc(it.price) + " " + esc(it.currency || "") : "—"}</td>
          <td><span class="badge">${esc(it.source)}</span></td>
          <td><a href="${esc(it.url)}" target="_blank" rel="noopener">مشاهده</a></td>
        </tr>`).join("")}
      </tbody></table></div>`;
  }

  function renderReports(reports) {
    const el = document.getElementById("miReports");
    if (!el) return;
    if (!reports.length) {
      el.innerHTML = `<p class="hint">${esc(t("noReports"))}</p>`;
      return;
    }
    el.innerHTML = reports.map(r => `
      <div class="item">
        <div style="margin-bottom:8px">
          <span class="badge b">${esc(r.provider)}</span>
          <span class="badge">Items: ${r.items_count}</span>
          ${r.avg_price != null ? `<span class="badge a">Avg: ${r.avg_price} (${r.min_price}–${r.max_price})</span>` : ""}
        </div>
        <p style="margin:0;white-space:pre-wrap">${esc(r.summary)}</p>
      </div>
    `).join("");
  }

  function mountUI() {
    const host = document.getElementById("miRoot");
    if (!host) return;
    host.innerHTML = `
      <section class="card" id="miCard">
        <h2>${esc(t("title"))}</h2>
        <p class="hint" style="margin-top:-12px;margin-bottom:16px">${esc(t("sub"))}</p>
        <div id="miHealth" style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:16px">${esc(t("statusLoading"))}</div>
        <div id="miNotice" style="display:none;padding:12px 16px;border-radius:12px;border:1px solid;margin-bottom:16px;font-size:14px"></div>

        <div class="grid">
          <div><input type="text" id="miName" placeholder="${esc(t("namePh"))}"></div>
          <div><input type="text" id="miKeyword" placeholder="${esc(t("kwPh"))}"></div>
          <div>
            <select id="miSourceType">
              <option value="json_api">JSON API</option>
              <option value="rss">RSS / Atom Feed</option>
              <option value="html">HTML Page</option>
            </select>
          </div>
          <div><input type="text" id="miUrl" placeholder="${esc(t("urlPh"))}"></div>
          <div><input type="text" id="miMin" placeholder="${esc(t("minPh"))}"></div>
          <div><input type="text" id="miMax" placeholder="${esc(t("maxPh"))}"></div>
        </div>
        <div class="actions">
          <button class="btn btn-primary" id="miCreateBtn">${esc(t("createBtn"))}</button>
          <button class="btn btn-ghost" id="miPresetBtn">${esc(t("presetBtn"))}</button>
          <button class="btn btn-ghost" id="miAlertBtn">${esc(t("testAlertBtn"))}</button>
          <button class="btn btn-ghost" id="miRefreshBtn">${esc(t("refreshBtn"))}</button>
        </div>

        <div style="margin-top:24px">
          <h3 style="color:var(--brand);margin:0 0 12px">${esc(t("tasksTitle"))}</h3>
          <div id="miTasks"></div>
        </div>
        <div style="margin-top:24px">
          <h3 style="color:var(--brand);margin:0 0 12px">${esc(t("itemsTitle"))}</h3>
          <div id="miItems"></div>
        </div>
        <div style="margin-top:24px">
          <h3 style="color:var(--brand);margin:0 0 12px">${esc(t("reportsTitle"))}</h3>
          <div id="miReports"></div>
        </div>
      </section>
    `;

    document.getElementById("miPresetBtn").onclick = () => {
      document.getElementById("miName").value = "پایش بازار محصولات دیجیتال";
      document.getElementById("miKeyword").value = "phone";
      document.getElementById("miSourceType").value = "json_api";
      document.getElementById("miUrl").value = "https://dummyjson.com/products/search?q=phone";
      document.getElementById("miMin").value = "100";
      document.getElementById("miMax").value = "2000";
    };

    document.getElementById("miCreateBtn").onclick = async () => {
      try {
        const minV = document.getElementById("miMin").value.trim();
        const maxV = document.getElementById("miMax").value.trim();
        await api("/api/tasks", {
          method: "POST",
          body: JSON.stringify({
            name: document.getElementById("miName").value.trim(),
            keyword: document.getElementById("miKeyword").value.trim(),
            source_type: document.getElementById("miSourceType").value,
            source_url: document.getElementById("miUrl").value.trim(),
            min_price: minV ? parseFloat(minV) : null,
            max_price: maxV ? parseFloat(maxV) : null,
            interval_minutes: 60,
            enabled: true
          })
        });
        notify("✅ وظیفه پایش ثبت شد.");
        loadAll();
      } catch (e) { notify(e.message, true); }
    };

    document.getElementById("miAlertBtn").onclick = async () => {
      try {
        const r = await api("/api/alerts/test", { method: "POST", body: JSON.stringify({}) });
        notify("نتیجه تست اعلان: " + JSON.stringify(r.results));
      } catch (e) { notify(e.message, true); }
    };

    document.getElementById("miRefreshBtn").onclick = loadAll;
    loadAll();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", mountUI);
  } else {
    mountUI();
  }
})();
