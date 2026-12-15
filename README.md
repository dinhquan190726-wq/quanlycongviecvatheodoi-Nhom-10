# QLCV – Quản lý công việc & theo dõi lỗi

App Android (React Native/Expo) + API Node.js (Render) + PostgreSQL (Supabase).
Bài tập lớn môn Kiểm thử phần mềm – Nhóm 10.

## Cấu trúc thư mục
| Thư mục | Nội dung |
|---|---|
| `backend/` | API Express, bảng workflow, bộ test API (`e2e/`, `test/`) |
| `mobile/` | App Expo (tên hiển thị **QLCV**, gói `com.nhom.qlcv`) |
| `maestro/` | 30 kịch bản kiểm thử giao diện (Maestro) |
| `docs/` | Excel test case, slide, hướng dẫn triển khai, quy định 20 test case, file nhập Jira |
| `.github/workflows/` | GitHub Actions tự chạy test API mỗi lần push |

## Chức năng
- Đăng ký / đăng nhập, 2 vai trò: **Quản lý**, **Thành viên**
- Tạo việc, sửa, xoá (quản lý), gán người (quản lý)
- Chuyển trạng thái theo workflow, có lịch sử thay đổi
- Lọc kết hợp (trạng thái + người + ưu tiên + quá hạn) và tìm kiếm
- Đánh dấu việc quá hạn, thống kê theo trạng thái

## Workflow
| Từ \ Đến | TODO | IN_PROGRESS | IN_REVIEW | DONE |
|---|---|---|---|---|
| TODO | – | Cả hai | ✗ | ✗ |
| IN_PROGRESS | Cả hai | – | Cả hai | ✗ |
| IN_REVIEW | ✗ | Cả hai | – | Chỉ quản lý |
| DONE | ✗ | Chỉ quản lý | ✗ | – |

Thành viên chỉ thao tác trên việc được gán cho mình hoặc do mình tạo.

## Chạy kiểm thử
```bash
cd backend && npm install
npm test                                   # 32 ca bảng chuyển trạng thái (không cần DB)
TEST_DATABASE_URL=postgresql://... node e2e/run-testcases.js   # 71 ca API trên PostgreSQL TEST (script XOÁ dữ liệu!)
```
Kiểm thử giao diện: xem `maestro/HUONG_DAN.md`. Triển khai từng bước (Supabase, Render, EAS, Jira): `docs/HUONG_DAN_TRIEN_KHAI.md`.
