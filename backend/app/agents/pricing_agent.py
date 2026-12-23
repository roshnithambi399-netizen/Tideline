import os
import pandas as pd
from .base import DATA_DIR, tracked

class PricingAgent:
    """Operating cost per container = (base + fuel + port + risk) x demand factor."""
    name = "Pricing Agent"
    def __init__(self):
        self.path = os.path.join(DATA_DIR, "pricing.csv")
        self.reload()
    def reload(self):
        self.df = pd.read_csv(self.path).set_index("route_id")

    @tracked("Pricing Agent")
    def cost(self, route_id, base_freight, override=None):
        p = self.df.loc[route_id]
        override = override or {}
        fuel = float(p.fuel_surcharge_usd) * (1 + float(override.get("fuel_extra_percent") or 0) / 100)
        risk = float(p.risk_surcharge_usd) + float(override.get("risk_extra_usd") or 0)
        port, demand = float(p.port_charge_usd), float(p.demand_factor)
        operating = float(base_freight) + fuel + port + risk
        return {"base_freight_usd": float(base_freight), "fuel_surcharge_usd": round(fuel, 2), "port_charge_usd": port,
                "risk_surcharge_usd": risk, "demand_factor": demand, "operating_cost_usd": round(operating, 2),
                "demand_adjusted_cost_usd": round(operating * demand, 2), "csv_margin_percent": float(p.target_margin_percent)}

    def set_margin(self, route_id, margin):
        self.df.loc[route_id, "target_margin_percent"] = margin
        self.df.reset_index().to_csv(self.path, index=False)

    def health(self):
        return {"ok": len(self.df) > 0, "detail": f"{len(self.df)} pricing rows loaded"}
