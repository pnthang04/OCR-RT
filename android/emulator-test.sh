#!/usr/bin/env bash
# Chạy app thật trên máy ảo Android ở chế độ máy bay. Dùng trong GitHub Actions.
set -euo pipefail
image="system-images;android-34;default;x86_64"
tools="$ANDROID_HOME/cmdline-tools/latest/bin"
sudo chmod 666 /dev/kvm
"$tools/sdkmanager" --install "$image" emulator > /dev/null < /dev/null
echo no | "$tools/avdmanager" create avd -n test -k "$image" --device pixel_5 --force > /dev/null
"$ANDROID_HOME/emulator/emulator" -avd test -no-window -no-audio -no-boot-anim -no-snapshot -gpu swiftshader_indirect -memory 3072 > emulator.log 2>&1 &
export PATH="$ANDROID_HOME/platform-tools:$PATH"
timeout 300 adb wait-for-device
timeout 300 bash -c 'until [ "$(adb shell getprop sys.boot_completed | tr -d "\r")" = 1 ]; do sleep 2; done'
adb shell cmd connectivity airplane-mode enable
mkdir -p emulator
status=0
(cd android && gradle --no-daemon -Pabi=x86_64 installRelease installReleaseAndroidTest)
adb shell am instrument -w io.github.pnthang04.ocrrt.test/androidx.test.runner.AndroidJUnitRunner | tee emulator/result.txt
grep -q "^OK (" emulator/result.txt || status=1
adb logcat -d -s OCR-RT:I AndroidRuntime:E > emulator/log.txt || true
adb pull /sdcard/Android/data/io.github.pnthang04.ocrrt/files/shots emulator/ || true
cat emulator/log.txt
adb emu kill || true
exit $status
