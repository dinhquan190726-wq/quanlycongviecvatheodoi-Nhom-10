const test = require('node:test');
const assert = require('node:assert');
const { STATUSES, TRANSITIONS, checkTransition, isOverdue } = require('../workflow');
const { buildTaskQuery } = require('../query');

// Kỳ vọng viết tay, độc lập với TRANSITIONS để bắt lỗi khi ai đó sửa nhầm bảng
const EXPECTED = {
  'TODO>IN_PROGRESS': ['manager', 'member'],
  'IN_PROGRESS>TODO': ['manager', 'member'],
  'IN_PROGRESS>IN_REVIEW': ['manager', 'member'],
  'IN_REVIEW>IN_PROGRESS': ['manager', 'member'],
  'IN_REVIEW>DONE': ['manager'],
  'DONE>IN_PROGRESS': ['manager'],
};

test('thử MỌI cặp trạng thái x mọi vai trò', () => {
  let count = 0;
  for (const from of STATUSES) for (const to of STATUSES) for (const role of ['manager', 'member']) {
    const r = checkTransition(from, to, role);
    count++;
    if (from === to) { assert.equal(r.reason, 'same_status', `${from}>${to}`); continue; }
    const allowed = EXPECTED[`${from}>${to}`];
    const want = allowed && allowed.includes(role);
    assert.equal(r.ok, !!want, `${from}>${to} (${role})`);
    if (!allowed) assert.equal(r.reason, 'not_allowed');
    else if (!want) assert.equal(r.reason, 'forbidden_role');
  }
  assert.equal(count, 32);
});

test('bảng TRANSITIONS khớp kỳ vọng', () => {
  const flat = Object.keys(TRANSITIONS).flatMap(f => Object.keys(TRANSITIONS[f]).map(t => `${f}>${t}`)).sort();
  assert.deepEqual(flat, Object.keys(EXPECTED).sort());
});

test('trạng thái lạ bị từ chối', () => {
  assert.equal(checkTransition('TODO', 'FOO', 'manager').reason, 'invalid_status');
});

test('việc quá hạn', () => {
  const now = new Date('2026-12-14T10:00:00Z');
  assert.equal(isOverdue({ status: 'TODO', due_date: '2026-12-13' }, now), true);
  assert.equal(isOverdue({ status: 'TODO', due_date: '2026-12-14' }, now), false);
  assert.equal(isOverdue({ status: 'DONE', due_date: '2026-12-01' }, now), false);
  assert.equal(isOverdue({ status: 'TODO', due_date: null }, now), false);
});

test('lọc kết hợp nhiều điều kiện', () => {
  const { text, values } = buildTaskQuery({ status: 'TODO', priority: 'HIGH', assignee: 'me', overdue: '1', q: 'login' }, 7);
  assert.deepEqual(values, ['TODO', 'HIGH', 7, '%login%']);
  for (const s of ['t.status = $1', 't.priority = $2', 't.assignee_id = $3', 'due_date < CURRENT_DATE', 'ILIKE $4']) assert.ok(text.includes(s), s);
  assert.equal(buildTaskQuery({}).values.length, 0);
  assert.ok(buildTaskQuery({ assignee: 'none' }).text.includes('assignee_id IS NULL'));
});

const { canSee, SORTS } = require('../query');

test('thành viên chỉ thấy việc được giao hoặc do mình tạo', () => {
  const { text, values } = buildTaskQuery({ status: 'TODO' }, 7, 'member');
  assert.deepEqual(values, [7, 'TODO']);
  assert.ok(text.includes('(t.assignee_id = $1 OR t.created_by = $1)'));
  assert.ok(text.includes('t.status = $2'));
  const m = buildTaskQuery({ status: 'TODO' }, 7, 'manager');
  assert.deepEqual(m.values, ['TODO']);
  assert.ok(!m.text.includes('created_by = $'));
});

test('canSee: quản lý xem tất cả, thành viên chỉ việc của mình', () => {
  const t = { assignee_id: 2, created_by: 1 };
  assert.equal(canSee(t, { id: 9, role: 'manager' }), true);
  assert.equal(canSee(t, { id: 2, role: 'member' }), true);
  assert.equal(canSee(t, { id: 1, role: 'member' }), true);
  assert.equal(canSee(t, { id: 3, role: 'member' }), false);
});

test('sắp xếp: chỉ nhận giá trị trong danh sách, không nối chuỗi từ người dùng', () => {
  assert.deepEqual(Object.keys(SORTS).sort(), ['due', 'newest', 'priority']);
  assert.ok(buildTaskQuery({ sort: 'due' }).text.endsWith('ORDER BY ' + SORTS.due));
  assert.throws(() => buildTaskQuery({ sort: 't.id; DROP TABLE tasks' }));
});
