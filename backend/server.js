require('dotenv').config();
const fs = require('fs'), path = require('path');
const express = require('express'), cors = require('cors');
const jwt = require('jsonwebtoken'), bcrypt = require('bcryptjs');
const pg = require('pg');
const { STATUSES, PRIORITIES, TRANSITIONS, checkTransition, today } = require('./workflow');
const { BASE, SORTS, canSee, buildTaskQuery } = require('./query');

pg.types.setTypeParser(1082, v => v); // DATE -> 'YYYY-MM-DD'
const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL, ssl: process.env.DB_SSL === 'false' ? false : { rejectUnauthorized: false }, max: 5 });
const SECRET = process.env.JWT_SECRET || 'dev-secret';
if (!process.env.JWT_SECRET && require.main === module) console.warn('CẢNH BÁO: chưa đặt JWT_SECRET, đang dùng khoá mặc định (không an toàn)');
const app = express();
app.use(cors()); app.use(express.json());

const wrap = fn => (req, res, next) => fn(req, res, next).catch(next);
const fail = (res, code, error) => res.status(code).json({ error });
const sign = u => jwt.sign({ id: u.id, role: u.role, name: u.name }, SECRET, { expiresIn: '7d' });
const publicUser = u => ({ id: u.id, name: u.name, email: u.email, role: u.role });
const DATE_RE = /^\d{4}-\d{2}-\d{2}$/;
const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const isInt = v => /^\d+$/.test(String(v));
const isStr = v => typeof v === 'string';
// Giá trị có gửi lên nhưng không phải chuỗi (số, mảng, đối tượng) -> 400 thay vì 500
const badTypes = (...vals) => vals.some(v => v !== undefined && v !== null && !isStr(v));
const BAD_BODY = 'Dữ liệu gửi lên không hợp lệ';
// Ngày hợp lệ theo lịch (loại 2026-02-30), không chỉ khớp mẫu YYYY-MM-DD
const isValidDate = s => {
  if (!DATE_RE.test(s)) return false;
  const [y, m, d] = s.split('-').map(Number), dt = new Date(Date.UTC(y, m - 1, d));
  return dt.getUTCFullYear() === y && dt.getUTCMonth() === m - 1 && dt.getUTCDate() === d;
};
// Người được gán phải tồn tại và còn hoạt động (chưa bị khoá)
const userExists = async id => isInt(id) && (await pool.query('SELECT 1 FROM users WHERE id=$1 AND active=true', [id])).rowCount > 0;
const mine = (t, u) => t.assignee_id === u.id || t.created_by === u.id;
const LIMITS = { name: 100, email: 254, password: 72, title: 200, description: 5000 }; // 72 = giới hạn của bcrypt
const tooLong = (v, k) => isStr(v) && v.length > LIMITS[k];
const STATUS_VN = { TODO: 'Cần làm', IN_PROGRESS: 'Đang làm', IN_REVIEW: 'Chờ duyệt', DONE: 'Hoàn thành' };
const vnDate = d => d.split('-').reverse().join('/');

// Đọc lại người dùng từ DB ở mỗi yêu cầu: đổi vai trò / khoá tài khoản có hiệu lực ngay, không đợi token hết hạn
const auth = wrap(async (req, res, next) => {
  let p;
  try { p = jwt.verify((req.headers.authorization || '').replace('Bearer ', ''), SECRET); }
  catch { return fail(res, 401, 'Chưa đăng nhập'); }
  const u = (await pool.query('SELECT id,name,role,active FROM users WHERE id=$1', [p.id])).rows[0];
  if (!u) return fail(res, 401, 'Chưa đăng nhập');
  if (!u.active) return fail(res, 401, 'Tài khoản đã bị khoá');
  req.user = { id: u.id, name: u.name, role: u.role };
  next();
});
const managerOnly = (req, res, next) => req.user.role === 'manager' ? next() : fail(res, 403, 'Chỉ quản lý được thực hiện thao tác này');
// pg thật trả DATE dạng chuỗi nhờ setTypeParser; pg-mem (chạy thử nhanh) trả Date nên chuẩn hoá cho chắc
const ymd = d => (d instanceof Date ? d.toISOString().slice(0, 10) : d);
const getTask = async id => {
  const t = (await pool.query(BASE + ' WHERE t.id = $1', [id])).rows[0];
  if (t) t.due_date = ymd(t.due_date);
  return t;
};
const notify = (userId, taskId, type, message) =>
  userId ? pool.query('INSERT INTO notifications(user_id,task_id,type,message) VALUES($1,$2,$3,$4)', [userId, taskId, type, message]) : null;

