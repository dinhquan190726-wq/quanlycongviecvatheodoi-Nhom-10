import React, { useEffect, useState, useCallback } from 'react';
import { View, Text, TextInput, TouchableOpacity, FlatList, ScrollView, StyleSheet, Alert,
  ActivityIndicator, SafeAreaView, StatusBar, RefreshControl, BackHandler, KeyboardAvoidingView, Platform } from 'react-native';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { api, setToken } from './src/api';

const C = { bg: '#F4F6FA', card: '#FFFFFF', primary: '#2563EB', text: '#0F172A', sub: '#64748B', border: '#E2E8F0', danger: '#DC2626' };
const ST = { TODO: { l: 'Cần làm', c: '#64748B' }, IN_PROGRESS: { l: 'Đang làm', c: '#2563EB' }, IN_REVIEW: { l: 'Chờ duyệt', c: '#D97706' }, DONE: { l: 'Hoàn thành', c: '#16A34A' } };
const PR = { LOW: { l: 'Thấp', c: '#16A34A' }, MEDIUM: { l: 'Trung bình', c: '#D97706' }, HIGH: { l: 'Cao', c: '#DC2626' } };
const FIELD = { title: 'Tiêu đề', description: 'Mô tả', priority: 'Mức ưu tiên', due_date: 'Hạn', assignee: 'Người thực hiện' };
const showVal = (f, v) => (v == null || v === '' ? (f === 'assignee' ? 'Chưa gán' : f === 'due_date' ? 'Không có hạn' : '(trống)')
  : f === 'priority' ? (PR[v]?.l || v) : f === 'due_date' ? v.split('-').reverse().join('/') : v);
const fmt = d => (d ? d.split('-').reverse().join('/') : 'Không có hạn');

/* ---------- UI nhỏ dùng chung ---------- */
const Chip = ({ label, active, onPress, color = C.primary }) => (
  <TouchableOpacity onPress={onPress} style={[s.chip, active && { backgroundColor: color, borderColor: color }]}>
    <Text style={[s.chipT, active && { color: '#fff' }]}>{label}</Text>
  </TouchableOpacity>
);
const Badge = ({ label, color }) => (
  <View style={[s.badge, { backgroundColor: color + '1A' }]}><Text style={[s.badgeT, { color }]}>{label}</Text></View>
);
const Btn = ({ label, onPress, color = C.primary, outline, disabled, style }) => (
  <TouchableOpacity disabled={disabled} onPress={onPress}
    style={[s.btn, outline ? { backgroundColor: '#fff', borderWidth: 1, borderColor: color } : { backgroundColor: color }, disabled && { opacity: 0.5 }, style]}>
    <Text style={[s.btnT, outline && { color }]}>{label}</Text>
  </TouchableOpacity>
);
const Field = ({ label, ...p }) => (
  <View style={{ marginBottom: 12 }}>
    <Text style={s.label}>{label}</Text>
    <TextInput placeholderTextColor="#94A3B8" style={[s.input, p.multiline && { height: 90, textAlignVertical: 'top' }]} {...p} />
  </View>
);

