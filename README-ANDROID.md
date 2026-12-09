# MegaStudio Android WebView

این پروژه APK اندرویدی رابط MegaStudio را می‌سازد. APK بک‌اند Python را داخل خود اجرا نمی‌کند و به سروری وصل می‌شود که `backend/run.sh` روی آن اجرا شده است.

آدرس پیش‌فرض داخل برنامه: `http://127.0.0.1:8765`

برای اتصال به کامپیوتر داخل شبکه، در منوی برنامه آدرسی مثل `http://192.168.1.20:8765` وارد کنید. بک‌اند باید با `HOST=0.0.0.0 PORT=8765 bash run.sh` اجرا شود و گوشی و کامپیوتر در یک شبکه باشند.

برای ساخت APK در GitHub، پروژه را push کنید و از Actions، workflow `Build MegaStudio APK` را اجرا کنید. خروجی در artifact با نام `MegaStudio-debug-apk` قرار می‌گیرد.

کلیدهای Gemini، OpenAI، تلگرام و webhook را داخل APK قرار ندهید. آن‌ها فقط در `.env` روی سرور بک‌اند نگهداری شوند.
