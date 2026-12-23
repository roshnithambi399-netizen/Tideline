import os
import pandas as pd
from .base import DATA_DIR, tracked

DOC_FIELDS = [("commercial_invoice", "Commercial Invoice"), ("packing_list", "Packing List"), ("certificate_of_origin", "Certificate of Origin")]

class CustomsAgent:
    name = "Customs Agent"
    def __init__(self):
        self.df = pd.read_csv(os.path.join(DATA_DIR, "customs.csv"))
        self.cargos = sorted(self.df.cargo_type.unique())

    @tracked("Customs Agent")
    def check(self, route_id, cargo):
        m = self.df[(self.df.route_id == route_id) & (self.df.cargo_type == cargo)]
        if m.empty: return {"status": "Unknown", "missing": [], "restricted": False, "hs_code_required": True}
        r = m.iloc[0]
        missing = [label for key, label in DOC_FIELDS if r[key] == "No"]
        return {"status": r.customs_status, "missing": missing, "restricted": r.restricted_cargo == "Yes",
                "hs_code_required": r.hs_code_required == "Yes"}

    def health(self):
        return {"ok": len(self.df) > 0, "detail": f"{len(self.df)} customs rules loaded"}