/* ---------- Đăng nhập / Đăng ký ---------- */
function LoginScreen({ onAuth }) {
  const [reg, setReg] = useState(false);
  const [f, setF] = useState({ name: '', email: '', password: '' });
  const [busy, setBusy] = useState(false);
  const set = k => v => setF({ ...f, [k]: v });
  const submit = async () => {
    setBusy(true);
    try { onAuth(await api(reg ? '/auth/register' : '/auth/login', { method: 'POST', body: reg ? f : { email: f.email, password: f.password } })); }
    catch (e) { Alert.alert('Lỗi', e.message); }
    setBusy(false);
  };
  return (
    <SafeAreaView style={[s.root, { justifyContent: 'center' }]}>
      <KeyboardAvoidingView behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
        <ScrollView contentContainerStyle={{ padding: 24 }} keyboardShouldPersistTaps="handled">
          <Text style={s.logo}>QLCV</Text>
          <Text style={[s.sub, { marginBottom: 24 }]}>Quản lý công việc & theo dõi lỗi cho nhóm</Text>
          <View style={s.card}>
            {reg && <Field label="Họ tên" value={f.name} onChangeText={set('name')} placeholder="Nguyễn Văn A" />}
            <Field label="Email" value={f.email} onChangeText={set('email')} autoCapitalize="none" keyboardType="email-address" placeholder="ban@email.com" />
            <Field label="Mật khẩu" value={f.password} onChangeText={set('password')} secureTextEntry placeholder="Tối thiểu 6 ký tự" />
            {reg && <Text style={s.sub}>Tài khoản mới có vai trò Thành viên. Quản lý sẽ cấp quyền quản lý khi cần.</Text>}
            <Btn label={busy ? 'Đang xử lý…' : reg ? 'Tạo tài khoản' : 'Đăng nhập'} onPress={submit} disabled={busy} style={{ marginTop: 16 }} />
            {busy && <Text style={[s.sub, { textAlign: 'center', marginTop: 10 }]}>Lần đầu máy chủ có thể mất ~1 phút để khởi động…</Text>}
          </View>
          <TouchableOpacity onPress={() => setReg(!reg)} style={{ marginTop: 18 }}>
            <Text style={{ color: C.primary, textAlign: 'center', fontWeight: '600' }}>{reg ? 'Đã có tài khoản? Đăng nhập' : 'Chưa có tài khoản? Đăng ký'}</Text>
          </TouchableOpacity>
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

/* ---------- Danh sách + lọc + tìm kiếm ---------- */
function ListScreen({ user, onOpen, onNew, onLogout, onNotif, onUsers }) {
  const [tasks, setTasks] = useState([]);
  const [stats, setStats] = useState({});
  const [q, setQ] = useState('');
  const [fl, setFl] = useState({ status: '', assignee: '', priority: '', overdue: false, sort: '' });
  const [unread, setUnread] = useState(0);
  const [loading, setLoading] = useState(true);
  const toggle = (k, v) => setFl(p => ({ ...p, [k]: p[k] === v ? (typeof v === 'boolean' ? false : '') : v }));

  const load = useCallback(async () => {
    const p = new URLSearchParams();
    if (q.trim()) p.set('q', q.trim());
    if (fl.status) p.set('status', fl.status);
    if (fl.assignee) p.set('assignee', fl.assignee);
    if (fl.priority) p.set('priority', fl.priority);
    if (fl.overdue) p.set('overdue', '1');
    if (fl.sort) p.set('sort', fl.sort);
    try {
      const [t, st, nt] = await Promise.all([api('/tasks?' + p.toString()), api('/stats'), api('/notifications').catch(() => ({ unread: 0 }))]);
      setTasks(t); setStats(st); setUnread(nt.unread);
    } catch (e) { Alert.alert('Lỗi', e.message); }
    setLoading(false);
  }, [q, fl]);

  useEffect(() => { const t = setTimeout(load, 300); return () => clearTimeout(t); }, [load]);

  return (
    <SafeAreaView style={s.root}>
      <View style={s.header}>
        <View>
          <Text style={s.hTitle}>Xin chào, {user.name}</Text>
          <Text style={s.sub}>{user.role === 'manager' ? 'Quản lý' : 'Thành viên nhóm'}</Text>
        </View>
        <View style={[s.row, { gap: 14 }]}>
          {user.role === 'manager' && <TouchableOpacity onPress={onUsers}><Text style={{ color: C.primary, fontWeight: '600' }}>👥 Nhân sự</Text></TouchableOpacity>}
          <TouchableOpacity onPress={onNotif}><Text style={{ color: C.primary, fontWeight: '600' }}>🔔{unread > 0 ? ` ${unread}` : ''}</Text></TouchableOpacity>
          <TouchableOpacity onPress={onLogout}><Text style={{ color: C.danger, fontWeight: '600' }}>Đăng xuất</Text></TouchableOpacity>
        </View>
      </View>

      <View style={[s.row, { paddingHorizontal: 16, gap: 8 }]}>
        {Object.keys(ST).map(k => (
          <View key={k} style={s.stat}><Text style={[s.statN, { color: ST[k].c }]}>{stats[k] ?? 0}</Text><Text style={s.statL}>{ST[k].l}</Text></View>
        ))}
        <View style={s.stat}><Text style={[s.statN, { color: C.danger }]}>{stats.overdue ?? 0}</Text><Text style={s.statL}>Quá hạn</Text></View>
      </View>

      <TextInput style={[s.input, { margin: 16, marginBottom: 8 }]} placeholder="Tìm theo tiêu đề, mô tả…" placeholderTextColor="#94A3B8" value={q} onChangeText={setQ} />
      <View style={{ height: 44 }}>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ paddingHorizontal: 16 }}>
          {Object.keys(ST).map(k => <Chip key={k} label={ST[k].l} color={ST[k].c} active={fl.status === k} onPress={() => toggle('status', k)} />)}
        </ScrollView>
      </View>
      <View style={{ height: 44 }}>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ paddingHorizontal: 16 }}>
          <Chip label="Của tôi" active={fl.assignee === 'me'} onPress={() => toggle('assignee', 'me')} />
          <Chip label="Chưa gán" active={fl.assignee === 'none'} onPress={() => toggle('assignee', 'none')} />
          <Chip label="Ưu tiên cao" color={C.danger} active={fl.priority === 'HIGH'} onPress={() => toggle('priority', 'HIGH')} />
          <Chip label="Quá hạn" color={C.danger} active={fl.overdue} onPress={() => toggle('overdue', true)} />
          <Chip label="Xếp theo hạn" active={fl.sort === 'due'} onPress={() => toggle('sort', 'due')} />
          <Chip label="Xếp theo ưu tiên" active={fl.sort === 'priority'} onPress={() => toggle('sort', 'priority')} />
        </ScrollView>
      </View>

      {loading ? <ActivityIndicator style={{ marginTop: 40 }} color={C.primary} size="large" /> : (
        <FlatList data={tasks} keyExtractor={t => String(t.id)} contentContainerStyle={{ padding: 16, paddingBottom: 100 }}
          refreshControl={<RefreshControl refreshing={false} onRefresh={load} />}
          ListEmptyComponent={<Text style={[s.sub, { textAlign: 'center', marginTop: 40 }]}>Không có công việc nào phù hợp</Text>}
          renderItem={({ item: t }) => (
            <TouchableOpacity style={[s.card, { marginBottom: 10 }, t.overdue && { borderLeftWidth: 4, borderLeftColor: C.danger }]} onPress={() => onOpen(t.id)}>
              <Text style={s.cTitle} numberOfLines={2}>#{t.id} · {t.title}</Text>
              <View style={[s.row, { marginTop: 8 }]}>
                <Badge label={ST[t.status].l} color={ST[t.status].c} />
                <Badge label={PR[t.priority].l} color={PR[t.priority].c} />
                {t.overdue && <Badge label="Quá hạn" color={C.danger} />}
              </View>
              <Text style={[s.sub, { marginTop: 8 }]}>👤 {t.assignee_name || 'Chưa gán'}   ·   📅 {fmt(t.due_date)}</Text>
            </TouchableOpacity>
          )} />
      )}
      <TouchableOpacity style={s.fab} onPress={onNew}><Text style={{ color: '#fff', fontSize: 28, marginTop: -2 }}>＋</Text></TouchableOpacity>
    </SafeAreaView>
  );
}

