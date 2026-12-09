package ir.megastudio.app;

import android.app.Activity;
import android.app.DownloadManager;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Bitmap;
import android.net.Uri;
import android.os.Bundle;
import android.os.Environment;
import android.view.Menu;
import android.view.MenuItem;
import android.webkit.DownloadListener;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.EditText;
import android.widget.Toast;
import androidx.annotation.Nullable;
import androidx.appcompat.app.AlertDialog;

public class MainActivity extends Activity {
    private static final String PREFS = "megastudio_settings";
    private static final String SERVER_KEY = "server_url";
    private static final String DEFAULT_SERVER = "http://127.0.0.1:8765";
    private WebView webView;
    private SharedPreferences prefs;
    private String currentUrl;

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        prefs = getSharedPreferences(PREFS, MODE_PRIVATE);
        currentUrl = prefs.getString(SERVER_KEY, DEFAULT_SERVER);
        webView = new WebView(this);
        setContentView(webView);
        configureWebView();
        loadServer();
    }

    private void configureWebView() {
        WebSettings s = webView.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setDatabaseEnabled(true);
        s.setAllowFileAccess(true);
        s.setAllowContentAccess(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        webView.setWebChromeClient(new WebChromeClient());
        webView.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest req) {
                String url = req.getUrl().toString();
                if (url.startsWith("megastudio://settings")) { showServerDialog(); return true; }
                if (url.startsWith("megastudio://retry")) { loadServer(); return true; }
                return false;
            }
            @Override public void onPageStarted(WebView view, String url, Bitmap favicon) { super.onPageStarted(view, url, favicon); }
            @Override public void onReceivedError(WebView view, WebResourceRequest req, WebResourceError error) {
                if (req.isForMainFrame()) showConnectionError();
            }
            @Override public void onReceivedError(WebView view, int errorCode, String description, String failingUrl) {
                showConnectionError();
            }
        });
        webView.setDownloadListener((url, userAgent, contentDisposition, mimeType, contentLength) -> {
            try {
                DownloadManager.Request request = new DownloadManager.Request(Uri.parse(url));
                request.setMimeType(mimeType);
                request.addRequestHeader("User-Agent", userAgent);
                request.setDescription("در حال دانلود از MegaStudio");
                request.setTitle(url.substring(url.lastIndexOf('/') + 1));
                request.allowScanningByMediaScanner();
                request.setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED);
                request.setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, url.substring(url.lastIndexOf('/') + 1));
                ((DownloadManager) getSystemService(DOWNLOAD_SERVICE)).enqueue(request);
                Toast.makeText(this, "دانلود شروع شد", Toast.LENGTH_SHORT).show();
            } catch (Exception e) { Toast.makeText(this, "دانلود انجام نشد: " + e.getMessage(), Toast.LENGTH_LONG).show(); }
        });
    }

    private void loadServer() {
        currentUrl = normalize(prefs.getString(SERVER_KEY, DEFAULT_SERVER));
        webView.loadUrl(currentUrl);
    }

    private String normalize(String raw) {
        String u = raw == null ? "" : raw.trim();
        if (!u.startsWith("http://") && !u.startsWith("https://")) u = "http://" + u;
        while (u.endsWith("/")) u = u.substring(0, u.length() - 1);
        return u;
    }

    private void showConnectionError() {
        String safe = currentUrl.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\"", "&quot;");
        String html = "<!doctype html><html lang='fa' dir='rtl'><meta name='viewport' content='width=device-width,initial-scale=1'>" +
                "<style>body{font-family:sans-serif;background:#eef2f6;padding:28px;color:#1e293b;text-align:center}" +
                ".card{max-width:520px;margin:40px auto;background:white;border-radius:20px;padding:28px;box-shadow:0 8px 30px #0001}" +
                "button{border:0;border-radius:12px;padding:14px 18px;margin:6px;font-size:16px;background:#0d9488;color:white}" +
                ".alt{background:#64748b}code{direction:ltr;display:block;word-break:break-all;margin:14px 0;color:#b45309}</style>" +
                "<div class='card'><h2>اتصال به سرور برقرار نشد</h2><p>سرور خاموش است یا آدرس آن درست نیست.</p><code>" + safe + "</code>" +
                "<button onclick=\"location.href='megastudio://settings'\">تغییر آدرس سرور</button>" +
                "<button class='alt' onclick=\"location.href='megastudio://retry'\">تلاش مجدد</button></div></html>";
        webView.loadDataWithBaseURL("file:///android_asset/", html, "text/html", "UTF-8", null);
    }

    private void showServerDialog() {
        final EditText input = new EditText(this);
        input.setSingleLine(true);
        input.setHint(DEFAULT_SERVER);
        input.setText(prefs.getString(SERVER_KEY, DEFAULT_SERVER));
        input.setSelectAllOnFocus(true);
        new AlertDialog.Builder(this)
                .setTitle("آدرس سرور MegaStudio")
                .setMessage("مثال: http://192.168.1.20:8765")
                .setView(input)
                .setNegativeButton("انصراف", null)
                .setNeutralButton("بازگشت به پیش‌فرض", (d, w) -> { prefs.edit().putString(SERVER_KEY, DEFAULT_SERVER).apply(); loadServer(); })
                .setPositiveButton("ذخیره و اتصال", (d, w) -> {
                    String url = normalize(input.getText().toString());
                    if (url.length() < 10) { Toast.makeText(this, "آدرس معتبر نیست", Toast.LENGTH_LONG).show(); return; }
                    prefs.edit().putString(SERVER_KEY, url).apply();
                    loadServer();
                }).show();
    }

    @Override public boolean onCreateOptionsMenu(Menu menu) {
        menu.add("تنظیمات سرور").setShowAsAction(MenuItem.SHOW_AS_ACTION_NEVER);
        menu.add("بارگذاری مجدد").setShowAsAction(MenuItem.SHOW_AS_ACTION_NEVER);
        return true;
    }
    @Override public boolean onOptionsItemSelected(MenuItem item) {
        if (item.getTitle().toString().contains("تنظیمات")) { showServerDialog(); return true; }
        if (item.getTitle().toString().contains("بارگذاری")) { loadServer(); return true; }
        return super.onOptionsItemSelected(item);
    }
    @Override public void onBackPressed() {
        if (webView.canGoBack()) webView.goBack(); else super.onBackPressed();
    }
}
