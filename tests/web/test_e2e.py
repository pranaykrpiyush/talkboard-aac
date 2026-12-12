"""End-to-end tests for the Talk Board page (app/src/main/assets/index.html).

Runs the real page in headless Chromium. Speech is replaced by a recorder so tests can
check what would be spoken, in which language. Run: pytest tests/web -q
"""
import base64
import json
import pathlib
import re

import pytest
from playwright.sync_api import sync_playwright, expect

ROOT = pathlib.Path(__file__).resolve().parents[2]
PAGE = ROOT / "app/src/main/assets/index.html"
URL = PAGE.as_uri()
HTML = PAGE.read_text(encoding="utf-8")

# Browser speech replaced by a recorder; optional fake Android bridge.
FAKE_SPEECH = """
window.__spoken = [];
const voices = [{name:'English India',lang:'en-IN'},{name:'Google Hindi',lang:'hi-IN'},{name:'Google Tamil',lang:'ta-IN'}];
window.SpeechSynthesisUtterance = function(t){ this.text = t; };
Object.defineProperty(window, 'speechSynthesis', {configurable:true, value:{
  speak(u){ window.__spoken.push({text:u.text, lang:u.lang, rate:u.rate, voice:u.voice && u.voice.name}); },
  cancel(){}, getVoices(){ return voices; }, addEventListener(){} }});
"""
FAKE_ANDROID = """
window.__native = [];
window.AndroidTTS = {
  speak2(t, r, v, tag){ window.__native.push({t, r, v, tag}); },
  speak(t, r, v){ window.__native.push({t, r, v, tag:''}); },
  voices(){ return JSON.stringify([{name:'ta-in-x-tam-local',lang:'ta-IN'},{name:'hi-in-x-hia-local',lang:'hi-IN'}]); },
  stop(){} };
"""


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


class App:
    """Small helper around one fresh page (fresh storage per test)."""

    def __init__(self, browser, android=False, width=1180, height=820, storage=None):
        self.ctx = browser.new_context(viewport={"width": width, "height": height}, has_touch=False)
        self.ctx.grant_permissions(["clipboard-read", "clipboard-write"])
        self.ctx.add_init_script(FAKE_SPEECH + (FAKE_ANDROID if android else ""))
        if storage:
            self.ctx.add_init_script(
                "if(!sessionStorage.getItem('seeded')){sessionStorage.setItem('seeded','1');"
                + "".join(f"localStorage.setItem({json.dumps(k)},{json.dumps(v)});" for k, v in storage.items())
                + "}")
        self.page = self.ctx.new_page()
        self.errors = []
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.page.on("console", lambda m: m.type == "error" and "fonts.g" not in m.text and self.errors.append(m.text))
        self.page.goto(URL)

    # --- helpers
    def skip_setup(self):
        self.page.click("#obskip")
        expect(self.page.locator("#ob")).to_be_hidden()

    def cell(self, label):
        return self.page.locator(f'#grid button.cell[aria-label="{label}"]')

    def tap(self, label):
        self.cell(label).click()
        self.page.wait_for_timeout(400)  # longer than the default repeat-tap guard

    def spoken(self):
        return self.page.evaluate("window.__spoken.map(s=>s.text)")

    def chips(self):
        return self.page.locator("#words .chip span").all_inner_texts()

    def unlock(self):
        box = self.page.locator("#lock").bounding_box()
        self.page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        self.page.mouse.down()
        self.page.wait_for_timeout(2150)
        self.page.mouse.up()
        expect(self.page.locator("#care")).to_be_visible()

    def open_settings(self):
        self.page.click("#set")
        expect(self.page.locator("#st")).to_be_visible()

    def reload(self):
        self.page.reload()
        self.page.wait_for_timeout(200)

    def close(self):
        assert self.errors == [], self.errors
        self.ctx.close()


@pytest.fixture
def app(browser):
    a = App(browser)
    yield a
    a.close()


# ---------------------------------------------------------------- static checks
def test_every_default_word_has_all_five_translations():
    tr = re.search(r"const TR=`(.*?)`;", HTML, re.S).group(1).strip().split("\n")
    table = {}
    for line in tr:
        key, vals = line.split("=", 1)
        parts = vals.split("|")
        assert len(parts) == 5 and all(p.strip() for p in parts), f"incomplete row: {line}"
        table[key] = parts
    used = re.findall(r"\b[wf]\('((?:[^'\\]|\\.)*)'|w\(\"([^\"]+)\"", HTML)
    labels = {a or b for a, b in used}
    labels.add("Back")
    missing = sorted(l for l in labels if l not in table)
    assert not missing, f"words without translations: {missing}"


