# QLCV – Quản lý công việc & theo dõi lỗi

App Android (React Native/Expo) + API Node.js (Render) + PostgreSQL (Supabase).
Bài tập lớn môn Kiểm thử phần mềm – Nhóm 10.

## Cấu trúc thư mục
| Thư mục | Nội dung |
|---|---|
| `backend/` | API Express, bảng workflow, bộ test API (`e2e/`, `test/`) |
| `mobile/` | App Expo (tên hiển thị **QLCV**, gói `com.nhom.qlcv`) |
| `maestro/` | 35 kịch bản kiểm thử giao diện (Maestro) |
| `docs/` | Excel test case, slide, hướng dẫn triển khai, quy định 20 test case, file nhập Jira |
| `.github/workflows/` | GitHub Actions tự chạy test API mỗi lần push |

## Chức năng
- Đăng ký / đăng nhập / đổi mật khẩu, 2 vai trò: **Quản lý**, **Thành viên**. Đăng ký công khai chỉ tạo Thành viên; tài khoản đầu tiên của hệ thống là quản lý
- **Quản lý nhân sự** (quản lý): xem danh sách, nâng/hạ vai trò, khoá/mở khoá tài khoản (có hiệu lực ngay)
- Tạo việc, sửa, xoá (quản lý), gán người (quản lý)
- Chuyển trạng thái theo workflow
- **Lịch sử đầy đủ**: đổi trạng thái và mọi lần sửa tiêu đề, mô tả, ưu tiên, hạn, người thực hiện (ai sửa, giá trị cũ → mới)
- **Thông báo**: được giao việc, việc đổi trạng thái, việc sắp đến hạn (trong 2 ngày); đánh dấu đã đọc
- Lọc kết hợp (trạng thái + người + ưu tiên + quá hạn), tìm kiếm, sắp xếp theo hạn / ưu tiên
- Đánh dấu việc quá hạn, thống kê theo trạng thái

## Workflow
| Từ \ Đến | TODO | IN_PROGRESS | IN_REVIEW | DONE |
|---|---|---|---|---|
| TODO | – | Cả hai | ✗ | ✗ |
| IN_PROGRESS | Cả hai | – | Cả hai | ✗ |
| IN_REVIEW | ✗ | Cả hai | – | Chỉ quản lý |
| DONE | ✗ | Chỉ quản lý | ✗ | – |

Thành viên chỉ **xem** và thao tác trên việc được gán cho mình hoặc do mình tạo (danh sách, chi tiết, thống kê); quản lý xem tất cả. Dữ liệu nhập có giới hạn độ dài (tiêu đề 200, mô tả 5000, họ tên 100, mật khẩu 6–72 ký tự).

## Chạy kiểm thử
```bash
cd backend && npm install
npm test                                   # 32 ca bảng chuyển trạng thái + kiểm thử truy vấn/phân quyền xem (không cần DB)
TEST_DATABASE_URL=postgresql://... node e2e/run-testcases.js   # 120 ca API trên PostgreSQL TEST (script XOÁ dữ liệu!)
npm run seed-manager -- quanly@t.vn 123456 "Quan Ly"          # tạo / nâng tài khoản quản lý (cần DATABASE_URL)
```
Kiểm thử giao diện: xem `maestro/HUONG_DAN.md`. Triển khai từng bước (Supabase, Render, EAS, Jira): `docs/HUONG_DAN_TRIEN_KHAI.md`.
