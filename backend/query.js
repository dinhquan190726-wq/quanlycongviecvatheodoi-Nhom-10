// Xây câu SQL lọc kết hợp nhiều điều kiện (có thể test không cần DB)
const BASE = `SELECT t.*, a.name AS assignee_name, c.name AS creator_name,
  (t.status <> 'DONE' AND t.due_date IS NOT NULL AND t.due_date < CURRENT_DATE) AS overdue
  FROM tasks t LEFT JOIN users a ON a.id = t.assignee_id LEFT JOIN users c ON c.id = t.created_by`;

function buildTaskQuery(f = {}, currentUserId = null) {
  const where = [], values = [];
  const add = (sql, v) => { values.push(v); where.push(sql.replace('?', '$' + values.length)); };
  if (f.status) add('t.status = ?', f.status);
  if (f.priority) add('t.priority = ?', f.priority);
  if (f.assignee === 'me') add('t.assignee_id = ?', currentUserId);
  else if (f.assignee === 'none') where.push('t.assignee_id IS NULL');
  else if (f.assignee) add('t.assignee_id = ?', Number(f.assignee));
  if (f.overdue === '1' || f.overdue === true)
    where.push("t.status <> 'DONE' AND t.due_date IS NOT NULL AND t.due_date < CURRENT_DATE");
  if (f.q && f.q.trim()) add('(t.title ILIKE ? OR t.description ILIKE ?)'.replace(/\?/g, '?'), `%${f.q.trim()}%`);
  // placeholder thứ 2 của q dùng lại cùng tham số
  let text = BASE + (where.length ? ' WHERE ' + where.join(' AND ') : '') + ' ORDER BY t.created_at DESC';
  if (f.q && f.q.trim()) text = text.replace('description ILIKE ?', `description ILIKE $${values.length}`);
  return { text, values };
}
module.exports = { BASE, buildTaskQuery };