# ---------------------------------------------------------------- first run
def test_first_run_shows_setup_and_skip_gives_full_board(app):
    expect(app.page.locator("#ob")).to_be_visible()
    expect(app.page.locator("#obs h1")).to_have_text("Welcome to Talk Board")
    app.skip_setup()
    assert app.page.locator("#grid button.cell").count() == 40
    app.reload()
    expect(app.page.locator("#ob")).to_be_hidden()  # setup is not shown again


def test_full_setup_flow_applies_every_choice(app):
    p = app.page
    p.click("#obn")                                           # welcome -> language
    p.click('.tile[data-k=lang][data-v=hi]')
    p.click('.tile[data-k=lang2][data-v=en]')
    p.click("#obn")                                           # -> voice
    expect(p.locator('.tile[data-k=voice]')).to_have_count(2)  # Automatic + one Hindi voice
    p.click('.tile[data-k=voice][data-v="Google Hindi"]')
    assert app.spoken()[-1] == "मुझे और आम चाहिए"              # sample plays in Hindi
    p.click("#ob_test")
    p.click("#obn")                                           # -> name
    p.fill("#ob_name", "Aarav")
    p.click("#obn")                                           # -> size
    p.click('.tile[data-k=level][data-v="1"]')
    p.click("#obn")                                           # -> look
    p.click('.tile[data-k=labels][data-v=above]')
    p.click('.tile[data-k=colors][data-v=contrast]')
    p.click("#obn")                                           # -> done
    expect(p.locator("#obs h1")).to_have_text("All set, Aarav!")
    p.click("#obn")
    expect(p.locator("#ob")).to_be_hidden()

    assert p.locator("#grid button.cell").count() == 13      # Starter board
    assert p.evaluate("document.documentElement.lang") == "hi"
    cls = p.evaluate("document.body.className")
    assert "lbl-above" in cls and "col-contrast" in cls
    want = app.cell("चाहिए")
    expect(want.locator("small")).to_have_text("want")      # second language underneath
    app.tap("चाहिए")
    last = p.evaluate("window.__spoken.at(-1)")
    assert last["text"] == "चाहिए" and last["lang"] == "hi-IN" and last["voice"] == "Google Hindi"


def test_board_positions_never_move_between_sizes(browser):
    positions = {}
    for level in (1, 2, 3):
        a = App(browser)
        a.page.click("#obn"); a.page.click("#obn"); a.page.click("#obn"); a.page.click("#obn")
        a.page.click(f'.tile[data-k=level][data-v="{level}"]')
        a.page.click("#obskip")
        positions[level] = a.page.evaluate(
            "[...document.querySelectorAll('#grid > *')].map((e,i)=>[i,e.getAttribute('aria-label')]).filter(x=>x[1])")
        a.close()
    for lv in (1, 2):
        for i, label in positions[lv]:
            assert [i, label] in positions[3], f"{label} moved between board sizes"
    assert len(positions[1]) == 13 and len(positions[2]) == 26 and len(positions[3]) == 40


# ---------------------------------------------------------------- talking
def test_sentence_strip_build_speak_delete_clear(app):
    app.skip_setup()
    for w in ("I", "want", "more"):
        app.tap(w)
    assert app.chips() == ["I", "want", "more"]
    assert app.spoken() == ["I", "want", "more"]
    app.page.click("#strip")
    assert app.spoken()[-1] == "I want more"
    app.page.click("#del")
    assert app.chips() == ["I", "want"]
    app.page.click("#clr")
    assert app.chips() == []
    expect(app.page.locator("#hint")).to_be_visible()


def test_repeat_taps_inside_guard_are_ignored(app):
    app.skip_setup()
    app.cell("more").click()
    app.cell("more").click()
    assert app.chips() == ["more"]


def test_folder_navigation_and_auto_home(app):
    app.skip_setup()
    app.tap("Food")
    expect(app.cell("Back")).to_be_visible()
    app.tap("mango")
    assert app.spoken()[-1] == "mango"
    expect(app.cell("Food")).to_be_visible()          # returned home automatically
    app.tap("Feelings")
    app.tap("too loud")
    assert app.spoken()[-1] == "it is too loud"       # custom spoken text
    app.tap("People")
    app.tap("Back")
    expect(app.cell("want")).to_be_visible()


