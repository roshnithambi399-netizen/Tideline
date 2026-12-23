"""Checks that routes, weather, customs and pricing CSVs line up. Run: python validate_data.py"""
import os, pandas as pd
D = os.path.join(os.path.dirname(__file__), "app", "data")
r, w, c, p = (pd.read_csv(os.path.join(D, f)) for f in ("routes.csv", "weather.csv", "customs.csv", "pricing.csv"))
ids = set(r.route_id); bad = 0
for name, df in (("weather", w), ("customs", c), ("pricing", p)):
    miss = ids - set(df.route_id); extra = set(df.route_id) - ids
    print(f"{name}: {len(df)} rows, missing routes: {len(miss)}, unknown routes: {len(extra)}"); bad += len(miss) + len(extra)
print("customs rows per route (should be 6):", c.groupby("route_id").size().unique())
print("OK" if not bad else "PROBLEMS FOUND")
