package in.bongopatrika.app;

import android.app.Activity;
import android.content.Intent;
import android.content.res.Configuration;
import android.graphics.Typeface;
import android.net.Uri;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.TextView;

/** দু'টি ট্যাব: খবর (সাইট) আর ভিজিটরের হিসাব। দু'টিই সাইট থেকে আসে, তাই রোজ নিজে থেকে নতুন হয়। */
public class MainActivity extends Activity {
    private static final String HOST = "skjasimuddin22-droid.github.io";
    private static final String BASE = "https://" + HOST + "/bongo-patrika/";
    private static final long STALE = 30 * 60 * 1000L;

    private final WebView[] web = new WebView[2];
    private final TextView[] tab = new TextView[2];
    private final String[] start = {BASE, BASE + "visitors.html"};
    private final boolean[] failed = new boolean[2];
    private ProgressBar bar;
    private LinearLayout error, root, tabs;
    private View line;
    private int current = 0;
    private long hiddenAt = 0;

    private int dp(int n) { return Math.round(n * getResources().getDisplayMetrics().density); }

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        FrameLayout stage = new FrameLayout(this);
        root.addView(stage, new LinearLayout.LayoutParams(-1, 0, 1));
        for (int i = 0; i < 2; i++) stage.addView(web[i] = makeWeb(i), new FrameLayout.LayoutParams(-1, -1));

        error = new LinearLayout(this);
        error.setOrientation(LinearLayout.VERTICAL);
        error.setGravity(Gravity.CENTER);
        error.setPadding(dp(32), 0, dp(32), 0);
        TextView msg = new TextView(this);
        msg.setText("সাইট খোলা গেল না। ইন্টারনেট চালু আছে কি না দেখুন।");
        msg.setTextSize(18);
        msg.setGravity(Gravity.CENTER);
        error.addView(msg);
        Button again = new Button(this);
        again.setText("আবার চেষ্টা করুন");
        again.setOnClickListener(new View.OnClickListener() { public void onClick(View v) { reload(current); } });
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-2, -2);
        lp.topMargin = dp(16);
        error.addView(again, lp);
        stage.addView(error, new FrameLayout.LayoutParams(-1, -1));

        bar = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        stage.addView(bar, new FrameLayout.LayoutParams(-1, dp(4), Gravity.TOP));

        line = new View(this);
        root.addView(line, new LinearLayout.LayoutParams(-1, Math.max(1, dp(1))));
        tabs = new LinearLayout(this);
        String[] names = {"খবর", "ভিজিটর"};
        for (int i = 0; i < 2; i++) {
            final int n = i;
            tab[i] = new TextView(this);
            tab[i].setText(names[i]);
            tab[i].setTextSize(18);
            tab[i].setGravity(Gravity.CENTER);
            tab[i].setOnClickListener(new View.OnClickListener() { public void onClick(View v) { pick(n); } });
            tabs.addView(tab[i], new LinearLayout.LayoutParams(0, dp(56), 1));
        }
        root.addView(tabs);
        setContentView(root);

        if (state != null) {
            current = state.getInt("tab");
            if (web[0].restoreState(state.getBundle("web")) == null) web[0].loadUrl(start[0]);
        } else web[0].loadUrl(start[0]);
        show();
    }

    private WebView makeWeb(final int i) {
        WebView w = new WebView(this);
        WebSettings s = w.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setUserAgentString(s.getUserAgentString() + " BongoPatrikaApp/1.0");
        w.setWebChromeClient(new WebChromeClient() {
            @Override public void onProgressChanged(WebView v, int p) {
                if (i == current) { bar.setProgress(p); bar.setVisibility(p < 100 ? View.VISIBLE : View.GONE); }
            }
        });
        w.setWebViewClient(new WebViewClient() {
            @SuppressWarnings("deprecation")
            @Override public boolean shouldOverrideUrlLoading(WebView v, String url) {
                Uri u = Uri.parse(url);
                boolean ours = "https".equals(u.getScheme()) && HOST.equals(u.getHost());
                if (ours && i == 0) return false;
                if (ours) { // ভিজিটর ট্যাবের খবরের লিংক খোলে খবরের ট্যাবে
                    if (url.startsWith(start[1])) return false;
                    failed[0] = false;
                    web[0].loadUrl(url);
                    pick(0);
                    return true;
                }
                String scheme = String.valueOf(u.getScheme());
                if (scheme.equals("https") || scheme.equals("http") || scheme.equals("mailto") || scheme.equals("tel")) {
                    try { startActivity(new Intent(Intent.ACTION_VIEW, u)); } catch (Exception ignored) { }
                }
                return true;
            }
            @Override public void onReceivedError(WebView v, WebResourceRequest r, WebResourceError e) {
                if (r.isForMainFrame()) { failed[i] = true; show(); }
            }
        });
        return w;
    }

    private void reload(int i) {
        failed[i] = false;
        String u = web[i].getUrl();
        web[i].loadUrl(u != null && u.startsWith(BASE) ? u : start[i]);
        show();
    }

    /** একই ট্যাবে আবার চাপলে প্রথম পাতায় ফেরে ও নতুন করে আনে। */
    private void pick(int i) {
        if (i == current && web[i].getUrl() != null) { failed[i] = false; web[i].loadUrl(start[i]); }
        else if (web[i].getUrl() == null) web[i].loadUrl(start[i]);
        current = i;
        show();
    }

    private void show() {
        int bg = getColor(R.color.bg);
        root.setBackgroundColor(bg);
        error.setBackgroundColor(bg);
        line.setBackgroundColor(getColor(R.color.line));
        for (int i = 0; i < 2; i++) {
            web[i].setBackgroundColor(bg);
            web[i].setVisibility(i == current ? View.VISIBLE : View.GONE);
            tab[i].setTextColor(getColor(i == current ? R.color.on : R.color.soft));
            tab[i].setTypeface(Typeface.DEFAULT, i == current ? Typeface.BOLD : Typeface.NORMAL);
            tab[i].setSelected(i == current);
        }
        bar.setVisibility(web[current].getProgress() < 100 && !failed[current] ? View.VISIBLE : View.GONE);
        error.setVisibility(failed[current] ? View.VISIBLE : View.GONE);
        if (web[1].getUrl() == null && current == 1 && !failed[1]) web[1].loadUrl(start[1]);
    }

    @Override public void onConfigurationChanged(Configuration c) { super.onConfigurationChanged(c); show(); }

    @SuppressWarnings("deprecation")
    @Override public void onBackPressed() {
        if (!failed[current] && web[current].canGoBack()) web[current].goBack();
        else if (current == 1) pick(0);
        else super.onBackPressed();
    }

    @Override protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        Bundle b = new Bundle();
        web[0].saveState(b);
        out.putBundle("web", b);
        out.putInt("tab", current);
    }

    @Override protected void onStop() { super.onStop(); hiddenAt = System.currentTimeMillis(); }

    @Override protected void onStart() {
        super.onStart();
        if (hiddenAt > 0 && System.currentTimeMillis() - hiddenAt > STALE) { failed[0] = false; web[0].loadUrl(start[0]); show(); }
    }

    @Override protected void onDestroy() { for (WebView w : web) w.destroy(); super.onDestroy(); }
}
