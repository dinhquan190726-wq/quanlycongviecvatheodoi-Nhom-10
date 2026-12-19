# Hướng dẫn triển khai QLCV từ đầu đến cuối

Thứ tự: **GitHub → Supabase → Render → EAS (APK) → Maestro → Jira**. Đã có sẵn Supabase, Render, GitHub, Jira, Expo từ bài cũ nên chỉ cần làm các bước đánh dấu ⭐.

## 0. Việc phải làm ngay vì code đã đổi (⭐)
Mã nguồn `backend/server.js` đã sửa thêm 8 lỗi và app đã đổi tên. Hai thứ này **chưa lên mạng** cho đến khi bạn push + build lại:
1. ⭐ Đẩy code lên GitHub (mục 1) → Render tự deploy lại API (mục 3).
2. ⭐ Build lại APK bằng EAS (mục 4) vì APK cũ vẫn tên "Jira Mini" và gói `com.nhom.jiramini`.
3. ⭐ Chạy Maestro bằng APK mới (mục 5).

## 1. GitHub
Repo hiện tại: `dinhquan190726-wq/quanlycongviecvatheodoi-Nhom-10` (phải để **Public**, đúng yêu cầu KAN-13).
```bash
cd QLCV                      # thư mục giải nén, đã có sẵn .git và remote origin
git status
git add -A
git commit -m "Đổi tên QLCV, sửa 8 lỗi đợt 2, thêm 20 ca API + 30 kịch bản Maestro"
git push origin main
```
- Không commit file `.apk` (đã chặn trong `.gitignore`). APK nộp kèm bằng GitHub **Releases** hoặc link EAS.
- Vào tab **Actions** của repo: workflow "Kiểm thử QLCV" tự chạy 32 ca bảng chuyển trạng thái + 120 ca API trên PostgreSQL thật. Chụp màn hình dấu tích xanh đưa vào báo cáo.
- Đổi tên repo (tuỳ chọn): Settings → Repository name → `qlcv`. GitHub tự chuyển hướng link cũ; nếu đổi thì cập nhật lại link trong slide 17 và trong Render (Settings → Build & Deploy → Repository).

## 2. Supabase (PostgreSQL)
- Không phải làm gì thêm: bảng được tạo tự động khi API khởi động (`schema.sql` dùng `IF NOT EXISTS`).
- Chuỗi kết nối dùng loại **Session pooler** (hỗ trợ IPv4): Project Settings → Database → Connection string.
- **Không dùng DB này để chạy `e2e/run-testcases.js`** vì script xoá sạch dữ liệu. Muốn chạy trên Supabase, tạo một project thứ hai tên `qlcv-test`, hoặc dùng Docker: `docker run -e POSTGRES_PASSWORD=pw -p 5432:5432 postgres:16` rồi `DB_SSL=false TEST_DATABASE_URL=postgresql://postgres:pw@localhost:5432/postgres node e2e/run-testcases.js`.
- Dọn dữ liệu rác do Maestro tạo (tài khoản `ui…@t.vn`, việc `KT…`) trong SQL Editor:
```sql
DELETE FROM tasks WHERE title LIKE 'KT%' OR title LIKE 'Viec ngay%';
DELETE FROM users WHERE email LIKE 'ui%@t.vn' OR email LIKE 'x5@t.vn';
```

## 3. Render (API)
- Service hiện có: `https://quanlycongviecvatheodoi-nhom-10.onrender.com`. **Giữ nguyên service này**, vì URL đó đã nằm trong `mobile/src/config.js` và trong APK. Tên hiển thị trong Render có thể đổi ở Settings → Name; đổi xong hãy mở lại URL để chắc chắn link không đổi trước khi build APK.
- ⭐ Sau khi push GitHub, vào service → tab **Events**: phải thấy một deploy mới "Live". Nếu chưa tự chạy: **Manual Deploy → Deploy latest commit**.
- Biến môi trường bắt buộc: `DATABASE_URL` (Supabase), `JWT_SECRET` (chuỗi bí mật dài). Thiếu `JWT_SECRET` server dùng khoá mặc định và in cảnh báo trong log.
- Kiểm tra bản mới đã lên: mở terminal (Git Bash hoặc PowerShell có curl) rồi chạy
  `curl -s -X POST https://quanlycongviecvatheodoi-nhom-10.onrender.com/auth/register -H "Content-Type: application/json" -d '{"name":"a","email":"abc","password":"123456","role":"member"}'`
  Kết quả đúng: `{"error":"Email không đúng định dạng"}`. (Bản cũ trả token, tức là chưa deploy.)
