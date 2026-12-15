import csv
from design import PARTS
rows = {}
for r, p in PARTS.items(): rows.setdefault((p["mpn"], p["dnp"]), []).append((r, p))
with open("../BOM.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f, delimiter=";"); w.writerow(["Qty","References","Value","MPN","Distributor","Order no.","Status 2026-12-15","Footprint or land pattern","Fit"])
    for (m, dnp), v in rows.items():
        p = v[0][1]; val = "SMA edge jack" if m == "132289" else p["value"]
        w.writerow([len(v), " ".join(r for r, _ in v), val, m, p["dist"], p["order"] or "see web shop", p["status"], p["fp"] or p["land"], "DNP" if dnp else "fit"])
print(len(rows), "BOM lines")
