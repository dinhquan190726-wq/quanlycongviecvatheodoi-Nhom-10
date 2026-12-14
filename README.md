# Jira Mini – Quản lý công việc & theo dõi lỗi

App Android (React Native/Expo) + API Node.js (Render) + PostgreSQL (Supabase).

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
Kiểm thử tự động thử **mọi cặp** trạng thái × 2 vai trò: `cd backend && npm test`.

## Triển khai
1. **Supabase**: tạo project → Project Settings → Database → copy chuỗi **Session pooler** (hỗ trợ IPv4). Bảng được tự tạo khi API khởi động (hoặc chạy `backend/schema.sql` trong SQL Editor).
2. **Render**: New → Web Service → nối repo GitHub → Root Directory `backend`, Build `npm install`, Start `npm start`, Plan Free. Env: `DATABASE_URL`, `JWT_SECRET`.
3. **Mobile**: sửa `mobile/src/config.js` thành URL Render, rồi:
   ```
   cd mobile && npm install
   npx expo start            # thử nhanh bằng Expo Go
   npm i -g eas-cli && eas login
   eas build -p android --profile preview   # tạo file .apk, tải link về
   ```
> Render free ngủ sau 15 phút không dùng, lần gọi đầu mất ~50 giây.
