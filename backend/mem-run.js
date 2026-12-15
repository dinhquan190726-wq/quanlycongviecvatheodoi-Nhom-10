// Harness: chạy run-testcases.js trên PostgreSQL giả lập trong bộ nhớ (pg-mem)
const path=require('path'), Module=require('module');
const { newDb } = require('pg-mem');
const mem = newDb(); const { Pool } = mem.adapters.createPg();
const pg = require('pg'); pg.Pool = Pool;
const fs=require('fs');
const src=fs.readFileSync(path.join(process.cwd(),'e2e/run-testcases.js'),'utf8')
  .replace("TRUNCATE task_history, tasks, users RESTART IDENTITY CASCADE","DELETE FROM task_history; DELETE FROM tasks; DELETE FROM users")
  .replace("TRUNCATE task_history, tasks RESTART IDENTITY","DELETE FROM task_history; DELETE FROM tasks")
  .replace("if (!process.env.TEST_DATABASE_URL)","process.env.TEST_DATABASE_URL='mem://x'; if (false)")
  .replace("fs.writeFileSync(path.join(__dirname, 'results.json')","fs.writeFileSync(process.env.OUT||'/tmp/results.json'");
const m=new Module(path.join(process.cwd(),'e2e/run-testcases.js')); m.filename=m.id; m.paths=Module._nodeModulePaths(process.cwd());
m._compile(src,m.filename);
