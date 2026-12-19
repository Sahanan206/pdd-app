
package com.sahana.smartlab

import android.os.Bundle
import android.webkit.WebChromeClient
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.appcompat.app.AppCompatActivity
import android.os.Build

class MainActivity : AppCompatActivity() {

    private lateinit var smartLabWebView: WebView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        // Enable WebView remote debugging for debug builds.
        // This is what makes the WEBVIEW context available to Appium/ChromeDriver.
        if (BuildConfig.DEBUG) {
            WebView.setWebContentsDebuggingEnabled(true)
        }

        smartLabWebView = WebView(this)

        smartLabWebView.settings.apply {
            javaScriptEnabled = true
            domStorageEnabled = true
            loadWithOverviewMode = true
            useWideViewPort = true
        }

        smartLabWebView.webViewClient = WebViewClient()
        smartLabWebView.webChromeClient = WebChromeClient()

        setContentView(smartLabWebView)

        if (savedInstanceState == null) {
            smartLabWebView.loadUrl(BuildConfig.SMARTLAB_WEB_URL)
        } else {
            smartLabWebView.restoreState(savedInstanceState)
        }
    }

    override fun onSaveInstanceState(outState: Bundle) {
        smartLabWebView.saveState(outState)
        super.onSaveInstanceState(outState)
    }

    @Deprecated("Deprecated in Android API")
    override fun onBackPressed() {
        if (smartLabWebView.canGoBack()) {
            smartLabWebView.goBack()
        } else {
            super.onBackPressed()
        }
    }

    override fun onDestroy() {
        smartLabWebView.destroy()
        super.onDestroy()
    }
}
