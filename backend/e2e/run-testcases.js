// Chạy toàn bộ test case qua API thật. Cần PostgreSQL thử nghiệm (KHÔNG dùng DB thật: script xoá dữ liệu).
//   TEST_DATABASE_URL=postgresql://... node e2e/run-testcases.js
if (!process.env.TEST_DATABASE_URL) { console.error('Thiếu TEST_DATABASE_URL'); process.exit(1); }
process.env.DATABASE_URL = process.env.TEST_DATABASE_URL;
const fs = require('fs'), path = require('path'), pg = require('pg');
const app = require('../server');

(async () => {
  const db = new pg.Pool({ connectionString: process.env.DATABASE_URL, ssl: process.env.DB_SSL === 'false' ? false : { rejectUnauthorized: false } });
  await db.query(fs.readFileSync(path.join(__dirname, '../schema.sql'), 'utf8'));
  await db.query('TRUNCATE notifications, task_history, tasks, users RESTART IDENTITY CASCADE');
  const server = app.listen(0), url = `http://localhost:${server.address().port}`;
  console.error = () => {};
  const call = async (method, p, token, body) => {
    const r = await fetch(url + p, { method, headers: { 'Content-Type': 'application/json', ...(token && { Authorization: 'Bearer ' + token }) }, body: body && JSON.stringify(body) });
    return { s: r.status, d: await r.json().catch(() => ({})) };
  };
  const reg = async (name, role) => (await call('POST', '/auth/register', null, { name, email: name + '@t.vn', password: '123456', role })).d;
  const M = await reg('quanly', 'manager'), A = await reg('an', 'member'), B = await reg('binh', 'member'); // M đăng ký đầu tiên => quản lý khởi tạo
  const mk = async (extra = {}, tk = M.token) => (await call('POST', '/tasks', tk, { title: 'Việc test', assignee_id: A.user.id, ...extra })).d;
  const out = [];
  const tc = async (id, group, name, steps, expected, fn) => {
    const [pass, actual] = await fn();
    out.push({ id, group, name, steps, expected, actual, result: pass ? 'Pass' : 'Fail' });
  };
  const http = (want, r) => [r.s === want, `HTTP ${r.s}${r.d.error ? ' - ' + r.d.error : ''}`];

  // 1. Bảng chuyển trạng thái: mọi cặp x 2 vai trò. Kỳ vọng viết tay theo đặc tả.
  const S = ['TODO', 'IN_PROGRESS', 'IN_REVIEW', 'DONE'];
  const BOTH = ['TODO>IN_PROGRESS', 'IN_PROGRESS>TODO', 'IN_PROGRESS>IN_REVIEW', 'IN_REVIEW>IN_PROGRESS'];
  const MGR = ['IN_REVIEW>DONE', 'DONE>IN_PROGRESS'];
  let n = 0;
  for (const from of S) for (const to of S) for (const [role, u] of [['Quản lý', M], ['Thành viên', A]]) {
    const k = `${from}>${to}`, isM = u === M;
    const want = BOTH.includes(k) || (MGR.includes(k) && isM) ? 200 : MGR.includes(k) ? 403 : 400;
    const t = await mk();
    await db.query('UPDATE tasks SET status=$1 WHERE id=$2', [from, t.id]);
    await tc(`TC-ST-${String(++n).padStart(2, '0')}`, 'Chuyển trạng thái', `${role}: ${from} → ${to}`,
      `Việc đang ở ${from}; ${role} chuyển sang ${to}`, `HTTP ${want}`, async () => http(want, await call('POST', `/tasks/${t.id}/transition`, u.token, { to })));
  }

  // 2. Chức năng, phân quyền, quá hạn, lọc, dữ liệu biên
  const simple = (id, group, name, steps, want, req) => tc(id, group, name, steps, `HTTP ${want}`, async () => http(want, await req()));
  const t = await mk();
  await simple('TC-AU-01', 'Tài khoản', 'Đăng nhập đúng', 'Email và mật khẩu đúng', 200, () => call('POST', '/auth/login', null, { email: 'an@t.vn', password: '123456' }));
  await simple('TC-AU-02', 'Tài khoản', 'Sai mật khẩu', 'Mật khẩu sai', 401, () => call('POST', '/auth/login', null, { email: 'an@t.vn', password: 'sai123' }));
  await simple('TC-AU-03', 'Tài khoản', 'Email trùng', 'Đăng ký lại an@t.vn', 409, () => call('POST', '/auth/register', null, { name: 'x', email: 'an@t.vn', password: '123456', role: 'member' }));
  await simple('TC-AU-04', 'Tài khoản', 'Mật khẩu 5 ký tự (biên)', 'Đăng ký mật khẩu 12345', 400, () => call('POST', '/auth/register', null, { name: 'x', email: 'x@t.vn', password: '12345', role: 'member' }));
  await simple('TC-AU-05', 'Tài khoản', 'Email sai định dạng', 'Đăng ký email "abc"', 400, () => call('POST', '/auth/register', null, { name: 'x', email: 'abc', password: '123456', role: 'member' }));
  await simple('TC-CR-01', 'Tạo việc', 'Tiêu đề trống', 'Tạo việc tiêu đề toàn dấu cách', 400, () => call('POST', '/tasks', M.token, { title: '   ' }));
  await simple('TC-CR-02', 'Tạo việc', 'Ngày không tồn tại', 'Hạn = 2026-02-30', 400, () => call('POST', '/tasks', M.token, { title: 'a', due_date: '2026-02-30' }));
  await simple('TC-CR-03', 'Tạo việc', 'Gán người không tồn tại', 'assignee_id = 9999', 400, () => call('POST', '/tasks', M.token, { title: 'a', assignee_id: 9999 }));
  await simple('TC-PQ-01', 'Phân quyền', 'Thành viên gán người', 'PATCH assignee_id', 403, () => call('PATCH', `/tasks/${t.id}`, A.token, { assignee_id: B.user.id }));
  await simple('TC-PQ-02', 'Phân quyền', 'Sửa việc người khác', 'Bình sửa việc của An', 403, () => call('PATCH', `/tasks/${t.id}`, B.token, { title: 'x' }));
  await simple('TC-PQ-03', 'Phân quyền', 'Chuyển việc người khác', 'Bình chuyển việc của An', 403, () => call('POST', `/tasks/${t.id}/transition`, B.token, { to: 'IN_PROGRESS' }));
  await simple('TC-PQ-04', 'Phân quyền', 'Thành viên xoá việc', 'An gọi DELETE', 403, () => call('DELETE', `/tasks/${t.id}`, A.token));
  await simple('TC-PQ-05', 'Phân quyền', 'Không có token', 'GET /tasks không đăng nhập', 401, () => call('GET', '/tasks'));
  await simple('TC-ER-01', 'Lỗi đầu vào', 'Xoá việc không tồn tại', 'Quản lý xoá id 9999', 404, () => call('DELETE', '/tasks/9999', M.token));
  await simple('TC-ER-02', 'Lỗi đầu vào', 'Mã việc không phải số', 'GET /tasks/abc', 404, () => call('GET', '/tasks/abc', M.token));
  await simple('TC-ER-03', 'Lỗi đầu vào', 'Bộ lọc người sai', 'GET /tasks?assignee=abc', 400, () => call('GET', '/tasks?assignee=abc', M.token));

  await db.query('TRUNCATE notifications, task_history, tasks RESTART IDENTITY');
  const late = await mk({ title: 'Lỗi đăng nhập', priority: 'HIGH', due_date: '2020-01-01' });
  const done = await mk({ title: 'Đã xong', due_date: '2020-01-01' });
  await db.query("UPDATE tasks SET status='DONE' WHERE id=$1", [done.id]);
  await mk({ title: 'Tương lai', due_date: '2099-01-01' });
  const list = (id, name, qs, titles) => tc(id, 'Lọc / quá hạn', name, 'GET /tasks?' + qs, `Chỉ trả về: ${titles.join(', ') || '(rỗng)'}`, async () => {
    const got = (await call('GET', '/tasks?' + qs, A.token)).d.map(x => x.title).sort();
    return [String(got) === String([...titles].sort()), 'Trả về: ' + (got.join(', ') || '(rỗng)')];
  });
  await list('TC-LC-01', 'Quá hạn không gồm việc DONE', 'overdue=1', ['Lỗi đăng nhập']);
  await list('TC-LC-02', 'Kết hợp 4 điều kiện + từ khoá', 'status=TODO&priority=HIGH&assignee=me&overdue=1&q=' + encodeURIComponent('đăng nhập'), ['Lỗi đăng nhập']);
  await list('TC-LC-03', 'Kết hợp không có kết quả', 'status=DONE&overdue=1', []);

  // ====== 3. Bộ ca bổ sung (20 ca): kiểu dữ liệu, biên, phân quyền, lịch sử ======
  const ymd = d => d.toISOString().slice(0, 10);
  const day = off => ymd(new Date(Date.now() + off * 864e5));
  const titles = async qs => (await call('GET', '/tasks?' + qs, M.token)).d.map(x => x.title);
  const sub = (id, group, name, steps, want, req) => simple(id, group, name, steps, want, req);

  // Kiểu dữ liệu sai -> phải là 400, không được 500
  await sub('TC-IN-01', 'Kiểu dữ liệu', 'Đăng ký: mật khẩu là số', 'Gửi password = 123456 (kiểu số)', 400, () => call('POST', '/auth/register', null, { name: 'n', email: 'in1@t.vn', password: 123456, role: 'member' }));
  await sub('TC-IN-02', 'Kiểu dữ liệu', 'Đăng ký: họ tên là số', 'Gửi name = 123 (kiểu số)', 400, () => call('POST', '/auth/register', null, { name: 123, email: 'in2@t.vn', password: '123456', role: 'member' }));
  await sub('TC-IN-03', 'Kiểu dữ liệu', 'Đăng ký: email là mảng', 'Gửi email = ["in3@t.vn"]', 400, () => call('POST', '/auth/register', null, { name: 'n', email: ['in3@t.vn'], password: '123456', role: 'member' }));
  await sub('TC-IN-04', 'Kiểu dữ liệu', 'Đăng nhập: mật khẩu là số', 'Đăng nhập an@t.vn với password = 123456 (kiểu số)', 400, () => call('POST', '/auth/login', null, { email: 'an@t.vn', password: 123456 }));
  await sub('TC-IN-05', 'Kiểu dữ liệu', 'Tạo việc: tiêu đề là số', 'POST /tasks với title = 123', 400, () => call('POST', '/tasks', M.token, { title: 123 }));
  const tIn = await mk({ title: 'Việc kiểu dữ liệu' });
  await sub('TC-IN-06', 'Kiểu dữ liệu', 'Sửa việc: tiêu đề là số', 'PATCH title = 123', 400, () => call('PATCH', `/tasks/${tIn.id}`, M.token, { title: 123 }));
  await sub('TC-IN-07', 'Kiểu dữ liệu', 'Lọc theo trạng thái không có thật', 'GET /tasks?status=ABC', 400, () => call('GET', '/tasks?status=ABC', M.token));
  await sub('TC-IN-08', 'Kiểu dữ liệu', 'Lọc theo ưu tiên không có thật', 'GET /tasks?priority=ABC', 400, () => call('GET', '/tasks?priority=ABC', M.token));
  await tc('TC-IN-09', 'Kiểu dữ liệu', 'Tạo việc không chọn ưu tiên', 'POST /tasks không có priority', 'HTTP 201, priority = MEDIUM', async () => {
    const r = await call('POST', '/tasks', M.token, { title: 'Mặc định ưu tiên' });
    return [r.s === 201 && r.d.priority === 'MEDIUM', `HTTP ${r.s}, priority = ${r.d.priority}`];
  });
  await sub('TC-IN-10', 'Kiểu dữ liệu', 'Sửa việc với nội dung rỗng', 'PATCH {} (không trường nào)', 400, () => call('PATCH', `/tasks/${tIn.id}`, M.token, {}));
  await sub('TC-IN-11', 'Kiểu dữ liệu', 'Chuyển trạng thái thiếu trường "to"', 'POST /tasks/:id/transition với {}', 400, () => call('POST', `/tasks/${tIn.id}/transition`, M.token, {}));

  // Tài khoản
  await sub('TC-AU-06', 'Tài khoản', 'Email trùng khác chữ hoa/thường', 'Đăng ký lại "AN@T.VN"', 409, () => call('POST', '/auth/register', null, { name: 'x', email: 'AN@T.VN', password: '123456', role: 'member' }));
  await sub('TC-AU-07', 'Tài khoản', 'Vai trò không hợp lệ', 'Đăng ký với role = admin', 400, () => call('POST', '/auth/register', null, { name: 'x', email: 'au7@t.vn', password: '123456', role: 'admin' }));
  await sub('TC-AU-08', 'Tài khoản', 'Token giả', 'GET /tasks với "Bearer abc.def.ghi"', 401, () => call('GET', '/tasks', 'abc.def.ghi'));

  // Phân quyền
  await tc('TC-PQ-06', 'Phân quyền', 'Thành viên tạo việc, cố gán cho người khác', 'An tạo việc kèm assignee_id của Bình', 'HTTP 201, người thực hiện = An (bỏ qua assignee_id)', async () => {
    const r = await call('POST', '/tasks', A.token, { title: 'An tự gán', assignee_id: B.user.id });
    return [r.s === 201 && r.d.assignee_id === A.user.id, `HTTP ${r.s}, assignee_id = ${r.d.assignee_id}`];
  });
  const tm = await mk({ title: 'Quản lý giao cho An' });
  await sub('TC-PQ-07', 'Phân quyền', 'Thành viên chuyển việc được giao', 'Quản lý giao việc cho An; An chuyển TODO → IN_PROGRESS', 200, () => call('POST', `/tasks/${tm.id}/transition`, A.token, { to: 'IN_PROGRESS' }));

  // Biên "quá hạn": hạn = hôm nay không quá hạn; hạn = hôm qua là quá hạn
  await mk({ title: 'Han hom nay', due_date: day(0) });
  await mk({ title: 'Han hom qua', due_date: day(-1) });
  await tc('TC-LC-04', 'Lọc / quá hạn', 'Biên: hạn = hôm nay không quá hạn', 'Tạo việc hạn hôm nay; GET /tasks?overdue=1&q=Han hom nay', 'Không có việc nào', async () => {
    const g = await titles('overdue=1&q=' + encodeURIComponent('Han hom nay'));
    return [g.length === 0, 'Trả về: ' + (g.join(', ') || '(rỗng)')];
  });
  await tc('TC-LC-05', 'Lọc / quá hạn', 'Biên: hạn = hôm qua là quá hạn', 'Tạo việc hạn hôm qua; GET /tasks?overdue=1&q=Han hom qua', 'Trả về đúng việc "Han hom qua"', async () => {
    const g = await titles('overdue=1&q=' + encodeURIComponent('Han hom qua'));
    return [String(g) === 'Han hom qua', 'Trả về: ' + (g.join(', ') || '(rỗng)')];
  });

  // Lịch sử
  await tc('TC-LS-01', 'Lịch sử', 'Ghi lịch sử mỗi lần chuyển trạng thái', 'Chuyển TODO → IN_PROGRESS; GET /tasks/:id', 'history có đúng 1 dòng TODO → IN_PROGRESS', async () => {
    const t2 = await mk({ title: 'Việc lịch sử' });
    await call('POST', `/tasks/${t2.id}/transition`, M.token, { to: 'IN_PROGRESS' });
    const h = (await call('GET', `/tasks/${t2.id}`, M.token)).d.history || [];
    return [h.length === 1 && h[0].from_status === 'TODO' && h[0].to_status === 'IN_PROGRESS', `history: ${h.map(x => x.from_status + '→' + x.to_status).join('; ') || '(rỗng)'}`];
  });

  // Bảo mật cơ bản
  await tc('TC-ER-04', 'Lỗi đầu vào', 'Chèn SQL vào ô tìm kiếm', "GET /tasks?q=' OR '1'='1", 'HTTP 200, không có việc nào, bảng tasks còn nguyên', async () => {
    const r = await call('GET', '/tasks?q=' + encodeURIComponent("' OR '1'='1"), M.token);
    const all = await call('GET', '/tasks', M.token);
    return [r.s === 200 && r.d.length === 0 && all.d.length > 0, `HTTP ${r.s}, kết quả ${Array.isArray(r.d) ? r.d.length : '?'}, tổng việc ${Array.isArray(all.d) ? all.d.length : '?'}`];
  });


  // ====== 4. Đợt 3: bảo mật đăng ký, giới hạn quyền xem, quản lý thành viên, thông báo, lịch sử sửa ======
  const regRaw = (name, extra = {}) => call('POST', '/auth/register', null, { name, email: name + '@t.vn', password: '123456', ...extra });
  const hasLine = (arr, f) => Array.isArray(arr) && arr.some(f);

  // Đăng ký / tài khoản
  await tc('TC-AU-09', 'Tài khoản', 'Tự đăng ký quản lý khi đã có người dùng', 'Đăng ký role = manager sau khi hệ thống đã có tài khoản', 'HTTP 403', async () => http(403, await regRaw('au9', { role: 'manager' })));
  await tc('TC-AU-10', 'Tài khoản', 'Đăng ký không gửi vai trò => thành viên', 'Đăng ký không có trường role', 'HTTP 200, role = member', async () => {
    const r = await regRaw('au10'); return [r.s === 200 && r.d.user.role === 'member', `HTTP ${r.s}, role = ${r.d.user && r.d.user.role}`];
  });
  await tc('TC-AU-11', 'Tài khoản', 'Tài khoản đầu tiên là quản lý khởi tạo', 'Xem vai trò tài khoản đăng ký đầu tiên', 'role = manager', async () => [M.user.role === 'manager', `role = ${M.user.role}`]);
  const P = await reg('pw', 'member');
  await sub('TC-AU-12', 'Tài khoản', 'Đổi mật khẩu: mật khẩu cũ sai', 'POST /auth/change-password với old_password sai', 401, () => call('POST', '/auth/change-password', P.token, { old_password: 'sai123', new_password: 'moi1234' }));
  await sub('TC-AU-13', 'Tài khoản', 'Đổi mật khẩu: mật khẩu mới 5 ký tự (biên)', 'new_password = 12345', 400, () => call('POST', '/auth/change-password', P.token, { old_password: '123456', new_password: '12345' }));
  await tc('TC-AU-14', 'Tài khoản', 'Đổi mật khẩu thành công rồi đăng nhập bằng mật khẩu mới', 'Đổi 123456 -> moi1234; đăng nhập cũ và mới', 'Mật khẩu cũ 401, mật khẩu mới 200', async () => {
    const ch = await call('POST', '/auth/change-password', P.token, { old_password: '123456', new_password: 'moi1234' });
    const old = await call('POST', '/auth/login', null, { email: 'pw@t.vn', password: '123456' });
    const nw = await call('POST', '/auth/login', null, { email: 'pw@t.vn', password: 'moi1234' });
    return [ch.s === 200 && old.s === 401 && nw.s === 200, `đổi ${ch.s}, mật khẩu cũ ${old.s}, mật khẩu mới ${nw.s}`];
  });

  // Dữ liệu quá dài
  await sub('TC-IN-12', 'Kiểu dữ liệu', 'Tiêu đề 201 ký tự (biên)', 'POST /tasks title dài 201 ký tự', 400, () => call('POST', '/tasks', M.token, { title: 'a'.repeat(201) }));
  await tc('TC-IN-13', 'Kiểu dữ liệu', 'Tiêu đề đúng 200 ký tự (biên)', 'POST /tasks title dài 200 ký tự', 'HTTP 201', async () => http(201, await call('POST', '/tasks', M.token, { title: 'a'.repeat(200) })));
  await sub('TC-IN-14', 'Kiểu dữ liệu', 'Mô tả 5001 ký tự (biên)', 'POST /tasks description dài 5001 ký tự', 400, () => call('POST', '/tasks', M.token, { title: 'x', description: 'a'.repeat(5001) }));
  await sub('TC-IN-15', 'Kiểu dữ liệu', 'Họ tên 101 ký tự', 'Đăng ký name dài 101 ký tự', 400, () => call('POST', '/auth/register', null, { name: 'a'.repeat(101), email: 'in15@t.vn', password: '123456' }));
  await sub('TC-IN-16', 'Kiểu dữ liệu', 'Mật khẩu 73 ký tự (bcrypt cắt ở 72)', 'Đăng ký password dài 73 ký tự', 400, () => call('POST', '/auth/register', null, { name: 'n', email: 'in16@t.vn', password: 'a'.repeat(73) }));
  await sub('TC-IN-17', 'Kiểu dữ liệu', 'Sắp xếp không có thật', 'GET /tasks?sort=abc', 400, () => call('GET', '/tasks?sort=abc', M.token));

  // Giới hạn quyền xem
  await db.query('TRUNCATE notifications, task_history, tasks RESTART IDENTITY');
  const tA = await mk({ title: 'Việc của An', assignee_id: A.user.id });
  const tB = await mk({ title: 'Việc của Bình', assignee_id: B.user.id, priority: 'HIGH' });
  const tM = await mk({ title: 'Việc chưa gán', assignee_id: null });
  await sub('TC-PQ-08', 'Phân quyền', 'Thành viên xem chi tiết việc của người khác', 'An GET /tasks/:id của Bình', 403, () => call('GET', `/tasks/${tB.id}`, A.token));
  await sub('TC-PQ-09', 'Phân quyền', 'Thành viên xem việc của mình', 'An GET /tasks/:id của An', 200, () => call('GET', `/tasks/${tA.id}`, A.token));
  await sub('TC-PQ-10', 'Phân quyền', 'Thành viên xem việc chưa gán do quản lý tạo', 'An GET việc chưa gán', 403, () => call('GET', `/tasks/${tM.id}`, A.token));
  await tc('TC-PQ-11', 'Phân quyền', 'Danh sách của thành viên chỉ có việc của mình', 'An GET /tasks', 'Chỉ trả về: Việc của An', async () => {
    const g = (await call('GET', '/tasks', A.token)).d.map(x => x.title); return [String(g) === 'Việc của An', 'Trả về: ' + (g.join(', ') || '(rỗng)')];
  });
  await tc('TC-PQ-12', 'Phân quyền', 'Quản lý xem được tất cả việc', 'Quản lý GET /tasks', '3 việc', async () => {
    const g = (await call('GET', '/tasks', M.token)).d; return [g.length === 3, `${g.length} việc`];
  });
  await tc('TC-PQ-13', 'Phân quyền', 'Thống kê của thành viên chỉ đếm việc của mình', 'An GET /stats; quản lý GET /stats', 'An: 1 việc TODO; Quản lý: 3 việc TODO', async () => {
    const a = (await call('GET', '/stats', A.token)).d, m = (await call('GET', '/stats', M.token)).d;
    return [a.TODO === 1 && m.TODO === 3, `An TODO=${a.TODO}, quản lý TODO=${m.TODO}`];
  });
  await sub('TC-PQ-14', 'Phân quyền', 'Thành viên xem danh sách tài khoản', 'An GET /users', 403, () => call('GET', '/users', A.token));
  await sub('TC-PQ-15', 'Phân quyền', 'Thành viên tự nâng quyền', 'An PATCH /users/:id của chính mình role = manager', 403, () => call('PATCH', `/users/${A.user.id}`, A.token, { role: 'manager' }));

  // Quản lý thành viên
  const C = await reg('cuong', 'member');
  await tc('TC-QT-01', 'Quản lý thành viên', 'Quản lý xem danh sách tài khoản', 'Quản lý GET /users', 'HTTP 200, có trường active', async () => {
    const r = await call('GET', '/users', M.token); return [r.s === 200 && r.d.length >= 4 && r.d.every(u => typeof u.active === 'boolean'), `HTTP ${r.s}, ${Array.isArray(r.d) ? r.d.length : '?'} tài khoản`];
  });
  await tc('TC-QT-02', 'Quản lý thành viên', 'Nâng thành viên thành quản lý, có hiệu lực ngay', 'PATCH role = manager; Cường (token cũ) xoá việc', 'PATCH 200 rồi DELETE 200', async () => {
    const up = await call('PATCH', `/users/${C.user.id}`, M.token, { role: 'manager' });
    const x = await mk({ title: 'Việc để xoá' }); const del = await call('DELETE', `/tasks/${x.id}`, C.token);
    return [up.s === 200 && up.d.role === 'manager' && del.s === 200, `PATCH ${up.s}, DELETE ${del.s}`];
  });
  await tc('TC-QT-03', 'Quản lý thành viên', 'Hạ quản lý về thành viên, có hiệu lực ngay', 'PATCH role = member; Cường xoá việc', 'PATCH 200 rồi DELETE 403', async () => {
    const dn = await call('PATCH', `/users/${C.user.id}`, M.token, { role: 'member' });
    const x = await mk({ title: 'Việc để xoá 2' }); const del = await call('DELETE', `/tasks/${x.id}`, C.token);
    return [dn.s === 200 && del.s === 403, `PATCH ${dn.s}, DELETE ${del.s}`];
  });
  await sub('TC-QT-04', 'Quản lý thành viên', 'Quản lý tự đổi vai trò của mình', 'PATCH /users/<id quản lý> role = member', 400, () => call('PATCH', `/users/${M.user.id}`, M.token, { role: 'member' }));
  await sub('TC-QT-05', 'Quản lý thành viên', 'Vai trò không hợp lệ', 'PATCH role = admin', 400, () => call('PATCH', `/users/${C.user.id}`, M.token, { role: 'admin' }));
  await sub('TC-QT-06', 'Quản lý thành viên', 'Cập nhật rỗng', 'PATCH {}', 400, () => call('PATCH', `/users/${C.user.id}`, M.token, {}));
  await sub('TC-QT-07', 'Quản lý thành viên', 'Người dùng không tồn tại', 'PATCH /users/9999', 404, () => call('PATCH', '/users/9999', M.token, { active: false }));
  await sub('TC-QT-08', 'Quản lý thành viên', 'Trường active sai kiểu', 'PATCH active = "false" (chuỗi)', 400, () => call('PATCH', `/users/${C.user.id}`, M.token, { active: 'false' }));
  await tc('TC-QT-09', 'Quản lý thành viên', 'Khoá tài khoản: token cũ và đăng nhập đều bị chặn', 'Khoá Cường; GET /tasks bằng token cũ; đăng nhập', 'Token cũ 401, đăng nhập 403', async () => {
    const lk = await call('PATCH', `/users/${C.user.id}`, M.token, { active: false });
    const old = await call('GET', '/tasks', C.token), lg = await call('POST', '/auth/login', null, { email: 'cuong@t.vn', password: '123456' });
    return [lk.s === 200 && old.s === 401 && lg.s === 403, `khoá ${lk.s}, token cũ ${old.s}, đăng nhập ${lg.s}`];
  });
  await sub('TC-QT-10', 'Quản lý thành viên', 'Gán việc cho tài khoản đã khoá', 'Tạo việc với assignee_id = Cường (đã khoá)', 400, () => call('POST', '/tasks', M.token, { title: 'x', assignee_id: C.user.id }));
  await tc('TC-QT-11', 'Quản lý thành viên', 'Mở khoá tài khoản', 'PATCH active = true; đăng nhập lại', 'Đăng nhập 200', async () => {
    const ul = await call('PATCH', `/users/${C.user.id}`, M.token, { active: true });
    const lg = await call('POST', '/auth/login', null, { email: 'cuong@t.vn', password: '123456' }); return [ul.s === 200 && lg.s === 200, `mở khoá ${ul.s}, đăng nhập ${lg.s}`];
  });

  // Thông báo
  const notifs = async tk => (await call('GET', '/notifications', tk)).d;
  await tc('TC-TB-01', 'Thông báo', 'Được giao việc thì có thông báo', 'Quản lý giao việc cho Bình; Bình GET /notifications', 'Có thông báo ASSIGNED chưa đọc', async () => {
    const n = await notifs(B.token); return [n.unread >= 1 && hasLine(n.items, x => x.type === 'ASSIGNED' && x.task_id === tB.id && !x.read), `unread = ${n.unread}`];
  });
  await tc('TC-TB-02', 'Thông báo', 'Người tự giao việc cho mình không bị thông báo', 'An tự tạo việc; An GET /notifications', 'Không có thông báo cho việc đó', async () => {
    const x = (await call('POST', '/tasks', A.token, { title: 'An tự tạo' })).d; const n = await notifs(A.token);
    return [!hasLine(n.items, i => i.task_id === x.id), `${n.items.length} thông báo`];
  });
  await tc('TC-TB-03', 'Thông báo', 'Đổi trạng thái thì báo cho người liên quan', 'Bình chuyển việc của mình sang IN_PROGRESS; quản lý GET /notifications', 'Quản lý nhận STATUS; Bình không tự nhận', async () => {
    await call('POST', `/tasks/${tB.id}/transition`, B.token, { to: 'IN_PROGRESS' });
    const m = await notifs(M.token), b = await notifs(B.token);
    return [hasLine(m.items, i => i.type === 'STATUS' && i.task_id === tB.id) && !hasLine(b.items, i => i.type === 'STATUS'), `quản lý STATUS = ${m.items.filter(i => i.type === 'STATUS').length}, Bình STATUS = ${b.items.filter(i => i.type === 'STATUS').length}`];
  });
  await tc('TC-TB-04', 'Thông báo', 'Đổi người thực hiện thì báo cho người mới', 'Quản lý gán lại việc của An cho Bình', 'Bình có thêm thông báo ASSIGNED cho việc đó', async () => {
    await call('PATCH', `/tasks/${tA.id}`, M.token, { assignee_id: B.user.id }); const n = await notifs(B.token);
    return [hasLine(n.items, i => i.type === 'ASSIGNED' && i.task_id === tA.id), `${n.items.length} thông báo`];
  });
  await tc('TC-TB-05', 'Thông báo', 'Sắp đến hạn thì có đúng 1 thông báo (không trùng)', 'Giao việc hạn ngày mai cho Bình; GET /notifications 2 lần', 'Đúng 1 DUE_SOON cho việc đó', async () => {
    const x = await mk({ title: 'Sắp hạn', assignee_id: B.user.id, due_date: day(1) });
    await notifs(B.token); const n = await notifs(B.token); const c = n.items.filter(i => i.type === 'DUE_SOON' && i.task_id === x.id).length;
    return [c === 1, `${c} thông báo DUE_SOON`];
  });
  await tc('TC-TB-06', 'Thông báo', 'Hạn còn xa thì chưa báo', 'Giao việc hạn sau 10 ngày cho Bình', 'Không có DUE_SOON cho việc đó', async () => {
    const x = await mk({ title: 'Còn xa', assignee_id: B.user.id, due_date: day(10) }); const n = await notifs(B.token);
    return [!hasLine(n.items, i => i.type === 'DUE_SOON' && i.task_id === x.id), 'không có'];
  });
  await tc('TC-TB-07', 'Thông báo', 'Đánh dấu một thông báo đã đọc', 'POST /notifications/:id/read', 'unread giảm đúng 1', async () => {
    const n = await notifs(B.token), first = n.items.find(i => !i.read); const r = await call('POST', `/notifications/${first.id}/read`, B.token); const n2 = await notifs(B.token);
    return [r.s === 200 && n2.unread === n.unread - 1, `unread ${n.unread} -> ${n2.unread}`];
  });
  await tc('TC-TB-08', 'Thông báo', 'Đọc thông báo của người khác', 'An đánh dấu đã đọc thông báo của Bình', 'HTTP 404', async () => {
    const n = await notifs(B.token); return http(404, await call('POST', `/notifications/${n.items[0].id}/read`, A.token));
  });
  await tc('TC-TB-09', 'Thông báo', 'Đánh dấu tất cả đã đọc', 'POST /notifications/read-all', 'unread = 0', async () => {
    await call('POST', '/notifications/read-all', B.token); const n = await notifs(B.token); return [n.unread === 0, `unread = ${n.unread}`];
  });
  await sub('TC-TB-10', 'Thông báo', 'Mã thông báo không phải số', 'POST /notifications/abc/read', 404, () => call('POST', '/notifications/abc/read', B.token));
  await sub('TC-TB-11', 'Thông báo', 'Không có token', 'GET /notifications không đăng nhập', 401, () => call('GET', '/notifications'));

  // Lịch sử chỉnh sửa
  const tH = await mk({ title: 'Tên cũ', description: 'mô tả cũ', assignee_id: A.user.id, due_date: '2030-01-01' });
  const hist = async () => (await call('GET', `/tasks/${tH.id}`, M.token)).d.history;
  await tc('TC-LS-02', 'Lịch sử', 'Sửa tiêu đề được ghi lịch sử', 'PATCH title', 'history có dòng title: Tên cũ → Tên mới, đúng người sửa', async () => {
    await call('PATCH', `/tasks/${tH.id}`, M.token, { title: 'Tên mới' }); const h = await hist();
    return [hasLine(h, x => x.field === 'title' && x.old_value === 'Tên cũ' && x.new_value === 'Tên mới' && x.user_name === 'quanly'), h.map(x => `${x.field}:${x.old_value}→${x.new_value}`).join('; ')];
  });
  await tc('TC-LS-03', 'Lịch sử', 'Sửa nhiều trường ghi mỗi trường một dòng', 'PATCH description + priority + due_date', '3 dòng lịch sử mới', async () => {
    const before = (await hist()).length; await call('PATCH', `/tasks/${tH.id}`, M.token, { description: 'mô tả mới', priority: 'HIGH', due_date: '2030-02-02' });
    const h = await hist(); return [h.length === before + 3 && hasLine(h, x => x.field === 'due_date' && x.old_value === '2030-01-01' && x.new_value === '2030-02-02'), `${h.length - before} dòng mới`];
  });
  await tc('TC-LS-04', 'Lịch sử', 'Đổi người thực hiện ghi tên người cũ và mới', 'PATCH assignee_id An -> Bình', 'Dòng assignee: an → binh', async () => {
    await call('PATCH', `/tasks/${tH.id}`, M.token, { assignee_id: B.user.id }); const h = await hist();
    return [hasLine(h, x => x.field === 'assignee' && x.old_value === 'an' && x.new_value === 'binh'), h.filter(x => x.field === 'assignee').map(x => `${x.old_value}→${x.new_value}`).join('; ')];
  });
  await tc('TC-LS-05', 'Lịch sử', 'Lưu mà không đổi gì thì không ghi lịch sử', 'PATCH với giá trị y như cũ', 'Số dòng lịch sử giữ nguyên', async () => {
    const before = (await hist()).length; const r = await call('PATCH', `/tasks/${tH.id}`, M.token, { title: 'Tên mới', priority: 'HIGH' }); const after = (await hist()).length;
    return [r.s === 200 && after === before, `HTTP ${r.s}, ${before} -> ${after} dòng`];
  });
  await tc('TC-LS-06', 'Lịch sử', 'Lịch sử gồm cả sửa trường và đổi trạng thái', 'Chuyển TODO → IN_PROGRESS; GET lịch sử', 'Có dòng trạng thái lẫn dòng sửa trường', async () => {
    await call('POST', `/tasks/${tH.id}/transition`, M.token, { to: 'IN_PROGRESS' }); const h = await hist();
    return [hasLine(h, x => x.to_status === 'IN_PROGRESS') && hasLine(h, x => x.field === 'title'), `${h.length} dòng`];
  });
  await sub('TC-LS-07', 'Lịch sử', 'Thành viên không xem được lịch sử việc người khác', 'An GET /tasks/:id việc của Bình', 403, () => call('GET', `/tasks/${tB.id}`, A.token));
  await tc('TC-LC-06', 'Lọc / quá hạn', 'Sắp xếp theo hạn: việc không có hạn xếp cuối', 'GET /tasks?sort=due', 'Việc có hạn sớm đứng trước, không hạn đứng cuối', async () => {
    await mk({ title: 'Hạn 2031', due_date: '2031-01-01' }); await mk({ title: 'Hạn 2029', due_date: '2029-01-01' }); await mk({ title: 'Không hạn' });
    const g = (await call('GET', '/tasks?sort=due', M.token)).d.map(x => x.due_date); const dated = g.filter(Boolean);
    return [dated.every((d, i) => i === 0 || dated[i - 1] <= d) && g.indexOf(null) > g.map(x => !!x).lastIndexOf(true), `thứ tự hạn: ${g.map(x => x || '-').join(' | ')}`];
  });

  fs.writeFileSync(process.env.RESULT_FILE || path.join(__dirname, 'results.json'), JSON.stringify(out, null, 1));
  console.log(`Tổng ${out.length} | Pass ${out.filter(x => x.result === 'Pass').length} | Fail ${out.filter(x => x.result === 'Fail').length}`);
  out.filter(x => x.result === 'Fail').forEach(x => console.log(x.id, x.name, '| mong đợi', x.expected, '| thực tế', x.actual));
  server.close(); await db.end(); process.exit(0);
})();