/* ---------- Chi tiết + chuyển trạng thái ---------- */
function DetailScreen({ id, user, onBack, onEdit }) {
  const [t, setT] = useState(null);
  const [wf, setWf] = useState(null);
  const load = useCallback(async () => {
    try { const [a, b] = await Promise.all([api('/tasks/' + id), wf ? wf : api('/workflow')]); setT(a); setWf(b); }
    catch (e) { Alert.alert('Lỗi', e.message); onBack(); }
  }, [id]);
  useEffect(() => { load(); }, [load]);
  if (!t || !wf) return <SafeAreaView style={s.root}><ActivityIndicator style={{ marginTop: 80 }} color={C.primary} size="large" /></SafeAreaView>;

  const isM = user.role === 'manager';
  const owner = t.assignee_id === user.id || t.created_by === user.id;
  const next = isM || owner ? Object.entries(wf.transitions[t.status] || {}).filter(([, roles]) => roles.includes(user.role)).map(([to]) => to) : [];
  const move = async to => {
    try { setT({ ...(await api(`/tasks/${t.id}/transition`, { method: 'POST', body: { to } })), history: t.history }); load(); }
    catch (e) { Alert.alert('Không thể chuyển', e.message); }
  };
  const del = () => Alert.alert('Xoá công việc?', 'Hành động này không thể hoàn tác.', [
    { text: 'Huỷ' },
    { text: 'Xoá', style: 'destructive', onPress: async () => { try { await api('/tasks/' + t.id, { method: 'DELETE' }); onBack(); } catch (e) { Alert.alert('Lỗi', e.message); } } },
  ]);

  return (
    <SafeAreaView style={s.root}>
      <View style={s.header}><TouchableOpacity onPress={onBack}><Text style={{ color: C.primary, fontWeight: '700' }}>← Quay lại</Text></TouchableOpacity>
        {(isM || owner) && <TouchableOpacity onPress={() => onEdit(t)}><Text style={{ color: C.primary, fontWeight: '700' }}>Sửa</Text></TouchableOpacity>}</View>
      <ScrollView contentContainerStyle={{ padding: 16 }}>
        <View style={s.card}>
          <Text style={s.dTitle}>#{t.id} · {t.title}</Text>
          <View style={[s.row, { marginVertical: 10 }]}>
            <Badge label={ST[t.status].l} color={ST[t.status].c} /><Badge label={'Ưu tiên: ' + PR[t.priority].l} color={PR[t.priority].c} />
            {t.overdue && <Badge label="Quá hạn" color={C.danger} />}
          </View>
          <Text style={s.body}>{t.description || 'Chưa có mô tả'}</Text>
          <View style={s.hr} />
          <Text style={s.meta}>👤 Người thực hiện: <Text style={s.metaB}>{t.assignee_name || 'Chưa gán'}</Text></Text>
          <Text style={s.meta}>✍️ Người tạo: <Text style={s.metaB}>{t.creator_name || '—'}</Text></Text>
          <Text style={s.meta}>📅 Hạn: <Text style={[s.metaB, t.overdue && { color: C.danger }]}>{fmt(t.due_date)}</Text></Text>
        </View>

        <Text style={s.section}>Chuyển trạng thái</Text>
        {next.length ? <View style={s.row}>{next.map(to => <Btn key={to} label={'→ ' + ST[to].l} color={ST[to].c} onPress={() => move(to)} />)}</View>
          : <Text style={s.sub}>Bạn không có thao tác chuyển trạng thái nào cho việc này.</Text>}

        <Text style={s.section}>Lịch sử</Text>
        {t.history.length === 0 && <Text style={s.sub}>Chưa có thay đổi nào</Text>}
        {t.history.map(h => (
          <View key={h.id} style={[s.card, { marginBottom: 8, padding: 12 }]}>
            {h.field
              ? <Text style={s.body} numberOfLines={3}>Sửa {FIELD[h.field] || h.field}: {showVal(h.field, h.old_value)} → <Text style={{ fontWeight: '700' }}>{showVal(h.field, h.new_value)}</Text></Text>
              : <Text style={s.body}>{ST[h.from_status]?.l} → <Text style={{ fontWeight: '700' }}>{ST[h.to_status]?.l}</Text></Text>}
            <Text style={s.sub}>{h.user_name || 'Ẩn danh'} · {new Date(h.created_at).toLocaleString('vi-VN')}</Text>
          </View>
        ))}
        {isM && <Btn label="Xoá công việc" color={C.danger} outline onPress={del} style={{ marginTop: 20 }} />}
      </ScrollView>
    </SafeAreaView>
  );
}