- Gói Free ngủ sau 15 phút, lần gọi đầu mất khoảng 50 giây. Trước khi chạy Maestro, mở URL gốc trên trình duyệt để đánh thức.

## 4. Expo EAS: tạo file APK
Cần tài khoản expo.dev (đã có, owner `dinhquan190726s-team`).
```bash
cd mobile
npm install
npm i -g eas-cli
eas login
eas build -p android --profile preview
```
- Lần build đầu tiên với gói mới `com.nhom.qlcv`, EAS hỏi **Generate a new Android Keystore?** → trả lời `Y`.
- Chờ build xong (vài phút đến vài chục phút do hàng đợi gói Free). Terminal in ra link tải `.apk`, hoặc vào https://expo.dev → project **jira-mini** → Builds.
- Lý do slug vẫn là `jira-mini`: slug phải khớp với dự án EAS đã tạo (`projectId` trong `app.json`). Đổi slug sẽ báo lỗi "slug mismatch". Tên hiển thị trên điện thoại lấy từ trường `name` = **QLCV**. Muốn slug cũng là `qlcv`: sửa `slug`, xoá khối `extra.eas` rồi chạy `eas init` để tạo dự án EAS mới.
- Thử nhanh không cần build: `npx expo start` rồi quét mã bằng Expo Go.
- Nếu đổi URL Render thì sửa `mobile/src/config.js` **trước** khi build.

## 5. Maestro trên máy ảo Android
Xem `maestro/HUONG_DAN.md` (cài Java 17, Maestro, adb, chạy `run-tests.ps1 -Apk <file>`). Sau khi chạy:
1. Mở `maestro/reports/report.html`, chụp màn hình đưa vào slide 14.
2. Điền Pass/Fail vào cột **G** (hoặc **I**) của 30 dòng TC-UI trong `docs/TestCase_QLCV_v3.xlsx`; sheet TongHop tự tính lại.
3. Ca nào Fail: ghi Bug trên Jira (mục 6), sửa, build lại, chạy lại như quy trình đợt 1.

## 6. Jira
Space "My Software Team" (mã KAN) hiện có 17 issue KAN-4…KAN-20, tất cả Done, **chưa gán Assignee và chưa có Due date**. Bổ sung:
1. Nhập `docs/jira_import_v2.csv` giống lần trước (nhập hàng loạt từ CSV): tạo 8 Bug mới (TC-IN-01…08) và các Task đợt 2.
2. Gán **Assignee** cho từng issue theo thành viên, đặt **Due date**. Mỗi thành viên phải có issue của mình (xem `docs/QUY_DINH_20_TEST_CASE.md`).
3. Với 8 Bug: chuyển trạng thái đúng như thực tế, vì đã sửa và chạy lại Pass hết (đợt 3: 120/120) nên đưa sang Done, ghi vào ô Comment kết quả `results_lan3_sau_sua.json`.
4. Cập nhật số liệu slide 16 (Quản lý trên Jira) sau khi nhập: hiện slide chỉ nêu 17 issue.


## Bổ sung đợt 3: nâng cấp CSDL và tạo tài khoản quản lý đầu tiên
1. **CSDL cũ (Supabase) tự nâng cấp**: mỗi lần server khởi động chạy `schema.sql` (có `ADD COLUMN IF NOT EXISTS`), thêm cột `users.active`, 3 cột của `task_history` và bảng `notifications`. Dữ liệu cũ giữ nguyên, tài khoản quản lý cũ vẫn là quản lý. Chỉ cần deploy lại Render.
2. **Đăng ký công khai chỉ tạo Thành viên.** Tài khoản đăng ký đầu tiên của một CSDL trống tự là quản lý. Với CSDL đã có người dùng, tạo hoặc nâng quản lý bằng:
```bash
cd backend && DATABASE_URL="postgresql://..." npm run seed-manager -- quanly@t.vn 123456 "Quan Ly"
```
   Lệnh chạy lại với cùng email sẽ đặt lại mật khẩu, nâng thành quản lý và mở khoá. Sau đó quản lý có thể nâng/hạ quyền và khoá/mở khoá người khác ngay trong app (nút **👥 Nhân sự**).
3. Kịch bản Maestro cần quyền quản lý dùng tài khoản `quanly@t.vn / 123456` ở bước 2; kịch bản 33 cần thêm thành viên `tv@t.vn / 123456` tên `TV Thong Bao`.
4. Build lại APK (EAS) để có màn hình Thông báo, Nhân sự và bỏ ô chọn vai trò khi đăng ký.
