// Chạy toàn bộ test case qua API thật. Cần PostgreSQL thử nghiệm (KHÔNG dùng DB thật: script xoá dữ liệu).
//   TEST_DATABASE_URL=postgresql://... node e2e/run-testcases.js
if (!process.env.TEST_DATABASE_URL) { console.error('Thiếu TEST_DATABASE_URL'); process.exit(1); }
process.env.DATABASE_URL = process.env.TEST_DATABASE_URL;
const fs = require('fs'), path = require('path'), pg = require('pg');
const app = require('../server');

(async () => {
  const db = new pg.Pool({ connectionString: process.env.DATABASE_URL, ssl: process.env.DB_SSL === 'false' ? false : { rejectUnauthorized: false } });
  await db.query(fs.readFileSync(path.join(__dirname, '../schema.sql'), 'utf8'));
  await db.query('TRUNCATE task_history, tasks, users RESTART IDENTITY CASCADE');
  const server = app.listen(0), url = `http://localhost:${server.address().port}`;
  console.error = () => {};
  const call = async (method, p, token, body) => {
    const r = await fetch(url + p, { method, headers: { 'Content-Type': 'application/json', ...(token && { Authorization: 'Bearer ' + token }) }, body: body && JSON.stringify(body) });
    return { s: r.status, d: await r.json().catch(() => ({})) };
  };
  const reg = async (name, role) => (await call('POST', '/auth/register', null, { name, email: name + '@t.vn', password: '123456', role })).d;
  const M = await reg('quanly', 'manager'), A = await reg('an', 'member'), B = await reg('binh', 'member');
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

  await db.query('TRUNCATE task_history, tasks RESTART IDENTITY');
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

  fs.writeFileSync(process.env.RESULT_FILE || path.join(__dirname, 'results.json'), JSON.stringify(out, null, 1));
  console.log(`Tổng ${out.length} | Pass ${out.filter(x => x.result === 'Pass').length} | Fail ${out.filter(x => x.result === 'Fail').length}`);
  out.filter(x => x.result === 'Fail').forEach(x => console.log(x.id, x.name, '| mong đợi', x.expected, '| thực tế', x.actual));
  server.close(); await db.end(); process.exit(0);
})();
