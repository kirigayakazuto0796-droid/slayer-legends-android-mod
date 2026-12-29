package org.slayerlegends.offlineprofile;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;

import java.io.IOException;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import org.json.JSONException;
import org.json.JSONObject;

public final class MainActivity extends Activity {
    private static final int REQUEST_IMPORT = 100;
    private static final int REQUEST_EXPORT = 101;
    private static final String APP_URL = "file:///android_asset/index.html";

    private WebView webView;
    private ValueCallback<Uri[]> fileChooserCallback;
    private byte[] pendingExport;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        webView = new WebView(this);

        WebSettings settings = webView.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setAllowFileAccess(true);
        settings.setAllowContentAccess(true);
        settings.setAllowFileAccessFromFileURLs(false);
        settings.setAllowUniversalAccessFromFileURLs(false);
        settings.setBlockNetworkLoads(true);

        webView.addJavascriptInterface(new OfflineBridge(), "OfflineBridge");
        webView.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                return !isLocalAppUrl(request.getUrl());
            }

            @Override
            public boolean shouldOverrideUrlLoading(WebView view, String url) {
                return !APP_URL.equals(url);
            }
        });
        webView.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(
                    WebView view,
                    ValueCallback<Uri[]> callback,
                    FileChooserParams params
            ) {
                if (fileChooserCallback != null) {
                    fileChooserCallback.onReceiveValue(null);
                }
                fileChooserCallback = callback;
                try {
                    startActivityForResult(params.createIntent(), REQUEST_IMPORT);
                    return true;
                } catch (ActivityNotFoundException exception) {
                    fileChooserCallback = null;
                    callback.onReceiveValue(null);
                    Toast.makeText(MainActivity.this, "No file picker is available.", Toast.LENGTH_LONG).show();
                    return false;
                }
            }
        });

        setContentView(webView);
        webView.loadUrl(APP_URL);
    }

    private boolean isLocalAppUrl(Uri uri) {
        return "file".equals(uri.getScheme())
                && "android_asset".equals(uri.getHost())
                && "/index.html".equals(uri.getPath());
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode == REQUEST_IMPORT) {
            if (fileChooserCallback != null) {
                fileChooserCallback.onReceiveValue(
                        WebChromeClient.FileChooserParams.parseResult(resultCode, data)
                );
                fileChooserCallback = null;
            }
            return;
        }
        if (requestCode == REQUEST_EXPORT) {
            writeExport(resultCode, data);
        }
    }

    private void writeExport(int resultCode, Intent data) {
        if (resultCode != RESULT_OK || data == null || data.getData() == null || pendingExport == null) {
            pendingExport = null;
            return;
        }
        try (OutputStream output = getContentResolver().openOutputStream(data.getData())) {
            if (output == null) {
                throw new IOException("Unable to open selected file");
            }
            output.write(pendingExport);
            Toast.makeText(this, "JSON backup saved.", Toast.LENGTH_LONG).show();
        } catch (IOException exception) {
            Toast.makeText(this, "Could not save JSON backup.", Toast.LENGTH_LONG).show();
        } finally {
            pendingExport = null;
        }
    }

    @Override
    public void onBackPressed() {
        if (webView != null && webView.canGoBack()) {
            webView.goBack();
        } else {
            super.onBackPressed();
        }
    }

    @Override
    protected void onDestroy() {
        if (webView != null) {
            webView.destroy();
            webView = null;
        }
        super.onDestroy();
    }

    private final class OfflineBridge {
        @JavascriptInterface
        public String getProfiles() {
            return getPreferences(MODE_PRIVATE).getString("profiles", "{}");
        }

        @JavascriptInterface
        public boolean setProfiles(String json) {
            try {
                new JSONObject(json);
                return getPreferences(MODE_PRIVATE).edit().putString("profiles", json).commit();
            } catch (JSONException exception) {
                return false;
            }
        }

        @JavascriptInterface
        public void saveJson(String profileId, String json) {
            runOnUiThread(() -> {
                String safeName = profileId.replaceAll("[^A-Za-z0-9_-]", "_");
                pendingExport = json.getBytes(StandardCharsets.UTF_8);
                Intent intent = new Intent(Intent.ACTION_CREATE_DOCUMENT);
                intent.addCategory(Intent.CATEGORY_OPENABLE);
                intent.setType("application/json");
                intent.putExtra(Intent.EXTRA_TITLE, safeName + ".json");
                try {
                    startActivityForResult(intent, REQUEST_EXPORT);
                } catch (ActivityNotFoundException exception) {
                    pendingExport = null;
                    Toast.makeText(MainActivity.this, "No file picker is available.", Toast.LENGTH_LONG).show();
                }
            });
        }
    }
}
