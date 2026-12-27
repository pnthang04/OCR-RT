#!/usr/bin/env bash
# Chạy app thật trên máy ảo Android ở chế độ máy bay. Dùng trong GitHub Actions.
set -euo pipefail
image="system-images;android-34;default;x86_64"
tools="$ANDROID_HOME/cmdline-tools/latest/bin"
export PATH="$ANDROID_HOME/platform-tools:$PATH"
export ANDROID_AVD_HOME="$HOME/.android/avd" # avdmanager và emulator phải cùng tìm một chỗ
mkdir -p emulator "$ANDROID_AVD_HOME"

# Đưa vài dòng cuối của nhật ký ra trang kết quả để xem được ngay khi lỗi.
note() { echo "::$1 title=$2::$(tail -c 3000 "$3" | sed 's/%/%25/g' | sed ':a;N;$!ba;s/\r//g;s/\n/%0A/g')"; }
failed() {
  note error emulator emulator/emulator.log
  [ -s emulator/result.txt ] && note error result emulator/result.txt
  exit 1
}

sudo chmod 666 /dev/kvm
(cd android && gradle --no-daemon -q -Pabi=x86_64 assembleRelease assembleReleaseAndroidTest) &
build=$!
"$tools/sdkmanager" --install "$image" emulator > emulator/sdk.log 2>&1 < /dev/null || { note error sdk emulator/sdk.log; exit 1; }
echo no | "$tools/avdmanager" create avd -n test -k "$image" --device pixel_5 --force > /dev/null
"$ANDROID_HOME/emulator/emulator" -avd test -no-window -no-audio -no-boot-anim -no-snapshot -gpu swiftshader_indirect -memory 3072 > emulator/emulator.log 2>&1 &
emulator=$!
for _ in $(seq 150); do
  kill -0 $emulator 2>/dev/null || failed
  [ "$(adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = 1 ] && break
  sleep 2
done
[ "$(adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = 1 ] || failed
wait $build
adb shell cmd connectivity airplane-mode enable
adb install android/app/build/outputs/apk/release/app-release.apk
adb install android/app/build/outputs/apk/androidTest/release/app-release-androidTest.apk
adb shell am instrument -w io.github.pnthang04.ocrrt.test/androidx.test.runner.AndroidJUnitRunner | tee emulator/result.txt
adb logcat -d -s OCR-RT:I AndroidRuntime:E > emulator/log.txt || true
adb pull /sdcard/Android/data/io.github.pnthang04.ocrrt/files/shots emulator/ || true
note notice log emulator/log.txt
grep -q "^OK (" emulator/result.txt || failed
adb emu kill || true
