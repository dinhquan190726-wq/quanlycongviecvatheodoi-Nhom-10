"""Đẩy testcase (kèm steps) từ testcases.py lên Zephyr Scale.
Chạy lại an toàn: testcase đã có trong zephyr_map.json sẽ được bỏ qua (script không sửa testcase cũ)."""
import json
import os
import config
from testcases import CASES
from zephyr_client import Zephyr

MAP = "zephyr_map.json"
mapping = json.load(open(MAP, encoding="utf-8")) if os.path.exists(MAP) else {}
z = Zephyr()

for c in CASES:
    if c["id"] in mapping:
        print(f"= {c['id']} đã có -> {mapping[c['id']]} (bỏ qua)")
        continue
    created = z.create_test_case(f"[{c['id']}] {c['name']}", c["objective"], c["precondition"],
                                 c["priority"], c["labels"], config.ZEPHYR_FOLDER_ID or None)
    key = created["key"]
    z.set_steps(key, c["steps"])
    mapping[c["id"]] = key
    json.dump(mapping, open(MAP, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"+ {c['id']} -> {key}")
print("Xong. Mapping lưu ở", MAP)
