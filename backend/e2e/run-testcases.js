// Chạy toàn bộ test case qua API thật. Cần PostgreSQL thử nghiệm (KHÔNG dùng DB thật: script xoá dữ liệu).
//   TEST_DATABASE_URL=postgresql://... node e2e/run-testcases.js
if (!process.env.TEST_DATABASE_URL) { console.error('Thiếu TEST_DATABASE_URL'); process.exit(1); }
process.env.DATABASE_URL = process.env.TEST_DATABASE_URL;
const fs = require('fs'), path = require('path'), pg = require('pg');
const app = require('../server');

(async () => {
  const db = new pg.Pool({ connectionString: process.env.DATABASE_URL, ssl: { rejectUnauthorized: false } });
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
  const list = (id, name, qs, ids) => tc(id, 'Lọc / quá hạn', name, 'GET /tasks?' + qs, `Trả về đúng việc số ${ids.join(', ') || '(rỗng)'}`, async () => {
    const got = (await call('GET', '/tasks?' + qs, A.token)).d.map(x => x.id).sort();
    return [String(got) === String(ids), 'Trả về: ' + (got.join(', ') || '(rỗng)')];
  });
  await list('TC-LC-01', 'Quá hạn không gồm việc DONE', 'overdue=1', [late.id]);
  await list('TC-LC-02', 'Kết hợp 4 điều kiện + từ khoá', 'status=TODO&priority=HIGH&assignee=me&overdue=1&q=' + encodeURIComponent('đăng nhập'), [late.id]);
  await list('TC-LC-03', 'Kết hợp không có kết quả', 'status=DONE&overdue=1', []);

  fs.writeFileSync(path.join(__dirname, 'results.json'), JSON.stringify(out, null, 1));
  console.log(`Tổng ${out.length} | Pass ${out.filter(x => x.result === 'Pass').length} | Fail ${out.filter(x => x.result === 'Fail').length}`);
  out.filter(x => x.result === 'Fail').forEach(x => console.log(x.id, x.name, '| mong đợi', x.expected, '| thực tế', x.actual));
  server.close(); await db.end(); process.exit(0);
})();
