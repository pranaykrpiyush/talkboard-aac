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
    private String pendingLang = "";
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
                say(pendingText, pendingRate, pendingVoice, pendingLang);
                pendingText = null;
            }
        }
    }

    @JavascriptInterface
    public void speak(String text, float rate, String voiceName) {
        speak2(text, rate, voiceName, "");
    }

    /** Speak in a given language (BCP-47 tag such as "hi-IN" or "ta-IN"); a chosen voice wins over the tag. */
    @JavascriptInterface
    public void speak2(String text, float rate, String voiceName, String langTag) {
        if (text == null || text.trim().isEmpty()) return;
        if (!ready) {
            synchronized (this) {
                pendingText = text;
                pendingRate = rate;
                pendingVoice = voiceName;
                pendingLang = langTag;
            }
            return;
        }
        say(text, rate, voiceName, langTag);
    }

    private void say(String text, float rate, String voiceName, String langTag) {
        tts.setSpeechRate(rate > 0 ? rate : 0.9f);
        boolean voiceSet = false;
        if (voiceName != null && !voiceName.isEmpty()) {
            Set<Voice> voices = tts.getVoices();
            if (voices != null) {
                for (Voice v : voices) {
                    if (v.getName().equals(voiceName)) {
                        tts.setVoice(v);
                        voiceSet = true;
                        break;
                    }
                }
            }
        }
        if (!voiceSet && langTag != null && !langTag.isEmpty()) {
            Locale want = Locale.forLanguageTag(langTag);
            int r = tts.setLanguage(want);
            if (r == TextToSpeech.LANG_MISSING_DATA || r == TextToSpeech.LANG_NOT_SUPPORTED) {
                tts.setLanguage(new Locale(want.getLanguage()));   // e.g. "ta" when "ta-IN" isn't installed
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
