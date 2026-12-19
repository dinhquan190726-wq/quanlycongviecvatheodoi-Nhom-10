<#
  Chạy kiểm thử tự động giao diện QLCV trên máy ảo Android.
  Ví dụ:
    .\run-tests.ps1 -Apk "C:\duong\dan\qlcv.apk"                                   # cài APK rồi chạy tất cả
    .\run-tests.ps1                                                                  # app đã cài sẵn
    .\run-tests.ps1 -Flow flows\11_man_hinh_dang_nhap.yaml                           # chạy thử 1 kịch bản
  Nếu bị chặn script:  powershell -ExecutionPolicy Bypass -File .\run-tests.ps1
#>
param(
  [string]$Apk,
  [string]$Device = "emulator-5554",
  [string]$Flow = "flows",
  [switch]$Junit
)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

# 1. Tìm adb
$adb = (Get-Command adb -ErrorAction SilentlyContinue).Source
if (-not $adb) {
  $c = Join-Path $env:LOCALAPPDATA "Android\Sdk\platform-tools\adb.exe"
  if (Test-Path $c) { $adb = $c; $env:Path += ";" + (Split-Path $c) }
}
if (-not $adb) { throw "Không tìm thấy adb. Cài Android Studio (platform-tools) hoặc thêm adb vào PATH." }
if (-not (Get-Command maestro -ErrorAction SilentlyContinue)) {
  throw "Chưa cài Maestro (xem HUONG_DAN.md, mục 1)."
}

# 2. Kiểm tra máy ảo đang chạy
$state = (& adb -s $Device get-state 2>&1) | Out-String
if ($state.Trim() -ne "device") {
  Write-Host "Thiết bị hiện có:"; & adb devices
  throw "Không thấy '$Device'. Bật máy ảo trước, hoặc truyền -Device <tên trong 'adb devices'>."
}

# 3. Cài APK nếu được chỉ định
if ($Apk) { Write-Host "Cài APK: $Apk"; & adb -s $Device install -r $Apk }
if (-not ((& adb -s $Device shell pm list packages com.nhom.qlcv) -match "com.nhom.qlcv")) {
  throw "App com.nhom.qlcv chưa được cài. Chạy lại với -Apk <đường dẫn file .apk>."
}

# 4. Chạy
New-Item -ItemType Directory -Force reports | Out-Null
$fmt = if ($Junit) { "junit" } else { "html" }
$out = if ($Junit) { "reports\report.xml" } else { "reports\report.html" }
Write-Host "Chạy: $Flow  ->  $out"
& maestro --device $Device test $Flow --format $fmt --output $out --debug-output reports\debug
$code = $LASTEXITCODE
Write-Host ""
if ($code -eq 0) { Write-Host "TẤT CẢ ĐẠT" -ForegroundColor Green } else { Write-Host "CÓ KỊCH BẢN LỖI (mã $code). Xem $out và reports\debug" -ForegroundColor Red }
exit $code
