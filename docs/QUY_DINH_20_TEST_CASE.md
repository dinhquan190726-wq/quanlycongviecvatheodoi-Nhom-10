# "Mỗi thành viên phải up 20 test case" nghĩa là gì và làm thế nào

## Cần xác nhận với giảng viên trước
Mình không có văn bản quy định của lớp bạn, nên đây là cách hiểu phổ biến. Hãy hỏi lại thầy/cô đúng 3 điều:
1. 20 ca là **tối thiểu cho mỗi người** (tổng nhóm = 20 × số thành viên) hay là tổng cả nhóm?
2. "Up" lên đâu: file Excel nộp, GitHub, hay Jira (mỗi test case là một issue)?
3. Có tính ca kiểm thử tự động (API, Maestro) hay chỉ ca viết tay?

## Vì sao có quy định này
Bài làm theo nhóm nhưng điểm chấm theo từng người. Mỗi thành viên phải có bằng chứng là chính mình đã **thiết kế** (và chạy) ít nhất 20 ca, để không có tình trạng một người làm hết.

## Một test case đạt yêu cầu có gì
| Thành phần | Ví dụ trong dự án |
|---|---|
| Mã và nhóm | `TC-IN-05`, nhóm "Kiểu dữ liệu" |
| Tên | Tạo việc: tiêu đề là số |
| Tiền điều kiện, dữ liệu | Đã đăng nhập quản lý; `title = 123` |
| Bước thực hiện | POST /tasks với title = 123 |
| Kết quả mong đợi | HTTP 400. **Viết trước khi chạy, theo đặc tả**, không chép từ kết quả thực tế |
| Kết quả thực tế, Pass/Fail | HTTP 500 → Fail |
| Người thiết kế, mức ưu tiên | cột K, L của sheet TestCases |
| Mã Jira nếu Fail | KAN-xx |

20 ca phải **khác nhau thật sự**: khác dữ liệu hoặc khác điều kiện. Đổi mỗi chữ "An" thành "Bình" không tính là ca mới.

## Cách nghĩ ra 20 ca (kỹ thuật thiết kế test)
- **Phân vùng tương đương**: nhóm đầu vào hợp lệ / không hợp lệ (email đúng, email thiếu @, email là mảng).
- **Giá trị biên**: mật khẩu 5 và 6 ký tự; hạn = hôm nay và hôm qua; ngày 2026-02-28 / 02-29 / 02-30.
- **Bảng chuyển trạng thái**: 16 cặp trạng thái × 2 vai trò (đã có 32 ca).
- **Bảng quyết định phân quyền**: vai trò × việc của mình/người khác × hành động.
- **Đoán lỗi**: sai kiểu dữ liệu, chuỗi rất dài, ký tự đặc biệt, SQL injection, bấm 2 lần, mất mạng.

## Cách "up" để có dấu vết rõ từng người (khuyến nghị làm cả 3)
1. **Excel**: ghi tên mình ở cột K (Người thiết kế). Sheet `ThanhVien` tự đếm và báo Đạt/Thiếu.
2. **GitHub**: mỗi người dùng tài khoản của mình, làm trên nhánh riêng rồi gửi Pull Request. Lịch sử commit ghi tên từng người:
```bash
git checkout -b tc-<ten-ban>
# sửa docs/TestCase_QLCV_v3.xlsx hoặc thêm kịch bản maestro/flows/..., thêm ca vào backend/e2e/run-testcases.js
git add -A && git commit -m "Thêm 20 test case của <ten-ban>"
git push -u origin tc-<ten-ban>        # rồi mở Pull Request trên GitHub
```
   Chủ repo phải thêm bạn vào Settings → Collaborators. Nhiều người sửa cùng file Excel dễ xung đột, nên mỗi người chỉ sửa các dòng của mình hoặc gửi dòng mới cho người gộp file.
3. **Jira**: tạo Task "20 test case – <tên>" với **Assignee = chính mình**; mọi Bug do ca của mình tìm ra phải do mình tạo (Reporter là tên mình). File `docs/jira_import_v2.csv` đã có sẵn 3 task mẫu.

## Hiện trạng trong bộ bài này
| Người | Số ca | Nội dung |
|---|---|---|
| Quân Đinh | 61 | 51 ca API đợt 1 + 10 ca UI Maestro đầu tiên (đã có sẵn trong bài cũ) |
| Thành viên 2 (đổi tên) | 20 | 20 ca API đợt 2: TC-IN-01…11, TC-AU-06…08, TC-PQ-06…07, TC-LC-04…05, TC-LS-01, TC-ER-04. **Đã chạy thật** trên PostgreSQL 16 |
| Thành viên 3 (đổi tên) | 20 | 20 ca UI: TC-UI-11…30. **Đã qua kiểm tra cú pháp Maestro, chưa chạy** trên máy ảo |
| Thành viên 4… (nếu có) | 0 | tự thiết kế ≥ 20 ca mới |

Thay "Thành viên 2/3" bằng tên thật: mở sheet TestCases, Ctrl+H.

## Lưu ý trung thực
40 ca đợt 2 được soạn sẵn để làm khung. Thầy/cô có thể hỏi vấn đáp từng người, nên mỗi thành viên phải **đọc hiểu, tự chạy lại và chỉnh sửa/bổ sung theo ý mình** phần được giao, chứ không chỉ đổi tên người thiết kế. Ý tưởng ca mới chưa ai làm, nên thử và ghi kết quả thật:
- Tiêu đề 1000 ký tự; tiêu đề có emoji hoặc tiếng Việt có dấu; hai việc trùng tiêu đề.
- Ô tìm kiếm gõ `%` hoặc `_` (có thể khớp mọi việc vì ILIKE không thoát ký tự đặc biệt).
- Mô tả rất dài; mô tả rỗng; sửa việc rồi xoá `due_date` bằng chuỗi rỗng.
- Token hết hạn sau 7 ngày; đăng nhập đồng thời trên 2 máy.
- Thành viên xem chi tiết việc của người khác (hiện đang cho xem, đặc tả chưa nói rõ: cần làm rõ rồi viết ca).
- Quản lý xoá việc đang có lịch sử (xoá kéo theo lịch sử). Chuyển trạng thái liên tiếp rất nhanh.
- UI: xoay màn hình khi đang nhập; mất mạng lúc bấm Lưu; kéo để làm mới danh sách.