def test_my_name_button_uses_child_name_in_each_language(app):
    p = app.page
    p.click("#obn"); p.click("#obn"); p.click("#obn")
    p.fill("#ob_name", "Meera")
    p.click("#obskip")
    app.tap("Chat")
    app.tap("my name")
    assert app.spoken()[-1] == "My name is Meera"
    app.unlock(); app.open_settings()
    p.select_option("#s_lang", "ta")
    p.click("#stf button.pri"); p.click("#done")
    app.tap("பேச்சு")
    app.tap("என் பெயர்")
    assert app.spoken()[-1] == "என் பெயர் Meera"


def test_hold_to_select(app):
    p = app.page
    app.skip_setup()
    app.unlock(); app.open_settings()
    p.select_option("#s_hold", "600")
    p.click("#stf button.pri"); p.click("#done")
    app.cell("more").click()                          # quick tap: ignored
    assert app.chips() == []
    box = app.cell("more").bounding_box()
    p.mouse.move(box["x"] + 20, box["y"] + 20)
    p.mouse.down()
    expect(app.cell("more")).to_have_class(re.compile("pressing"))
    p.wait_for_timeout(700)
    p.mouse.up()
    assert app.chips() == ["more"]


def test_speak_on_tap_off_still_speaks_sentence(app):
    p = app.page
    app.skip_setup()
    app.unlock(); app.open_settings()
    p.uncheck("#s_tap")
    p.click("#stf button.pri"); p.click("#done")
    app.tap("help")
    assert app.spoken() == []
    p.click("#strip")
    assert app.spoken() == ["help"]


# ---------------------------------------------------------------- caregiver mode
def test_lock_needs_a_long_press(app):
    app.skip_setup()
    app.page.click("#lock")
    expect(app.page.locator("#care")).to_be_hidden()
    expect(app.page.locator("#toast")).to_have_class(re.compile("on"))


def test_add_edit_hide_remove_words_and_persist(app):
    p = app.page
    app.skip_setup()
    app.tap("Food")                                           # go into the folder, then unlock
    app.unlock()
    p.locator("#grid button.add").first.click()               # empty slot -> add
    expect(p.locator("#edt")).to_have_text("Add a word")
    p.fill("#fl", "dal"); p.fill("#fy", "🍲"); p.select_option("#fk", "noun")
    p.click("#edf button.pri")
    expect(app.cell("dal")).to_be_visible()
    app.tap("Back")
    app.tap("want")                                           # editing, not speaking
    assert app.spoken() == []
    p.fill("#fl", "need"); p.fill("#fs", "I need")
    p.click("#edf button.pri")
    app.tap("stop")
    p.check("#fh")                                            # hide
    p.click("#edf button.pri")
    app.tap("yes")
    p.click("#delb")                                          # remove
    p.click("#done")
    expect(app.cell("stop")).to_have_count(0)
    expect(app.cell("yes")).to_have_count(0)
    app.tap("need")
    assert app.spoken()[-1] == "I need"
    app.reload()
    expect(app.cell("need")).to_be_visible()
    expect(app.cell("stop")).to_have_count(0)
    app.tap("Food")
    expect(app.cell("dal")).to_be_visible()


