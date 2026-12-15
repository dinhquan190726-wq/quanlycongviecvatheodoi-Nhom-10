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
