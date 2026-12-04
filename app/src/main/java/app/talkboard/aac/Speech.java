package app.talkboard.aac;

import android.content.Context;
import android.speech.tts.TextToSpeech;
import android.speech.tts.Voice;
import android.webkit.JavascriptInterface;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.Locale;
import java.util.Set;

/** Native text-to-speech exposed to the page as window.AndroidTTS. Works offline with installed voices. */
public class Speech implements TextToSpeech.OnInitListener {

    private final TextToSpeech tts;
    private volatile boolean ready = false;
    private String pendingText;
    private float pendingRate = 0.9f;
    private String pendingVoice = "";
    private int counter = 0;

    Speech(Context context) {
        tts = new TextToSpeech(context.getApplicationContext(), this);
    }

    @Override
    public void onInit(int status) {
        if (status != TextToSpeech.SUCCESS) return;
        int r = tts.setLanguage(new Locale("en", "IN"));
        if (r == TextToSpeech.LANG_MISSING_DATA || r == TextToSpeech.LANG_NOT_SUPPORTED) {
            tts.setLanguage(Locale.UK);
        }
        ready = true;
        synchronized (this) {
            if (pendingText != null) {
                say(pendingText, pendingRate, pendingVoice);
                pendingText = null;
            }
        }
    }

    @JavascriptInterface
    public void speak(String text, float rate, String voiceName) {
        if (text == null || text.trim().isEmpty()) return;
        if (!ready) {
            synchronized (this) {
                pendingText = text;
                pendingRate = rate;
                pendingVoice = voiceName;
            }
            return;
        }
        say(text, rate, voiceName);
    }

    private void say(String text, float rate, String voiceName) {
        tts.setSpeechRate(rate > 0 ? rate : 0.9f);
        if (voiceName != null && !voiceName.isEmpty()) {
            Set<Voice> voices = tts.getVoices();
            if (voices != null) {
                for (Voice v : voices) {
                    if (v.getName().equals(voiceName)) {
                        tts.setVoice(v);
                        break;
                    }
                }
            }
        }
        tts.speak(text, TextToSpeech.QUEUE_FLUSH, null, "tb" + (counter++));
    }

    @JavascriptInterface
    public String voices() {
        JSONArray out = new JSONArray();
        try {
            Set<Voice> voices = ready ? tts.getVoices() : null;
            if (voices != null) {
                for (Voice v : voices) {
                    if (v.isNetworkConnectionRequired()) continue;   // offline voices only
                    Set<String> f = v.getFeatures();
                    if (f != null && f.contains(TextToSpeech.Engine.KEY_FEATURE_NOT_INSTALLED)) continue;
                    JSONObject o = new JSONObject();
                    o.put("name", v.getName());
                    o.put("lang", v.getLocale().toLanguageTag());
                    out.put(o);
                }
            }
        } catch (Exception ignored) {
        }
        return out.toString();
    }

    @JavascriptInterface
    public void stop() {
        if (ready) tts.stop();
    }

    void shutdown() {
        tts.stop();
        tts.shutdown();
    }
}
