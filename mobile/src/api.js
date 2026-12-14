import { API_URL } from './config';
let token = null;
export const setToken = t => { token = t; };

export async function api(path, { method = 'GET', body } = {}) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), 70000); // Render free có thể mất ~50s để thức dậy
  try {
    const r = await fetch(API_URL + path, {
      method, signal: ctrl.signal,
      headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: 'Bearer ' + token } : {}) },
      body: body ? JSON.stringify(body) : undefined,
    });
    const d = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(d.error || 'Lỗi ' + r.status);
    return d;
  } catch (e) {
    if (e.name === 'AbortError') throw new Error('Máy chủ phản hồi quá lâu, thử lại sau');
    if (e.message === 'Network request failed') throw new Error('Không kết nối được máy chủ');
    throw e;
  } finally { clearTimeout(timer); }
}
