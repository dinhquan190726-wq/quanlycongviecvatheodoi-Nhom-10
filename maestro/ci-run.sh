#!/usr/bin/env bash
# Chạy trong máy ảo Android do android-emulator-runner dựng. Mỗi dòng của "script:" bên workflow
# chạy ở một shell riêng nên gom lệnh vào file này.
set -uo pipefail
FLOW="${1:-maestro/flows}"
mkdir -p maestro/reports
adb install -r qlcv.apk
adb shell pm list packages | grep com.nhom.qlcv
# Kiểm tra cú pháp trước, sai thì dừng ngay
maestro check-syntax maestro/flows/*.yaml maestro/subflows/*.yaml || exit 1
# Không dùng "set -e": cần chạy hết các kịch bản rồi mới trả mã lỗi
maestro test "$FLOW" \
  --format junit --output maestro/reports/report.xml \
  --debug-output maestro/reports/debug
code=$?
echo "Maestro thoát mã $code"
exit $code
