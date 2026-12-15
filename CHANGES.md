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
