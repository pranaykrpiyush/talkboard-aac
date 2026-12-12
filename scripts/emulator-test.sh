#!/bin/bash
# Runs the instrumented tests on the booted emulator and, on failure, puts the useful part of the
# Gradle output and any app crash into the run's annotations so it can be read without the full log.
set -u
chmod +x gradlew
./gradlew connectedDebugAndroidTest --no-daemon --stacktrace > gradle.log 2>&1
status=$?
tail -n 40 gradle.log
adb pull /sdcard/Android/data/app.talkboard.aac/files/emulator-screenshot.png emulator-screenshot.png || true
if [ $status -ne 0 ]; then
  enc() { sed 's/%/%25/g' | awk '{printf "%s%%0A", $0}'; }
  g=$(grep -E -B1 -A12 "What went wrong|error:|FAILED|Test failed|INSTRUMENTATION_|java\.lang\.|Caused by" gradle.log | head -50 | enc)
  echo "::error title=Gradle output::${g:0:3800}"
  c=$(adb logcat -d -s AndroidRuntime:E TalkBoard:E chromium:E 2>/dev/null | tail -25 | enc)
  [ -n "$c" ] && echo "::error title=Device log::${c:0:3800}"
fi
exit $status