/* ---------- Tạo / sửa ---------- */
function FormScreen({ task, user, onBack, onDone }) {
  const isM = user.role === 'manager';
  const [f, setF] = useState({ title: task?.title || '', description: task?.description || '', priority: task?.priority || 'MEDIUM', due_date: task?.due_date || '', assignee_id: task?.assignee_id || null });
  const [users, setUsers] = useState([]);
  const [busy, setBusy] = useState(false);
  useEffect(() => { if (isM) api('/users').then(setUsers).catch(() => {}); }, []);
  const set = k => v => setF({ ...f, [k]: v });
  const save = async () => {
    if (!f.title.trim()) return Alert.alert('Thiếu thông tin', 'Vui lòng nhập tiêu đề');
    if (f.due_date && !/^\d{4}-\d{2}-\d{2}$/.test(f.due_date)) return Alert.alert('Sai định dạng', 'Hạn phải có dạng YYYY-MM-DD, ví dụ 2026-12-31');
    const body = { title: f.title, description: f.description, priority: f.priority, due_date: f.due_date };
    if (isM) body.assignee_id = f.assignee_id;
    setBusy(true);
    try { await api(task ? '/tasks/' + task.id : '/tasks', { method: task ? 'PATCH' : 'POST', body }); onDone(); }
    catch (e) { Alert.alert('Lỗi', e.message); }
    setBusy(false);
  };
  return (
    <SafeAreaView style={s.root}>
      <View style={s.header}><TouchableOpacity onPress={onBack}><Text style={{ color: C.primary, fontWeight: '700' }}>← Huỷ</Text></TouchableOpacity>
        <Text style={s.hTitle}>{task ? 'Sửa công việc' : 'Công việc mới'}</Text><View style={{ width: 50 }} /></View>
      <ScrollView contentContainerStyle={{ padding: 16 }} keyboardShouldPersistTaps="handled">
        <View style={s.card}>
          <Field label="Tiêu đề *" value={f.title} onChangeText={set('title')} placeholder="VD: Lỗi không đăng nhập được" />
          <Field label="Mô tả" value={f.description} onChangeText={set('description')} multiline placeholder="Chi tiết công việc / các bước tái hiện lỗi" />
          <Text style={s.label}>Mức ưu tiên</Text>
          <View style={[s.row, { marginBottom: 12 }]}>{Object.keys(PR).map(k => <Chip key={k} label={PR[k].l} color={PR[k].c} active={f.priority === k} onPress={() => set('priority')(k)} />)}</View>
          <Field label="Hạn hoàn thành (YYYY-MM-DD)" value={f.due_date || ''} onChangeText={set('due_date')} placeholder="2026-12-31" keyboardType="numbers-and-punctuation" />
          {isM && (<>
            <Text style={s.label}>Gán cho</Text>
            <View style={s.row}>
              <Chip label="Chưa gán" active={!f.assignee_id} onPress={() => set('assignee_id')(null)} />
              {users.filter(u => u.active).map(u => <Chip key={u.id} label={u.name} active={f.assignee_id === u.id} onPress={() => set('assignee_id')(u.id)} />)}
            </View>
          </>)}
          {!isM && !task && <Text style={s.sub}>Việc bạn tạo sẽ được tự gán cho bạn.</Text>}
        </View>
        <Btn label={busy ? 'Đang lưu…' : 'Lưu'} onPress={save} disabled={busy} style={{ marginTop: 16 }} />
      </ScrollView>
    </SafeAreaView>
  );
}

