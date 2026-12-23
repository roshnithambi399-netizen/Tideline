"""Creates pricing.csv (one row per route in routes.csv) using the Milestone-2 layout:
pricing_id, route_id, fuel_surcharge_usd, port_charge_usd, demand_factor, risk_surcharge_usd, target_margin_percent
Run:  python generate_pricing.py
"""
import csv, os, random
import pandas as pd
D = os.path.join(os.path.dirname(__file__), "app", "data")
def main():
    routes = pd.read_csv(os.path.join(D, "routes.csv"))
    weather = pd.read_csv(os.path.join(D, "weather.csv")).set_index("route_id")
    rnd = random.Random(7)
    out = []
    for i, r in enumerate(routes.itertuples(), 1):
        fuel = int(round(r.base_freight_usd * rnd.uniform(0.05, 0.08) / 5) * 5)
        port = 50 + 25 * int(r.transshipments)
        storm = float(weather.loc[r.route_id, "storm_probability"])
        risk = 25 if storm < 15 else 50 if storm < 25 else 100
        demand = rnd.choice([0.95, 1.00, 1.00, 1.05, 1.10])
        margin = 15 if r.route_type == "Standard" else rnd.choice([12, 15, 15, 18])
        out.append([f"P{i:04d}", r.route_id, fuel, port, demand, risk, margin])
    pd.DataFrame(out, columns=["pricing_id","route_id","fuel_surcharge_usd","port_charge_usd","demand_factor","risk_surcharge_usd","target_margin_percent"]).to_csv(os.path.join(D, "pricing.csv"), index=False)
    print("pricing.csv rows:", len(out))
if __name__ == "__main__":
    main()
