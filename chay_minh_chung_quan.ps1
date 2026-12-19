# Chạy test case của Đinh Văn Quân và lưu minh chứng cho từng lệnh.
# Đứng ở THƯ MỤC GỐC của repo (thấy thư mục backend), mở PowerShell, rồi chạy:
#   .\chay_minh_chung_quan.ps1 -DbUrl "postgresql://postgres:MATKHAU@localhost:5432/qlcv_test"
#   .\chay_minh_chung_quan.ps1 -DbUrl "..." -Maestro   # thêm 10 kịch bản UI (cần APK + máy ảo Android)
# DB trên máy (localhost) tự tắt SSL; DB đám mây (Supabase...) tự bật SSL.
# Cảnh báo: script test XOÁ dữ liệu trong DB, chỉ dùng DB thử nghiệm.
param(
  [Parameter(Mandatory=$true)][string]$DbUrl,
  [switch]$Maestro,
  [switch]$NoSsl
)
$root = (Get-Location).Path
if (-not (Test-Path (Join-Path $root "backend\e2e"))) {
  Write-Host "SAI THƯ MỤC: hãy cd về thư mục gốc repo (nơi có thư mục backend) rồi chạy lại. Đang đứng ở: $root" -ForegroundColor Red
  exit 1
}
if ($DbUrl -match "MATKHAU") {
  Write-Host "Bạn chưa thay MATKHAU bằng mật khẩu thật của PostgreSQL." -ForegroundColor Red
  exit 1
}
$dir = Join-Path $root "minh_chung_quan"
New-Item -ItemType Directory -Force $dir | Out-Null
if ($NoSsl -or $DbUrl -match "@(localhost|127\.0\.0\.1)[:/]") { $env:DB_SSL = "false" } else { Remove-Item Env:DB_SSL -ErrorAction SilentlyContinue }
$env:TEST_DATABASE_URL = $DbUrl

function Run-Step($id, $title, $display, [scriptblock]$cmd) {
  $log = Join-Path $dir "$id.log"
  $start = Get-Date
  $gitHash = (git rev-parse --short HEAD 2>$null)
  @(
    "=== $id | $title",
    "Người chạy : Đinh Văn Quân",
    "Bắt đầu    : $($start.ToString('yyyy-MM-dd HH:mm:ss'))",
    "Máy        : $env:COMPUTERNAME | node $(node -v) | commit $gitHash",
    "Lệnh       : $display",
    "-----------------------------------------"
  ) | Out-File $log -Encoding utf8
  & $cmd 2>&1 | Tee-Object -FilePath $log -Append
  $code = $LASTEXITCODE
  @(
    "-----------------------------------------",
    "Kết thúc   : $((Get-Date).ToString('yyyy-MM-dd HH:mm:ss')) | exit code = $code (0 = thành công)"
  ) | Out-File $log -Append -Encoding utf8
  $color = "Cyan"; if ($code -ne 0) { $color = "Red" }
  Write-Host "`n>> $id xong, exit code $code. Minh chứng: $log`n" -ForegroundColor $color
}

# Lệnh 1: unit test (8 ca)
if (Test-Path (Join-Path $root "backend\package.json")) {
  Run-Step "L01_unit_test" "npm test (8 ca unit)" "npm test --prefix backend" { npm test --prefix backend }
}

# Lệnh 2: 51 ca API đợt 1 của Quân (TC-ST, TC-LC, TC-ER, TC-PQ, TC-AU, TC-CR)
$env:RESULT_FILE = Join-Path $dir "ket_qua_api_dot1.json"
Run-Step "L02_api_dot1" "API đợt 1" "node backend/e2e/run-testcases.js" { node backend/e2e/run-testcases.js }

# Lệnh 3-12: 10 kịch bản Maestro (TC-UI-01..10)
if ($Maestro) {
  $flows = Get-ChildItem (Join-Path $root "maestro\flows\*.yaml") | Where-Object { $_.Name -match '^(0[1-9]|10)_' } | Sort-Object Name
  $i = 3
  foreach ($f in $flows) {
    $id = "L{0:00}_ui_{1}" -f $i, $f.BaseName
    $xml = Join-Path $dir "$id.xml"
    $flow = $f.FullName
    Run-Step $id "maestro test $($f.Name)" "maestro test --format junit --output $id.xml $($f.Name)" { maestro test --format junit --output $xml $flow }
    adb shell screencap -p /sdcard/mc.png | Out-Null
    adb pull /sdcard/mc.png (Join-Path $dir "$id.png") | Out-Null
    $i++
  }
} else {
  Write-Host "Chưa chạy Maestro (thiếu -Maestro). 10 ca TC-UI-01..10 vẫn là 'Chưa chạy'." -ForegroundColor Yellow
}

# Băm SHA256 để chứng minh file minh chứng không bị sửa
Get-ChildItem $dir -File | Where-Object { $_.Name -ne "SHA256.txt" } |
  ForEach-Object { "$((Get-FileHash $_.FullName -Algorithm SHA256).Hash)  $($_.Name)" } |
  Out-File (Join-Path $dir "SHA256.txt") -Encoding utf8
Write-Host "Xong. Minh chứng nằm trong: $dir" -ForegroundColor Green
