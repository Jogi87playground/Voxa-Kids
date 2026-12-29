package pl.aquariuscodex.voxakids;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.media.AudioAttributes;
import android.media.AudioFormat;
import android.media.AudioManager;
import android.media.AudioRecord;
import android.media.MediaRecorder;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.speech.tts.Voice;
import android.util.AtomicFile;
import android.util.Base64;
import android.view.View;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.ValueCallback;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.Locale;
import java.util.Set;

/** Okno aplikacji. Ćwiczenia są w assets, a tutaj jest zapis danych, lektor z urządzenia, mikrofon i przycisk Wstecz. */
public class MainActivity extends Activity {
    private static final String PAGE = "file:///android_asset/index.html";

    private WebView web;
    private AtomicFile store;
    private volatile TextToSpeech tts;
    private volatile String ttsStatus = "start";
    private volatile boolean paused;
    private boolean immersive;
    private volatile Mic mic;
    private String micAnswer;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        store = new AtomicFile(new File(getFilesDir(), "voxa.json"));
        setVolumeControlStream(AudioManager.STREAM_MUSIC);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        startTts();
        openPage();
    }

    private void openPage() {
        web = new WebView(this);
        web.setBackgroundColor(0xFFFFF8EC);
        web.setOverScrollMode(View.OVER_SCROLL_NEVER);
        if (Build.VERSION.SDK_INT >= 26) web.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO_EXCLUDE_DESCENDANTS);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setBlockNetworkLoads(true);
        s.setAllowContentAccess(false);
        s.setGeolocationEnabled(false);
        s.setTextZoom(100);
        s.setSupportZoom(false);
        s.setMediaPlaybackRequiresUserGesture(false);       // papuga i dzięcioł odzywają się same
        web.addJavascriptInterface(new Bridge(), "VoxaAndroid");
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, String url) {
                return true;                    // aplikacja nie otwiera żadnych stron
            }

            @Override
            public boolean onRenderProcessGone(WebView view, RenderProcessGoneDetail detail) {
                if (view == web) {              // system zabrał pamięć: otwieramy ekran od nowa, dane są w pliku
                    view.destroy();
                    openPage();
                }
                return true;
            }
        });
        setContentView(web);
        web.loadUrl(PAGE);
    }

    private void js(final String code) {
        runOnUiThread(new Runnable() {
            @Override
            public void run() {
                if (web != null) web.evaluateJavascript(code, null);
            }
        });
    }

    // ------------------------------------------------------------ lektor
    private void startTts() {
        setTtsStatus("start");
        tts = new TextToSpeech(this, new TextToSpeech.OnInitListener() {
            @Override
            public void onInit(final int result) {
                new Handler(Looper.getMainLooper()).post(new Runnable() {   // dopiero po przypisaniu pola tts
                    @Override
                    public void run() {
                        if (result == TextToSpeech.SUCCESS) chooseVoice(); else setTtsStatus("none");
                    }
                });
            }
        });
    }

    private volatile String language = "pl";
    private Locale locale() {
        switch (language) {
            case "de": return Locale.GERMANY;
            case "en": return Locale.UK;
            case "es": return new Locale("es", "ES");
            case "pt": return new Locale("pt", "PT");
            case "ru": return new Locale("ru", "RU");
            case "zh": return Locale.SIMPLIFIED_CHINESE;
            default: return new Locale("pl", "PL");
        }
    }

    /** Wybiera głos w języku aplikacji, który działa bez internetu. Głosu sieciowego nie używamy, bo wysyłałby tekst na zewnątrz. */
    private void chooseVoice() {
        TextToSpeech t = tts;
        if (t == null) return;
        Voice best = null;
        try {
            t.setLanguage(locale());
            Set<Voice> voices = t.getVoices();
            Voice now = t.getVoice();
            if (voices != null) {
                for (Voice v : voices) {
                    if (!offlineVoice(v)) continue;
                    if (now != null && v.getName().equals(now.getName())) { best = v; break; }
                    if (best == null || score(v) > score(best)) best = v;
                }
            }
            if (best == null && offlineVoice(now)) best = now;
            if (best != null && t.setVoice(best) != TextToSpeech.SUCCESS) best = null;
        } catch (RuntimeException e) {          // niektóre silniki mowy zgłaszają tu błędy
            best = null;
        }
        if (best == null) { setTtsStatus("missing"); return; }
        t.setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA)
                .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build());
        t.setOnUtteranceProgressListener(new UtteranceProgressListener() {
            @Override public void onStart(String id) { }
            @Override public void onDone(String id) { spoken(id); }
            @Override public void onError(String id) { spoken(id); }
            @Override public void onStop(String id, boolean interrupted) { spoken(id); }
        });
        setTtsStatus("ok");
    }

    private int score(Voice v) {                 // najpierw właściwy kraj (np. portugalski z Portugalii, a nie z Brazylii), potem jakość
        return (locale().getCountry().equals(v.getLocale().getCountry()) ? 100000 : 0) + v.getQuality();
    }
    private boolean offlineVoice(Voice v) {
        if (v == null || v.getLocale() == null || v.isNetworkConnectionRequired()) return false;
        String lang = v.getLocale().getLanguage();
        if (!language.equals(lang) && !locale().getISO3Language().equals(lang)) return false;
        return v.getFeatures() == null || !v.getFeatures().contains(TextToSpeech.Engine.KEY_FEATURE_NOT_INSTALLED);
    }

    private void spoken(String id) {
        if (id != null && id.matches("\\d+")) js("window.onVoxaTts&&onVoxaTts('" + id + "')");
    }

    private void setTtsStatus(String s) {
        ttsStatus = s;
        js("window.onVoxaTtsStatus&&onVoxaTtsStatus('" + s + "')");
    }

    // ------------------------------------------------------------ mikrofon
    /** Czyta dźwięk do krótkiego bufora w pamięci. Nic nie jest zapisywane ani wysyłane. */
    private static final class Mic extends Thread {
        private static final int RATE = 16000, FRAME = 640, KEEP = 50 * FRAME;      // ramka 20 ms, najwyżej 1 s zaległości
        private final AudioRecord rec;
        private final byte[] ring = new byte[KEEP];
        private long written, read;
        private volatile boolean on = true;

        private Mic(AudioRecord rec) { super("mikrofon"); this.rec = rec; }

        static Mic open() {
            for (int source : new int[]{MediaRecorder.AudioSource.VOICE_RECOGNITION, MediaRecorder.AudioSource.MIC}) {
                AudioRecord r = null;
                try {
                    int min = AudioRecord.getMinBufferSize(RATE, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT);
                    r = new AudioRecord(source, RATE, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT, Math.max(min, 4 * FRAME));
                    if (r.getState() == AudioRecord.STATE_INITIALIZED) {
                        r.startRecording();
                        if (r.getRecordingState() == AudioRecord.RECORDSTATE_RECORDING) {
                            Mic m = new Mic(r);
                            m.start();
                            return m;
                        }
                    }
                } catch (RuntimeException e) { /* brak zgody albo mikrofon zajęty: próbujemy drugiego źródła */ }
                if (r != null) r.release();
            }
            return null;
        }

        @Override
        public void run() {
            byte[] b = new byte[FRAME];
            try {
                while (on) {
                    int n = rec.read(b, 0, FRAME);
                    if (n <= 0) { if (n < 0) break; continue; }
                    synchronized (ring) {
                        for (int i = 0; i < n; i++) ring[(int) (written++ % KEEP)] = b[i];
                        if (written - read > KEEP) read = (written - KEEP + FRAME - 1) / FRAME * FRAME;
                    }
                }
            } finally {
                try { rec.stop(); } catch (RuntimeException e) { /* już zatrzymany */ }
                rec.release();
            }
        }

        String take() {
            synchronized (ring) {
                int n = (int) ((written - read) / FRAME * FRAME);
                if (n <= 0) return "";
                byte[] out = new byte[n];
                for (int i = 0; i < n; i++) out[i] = ring[(int) (read++ % KEEP)];
                return Base64.encodeToString(out, Base64.NO_WRAP);
            }
        }
    }

    private void answerMic() {
        if (micAnswer != null) js("window.onVoxaMic&&onVoxaMic('" + micAnswer + "')");
        micAnswer = null;
    }

    private boolean micAllowed() { return checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED; }

    private synchronized void stopMic() {
        Mic m = mic;
        mic = null;
        if (m != null) m.on = false;
    }

    @Override
    public void onRequestPermissionsResult(int code, String[] names, int[] results) {
        super.onRequestPermissionsResult(code, names, results);
        if (code != 1) return;
        // „blocked”: system nie pokaże już pytania, zgodę można dać tylko w ustawieniach
        String r = micAllowed() ? "ok" : names.length > 0 && !shouldShowRequestPermissionRationale(Manifest.permission.RECORD_AUDIO) ? "blocked" : "no";
        micAnswer = r;
        if (!paused) answerMic();               // zwykle okno wraca dopiero za chwilę i odpowiedź wysyła onResume
    }

    // ------------------------------------------------------------ to, co widzi JavaScript
    private class Bridge {
        @JavascriptInterface
        public String load() {
            try {
                return new String(store.readFully(), StandardCharsets.UTF_8);
            } catch (IOException e) {
                return "";                      // pierwsze uruchomienie
            }
        }

        @JavascriptInterface
        public synchronized boolean save(String json) {
            FileOutputStream out = null;
            try {
                out = store.startWrite();
                out.write(json.getBytes(StandardCharsets.UTF_8));
                store.finishWrite(out);
                return true;
            } catch (IOException e) {
                if (out != null) store.failWrite(out);
                return false;
            }
        }

        @JavascriptInterface
        public String ttsStatus() { return ttsStatus; }

        @JavascriptInterface
        public void setLanguage(String code) {  // język wybrany w aplikacji; szukamy dla niego głosu
            if (code == null || !code.matches("de|en|es|pl|pt|ru|zh") || code.equals(language)) return;
            language = code;
            if (!"ok".equals(ttsStatus) && !"missing".equals(ttsStatus)) return;    // głos dopiero się uruchamia i sam weźmie nowy język
            ttsStatus = "start";
            runOnUiThread(new Runnable() {
                @Override
                public void run() { chooseVoice(); }
            });
        }

        /** Strony autora otwiera przeglądarka. Aplikacja sama nie ma dostępu do internetu, a innych adresów nie przyjmuje. */
        @JavascriptInterface
        public void openLink(final String url) {
            if (!java.util.Arrays.asList("https://aquariuscodex.com", "https://www.tiktok.com/@jogin87",
                    "https://www.facebook.com/profile.php?id=100024754463985", "https://ko-fi.com/jogin87").contains(url)) return;
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    try {
                        startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url)));
                    } catch (RuntimeException e) { /* brak przeglądarki: zostajemy w aplikacji */ }
                }
            });
        }

        @JavascriptInterface
        public boolean speak(String id, String text, double rate) {
            TextToSpeech t = tts;
            if (paused || t == null || !"ok".equals(ttsStatus)) return false;
            t.setSpeechRate((float) rate);
            return t.speak(text, TextToSpeech.QUEUE_FLUSH, null, id) == TextToSpeech.SUCCESS;
        }

        @JavascriptInterface
        public void stopSpeech() {
            TextToSpeech t = tts;
            if (t != null) t.stop();
        }

        @JavascriptInterface
        public void recheckTts() {              // opiekun mógł właśnie zainstalować głos
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    if ("ok".equals(ttsStatus) || "start".equals(ttsStatus)) return;
                    if (tts != null) tts.shutdown();
                    startTts();
                }
            });
        }

        @JavascriptInterface
        public void openTtsSettings() {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    for (String action : new String[]{"com.android.settings.TTS_SETTINGS", android.provider.Settings.ACTION_SETTINGS}) {
                        try {
                            startActivity(new Intent(action));
                            return;
                        } catch (RuntimeException e) { /* brak takiego ekranu: próbujemy ogólnych ustawień */ }
                    }
                }
            });
        }

        @JavascriptInterface
        public boolean micAllowed() { return MainActivity.this.micAllowed(); }

        @JavascriptInterface
        public void askMic() {
            runOnUiThread(new Runnable() {
                @Override
                public void run() { requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, 1); }
            });
        }

        @JavascriptInterface
        public boolean micStart() {
            synchronized (MainActivity.this) {
                stopMic();
                if (paused || !MainActivity.this.micAllowed()) return false;
                mic = Mic.open();
                return mic != null;
            }
        }

        @JavascriptInterface
        public void micStop() { stopMic(); }

        @JavascriptInterface
        public String micRead() {
            Mic m = mic;
            return m == null ? "" : m.take();
        }

        @JavascriptInterface
        public void openAppSettings() {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    try {
                        startActivity(new Intent(android.provider.Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.fromParts("package", getPackageName(), null)));
                    } catch (RuntimeException e) { /* brak ekranu ustawień: zostajemy w aplikacji */ }
                }
            });
        }

        @JavascriptInterface
        public void close() {
            runOnUiThread(new Runnable() {
                @Override
                public void run() { finishAndRemoveTask(); }
            });
        }

        @JavascriptInterface
        public void immersive(final boolean on) {
            runOnUiThread(new Runnable() {
                @Override
                public void run() { immersive = on; applyImmersive(); }
            });
        }
    }

    // ------------------------------------------------------------ okno
    private void applyImmersive() {
        getWindow().getDecorView().setSystemUiVisibility(immersive
                ? View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY | View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                : View.SYSTEM_UI_FLAG_VISIBLE);
    }

    @Override
    public void onWindowFocusChanged(boolean focus) {
        super.onWindowFocusChanged(focus);
        if (focus) applyImmersive();
    }

    @Override
    public void onBackPressed() {
        web.evaluateJavascript("window.onVoxaBack?onVoxaBack():'0'", new ValueCallback<String>() {
            @Override
            public void onReceiveValue(String handled) {
                if (!"\"1\"".equals(handled)) moveTaskToBack(true);
            }
        });
    }

    @Override
    protected void onPause() {
        paused = true;
        js("window.onVoxaPause&&onVoxaPause()");
        if (tts != null) tts.stop();
        stopMic();
        super.onPause();
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (paused) {
            paused = false;
            js("window.onVoxaResume&&onVoxaResume()");
        }
        answerMic();
    }

    @Override
    protected void onDestroy() {
        stopMic();
        if (tts != null) tts.shutdown();
        tts = null;
        if (web != null) web.destroy();
        web = null;
        super.onDestroy();
    }
}
