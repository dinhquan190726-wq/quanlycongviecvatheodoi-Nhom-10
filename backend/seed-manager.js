// Tạo hoặc nâng một tài khoản lên QUẢN LÝ (đăng ký công khai không còn tạo được quản lý).
//   cd backend && DATABASE_URL=... node seed-manager.js quanly@t.vn 123456 "Quan Ly"
// Chạy lại với cùng email: đặt lại mật khẩu, vai trò = manager, mở khoá.
require('dotenv').config();
const fs = require('fs'), path = require('path'), pg = require('pg'), bcrypt = require('bcryptjs');
const [email, password, name = 'Quan Ly'] = process.argv.slice(2);
if (!email || !password || password.length < 6) { console.error('Dùng: node seed-manager.js <email> <mật khẩu >= 6 ký tự> ["Họ tên"]'); process.exit(1); }
const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL, ssl: process.env.DB_SSL === 'false' ? false : { rejectUnauthorized: false } });
(async () => {
  await pool.query(fs.readFileSync(path.join(__dirname, 'schema.sql'), 'utf8'));
  const r = await pool.query(`INSERT INTO users(name,email,password_hash,role,active) VALUES($1,$2,$3,'manager',true)
    ON CONFLICT (email) DO UPDATE SET role='manager', active=true, password_hash=EXCLUDED.password_hash RETURNING id,email,role`,
    [name, email.trim().toLowerCase(), await bcrypt.hash(password, 10)]);
  console.log('Đã tạo/nâng quản lý:', r.rows[0]);
  await pool.end();
})().catch(e => { console.error(e.message); process.exit(1); });