/* ---------- Thông báo ---------- */
const NT = { ASSIGNED: '📌', STATUS: '🔄', DUE_SOON: '⏰' };
function NotifScreen({ onBack, onOpen }) {
  const [d, setD] = useState(null);
  const load = useCallback(async () => { try { setD(await api('/notifications')); } catch (e) { Alert.alert('Lỗi', e.message); } }, []);
  useEffect(() => { load(); }, [load]);
  const readAll = async () => { try { await api('/notifications/read-all', { method: 'POST' }); load(); } catch (e) { Alert.alert('Lỗi', e.message); } };
  const open = async n => { try { if (!n.read) await api(`/notifications/${n.id}/read`, { method: 'POST' }); } catch {} onOpen(n.task_id); };
  return (
    <SafeAreaView style={s.root}>
      <View style={s.header}><TouchableOpacity onPress={onBack}><Text style={{ color: C.primary, fontWeight: '700' }}>← Quay lại</Text></TouchableOpacity>
        <Text style={s.hTitle}>Thông báo</Text>
        <TouchableOpacity onPress={readAll}><Text style={{ color: C.primary, fontWeight: '700' }}>Đọc hết</Text></TouchableOpacity></View>
      {!d ? <ActivityIndicator style={{ marginTop: 40 }} color={C.primary} size="large" /> : (
        <FlatList data={d.items} keyExtractor={n => String(n.id)} contentContainerStyle={{ padding: 16 }}
          refreshControl={<RefreshControl refreshing={false} onRefresh={load} />}
          ListEmptyComponent={<Text style={[s.sub, { textAlign: 'center', marginTop: 40 }]}>Chưa có thông báo nào</Text>}
          renderItem={({ item: n }) => (
            <TouchableOpacity style={[s.card, { marginBottom: 8, padding: 12 }, !n.read && { borderLeftWidth: 4, borderLeftColor: C.primary }]} onPress={() => open(n)}>
              <Text style={[s.body, !n.read && { fontWeight: '700' }]}>{NT[n.type] || '•'} {n.message}</Text>
              <Text style={s.sub}>{new Date(n.created_at).toLocaleString('vi-VN')}</Text>
            </TouchableOpacity>
          )} />
      )}
    </SafeAreaView>
  );
}

