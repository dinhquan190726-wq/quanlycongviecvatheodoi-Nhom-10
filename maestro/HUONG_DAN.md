# Kiểm thử giao diện QLCV trên máy ảo Android bằng Maestro

Công cụ: **Maestro** (kịch bản YAML, nhận diện phần tử theo chữ hiển thị nên không cần sửa code app).
App cần test: `com.nhom.qlcv` (APK build bằng EAS, xem `docs/HUONG_DAN_TRIEN_KHAI.md` mục 4). **Không dùng APK cũ** `application-8418146e-….apk` vì nó vẫn là "Jira Mini" (`com.nhom.jiramini`) và sẽ làm kịch bản dừng ngay khi mở app.

## 1. Cài đặt (làm một lần)
1. **Java 17 trở lên**: `java -version`, và `JAVA_HOME` trỏ tới JDK.
2. **Maestro**: tải https://github.com/mobile-dev-inc/maestro/releases/latest/download/maestro.zip, giải nén, thêm thư mục `bin` vào `PATH`, kiểm tra `maestro --version`.
3. **adb** đi kèm Android Studio (`%LOCALAPPDATA%\Android\Sdk\platform-tools`).

## 1b. Dữ liệu cần có trước khi chạy
Đăng ký công khai không còn tạo được quản lý, nên cần:
- Quản lý cấp sẵn: `cd backend && DATABASE_URL=... npm run seed-manager -- quanly@t.vn 123456 "Quan Ly"` (kịch bản 08, 09, 15, 23, 27, 28, 29, 32, 33 dùng tài khoản này).
- Chỉ cho kịch bản 33: đăng ký trên app một thành viên `tv@t.vn` / `123456`, họ tên `TV Thong Bao`.

## 2. Chạy
1. Bật máy ảo, kiểm tra `adb devices` thấy `emulator-5554  device`.
2. Đánh thức server Render: mở `https://quanlycongviecvatheodoi-nhom-10.onrender.com` trên trình duyệt.
```powershell
cd maestro
.\run-tests.ps1 -Apk "C:\duong\dan\qlcv.apk"      # lần đầu: cài APK rồi chạy cả 35 kịch bản
.\run-tests.ps1                                    # các lần sau
.\run-tests.ps1 -Flow flows\11_man_hinh_dang_nhap.yaml   # thử 1 kịch bản (nên làm đầu tiên)
.\run-tests.ps1 -Junit                             # xuất XML thay vì HTML
```
macOS/Linux: `adb install -r qlcv.apk && maestro test flows --format html --output reports/report.html --debug-output reports/debug`.
Kiểm tra cú pháp không cần máy ảo: `maestro check-syntax flows/*.yaml subflows/*.yaml`.

Kết quả: `reports\report.html`, ảnh chụp và log từng bước trong `reports\debug`.

## 3. Các kịch bản (mã trùng sheet TestCases trong Excel)
| File | Mã | Kiểm tra |
|---|---|---|
| 01–10 | TC-UI-01…10 | 10 kịch bản cũ: sai mật khẩu, email sai, mật khẩu 5 ký tự, tiêu đề trống, ngày sai, ngày 30/2, chuyển trạng thái (thành viên, quản lý), lọc/tìm, giữ phiên |
| 11 | TC-UI-11 | Màn hình đăng nhập hiển thị tên QLCV và các ô |
| 12 | TC-UI-12 | Chuyển qua lại Đăng nhập ↔ Đăng ký |
| 13 | TC-UI-13 | Đăng nhập để trống → "Sai email hoặc mật khẩu" |
| 14, 15 | TC-UI-14, 15 | Đăng ký thành viên thành công; quản lý cấp sẵn đăng nhập đúng vai trò |
| 16 | TC-UI-16 | Đăng ký email đã tồn tại |
| 17 | TC-UI-17 | Đăng xuất rồi đăng nhập lại |
| 18 | TC-UI-18 | Tìm không có kết quả |
| 19 | TC-UI-19 | Thanh thống kê và các nút lọc |
| 20, 21 | TC-UI-20, 21 | Tạo việc hợp lệ; tạo việc có mô tả và ưu tiên Cao |
| 22, 23 | TC-UI-22, 23 | Thành viên tự gán việc; chỉ quản lý thấy "Gán cho" |
| 24 | TC-UI-24 | Sửa tiêu đề |
| 25, 26 | TC-UI-25, 26 | Huỷ khi tạo; Quay lại từ chi tiết |
| 27, 28 | TC-UI-27, 28 | Nút Xoá chỉ có với quản lý; Huỷ xoá |
| 29 | TC-UI-29 | Lọc "Chưa gán" và "Của tôi" |
| 30 | TC-UI-30 | Việc quá hạn hiện ngày 01/01/2020 và nhãn Quá hạn |
| 31 | TC-UI-31 | Màn hình đăng ký không có lựa chọn Quản lý |
| 32 | TC-UI-32 | Nút và màn hình Nhân sự chỉ dành cho quản lý |
| 33 | TC-UI-33 | Thành viên nhận thông báo khi được giao việc |
| 34 | TC-UI-34 | Nút sắp xếp theo hạn / ưu tiên |
| 35 | TC-UI-35 | Lịch sử ghi lần sửa tiêu đề |

`subflows/` là bước dùng chung (đăng ký, tạo việc, mở việc), không chạy riêng.

## 4. Lưu ý
- Mỗi lần chạy tạo tài khoản `ui<số>@t.vn` và việc `KT<số>` trên DB thật. Dọn bằng câu SQL ở `docs/HUONG_DAN_TRIEN_KHAI.md` mục 2.
- Chữ gõ vào ô nhập chỉ dùng ASCII không dấu vì gõ tiếng Việt qua công cụ tự động hay lỗi.
- Kịch bản 02 và 06 phụ thuộc bản API đã sửa: nếu Render chưa deploy lại, chúng sẽ Fail đúng như mong đợi.
- Các kịch bản 11–35 được viết dựa trên mã nguồn `App.js`; 11–30 đã qua `maestro check-syntax`, riêng 31–35 và các kịch bản sửa đợt 3 **chưa kiểm cú pháp và chưa chạy trên máy ảo** (môi trường làm việc không có Maestro). Lần chạy đầu có thể phải chỉnh chữ cho khớp màn hình (xem bảng xử lý sự cố).

## 5. Xử lý sự cố
| Hiện tượng | Cách xử lý |
|---|---|
| `Element not found: ...` | Xem ảnh chụp trong `reports\debug`; sửa chữ trong `tapOn`/`assertVisible`. `maestro studio` cho phép bấm chọn phần tử và xem đúng chữ Maestro nhìn thấy. |
| Nút hộp thoại ("Huỷ", "Xoá", "OK") không bấm được | Android có thể in hoa chữ nút. Dùng regex không phân biệt hoa thường: `tapOn: "(?i)huỷ"`. |
| Bàn phím che nút "Tạo tài khoản"/"Lưu" | Thêm `- scrollUntilVisible: {element: "Lưu"}` trước `tapOn`. |
| Không bấm được nút `＋` | Thay bằng `tapOn: {point: "88%,90%"}`. |
| `Unable to launch app` | `adb kill-server`, `adb start-server`, kiểm tra `adb devices` và đã cài đúng APK `com.nhom.qlcv`. |
| Hết thời gian chờ ở bước đầu | Server Render đang ngủ: mở URL gốc trên trình duyệt đợi ~1 phút rồi chạy lại. |