def test_photo_replaces_symbol(app, tmp_path):
    p = app.page
    png = tmp_path / "cup.png"
    png.write_bytes(base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAYAAABytg0kAAAAFklEQVR4nGP8z8DwnwEJMDGgAWQBAP4TAgKx8yJ9AAAAAElFTkSuQmCC"))
    app.skip_setup()
    app.unlock()
    app.tap("drink")
    p.set_input_files("#fp", str(png))
    expect(p.locator("#prev img")).to_be_visible()
    p.click("#edf button.pri")
    expect(app.cell("drink").locator("img")).to_be_visible()
    app.reload()
    expect(app.cell("drink").locator("img")).to_be_visible()


def test_second_language_label_can_be_edited(app):
    p = app.page
    app.skip_setup()
    app.unlock(); app.open_settings()
    p.select_option("#s_lang2", "ta")
    p.click("#stf button.pri")
    app.tap("want")
    expect(p.locator("#fl2w")).to_be_visible()
    expect(p.locator("#fl2")).to_have_value("வேண்டும்")
    p.fill("#fl2", "வேணும்")
    p.click("#edf button.pri")
    expect(app.cell("want").locator("small")).to_have_text("வேணும்")


def test_edit_dialog_shows_only_the_relevant_fields(app):
    p = app.page
    app.skip_setup()
    app.unlock()
    app.tap("want")                                           # a normal word on the full board
    expect(p.locator("#ftw")).to_be_hidden()                  # it is already on the board
    expect(p.locator("#fsw")).to_be_visible()
    expect(p.locator("#fl2w")).to_be_hidden()                 # no second language chosen
    expect(p.locator("#openf")).to_be_hidden()
    p.click("#cancel")
    app.tap("Food")                                           # a folder
    expect(p.locator("#fsw")).to_be_hidden()
    expect(p.locator("#fkw")).to_be_hidden()
    expect(p.locator("#openf")).to_be_visible()
    expect(p.locator("#delb")).to_be_hidden()


def test_word_from_bigger_board_can_be_shown_at_starter(app):
    p = app.page
    p.click("#obn"); p.click("#obn"); p.click("#obn"); p.click("#obn")
    p.click('.tile[data-k=level][data-v="1"]')
    p.click("#obskip")
    expect(app.cell("you")).to_have_count(0)
    app.unlock()
    app.tap("you")                                            # dimmed in caregiver mode
    expect(p.locator("#ftw")).to_be_visible()
    p.check("#ft")
    p.click("#edf button.pri")
    p.click("#done")
    expect(app.cell("you")).to_be_visible()


# ---------------------------------------------------------------- settings
def test_look_settings(app):
    p = app.page
    app.skip_setup()
    app.unlock(); app.open_settings()
    p.select_option("#s_labels", "none")
    assert "lbl-none" in p.evaluate("document.body.className")
    p.select_option("#s_caps", "upper")
    p.select_option("#s_colors", "plain")
    p.select_option("#s_theme", "dark")
    p.locator("#s_ts").fill("1.3")
    p.click("#stf button.pri"); p.click("#done")
    assert p.evaluate("document.documentElement.dataset.theme") == "dark"
    assert p.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--ts').trim()") == "1.3"
    assert "col-plain" in p.evaluate("document.body.className")
    expect(app.cell("WANT")).to_have_count(1)
    app.reload()
    assert p.evaluate("document.documentElement.dataset.theme") == "dark"


def test_voice_choice_and_missing_voice_note(app):
    p = app.page
    app.skip_setup()
    app.unlock(); app.open_settings()
    p.select_option("#s_lang", "kn")                          # no Kannada voice in the fake list
    expect(p.locator("#s_vnote")).to_contain_text("No ಕನ್ನಡ (Kannada) voice")
    p.select_option("#s_lang", "ta")
    expect(p.locator("#s_vnote")).to_have_text("")
    p.select_option("#s_voice", "Google Tamil")
    p.locator("#s_rate").fill("1.2")
    p.click("#s_test")
    last = p.evaluate("window.__spoken.at(-1)")
    assert last == {"text": "எனக்கு இன்னும் மாம்பழம் வேண்டும்", "lang": "ta-IN", "rate": 1.2, "voice": "Google Tamil"}


def test_backup_reset_restore(app):
    p = app.page
    app.skip_setup()
    app.unlock()
    app.tap("want"); p.fill("#fl", "need"); p.click("#edf button.pri")
    app.open_settings()
    p.click("#s_copy")
    backup = p.evaluate("navigator.clipboard.readText()")
    data = json.loads(backup)
    assert data["app"] == "talkboard" and data["boards"]["home"][2]["label"]["en"] == "need"
    p.click("#reset"); p.click("#reset")                     # two taps to reset
    p.click("#stf button.pri")
    expect(app.cell("want")).to_be_visible()
    app.open_settings()
    p.click("#s_rb"); p.fill("#s_bk", "not json"); p.click("#s_rgo")
    expect(p.locator("#toast")).to_contain_text("doesn’t look like")
    p.fill("#s_bk", backup); p.click("#s_rgo")
    p.click("#stf button.pri")
    expect(app.cell("need")).to_be_visible()


def test_run_setup_again(app):
    app.skip_setup()
    app.unlock(); app.open_settings()
    app.page.click("#s_setup")
    expect(app.page.locator("#ob")).to_be_visible()
    expect(app.page.locator("#care")).to_be_hidden()


# ---------------------------------------------------------------- upgrades, Android, layout
def test_upgrade_from_first_version_keeps_custom_words(browser):
    old_home = [{"label": "I", "kind": "pron", "sym": "🙋", "say": "I"},
                {"label": "chai", "kind": "noun", "sym": "🍵", "say": "I want chai"}] + [None] * 38
    old = {"boards": {"home": old_home}, "settings": {"rate": 1.1, "guard": 0, "autoHome": False, "voice": "X"}}
    a = App(browser, storage={"talkboard.v1": json.dumps(old)})
    expect(a.page.locator("#ob")).to_be_hidden()               # existing users skip setup
    a.tap("chai")
    assert a.spoken()[-1] == "I want chai"
    a.unlock(); a.open_settings()
    a.page.select_option("#s_lang", "hi")
    a.page.click("#stf button.pri"); a.page.click("#done")
    expect(a.cell("मैं")).to_be_visible()                     # old words pick up translations
    expect(a.cell("chai")).to_be_visible()                     # custom word falls back to English
    a.close()


def test_android_bridge_and_back_button(browser):
    a = App(browser, android=True)
    p = a.page
    p.click("#obn"); p.click('.tile[data-k=lang][data-v=ta]'); p.click("#obn")
    expect(p.locator('.tile[data-k=voice]')).to_have_count(2)   # voices come from the bridge
    p.click("#obskip")
    a.tap("வேண்டும்")
    assert p.evaluate("window.__native.at(-1)") == {"t": "வேண்டும்", "r": 0.9, "v": "", "tag": "ta-IN"}
    assert a.spoken() == []                                     # browser speech not used
    a.unlock(); a.open_settings()
    expect(p.locator("#full")).to_be_hidden()
    p.evaluate("tbBack()")
    expect(p.locator("#st")).to_be_hidden()
    p.click("#done")
    a.tap("உணவு")
    p.evaluate("tbBack()")
    expect(a.cell("வேண்டும்")).to_be_visible()
    p.evaluate("tbBack()")                                      # at Home: stays put
    expect(a.cell("வேண்டும்")).to_be_visible()
    a.close()


@pytest.mark.parametrize("size", [(360, 740), (740, 360), (800, 1280), (1280, 800)])
def test_layout_fits_without_horizontal_scroll(browser, size):
    a = App(browser, width=size[0], height=size[1])
    a.skip_setup()
    p = a.page
    assert p.evaluate("document.documentElement.scrollWidth") <= size[0]
    boxes = p.evaluate("[...document.querySelectorAll('#grid > *')].map(e=>{const r=e.getBoundingClientRect();return [r.right,r.bottom]})")
    assert max(b[0] for b in boxes) <= size[0] + 1 and max(b[1] for b in boxes) <= size[1] + 1
    a.unlock(); a.open_settings()
    assert p.evaluate("document.getElementById('st').scrollWidth <= document.getElementById('st').clientWidth + 1")
    a.close()


# ---------------------------------------------------------------- installable web version (PWA)
def test_web_version_installs_and_works_offline(browser, tmp_path):
    import http.server, shutil, threading, functools
    site = tmp_path / "site"
    site.mkdir()
    shutil.copy(PAGE, site / "index.html")
    for f in (ROOT / "web").iterdir():
        shutil.copy(f, site / f.name)
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(site))
    handler.log_message = lambda *a, **k: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}/"
    try:
        ctx = browser.new_context(viewport={"width": 1180, "height": 820})
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(base)
        pg.evaluate("navigator.serviceWorker.ready.then(()=>true)")
        manifest = json.loads((site / "manifest.webmanifest").read_text())
        assert manifest["name"] and {i["sizes"] for i in manifest["icons"]} >= {"192x192", "512x512"}
        for icon in manifest["icons"]:
            assert (site / icon["src"]).exists()
        assert pg.evaluate("fetch('manifest.webmanifest').then(r=>r.ok)")
        pg.reload()                                           # page now controlled by the worker
        pg.wait_for_function("navigator.serviceWorker.controller !== null")
        pg.click("#obskip")
        ctx.set_offline(True)
        pg.reload()
        expect(pg.locator('#grid button.cell[aria-label="want"]')).to_be_visible()
        assert errs == [], errs
        # nothing is fetched from other hosts
        reqs = []
        ctx.on("request", lambda r: reqs.append(r.url))
        pg.reload()
        assert all(u.startswith(base) or u.startswith("data:") for u in reqs), reqs
        ctx.close()
    finally:
        srv.shutdown()
