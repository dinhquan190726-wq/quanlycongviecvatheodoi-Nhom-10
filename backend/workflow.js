// Bảng chuyển trạng thái: TRANSITIONS[từ][đến] = các vai trò được phép
const STATUSES = ['TODO', 'IN_PROGRESS', 'IN_REVIEW', 'DONE'];
const PRIORITIES = ['LOW', 'MEDIUM', 'HIGH'];
const ALL = ['manager', 'member'];
const TRANSITIONS = {
  TODO: { IN_PROGRESS: ALL },
  IN_PROGRESS: { TODO: ALL, IN_REVIEW: ALL },
  IN_REVIEW: { IN_PROGRESS: ALL, DONE: ['manager'] }, // chỉ quản lý duyệt xong
  DONE: { IN_PROGRESS: ['manager'] }, // chỉ quản lý mở lại
};

function checkTransition(from, to, role) {
  if (!STATUSES.includes(from) || !STATUSES.includes(to)) return { ok: false, reason: 'invalid_status' };
  if (from === to) return { ok: false, reason: 'same_status' };
  const roles = TRANSITIONS[from][to];
  if (!roles) return { ok: false, reason: 'not_allowed' };
  if (!roles.includes(role)) return { ok: false, reason: 'forbidden_role' };
  return { ok: true };
}

const today = (now = new Date()) => now.toISOString().slice(0, 10);
// Quá hạn: có hạn, hạn < hôm nay, và chưa DONE
function isOverdue(task, now = new Date()) {
  return task.status !== 'DONE' && !!task.due_date && task.due_date < today(now);
}

module.exports = { STATUSES, PRIORITIES, TRANSITIONS, checkTransition, isOverdue, today };