/* ---------- Quản lý nhân sự (chỉ quản lý) ---------- */
function UsersScreen({ me, onBack }) {
  const [users, setUsers] = useState(null);
  const load = useCallback(async () => { try { setUsers(await api('/users')); } catch (e) { Alert.alert('Lỗi', e.message); } }, []);
  useEffect(() => { load(); }, [load]);
  const patch = async (u, body) => { try { await api('/users/' + u.id, { method: 'PATCH', body }); load(); } catch (e) { Alert.alert('Lỗi', e.message); } };
  const ask = (u, title, body) => Alert.alert(title, u.name + ' (' + u.email + ')', [{ text: 'Huỷ' }, { text: 'Đồng ý', onPress: () => patch(u, body) }]);
  return (
    <SafeAreaView style={s.root}>
      <View style={s.header}><TouchableOpacity onPress={onBack}><Text style={{ color: C.primary, fontWeight: '700' }}>← Quay lại</Text></TouchableOpacity>
        <Text style={s.hTitle}>Nhân sự</Text><View style={{ width: 60 }} /></View>
      {!users ? <ActivityIndicator style={{ marginTop: 40 }} color={C.primary} size="large" /> : (
        <FlatList data={users} keyExtractor={u => String(u.id)} contentContainerStyle={{ padding: 16 }}
          renderItem={({ item: u }) => (
            <View style={[s.card, { marginBottom: 10 }, !u.active && { opacity: 0.6 }]}>
              <Text style={s.cTitle}>{u.name}{u.id === me.id ? ' (bạn)' : ''}</Text>
              <Text style={s.sub}>{u.email}</Text>
              <View style={[s.row, { marginTop: 8 }]}>
                <Badge label={u.role === 'manager' ? 'Quản lý' : 'Thành viên'} color={u.role === 'manager' ? C.primary : C.sub} />
                {!u.active && <Badge label="Đã khoá" color={C.danger} />}
              </View>
              {u.id !== me.id && (
                <View style={[s.row, { marginTop: 10 }]}>
                  <Btn outline label={u.role === 'manager' ? 'Hạ xuống thành viên' : 'Nâng lên quản lý'} onPress={() => ask(u, u.role === 'manager' ? 'Hạ xuống thành viên?' : 'Nâng lên quản lý?', { role: u.role === 'manager' ? 'member' : 'manager' })} />
                  <Btn outline color={u.active ? C.danger : '#16A34A'} label={u.active ? 'Khoá' : 'Mở khoá'} onPress={() => ask(u, u.active ? 'Khoá tài khoản?' : 'Mở khoá tài khoản?', { active: !u.active })} />
                </View>
              )}
            </View>
          )} />
      )}
    </SafeAreaView>
  );
}