app.get('/', (_, res) => res.json({ ok: true, name: 'QLCV API' }));

/* ---------- Tài khoản ---------- */
// Đăng ký công khai luôn tạo "thành viên". Chỉ tài khoản đầu tiên của hệ thống (khởi tạo) là quản lý;
// muốn thêm quản lý phải do quản lý hiện có nâng quyền qua PATCH /users/:id.
app.post('/auth/register', wrap(async (req, res) => {
  const { name, email, password, role } = req.body;
  if (badTypes(name, email, password, role)) return fail(res, 400, BAD_BODY);
  if (!name || !email || !password || password.length < 6) return fail(res, 400, 'Nhập đủ tên, email, mật khẩu (>= 6 ký tự)');
  if (tooLong(name, 'name') || tooLong(email, 'email') || tooLong(password, 'password')) return fail(res, 400, 'Họ tên, email hoặc mật khẩu quá dài');
  if (!EMAIL_RE.test(String(email).trim())) return fail(res, 400, 'Email không đúng định dạng');
  if (role !== undefined && role !== null && !['manager', 'member'].includes(role)) return fail(res, 400, 'Vai trò không hợp lệ');
  const first = (await pool.query('SELECT 1 FROM users LIMIT 1')).rowCount === 0;
  if (role === 'manager' && !first) return fail(res, 403, 'Không thể tự đăng ký tài khoản quản lý');
  try {
    const r = await pool.query('INSERT INTO users(name,email,password_hash,role) VALUES($1,$2,$3,$4) RETURNING *',
      [name.trim(), email.trim().toLowerCase(), await bcrypt.hash(password, 10), first ? 'manager' : 'member']);
    res.json({ token: sign(r.rows[0]), user: publicUser(r.rows[0]) });
  } catch (e) { if (e.code === '23505') return fail(res, 409, 'Email đã tồn tại'); throw e; }
}));

app.post('/auth/login', wrap(async (req, res) => {
  if (badTypes(req.body.email, req.body.password)) return fail(res, 400, BAD_BODY);
  const r = await pool.query('SELECT * FROM users WHERE email=$1', [(req.body.email || '').trim().toLowerCase()]);
  const u = r.rows[0];
  if (!u || !(await bcrypt.compare(req.body.password || '', u.password_hash))) return fail(res, 401, 'Sai email hoặc mật khẩu');
  if (!u.active) return fail(res, 403, 'Tài khoản đã bị khoá, liên hệ quản lý');
  res.json({ token: sign(u), user: publicUser(u) });
}));

app.post('/auth/change-password', auth, wrap(async (req, res) => {
  const { old_password, new_password } = req.body;
  if (badTypes(old_password, new_password) || !old_password || !new_password) return fail(res, 400, BAD_BODY);
  if (new_password.length < 6 || tooLong(new_password, 'password')) return fail(res, 400, 'Mật khẩu mới phải từ 6 đến 72 ký tự');
  const u = (await pool.query('SELECT * FROM users WHERE id=$1', [req.user.id])).rows[0];
  if (!(await bcrypt.compare(old_password, u.password_hash))) return fail(res, 401, 'Mật khẩu cũ không đúng');
  await pool.query('UPDATE users SET password_hash=$1 WHERE id=$2', [await bcrypt.hash(new_password, 10), u.id]);
  res.json({ ok: true });
}));

app.get('/workflow', auth, (_, res) => res.json({ statuses: STATUSES, priorities: PRIORITIES, transitions: TRANSITIONS }));

/* ---------- Quản lý thành viên (chỉ quản lý) ---------- */
app.get('/users', auth, managerOnly, wrap(async (_, res) =>
  res.json((await pool.query('SELECT id,name,email,role,active FROM users ORDER BY name')).rows)));

