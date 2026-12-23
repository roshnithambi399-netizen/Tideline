from .base import tracked

class MarginAgent:
    """Margin (not markup): selling price = cost / (1 - margin%).  Cost 2000, margin 20% -> price 2500."""
    name = "Margin Agent"
    @tracked("Margin Agent")
    def price(self, cost, margin_percent):
        m = min(max(float(margin_percent), 0), 90)
        selling = cost / (1 - m / 100)
        return {"selling_price_usd": round(selling, 2), "profit_usd": round(selling - cost, 2), "margin_percent": m}
    def health(self):
        t = self.price(2000, 20)
        return {"ok": abs(t["selling_price_usd"] - 2500) < .01, "detail": "self-test: cost 2000 @20% = 2500"}
