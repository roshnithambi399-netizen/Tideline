import os
import pandas as pd
from .base import DATA_DIR, tracked

class RouteAgent:
    """Finds every route for an origin/destination and scores them (0-100, best near 100).
    Score = Transit 40% + Distance 25% + Stops (transshipments) 35%."""
    name = "Route Agent"
    def __init__(self):
        self.routes = pd.read_csv(os.path.join(DATA_DIR, "routes.csv"))
        if "active" not in self.routes.columns: self.routes["active"] = 1       # admins can switch routes off without deleting them
        self.routes["active"] = self.routes["active"].fillna(1).astype(int)

    def cities(self):
        r = self.routes[self.routes.active == 1]
        return {"origins": sorted(r.origin.unique()), "destinations": sorted(r.destination.unique()),
                "pairs": r.groupby("origin").destination.unique().apply(lambda x: sorted(x)).to_dict()}

    @staticmethod
    def _norm(s, lower_is_better=True):
        lo, hi = s.min(), s.max()
        if hi == lo: return pd.Series([100.0] * len(s), index=s.index)
        return (100 * (hi - s) / (hi - lo)) if lower_is_better else (100 * (s - lo) / (hi - lo))

    @tracked("Route Agent")
    def find(self, origin, destination):
        m = self.routes[(self.routes.origin == origin) & (self.routes.destination == destination) & (self.routes.active == 1)].copy()
        if m.empty: return []
        m["transit_score"] = self._norm(m.transit_days)
        m["distance_score"] = self._norm(m.distance_nm)
        m["transshipment_score"] = (100 - m.transshipments * 20).clip(lower=0)
        m["route_score"] = m.transit_score * .40 + m.distance_score * .25 + m.transshipment_score * .35
        m = m.sort_values(["route_score", "route_id"], ascending=[False, True])
        return m.to_dict("records")

    def health(self):
        return {"ok": len(self.routes) > 0, "detail": f"{len(self.routes)} routes loaded"}
