# Talk Board (Android)

An offline AAC board for children who are minimally speaking or non-speaking. It wraps `app/src/main/assets/index.html` in a full-screen WebView and speaks with Android's built-in text-to-speech engine.

## Get an APK

**Option A: GitHub Actions (no local setup).** Push this folder to a GitHub repo. The *Build APK* workflow runs on every push. Open the run under **Actions** and download **TalkBoard-debug-apk**.

**Option B: Android Studio.** Open this folder, let Gradle sync, then choose **Build > Build App Bundle(s) / APK(s) > Build APK(s)**. To build from the command line, run `./gradlew assembleDebug` (needs JDK 17 and the Android SDK). The APK is written to `app/build/outputs/apk/debug/`.

To install it, copy the APK to the tablet and open it, allowing "Install unknown apps" for your file manager. If the tablet is connected by USB, `adb install app-debug.apk` also works.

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

- **Offline:** the app has no INTERNET permission. The page falls back to the system font.
- **Speech:** the app prefers an Indian English voice if one is installed. On the device, go to Settings > System > Languages > Text-to-speech and download the voices (including Tamil and Hindi) so they're available offline.
- **Stable layout:** the screen is locked to landscape and system font scaling is ignored, so buttons never move.
- **Back button:** it closes a dialog or returns to Home, but never exits the app. For a child, also turn on Android's **App pinning** (Settings > Security > App pinning) so the board stays on screen.
- **Storage:** boards and photos are saved on the device in WebView localStorage. They are lost if you clear the app's data.

## Before a Play Store release

- Create a signing key and a signed release build (**Build > Generate Signed App Bundle**).
- Move storage from localStorage to a real database (Room) with export/backup.
- Replace emoji placeholders with ARASAAC symbols (CC BY-NC-SA, with attribution) bundled in `assets/`.
