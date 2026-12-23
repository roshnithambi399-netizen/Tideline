import os
import pandas as pd
from .base import DATA_DIR, tracked

class WeatherAgent:
    name = "Weather Agent"
    def __init__(self):
        self.weather = pd.read_csv(os.path.join(DATA_DIR, "weather.csv")).set_index("route_id")

    @staticmethod
    def calculate_risk(wind, wave, vis, storm):
        pts = (3 if wind >= 35 else 2 if wind >= 25 else 1) + (3 if wave >= 4.5 else 2 if wave >= 3 else 1) \
            + (3 if vis < 8 else 2 if vis < 12 else 1) + (3 if storm >= 40 else 2 if storm >= 20 else 1)
        return ("HIGH" if pts >= 10 else "MEDIUM" if pts >= 7 else "LOW"), pts

    @tracked("Weather Agent")
    def assess(self, route_id):
        if route_id not in self.weather.index: return None
        w = self.weather.loc[route_id]
        lvl, pts = self.calculate_risk(float(w.wind_speed_knots), float(w.wave_height_m), float(w.visibility_km), float(w.storm_probability))
        return {"route_id": route_id, "region": w.region, "wind_speed_knots": float(w.wind_speed_knots), "wave_height_m": float(w.wave_height_m),
                "visibility_km": float(w.visibility_km), "storm_probability_percent": float(w.storm_probability),
                "condition": w.weather_condition, "risk": lvl, "risk_points": pts,
                "advice": {"LOW": "Proceed normally.", "MEDIUM": "Monitor weather conditions.", "HIGH": "Expect delays; consider another route."}[lvl]}

    def health(self):
        return {"ok": len(self.weather) > 0, "detail": f"{len(self.weather)} weather rows loaded"}
