require('dotenv').config();
const fs = require('fs'), path = require('path');
const express = require('express'), cors = require('cors');
const jwt = require('jsonwebtoken'), bcrypt = require('bcryptjs');
const pg = require('pg');
const { STATUSES, PRIORITIES, TRANSITIONS, checkTransition } = require('./workflow');
const { BASE, buildTaskQuery } = require('./query');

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
const userExists = async id => isInt(id) && (await pool.query('SELECT 1 FROM users WHERE id=$1', [id])).rowCount > 0;
const mine = (t, u) => t.assignee_id === u.id || t.created_by === u.id;

function auth(req, res, next) {
  try { req.user = jwt.verify((req.headers.authorization || '').replace('Bearer ', ''), SECRET); next(); }
  catch { fail(res, 401, 'Chưa đăng nhập'); }
}
const getTask = async id => (await pool.query(BASE + ' WHERE t.id = $1', [id])).rows[0];

app.get('/', (_, res) => res.json({ ok: true, name: 'QLCV API' }));

app.post('/auth/register', wrap(async (req, res) => {
  const { name, email, password, role } = req.body;
  if (badTypes(name, email, password, role)) return fail(res, 400, BAD_BODY);
  if (!name || !email || !password || password.length < 6) return fail(res, 400, 'Nhập đủ tên, email, mật khẩu (>= 6 ký tự)');
  if (!EMAIL_RE.test(String(email).trim())) return fail(res, 400, 'Email không đúng định dạng');
  if (!['manager', 'member'].includes(role)) return fail(res, 400, 'Vai trò không hợp lệ');
  try {
    const r = await pool.query('INSERT INTO users(name,email,password_hash,role) VALUES($1,$2,$3,$4) RETURNING *',
      [name.trim(), email.trim().toLowerCase(), await bcrypt.hash(password, 10), role]);
    res.json({ token: sign(r.rows[0]), user: publicUser(r.rows[0]) });
  } catch (e) { if (e.code === '23505') return fail(res, 409, 'Email đã tồn tại'); throw e; }
}));

app.post('/auth/login', wrap(async (req, res) => {
  if (badTypes(req.body.email, req.body.password)) return fail(res, 400, BAD_BODY);
  const r = await pool.query('SELECT * FROM users WHERE email=$1', [(req.body.email || '').trim().toLowerCase()]);
  const u = r.rows[0];
  if (!u || !(await bcrypt.compare(req.body.password || '', u.password_hash))) return fail(res, 401, 'Sai email hoặc mật khẩu');
  res.json({ token: sign(u), user: publicUser(u) });
}));

app.get('/workflow', auth, (_, res) => res.json({ statuses: STATUSES, priorities: PRIORITIES, transitions: TRANSITIONS }));
app.get('/users', auth, wrap(async (_, res) => res.json((await pool.query('SELECT id,name,email,role FROM users ORDER BY name')).rows)));

app.get('/stats', auth, wrap(async (_, res) => {
  const r = await pool.query(`SELECT status, COUNT(*)::int n FROM tasks GROUP BY status`);
  const o = await pool.query(`SELECT COUNT(*)::int n FROM tasks WHERE status<>'DONE' AND due_date < CURRENT_DATE`);
  const out = { TODO: 0, IN_PROGRESS: 0, IN_REVIEW: 0, DONE: 0, overdue: o.rows[0].n };
  r.rows.forEach(x => (out[x.status] = x.n));
  res.json(out);
}));

app.get('/tasks', auth, wrap(async (req, res) => {
  const a = req.query.assignee;
  if (a && !['me', 'none'].includes(a) && !isInt(a)) return fail(res, 400, 'Bộ lọc người thực hiện không hợp lệ');
  if (req.query.status && !STATUSES.includes(req.query.status)) return fail(res, 400, 'Bộ lọc trạng thái không hợp lệ');
  if (req.query.priority && !PRIORITIES.includes(req.query.priority)) return fail(res, 400, 'Bộ lọc ưu tiên không hợp lệ');
  const { text, values } = buildTaskQuery(req.query, req.user.id);
  res.json((await pool.query(text, values)).rows);
}));

app.get('/tasks/:id', auth, wrap(async (req, res) => {
  if (!isInt(req.params.id)) return fail(res, 404, 'Không tìm thấy công việc');
  const t = await getTask(req.params.id);
  if (!t) return fail(res, 404, 'Không tìm thấy công việc');
  const h = await pool.query(`SELECT h.*, u.name AS user_name FROM task_history h LEFT JOIN users u ON u.id=h.user_id
    WHERE h.task_id=$1 ORDER BY h.created_at DESC`, [t.id]);
  res.json({ ...t, history: h.rows });
}));

app.post('/tasks', auth, wrap(async (req, res) => {
  const b = req.body, isM = req.user.role === 'manager';
  if (badTypes(b.title, b.description, b.priority, b.due_date)) return fail(res, 400, BAD_BODY);
  if (!b.title || !b.title.trim()) return fail(res, 400, 'Tiêu đề không được để trống');
  const priority = b.priority || 'MEDIUM';
  if (!PRIORITIES.includes(priority)) return fail(res, 400, 'Mức ưu tiên không hợp lệ');
  if (b.due_date && !isValidDate(b.due_date)) return fail(res, 400, 'Hạn phải là ngày hợp lệ dạng YYYY-MM-DD');
  if (isM && b.assignee_id && !(await userExists(b.assignee_id))) return fail(res, 400, 'Người thực hiện không tồn tại');
  const assignee = isM ? (b.assignee_id || null) : req.user.id; // thành viên chỉ tự nhận việc
  const r = await pool.query(`INSERT INTO tasks(title,description,priority,due_date,assignee_id,created_by)
    VALUES($1,$2,$3,$4,$5,$6) RETURNING id`, [b.title.trim(), b.description || null, priority, b.due_date || null, assignee, req.user.id]);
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
  if (f.priority && !PRIORITIES.includes(f.priority)) return fail(res, 400, 'Mức ưu tiên không hợp lệ');
  if (f.due_date && !isValidDate(f.due_date)) return fail(res, 400, 'Hạn phải là ngày hợp lệ dạng YYYY-MM-DD');
  if (f.assignee_id && !(await userExists(f.assignee_id))) return fail(res, 400, 'Người thực hiện không tồn tại');
  const keys = Object.keys(f);
  if (!keys.length) return fail(res, 400, 'Không có gì để cập nhật');
  await pool.query(`UPDATE tasks SET ${keys.map((k, i) => `${k}=$${i + 1}`).join(',')}, updated_at=now() WHERE id=$${keys.length + 1}`,
    [...keys.map(k => f[k]), t.id]);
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
  res.json(await getTask(t.id));
}));

app.delete('/tasks/:id', auth, wrap(async (req, res) => {
  if (req.user.role !== 'manager') return fail(res, 403, 'Chỉ quản lý được xoá');
  if (!isInt(req.params.id)) return fail(res, 404, 'Không tìm thấy công việc');
  const r = await pool.query('DELETE FROM tasks WHERE id=$1', [req.params.id]);
  if (!r.rowCount) return fail(res, 404, 'Không tìm thấy công việc');
  res.json({ ok: true });
}));

app.use((err, _req, res, _next) => { console.error(err); fail(res, 500, 'Lỗi máy chủ'); });

if (require.main === module) {
  pool.query(fs.readFileSync(path.join(__dirname, 'schema.sql'), 'utf8'))
    .then(() => app.listen(process.env.PORT || 3000, () => console.log('API chạy')))
    .catch(e => { console.error('Lỗi kết nối DB', e.message); process.exit(1); });
}
module.exports = app;
