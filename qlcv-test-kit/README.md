# Bộ test QLCV (Appium + Python → Zephyr Scale)

Gồm 24 testcase (15 tự động, 9 thủ công) cho app `com.nhom.qlcv`.

## Cấu trúc
| File | Vai trò |
|---|---|
| `testcases.py` | Nguồn duy nhất của testcase (tên, bước, kết quả mong đợi) |
| `qlcv_testcases.csv` | Bản CSV để xem/duyệt bằng Excel (`python export_csv.py` để tạo lại) |
| `push_testcases.py` | Đẩy testcase + steps lên Zephyr Scale, lưu mapping vào `zephyr_map.json` |
| `locators.py`, `pages.py` | Locator và thao tác dùng chung |
| `tests/` | Script Appium (pytest), mỗi test gắn `@pytest.mark.zephyr("AUTH-04")` |
| `report_to_zephyr.py` | Tạo Test Cycle + Execution, đính kèm ảnh kết quả |
| `dump_ui.py` | Chụp màn hình + dump XML để lấy locator đúng |

## Chuẩn bị (một lần)
1. Cài JDK 17, Android Studio (SDK + emulator Android 7.0+ hoặc dùng điện thoại bật USB debugging), Node.js.
2. `npm i -g appium` rồi `appium driver install uiautomator2`.
3. `pip install -r requirements.txt`
4. `copy .env.example .env` và điền: đường dẫn APK, tài khoản QA, token Zephyr, thông tin Jira.
   - Token Zephyr: Jira → avatar → *Zephyr Scale API Access Tokens*.
   - Token Jira: https://id.atlassian.com/manage-profile/security/api-tokens
5. Tạo sẵn 1 tài khoản QA trong app (đúng `QA_EMAIL`/`QA_PASSWORD`).

## Quy trình chạy
```
python push_testcases.py          # 1) đưa testcase lên Zephyr Scale (chạy 1 lần, chạy lại sẽ bỏ qua case đã có)
appium                            # 2) mở ở terminal khác, để chạy nền
python dump_ui.py login           # 3) (lần đầu) lấy locator thật, sửa locators.py
pytest                            # 4) chạy auto test -> results/results.json + results/screenshots/*.png
python report_to_zephyr.py        # 5) đẩy kết quả + ảnh lên Jira/Zephyr
```

## Ảnh kết quả nằm ở đâu?
Zephyr Scale Cloud API v2 **không có endpoint upload file vào Test Execution**. Vì vậy script:
1. tạo 1 issue Jira "[Auto test] Bằng chứng chạy test…" và đính kèm toàn bộ ảnh vào đó;
2. link issue đó vào từng Test Execution (nếu API link trả lỗi thì script chỉ in cảnh báo);
3. ghi key issue + tên file ảnh vào phần *Comment* của execution.

Ảnh thật vẫn lưu cục bộ ở `results/screenshots/` (tên có dạng `AUTH-04_02_FINAL-PASS.png`).
Nếu muốn ảnh nằm ngay trong execution, hãy đính kèm thủ công trên giao diện Zephyr.

## Lưu ý quan trọng
- **Locator là dự đoán.** Mình chỉ đọc được cấu trúc từ bytecode, chưa thấy giao diện thật. Ô nhập dùng chỉ số (`EditText[1]`, `[2]`…), còn nút/nhãn dùng chữ tiếng Việt đoán trước → cần chỉnh `locators.py`. Nên nhờ nhóm thêm `testID`/`accessibilityLabel` vào code React Native để locator bền hơn.
- Các **bước và kết quả mong đợi** được suy ra từ chức năng, hãy đối chiếu đặc tả của nhóm trước khi dùng chính thức.
- Backend chạy trên Render gói free, request đầu có thể mất ~60s. `conftest.py` có bước warm-up và timeout 90s; đặt `API_BASE_URL=` (trống) nếu không muốn gọi.
- Mỗi test chạy `clearApp` để bắt đầu từ trạng thái đăng xuất.
- Các endpoint Zephyr (`/testcases`, `/teststeps`, `/testcycles`, `/testexecutions`, `links/issues`) và tên mặc định (`Normal`, `Pass`/`Fail`) theo Zephyr Scale Cloud v2; nếu workspace của bạn đổi tên Priority/Status thì sửa trong `testcases.py` / `zephyr_client.py`. Mình chưa chạy thử trên Jira của bạn nên lần đầu hãy thử với 1–2 testcase.
