package app.talkboard.aac;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import android.app.Instrumentation;
import android.content.Context;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.graphics.Bitmap;
import android.view.KeyEvent;
import android.view.ViewGroup;
import android.webkit.WebView;

import androidx.lifecycle.Lifecycle;
import androidx.test.core.app.ActivityScenario;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;

import org.junit.Test;
import org.junit.runner.RunWith;

import java.io.File;
import java.io.FileOutputStream;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

/** Runs the real app on a device or emulator and drives the board through its WebView. */
@RunWith(AndroidJUnit4.class)
public class EndToEndTest {

    private final Instrumentation inst = InstrumentationRegistry.getInstrumentation();
    private ActivityScenario<MainActivity> scenario;

    private String js(String script) throws Exception {
        final CountDownLatch latch = new CountDownLatch(1);
        final String[] out = new String[1];
        scenario.onActivity(a -> {
            WebView w = (WebView) ((ViewGroup) a.findViewById(android.R.id.content)).getChildAt(0);
            w.evaluateJavascript(script, v -> { out[0] = v; latch.countDown(); });
        });
        assertTrue("JavaScript timed out: " + script, latch.await(15, TimeUnit.SECONDS));
        return out[0];
    }

    /** Polls until the script returns the expected value (JSON form, e.g. "true", "40", "\"x\""). */
    private void waitFor(String script, String expected) throws Exception {
        String last = null;
        for (int i = 0; i < 60; i++) {
            last = js(script);
            if (expected.equals(last)) return;
            Thread.sleep(250);
        }
        assertEquals("Timed out waiting for: " + script, expected, last);
    }

    private void launchAndWaitForPage() throws Exception {
        scenario = ActivityScenario.launch(MainActivity.class);
        waitFor("document.readyState", "\"complete\"");
        waitFor("typeof window.tbBack", "\"function\"");
    }

    private void pressBack() {
        inst.sendKeyDownUpSync(KeyEvent.KEYCODE_BACK);
        inst.waitForIdleSync();
    }

    @Test
    public void appHasNoInternetPermission() throws Exception {
        Context ctx = inst.getTargetContext();
        PackageInfo info = ctx.getPackageManager().getPackageInfo(ctx.getPackageName(), PackageManager.GET_PERMISSIONS);
        if (info.requestedPermissions != null) {
            for (String p : info.requestedPermissions) {
                assertFalse("Unexpected permission " + p, p.contains("INTERNET"));
            }
        }
    }

    @Test
    public void boardSpeaksNavigatesAndRemembersSettings() throws Exception {
        // A fresh emulator has no saved data, so the first-run setup appears.
        launchAndWaitForPage();

        // First run: setup is shown, and the native speech bridge is present.
        waitFor("document.getElementById('ob').hidden", "false");
        assertEquals("\"object\"", js("typeof window.AndroidTTS"));
        assertEquals("true", js("Array.isArray(JSON.parse(AndroidTTS.voices()))"));
        assertEquals("\"ok\"", js("AndroidTTS.speak2('hello', 0.9, '', 'en-IN'); 'ok'"));
        assertEquals("\"ok\"", js("AndroidTTS.speak2('नमस्ते', 0.9, '', 'hi-IN'); 'ok'"));

        // Setup in Tamil with English underneath, Starter board.
        js("document.getElementById('obn').click(); 1");
        js("document.querySelector('.tile[data-k=lang][data-v=ta]').click(); 1");
        js("document.querySelector('.tile[data-k=lang2][data-v=en]').click(); 1");
        for (int i = 0; i < 3; i++) js("document.getElementById('obn').click(); 1");
        js("document.querySelector('.tile[data-k=level][data-v=\"1\"]').click(); 1");
        js("document.getElementById('obskip').click(); 1");
        waitFor("document.getElementById('ob').hidden", "true");
        assertEquals("13", js("document.querySelectorAll('#grid button.cell').length"));

        // Tap a word: it joins the sentence strip.
        js("document.querySelector('#grid button.cell[aria-label=\"வேண்டும்\"]').click(); 1");
        waitFor("document.querySelectorAll('#words .chip').length", "1");

        // Folder, then the hardware Back button returns Home without leaving the app.
        Thread.sleep(500);
        js("document.querySelector('#grid button.cell[aria-label=\"உணவு\"]').click(); 1");
        waitFor("!!document.querySelector('#grid button.cell[aria-label=\"மாம்பழம்\"]')", "true");
        pressBack();
        waitFor("!!document.querySelector('#grid button.cell[aria-label=\"வேண்டும்\"]')", "true");
        assertEquals(Lifecycle.State.RESUMED, scenario.getState());
        pressBack();                                   // already Home: must stay in the app
        Thread.sleep(800);
        assertEquals(Lifecycle.State.RESUMED, scenario.getState());

        // Settings survive closing and reopening the app.
        Thread.sleep(7000);                            // let WebView flush local storage to disk
        scenario.close();
        launchAndWaitForPage();
        assertEquals("true", js("document.getElementById('ob').hidden"));
        assertEquals("\"ta\"", js("JSON.parse(localStorage.getItem('talkboard.v2')).settings.lang"));
        assertEquals("13", js("document.querySelectorAll('#grid button.cell').length"));

        // Evidence for the CI run: a real screenshot of the app.
        Bitmap shot = inst.getUiAutomation().takeScreenshot();
        File dir = inst.getTargetContext().getExternalFilesDir(null);
        if (shot != null && dir != null) {
            try (FileOutputStream out = new FileOutputStream(new File(dir, "emulator-screenshot.png"))) {
                shot.compress(Bitmap.CompressFormat.PNG, 100, out);
            }
        }
        scenario.close();
    }
}
