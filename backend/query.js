// Xây câu SQL lọc kết hợp nhiều điều kiện (có thể test không cần DB)
const BASE = `SELECT t.*, a.name AS assignee_name, c.name AS creator_name,
  (t.status <> 'DONE' AND t.due_date IS NOT NULL AND t.due_date < CURRENT_DATE) AS overdue
  FROM tasks t LEFT JOIN users a ON a.id = t.assignee_id LEFT JOIN users c ON c.id = t.created_by`;

// Quản lý xem tất cả; thành viên chỉ thấy việc được giao hoặc do mình tạo
const canSee = (t, u) => u.role === 'manager' || t.assignee_id === u.id || t.created_by === u.id;

function buildTaskQuery(f = {}, currentUserId = null, role = 'manager') {
  const where = [], values = [];
  const add = (sql, v) => { values.push(v); where.push(sql.replace('?', '$' + values.length)); };
  if (role !== 'manager') {
    values.push(currentUserId);
    where.push(`(t.assignee_id = $${values.length} OR t.created_by = $${values.length})`);
  }
  if (f.status) add('t.status = ?', f.status);
  if (f.priority) add('t.priority = ?', f.priority);
  if (f.assignee === 'me') add('t.assignee_id = ?', currentUserId);
  else if (f.assignee === 'none') where.push('t.assignee_id IS NULL');
  else if (f.assignee) add('t.assignee_id = ?', Number(f.assignee));
  if (f.overdue === '1' || f.overdue === true)
    where.push("t.status <> 'DONE' AND t.due_date IS NOT NULL AND t.due_date < CURRENT_DATE");
  if (f.sort && !SORTS[f.sort]) throw new Error('bad sort');
  let q = f.q && f.q.trim() ? f.q.trim() : null;
  if (q) { values.push(`%${q}%`); where.push(`(t.title ILIKE $${values.length} OR t.description ILIKE $${values.length})`); }
  const text = BASE + (where.length ? ' WHERE ' + where.join(' AND ') : '') + ' ORDER BY ' + (SORTS[f.sort] || SORTS.newest);
  return { text, values };
}
const SORTS = {
  newest: 't.created_at DESC, t.id DESC',
  due: 't.due_date ASC NULLS LAST, t.id DESC',
  priority: "CASE t.priority WHEN 'HIGH' THEN 0 WHEN 'MEDIUM' THEN 1 ELSE 2 END, t.id DESC",
};
module.exports = { BASE, SORTS, canSee, buildTaskQuery };