/* ---------- Gốc ---------- */
export default function App() {
  const [user, setUser] = useState(null);
  const [ready, setReady] = useState(false);
  const [scr, setScr] = useState({ name: 'list' });

  useEffect(() => { (async () => {
    const raw = await AsyncStorage.getItem('session');
    if (raw) { const d = JSON.parse(raw); setToken(d.token); setUser(d.user); }
    setReady(true);
  })(); }, []);
  useEffect(() => {
    const h = BackHandler.addEventListener('hardwareBackPress', () => { if (scr.name !== 'list') { setScr({ name: 'list' }); return true; } return false; });
    return () => h.remove();
  }, [scr]);

  const onAuth = async d => { setToken(d.token); setUser(d.user); await AsyncStorage.setItem('session', JSON.stringify(d)); };
  const logout = async () => { setToken(null); setUser(null); setScr({ name: 'list' }); await AsyncStorage.removeItem('session'); };

  if (!ready) return <View style={[s.root, { justifyContent: 'center' }]}><ActivityIndicator color={C.primary} size="large" /></View>;
  if (!user) return <LoginScreen onAuth={onAuth} />;
  if (scr.name === 'detail') return <DetailScreen key={scr.id} id={scr.id} user={user} onBack={() => setScr({ name: 'list' })} onEdit={t => setScr({ name: 'form', task: t })} />;
  if (scr.name === 'form') return <FormScreen task={scr.task} user={user} onBack={() => setScr(scr.task ? { name: 'detail', id: scr.task.id } : { name: 'list' })}
    onDone={() => setScr(scr.task ? { name: 'detail', id: scr.task.id } : { name: 'list' })} />;
  if (scr.name === 'notif') return <NotifScreen onBack={() => setScr({ name: 'list' })} onOpen={id => setScr({ name: 'detail', id })} />;
  if (scr.name === 'users') return <UsersScreen me={user} onBack={() => setScr({ name: 'list' })} />;
  return <ListScreen user={user} onOpen={id => setScr({ name: 'detail', id })} onNew={() => setScr({ name: 'form' })} onLogout={logout}
    onNotif={() => setScr({ name: 'notif' })} onUsers={() => setScr({ name: 'users' })} />;
}

const s = StyleSheet.create({
  root: { flex: 1, backgroundColor: C.bg, paddingTop: Platform.OS === 'android' ? StatusBar.currentHeight : 0 },
  row: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', gap: 8 },
  header: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', padding: 16 },
  hTitle: { fontSize: 18, fontWeight: '700', color: C.text },
  logo: { fontSize: 34, fontWeight: '800', color: C.primary, textAlign: 'center' },
  sub: { color: C.sub, fontSize: 13 },
  card: { backgroundColor: C.card, borderRadius: 14, padding: 16, borderWidth: 1, borderColor: C.border },
  cTitle: { fontSize: 16, fontWeight: '600', color: C.text },
  dTitle: { fontSize: 20, fontWeight: '700', color: C.text },
  body: { fontSize: 15, color: C.text, lineHeight: 21 },
  meta: { color: C.sub, marginTop: 6, fontSize: 14 }, metaB: { color: C.text, fontWeight: '600' },
  hr: { height: 1, backgroundColor: C.border, marginVertical: 12 },
  section: { fontSize: 15, fontWeight: '700', color: C.text, marginTop: 22, marginBottom: 10 },
  label: { fontSize: 13, fontWeight: '600', color: C.sub, marginBottom: 6 },
  input: { backgroundColor: '#fff', borderWidth: 1, borderColor: C.border, borderRadius: 10, paddingHorizontal: 12, paddingVertical: 10, fontSize: 15, color: C.text },
  chip: { paddingHorizontal: 14, paddingVertical: 7, borderRadius: 20, borderWidth: 1, borderColor: C.border, backgroundColor: '#fff', marginRight: 8, marginBottom: 4 },
  chipT: { color: C.text, fontSize: 13, fontWeight: '600' },
  badge: { paddingHorizontal: 10, paddingVertical: 4, borderRadius: 8 }, badgeT: { fontSize: 12, fontWeight: '700' },
  btn: { paddingVertical: 12, paddingHorizontal: 18, borderRadius: 10, alignItems: 'center' }, btnT: { color: '#fff', fontWeight: '700', fontSize: 15 },
  stat: { flex: 1, backgroundColor: '#fff', borderRadius: 12, paddingVertical: 10, alignItems: 'center', borderWidth: 1, borderColor: C.border },
  statN: { fontSize: 20, fontWeight: '800' }, statL: { fontSize: 10, color: C.sub, marginTop: 2 },
  fab: { position: 'absolute', right: 20, bottom: 28, width: 58, height: 58, borderRadius: 29, backgroundColor: C.primary, alignItems: 'center', justifyContent: 'center', elevation: 6 },
});
