# Talk Board (Android)

An offline AAC board for children who are minimally speaking or non-speaking. It wraps `app/src/main/assets/index.html` in a full-screen WebView and speaks with Android's built-in text-to-speech engine.

## Get the app

- **Android APK:** download `TalkBoard.apk` from the [latest release](https://github.com/pranaykrpiyush/talkboard-aac/releases/latest) and open it on the tablet (allow "Install unknown apps" for your browser or file manager).
- **Web version:** `https://pranaykrpiyush.github.io/talkboard-aac/` works offline and can be added to the home screen on Android and iPhone.
- **Build it yourself:** open this folder in Android Studio, or run `./gradlew assembleDebug` (needs JDK 17 and the Android SDK). The APK is written to `app/build/outputs/apk/debug/`.
- More ways to distribute it for free (Obtainium, F-Droid, IzzyOnDroid): see [PUBLISHING.md](PUBLISHING.md).

## Tests

CI runs on every push: 27 end-to-end tests of the page in headless Chromium (`pytest tests/web`, needs `pip install playwright pytest && playwright install chromium`), and an instrumented test that runs the real Android app on an emulator (`./gradlew connectedDebugAndroidTest`). Pushing a tag such as `v0.4` builds the APK and publishes a release with the notes in `RELEASE_NOTES.md`.

## Signed releases

Builds are signed with your upload key once these four repository secrets exist (Settings > Secrets and variables > Actions):

| Secret | Value |
|---|---|
| `KEYSTORE_BASE64` | `base64 -w0 talkboard-upload.jks` (on a Mac: `base64 -i talkboard-upload.jks`) |
| `KEYSTORE_PASSWORD` | the keystore password |
| `KEY_ALIAS` | `talkboard` |
| `KEY_PASSWORD` | the key password (often the same) |

To create the keystore once on your own computer, run `keytool -genkeypair -v -keystore talkboard-upload.jks -alias talkboard -keyalg RSA -keysize 2048 -validity 10000`. Back up the file and its password, and never commit them.

With the secrets set, each release has a signed `TalkBoard.apk` for sideloading and a `TalkBoard.aab` for the Play Store (use Play App Signing). Without them, CI builds a debug APK as before. To sign locally, set `KEYSTORE_FILE` and the three other variables, then run `./gradlew assembleRelease bundleRelease`.

## Languages and setup

- **Languages:** the board comes in English, Hindi, Tamil, Telugu, Kannada and Malayalam. You can also show a second language under each word. All the translations are in one `TR` table near the top of `index.html`. They are a starting point: have a native speaker check them, and caregivers can edit any word in the app.
- **First-run setup:** on first launch the app asks for the main and second language, the voice and speed, the child's name, the board size (Starter, Growing or Full) and how the buttons look. A caregiver can run it again from Settings.
- **Customization (caregiver mode, then Settings):** labels above, below or hidden; UPPERCASE; text size; colour-coded, plain or high-contrast colours; theme; hold-to-select; ignoring repeat taps; whether each word is spoken on tap; and backup and restore.
- **Board size and motor planning:** a smaller board hides words without moving anything. As the board grows, new words fill the empty spots.

## How it works

| Piece | File |
|---|---|
| The board UI (same page as the web version) | `app/src/main/assets/index.html` |
| Full-screen host, photo picker, Back-button handling | `MainActivity.java` |
| Native speech bridge (`window.AndroidTTS`) | `Speech.java` |

- **Offline:** the app has no INTERNET permission and downloads nothing, not even fonts.
- **Speech:** the app prefers an Indian English voice if one is installed. On the device, go to Settings > System > Languages > Text-to-speech and download the voices (including Tamil and Hindi) so they're available offline.
- **Stable layout:** the screen is locked to landscape and system font scaling is ignored, so buttons never move.
- **Back button:** it closes a dialog or returns to Home, but never exits the app. For a child, also turn on Android's **App pinning** (Settings > Security > App pinning) so the board stays on screen.
- **Storage:** boards and photos are saved on the device in WebView localStorage. They are lost if you clear the app's data.

## Before a Play Store release

- Create a signing key and a signed release build (**Build > Generate Signed App Bundle**).
- Move storage from localStorage to a real database (Room) with export/backup.
- Replace emoji placeholders with ARASAAC symbols (CC BY-NC-SA, with attribution) bundled in `assets/`.

## Licence

MIT, see [LICENSE](LICENSE). Privacy policy: [PRIVACY.md](PRIVACY.md).