app.patch('/users/:id', auth, managerOnly, wrap(async (req, res) => {
  if (!isInt(req.params.id)) return fail(res, 404, 'Không tìm thấy người dùng');
  const b = req.body, id = Number(req.params.id);
  if (badTypes(b.role) || (b.active !== undefined && typeof b.active !== 'boolean')) return fail(res, 400, BAD_BODY);
  if (b.role === undefined && b.active === undefined) return fail(res, 400, 'Không có gì để cập nhật');
  if (b.role !== undefined && !['manager', 'member'].includes(b.role)) return fail(res, 400, 'Vai trò không hợp lệ');
  const u = (await pool.query('SELECT id FROM users WHERE id=$1', [id])).rows[0];
  if (!u) return fail(res, 404, 'Không tìm thấy người dùng');
  if (id === req.user.id) return fail(res, 400, 'Không thể tự đổi vai trò hoặc khoá chính mình');
  const f = {};
  if (b.role !== undefined) f.role = b.role;
  if (b.active !== undefined) f.active = b.active;
  const keys = Object.keys(f);
  const r = await pool.query(`UPDATE users SET ${keys.map((k, i) => `${k}=$${i + 1}`).join(',')} WHERE id=$${keys.length + 1} RETURNING id,name,email,role,active`,
    [...keys.map(k => f[k]), id]);
  res.json(r.rows[0]);
}));

/* ---------- Thống kê, danh sách, chi tiết ---------- */
app.get('/stats', auth, wrap(async (req, res) => {
  const isM = req.user.role === 'manager', v = isM ? [] : [req.user.id];
  const scope = isM ? '' : '(assignee_id=$1 OR created_by=$1)';
  const r = await pool.query(`SELECT status, COUNT(*)::int n FROM tasks ${scope ? 'WHERE ' + scope : ''} GROUP BY status`, v);
  const o = await pool.query(`SELECT COUNT(*)::int n FROM tasks WHERE status<>'DONE' AND due_date < CURRENT_DATE ${scope ? 'AND ' + scope : ''}`, v);
  const out = { TODO: 0, IN_PROGRESS: 0, IN_REVIEW: 0, DONE: 0, overdue: o.rows[0].n };
  r.rows.forEach(x => (out[x.status] = x.n));
  res.json(out);
}));

app.get('/tasks', auth, wrap(async (req, res) => {
  const a = req.query.assignee;
  if (a && !['me', 'none'].includes(a) && !isInt(a)) return fail(res, 400, 'Bộ lọc người thực hiện không hợp lệ');
  if (req.query.status && !STATUSES.includes(req.query.status)) return fail(res, 400, 'Bộ lọc trạng thái không hợp lệ');
  if (req.query.priority && !PRIORITIES.includes(req.query.priority)) return fail(res, 400, 'Bộ lọc ưu tiên không hợp lệ');
  if (req.query.sort && !SORTS[req.query.sort]) return fail(res, 400, 'Cách sắp xếp không hợp lệ');
  if (req.query.q !== undefined && !isStr(req.query.q)) return fail(res, 400, BAD_BODY);
  const { text, values } = buildTaskQuery(req.query, req.user.id, req.user.role);
  res.json((await pool.query(text, values)).rows);
}));

app.get('/tasks/:id', auth, wrap(async (req, res) => {
  if (!isInt(req.params.id)) return fail(res, 404, 'Không tìm thấy công việc');
  const t = await getTask(req.params.id);
  if (!t) return fail(res, 404, 'Không tìm thấy công việc');
  if (!canSee(t, req.user)) return fail(res, 403, 'Bạn không có quyền xem việc này');
  const h = await pool.query(`SELECT h.*, u.name AS user_name FROM task_history h LEFT JOIN users u ON u.id=h.user_id
    WHERE h.task_id=$1 ORDER BY h.created_at DESC, h.id DESC`, [t.id]);
  res.json({ ...t, history: h.rows });
}));

app.post('/tasks', auth, wrap(async (req, res) => {
  const b = req.body, isM = req.user.role === 'manager';
  if (badTypes(b.title, b.description, b.priority, b.due_date)) return fail(res, 400, BAD_BODY);
  if (!b.title || !b.title.trim()) return fail(res, 400, 'Tiêu đề không được để trống');
  if (tooLong(b.title.trim(), 'title')) return fail(res, 400, `Tiêu đề tối đa ${LIMITS.title} ký tự`);
  if (tooLong(b.description, 'description')) return fail(res, 400, `Mô tả tối đa ${LIMITS.description} ký tự`);
  const priority = b.priority || 'MEDIUM';
  if (!PRIORITIES.includes(priority)) return fail(res, 400, 'Mức ưu tiên không hợp lệ');
  if (b.due_date && !isValidDate(b.due_date)) return fail(res, 400, 'Hạn phải là ngày hợp lệ dạng YYYY-MM-DD');
  if (isM && b.assignee_id && !(await userExists(b.assignee_id))) return fail(res, 400, 'Người thực hiện không tồn tại hoặc đã bị khoá');
  const assignee = isM ? (b.assignee_id || null) : req.user.id; // thành viên chỉ tự nhận việc
  const r = await pool.query(`INSERT INTO tasks(title,description,priority,due_date,assignee_id,created_by)
    VALUES($1,$2,$3,$4,$5,$6) RETURNING id`, [b.title.trim(), b.description || null, priority, b.due_date || null, assignee, req.user.id]);
  if (assignee && assignee !== req.user.id) await notify(assignee, r.rows[0].id, 'ASSIGNED', `${req.user.name} giao cho bạn việc "${b.title.trim()}"`);
  res.status(201).json(await getTask(r.rows[0].id));
}));

