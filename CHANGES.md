# Thay đổi sau kiểm thử (sửa 6 lỗi)
Sửa trong `backend/server.js`:
| Lỗi | Cách sửa |
|---|---|
| TC-AU-05 email sai định dạng | `EMAIL_RE`, trả 400 |
| TC-CR-02 ngày 2026-02-30 | `isValidDate()` kiểm tra theo lịch, trả 400 |
| TC-CR-03 assignee_id không tồn tại | `userExists()`, trả 400 (cả POST và PATCH) |
| TC-ER-01 xoá việc không tồn tại | kiểm tra `rowCount`, trả 404 |
| TC-ER-02 mã việc không phải số | `isInt()`, trả 404 (GET, PATCH, DELETE, transition) |
| TC-ER-03 `?assignee=abc` | kiểm tra bộ lọc, trả 400 |

Kết quả: lần 1 = 45/51 Pass, lần 2 = 51/51 Pass (xem `backend/e2e/results_lan1.json`, `results_lan2.json`).
`backend/mem-run.js` chạy bộ 51 ca trên PostgreSQL giả lập (pg-mem), không cần DB thật: `npm i --no-save pg-mem && node mem-run.js`.

# Đợt 2 (15/12/2026): bổ sung 20 ca API, sửa thêm 8 lỗi, đổi tên QLCV
Sửa trong `backend/server.js`:
| Ca lỗi | Hiện tượng | Cách sửa |
|---|---|---|
| TC-IN-01..04 | mật khẩu/họ tên/email gửi kiểu số hoặc mảng làm `.trim()`/bcrypt ném lỗi → HTTP 500 | `badTypes()` kiểm tra kiểu chuỗi, trả 400 (đăng ký, đăng nhập) |
| TC-IN-05, 06 | tiêu đề kiểu số khi tạo/sửa việc → HTTP 500 | `badTypes()` ở POST và PATCH `/tasks`, trả 400 |
| TC-IN-07, 08 | `?status=ABC`, `?priority=ABC` trả 200 rỗng | kiểm tra giá trị hợp lệ, trả 400 (đồng nhất với TC-ER-03) |

Kết quả trên PostgreSQL 16 thật: trước sửa 63/71 Pass (8 Fail), sau sửa 71/71 Pass
(`backend/e2e/results_lan3_truoc_sua.json`, `results_lan3_sau_sua.json`).

Các thay đổi khác
- Đổi tên sản phẩm: Jira Mini → **QLCV** (tên app, API, gói Android `com.nhom.qlcv`). `slug` Expo giữ `jira-mini` vì đang gắn với dự án EAS (`projectId`).
- Ca TC-LC-01..05 so sánh theo **tiêu đề việc** thay vì id (id tự tăng khác nhau giữa các lần chạy, làm cột "kỳ vọng" và "thực tế" lệch nhau ở bản cũ).
- `DB_SSL=false` cho phép chạy test trên PostgreSQL không có SSL (GitHub Actions).
- `mem-run.js` (pg-mem) chỉ để chạy nhanh: pg-mem coi `CURRENT_DATE` là timestamp nên ca TC-LC-04 báo Fail giả. Kết quả chính thức lấy từ PostgreSQL thật.
- Thêm `maestro/` (30 kịch bản), `.github/workflows/test.yml`, `docs/`.


# Đợt 3 (19/12/2026): sửa bảo mật, giới hạn quyền xem, quản lý nhân sự, thông báo, lịch sử sửa
Theo bản đánh giá chức năng còn thiếu. Kết quả: **120/120 Pass trên PostgreSQL 16 thật** (`backend/e2e/results.json`; 71 ca cũ + 49 ca mới), `npm test` 8/8.

| Việc | Thay đổi |
|---|---|
| Lỗ hổng tự đăng ký quản lý | `POST /auth/register` luôn tạo thành viên; gửi `role=manager` khi đã có người dùng -> 403. Tài khoản đầu tiên của CSDL trống là quản lý (khởi tạo). `npm run seed-manager` tạo/nâng quản lý. App bỏ ô chọn vai trò |
| Giới hạn quyền xem | Thành viên chỉ thấy việc được giao hoặc do mình tạo ở `GET /tasks`, `GET /tasks/:id` (403 nếu không phải), `GET /stats`. `GET /users` chỉ quản lý |
| Quản lý nhân sự | `GET /users` (kèm `active`), `PATCH /users/:id` đổi `role` / `active`. Không tự đổi/khoá chính mình. Middleware `auth` đọc lại người dùng từ DB nên đổi quyền / khoá có hiệu lực ngay; đăng nhập tài khoản khoá -> 403; không gán việc cho tài khoản khoá |
| Thông báo | Bảng `notifications`; `GET /notifications`, `POST /notifications/read-all`, `POST /notifications/:id/read`. Sinh khi: được giao việc, đổi trạng thái (báo người giao/người nhận, trừ người thao tác), việc sắp đến hạn (<= 2 ngày, mỗi việc một lần, đổi hạn thì báo lại) |
| Lịch sử chỉnh sửa | `task_history` thêm `field/old_value/new_value`; mỗi trường đổi một dòng (tiêu đề, mô tả, ưu tiên, hạn, người thực hiện theo tên). Lưu không đổi gì thì không ghi |
| Khác | Giới hạn độ dài dữ liệu (tiêu đề 200, mô tả 5000, họ tên 100, email 254, mật khẩu 72); `POST /auth/change-password`; `GET /tasks?sort=newest|due|priority` |

Giao diện (`mobile/App.js`): chuông thông báo kèm số chưa đọc, màn hình Thông báo, màn hình Nhân sự (quản lý), chip sắp xếp, lịch sử hiển thị cả dòng sửa trường. Chưa có màn hình đổi mật khẩu (API đã có).
Maestro: 35 kịch bản (thêm TC-UI-31..35, sửa 08, 09, 12, 15, 23, 27, 28, 29 vì không còn đăng ký được quản lý; dùng `subflows/login_manager.yaml`). **Chưa chạy trên máy ảo.**
CSDL cũ tự nâng cấp khi khởi động (`ADD COLUMN IF NOT EXISTS`), đã thử trên CSDL tạo từ schema cũ.
Các file `docs/*.xlsx`, `docs/*.pptx`, `docs/jira_import_v2.csv` **chưa cập nhật** theo 49 ca mới (mã TC-AU-09..14, TC-IN-12..17, TC-PQ-08..15, TC-QT-01..11, TC-TB-01..11, TC-LS-02..07, TC-LC-06).
