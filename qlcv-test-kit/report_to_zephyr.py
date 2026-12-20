"""Đọc results/results.json -> tạo Test Cycle + Test Execution trên Zephyr Scale,
đính kèm ảnh vào 1 issue Jira và link issue đó vào từng execution."""
import json
import datetime as dt
import os
import config
from zephyr_client import Zephyr, Jira, ApiError

results = json.load(open("results/results.json", encoding="utf-8"))
mapping = json.load(open("zephyr_map.json", encoding="utf-8"))
z, jira = Zephyr(), Jira()
stamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M")

shots = [p for r in results for p in r["screenshots"] if os.path.exists(p)]
issue = jira.create_issue(f"[Auto test] Bằng chứng chạy test QLCV {stamp}",
                          f"Ảnh chụp kết quả của lần chạy auto test lúc {stamp}. Tạo tự động.")
print("Issue bằng chứng:", issue["key"])
jira.attach(issue["key"], shots)
issue_url = f"{config.JIRA_BASE_URL}/browse/{issue['key']}"

cycle = z.create_cycle(f"Auto test {stamp}", "Chạy bằng Appium + pytest")
print("Test cycle:", cycle["key"])

for r in results:
    case_key = mapping.get(r["zephyr_id"])
    if not case_key:
        print(f"! Bỏ qua {r['zephyr_id']}: chưa có trong zephyr_map.json (chạy push_testcases.py trước)")
        continue
    names = ", ".join(os.path.basename(p) for p in r["screenshots"])
    comment = (f"<b>{r['status']}</b> - {r['nodeid']}<br>"
               f"Ảnh kết quả: {issue['key']} ({issue_url})<br>File: {names}")
    if r.get("error"):
        comment += f"<br><pre>{r['error'][:1500]}</pre>"
    ex = z.create_execution(case_key, cycle["key"], r["status"], comment, r["duration_ms"])
    # API tạo execution chỉ trả về "id" (số), không có "key" -> dùng id (API chấp nhận cả id lẫn key)
    ex_ref = ex.get("key") or ex.get("id")
    try:
        z.link_issue_to_execution(ex_ref, issue["id"])
    except ApiError as e:
        print("  (không link được issue, ảnh vẫn nằm ở", issue["key"], ")", str(e)[:150])
    print(f"{r['zephyr_id']:8} {r['status']:5} -> {ex_ref}")