app.patch('/tasks/:id', auth, wrap(async (req, res) => {
  if (!isInt(req.params.id)) return fail(res, 404, 'Không tìm thấy công việc');
  const t = await getTask(req.params.id), b = req.body, isM = req.user.role === 'manager';
  if (!t) return fail(res, 404, 'Không tìm thấy công việc');
  if (!isM && !mine(t, req.user)) return fail(res, 403, 'Bạn không có quyền sửa việc này');
  if (badTypes(b.title, b.description, b.priority, b.due_date)) return fail(res, 400, BAD_BODY);
  const f = {};
  for (const k of ['title', 'description', 'priority', 'due_date']) if (k in b) f[k] = b[k] === '' ? null : b[k];
  if ('assignee_id' in b) { if (!isM) return fail(res, 403, 'Chỉ quản lý được gán người'); f.assignee_id = b.assignee_id || null; }
  if ('title' in f && !(f.title || '').trim()) return fail(res, 400, 'Tiêu đề không được để trống');
  if ('title' in f) f.title = f.title.trim();
  if (tooLong(f.title, 'title')) return fail(res, 400, `Tiêu đề tối đa ${LIMITS.title} ký tự`);
  if (tooLong(f.description, 'description')) return fail(res, 400, `Mô tả tối đa ${LIMITS.description} ký tự`);
  if (f.priority && !PRIORITIES.includes(f.priority)) return fail(res, 400, 'Mức ưu tiên không hợp lệ');
  if (f.due_date && !isValidDate(f.due_date)) return fail(res, 400, 'Hạn phải là ngày hợp lệ dạng YYYY-MM-DD');
  if (f.assignee_id && !(await userExists(f.assignee_id))) return fail(res, 400, 'Người thực hiện không tồn tại hoặc đã bị khoá');
  if (!Object.keys(f).length) return fail(res, 400, 'Không có gì để cập nhật');

  // Chỉ ghi nhận các trường thực sự thay đổi
  const same = (a, c) => (a ?? null) === (c ?? null);
  const changed = Object.keys(f).filter(k => k === 'assignee_id' ? !same(t.assignee_id, f.assignee_id ? Number(f.assignee_id) : null) : !same(t[k], f[k]));
  if (!changed.length) return res.json(t);
  const rows = []; // [field, old, new]
  for (const k of changed) {
    if (k === 'assignee_id') {
      const nu = f.assignee_id ? (await pool.query('SELECT name FROM users WHERE id=$1', [f.assignee_id])).rows[0].name : null;
      rows.push(['assignee', t.assignee_name || null, nu]);
    } else rows.push([k, t[k] ?? null, f[k] ?? null]);
  }
  await pool.query(`UPDATE tasks SET ${changed.map((k, i) => `${k}=$${i + 1}`).join(',')}, updated_at=now() WHERE id=$${changed.length + 1}`,
    [...changed.map(k => f[k]), t.id]);
  for (const [field, o, n] of rows)
    await pool.query('INSERT INTO task_history(task_id,user_id,field,old_value,new_value) VALUES($1,$2,$3,$4,$5)', [t.id, req.user.id, field, o, n]);
  if (changed.includes('due_date')) await pool.query("DELETE FROM notifications WHERE task_id=$1 AND type='DUE_SOON'", [t.id]); // hạn mới -> cảnh báo lại
  if (changed.includes('assignee_id') && f.assignee_id && Number(f.assignee_id) !== req.user.id)
    await notify(Number(f.assignee_id), t.id, 'ASSIGNED', `${req.user.name} giao cho bạn việc "${f.title || t.title}"`);
  res.json(await getTask(t.id));
}));

