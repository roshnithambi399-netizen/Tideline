"""Completes customs.csv (3,900 rows = 650 routes x 6 cargo types).
The uploaded attachment was cut off at C2048 (route R0342). We keep those rows
exactly as they are and generate the remaining ones with the same rules:
  - missing document => "Warning";  restricted cargo => "Restricted";  else "Valid"
Run:  python generate_customs.py
"""
import csv, os, random
D = os.path.join(os.path.dirname(__file__), "app", "data")
CARGOS = ["General Cargo", "Electronics", "Automotive", "Food", "Chemicals", "Pharmaceuticals"]
MISS = {"General Cargo": .10, "Electronics": .25, "Automotive": .15, "Food": .22, "Chemicals": .35, "Pharmaceuticals": .40}
RESTRICT = {"General Cargo": 0, "Electronics": .04, "Automotive": 0, "Food": 0, "Chemicals": .08, "Pharmaceuticals": .12}

def main():
    rows = list(csv.DictReader(open(os.path.join(D, "customs.csv"))))
    routes = [r["route_id"] for r in csv.DictReader(open(os.path.join(D, "routes.csv")))]
    have = {(r["route_id"], r["cargo_type"]) for r in rows}
    rnd = random.Random(2026)
    n = len(rows)
    for rid in routes:
        for cargo in CARGOS:
            if (rid, cargo) in have:
                continue
            n += 1
            docs = {k: ("No" if rnd.random() < MISS[cargo] / 2 else "Yes") for k in ("commercial_invoice", "packing_list", "certificate_of_origin")}
            restricted = "Yes" if rnd.random() < RESTRICT[cargo] else "No"
            status = "Restricted" if restricted == "Yes" else ("Valid" if all(v == "Yes" for v in docs.values()) else "Warning")
            rows.append(dict(customs_id=f"C{n:04d}", route_id=rid, cargo_type=cargo, hs_code_required="Yes", **docs, restricted_cargo=restricted, customs_status=status))
    rows.sort(key=lambda r: r["customs_id"])
    cols = ["customs_id","route_id","cargo_type","hs_code_required","commercial_invoice","packing_list","certificate_of_origin","restricted_cargo","customs_status"]
    with open(os.path.join(D, "customs.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(rows)
    print("customs.csv rows:", len(rows))
if __name__ == "__main__":
    main()
