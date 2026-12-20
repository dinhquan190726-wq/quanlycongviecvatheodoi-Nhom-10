"""Xuất testcase ra CSV (mỗi dòng 1 bước) để xem/duyệt bằng Excel."""
import csv
from testcases import CASES

with open("qlcv_testcases.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["ID", "Tên", "Ưu tiên", "Nhãn", "Tự động", "Điều kiện tiên quyết", "Mục tiêu",
                "Bước #", "Mô tả bước", "Dữ liệu test", "Kết quả mong đợi"])
    for c in CASES:
        for i, (d, t, e) in enumerate(c["steps"], 1):
            first = i == 1
            w.writerow([c["id"] if first else "", c["name"] if first else "", c["priority"] if first else "",
                        ",".join(c["labels"]) if first else "", "Yes" if c["automated"] else "No" if first else "",
                        c["precondition"] if first else "", c["objective"] if first else "", i, d, t, e])
print("OK ->", "qlcv_testcases.csv")