app.post('/tasks/:id/transition', auth, wrap(async (req, res) => {
  if (!isInt(req.params.id)) return fail(res, 404, 'Không tìm thấy công việc');
  const t = await getTask(req.params.id), to = req.body.to;
  if (!t) return fail(res, 404, 'Không tìm thấy công việc');
  if (req.user.role !== 'manager' && !mine(t, req.user)) return fail(res, 403, 'Việc này không thuộc về bạn');
  const c = checkTransition(t.status, to, req.user.role);
  const msg = { invalid_status: 'Trạng thái không hợp lệ', same_status: 'Việc đang ở trạng thái này rồi',
    not_allowed: `Không thể chuyển từ ${t.status} sang ${to}`, forbidden_role: 'Vai trò của bạn không được phép chuyển trạng thái này' };
  if (!c.ok) return fail(res, c.reason === 'forbidden_role' ? 403 : 400, msg[c.reason]);
  await pool.query('UPDATE tasks SET status=$1, updated_at=now() WHERE id=$2', [to, t.id]);
  await pool.query('INSERT INTO task_history(task_id,user_id,from_status,to_status) VALUES($1,$2,$3,$4)', [t.id, req.user.id, t.status, to]);
  const text = `${req.user.name} chuyển việc "${t.title}" từ ${STATUS_VN[t.status]} sang ${STATUS_VN[to]}`;
  for (const uid of new Set([t.assignee_id, t.created_by])) if (uid && uid !== req.user.id) await notify(uid, t.id, 'STATUS', text);
  res.json(await getTask(t.id));
}));

app.delete('/tasks/:id', auth, managerOnly, wrap(async (req, res) => {
  if (!isInt(req.params.id)) return fail(res, 404, 'Không tìm thấy công việc');
  const r = await pool.query('DELETE FROM tasks WHERE id=$1', [req.params.id]);
  if (!r.rowCount) return fail(res, 404, 'Không tìm thấy công việc');
  res.json({ ok: true });
}));

/* ---------- Thông báo ---------- */
// Việc được giao cho mình, chưa DONE, hạn trong 2 ngày tới (kể cả hôm nay) -> tạo thông báo DUE_SOON một lần
async function makeDueSoon(userId) {
  const lim = new Date(Date.now() + 2 * 864e5).toISOString().slice(0, 10), now = today();
  const ts = (await pool.query("SELECT id,title,due_date FROM tasks WHERE assignee_id=$1 AND status<>'DONE' AND due_date IS NOT NULL", [userId])).rows
    .map(t => ({ ...t, due_date: ymd(t.due_date) })).filter(t => t.due_date >= now && t.due_date <= lim);
  if (!ts.length) return;
  const have = new Set((await pool.query("SELECT task_id FROM notifications WHERE user_id=$1 AND type='DUE_SOON'", [userId])).rows.map(r => r.task_id));
  for (const t of ts) if (!have.has(t.id)) await notify(userId, t.id, 'DUE_SOON', `Việc "${t.title}" sắp đến hạn (${vnDate(t.due_date)})`);
}

app.get('/notifications', auth, wrap(async (req, res) => {
  await makeDueSoon(req.user.id);
  const items = (await pool.query('SELECT * FROM notifications WHERE user_id=$1 ORDER BY created_at DESC, id DESC LIMIT 50', [req.user.id])).rows;
  const unread = (await pool.query('SELECT COUNT(*)::int n FROM notifications WHERE user_id=$1 AND read=false', [req.user.id])).rows[0].n;
  res.json({ unread, items });
}));

app.post('/notifications/read-all', auth, wrap(async (req, res) => {
  await pool.query('UPDATE notifications SET read=true WHERE user_id=$1', [req.user.id]);
  res.json({ ok: true });
}));

app.post('/notifications/:id/read', auth, wrap(async (req, res) => {
  if (!isInt(req.params.id)) return fail(res, 404, 'Không tìm thấy thông báo');
  const r = await pool.query('UPDATE notifications SET read=true WHERE id=$1 AND user_id=$2', [req.params.id, req.user.id]);
  if (!r.rowCount) return fail(res, 404, 'Không tìm thấy thông báo');
  res.json({ ok: true });
}));

app.use((err, _req, res, _next) => { console.error(err); fail(res, 500, 'Lỗi máy chủ'); });

if (require.main === module) {
  pool.query(fs.readFileSync(path.join(__dirname, 'schema.sql'), 'utf8'))
    .then(() => app.listen(process.env.PORT || 3000, () => console.log('API chạy')))
    .catch(e => { console.error('Lỗi kết nối DB', e.message); process.exit(1); });
}
module.exports = app;
