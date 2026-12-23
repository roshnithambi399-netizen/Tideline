import io, os, hmac, hashlib, json
import qrcode
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from reportlab.platypus import Table, TableStyle

NAVY, TEAL, GREY = colors.HexColor("#0b3a53"), colors.HexColor("#0b6e8f"), colors.HexColor("#5b6b75")

def sign(ref):
    return hmac.new(os.getenv("JWT_SECRET", "dev").encode(), ref.encode(), hashlib.sha256).hexdigest()[:16]

def verify_url(ref):
    base = os.getenv("PUBLIC_URL", "http://localhost:5173").rstrip("/")
    return f"{base}/verify?ref={ref}&sig={sign(ref)}"

def _table(c, data, x, y, widths, header=True):
    t = Table(data, colWidths=widths)
    st = [("FONTSIZE", (0, 0), (-1, -1), 9), ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#1b2b34")), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
          ("TOPPADDING", (0, 0), (-1, -1), 4), ("LINEBELOW", (0, 0), (-1, -1), .25, colors.HexColor("#d6e0e6")), ("ALIGN", (1, 0), (-1, -1), "RIGHT")]
    if header: st += [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e6f0f5")), ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]
    t.setStyle(TableStyle(st)); w, h = t.wrapOn(c, 0, 0); t.drawOn(c, x, y - h); return y - h

def build_quote_pdf(q):
    bd, snap = json.loads(q["breakdown"]), json.loads(q["route_snapshot"])
    docs = json.loads(q["docs"] or "{}"); pc = bd["per_container"]; n = q["containers"]
    buf = io.BytesIO(); c = canvas.Canvas(buf, pagesize=A4); W, H = A4
    c.setFillColor(NAVY); c.rect(0, H - 32 * mm, W, 32 * mm, fill=1, stroke=0)
    c.setFillColor(colors.white); c.setFont("Helvetica-Bold", 24); c.drawString(20 * mm, H - 18 * mm, "Tideline")
    c.setFont("Helvetica", 10); c.drawString(20 * mm, H - 25 * mm, "Official freight quotation")
    c.setFont("Helvetica-Bold", 12); c.drawRightString(W - 20 * mm, H - 16 * mm, q["ref"]); c.setFont("Helvetica", 9)
    c.drawRightString(W - 20 * mm, H - 22 * mm, f"Approved: {(q['decided_at'] or '')[:10]}"); c.drawRightString(W - 20 * mm, H - 27 * mm, f"Valid until: {q['valid_until']}")
    y = H - 42 * mm
    c.setFillColor(NAVY); c.setFont("Helvetica-Bold", 12); c.drawString(20 * mm, y, "Shipment"); y -= 4 * mm
    y = _table(c, [["Customer", q["user_email"]], ["Trip", f"{q['origin']}  ->  {q['destination']}"], ["Cargo", f"{n} x container of {q['cargo']}"],
                   ["Route", f"{q['route_id']}  |  {snap['distance_nm']} nm  |  {snap['transit_days']} days  |  {snap['stops']} stop(s)"],
                   ["Sea lane (estimated)", (snap.get('lane') or {}).get("label", "-")]], 20 * mm, y, [45 * mm, 125 * mm], header=False)
    y -= 8 * mm; c.setFillColor(NAVY); c.setFont("Helvetica-Bold", 12); c.drawString(20 * mm, y, "Cost breakdown"); y -= 4 * mm
    adj = round(pc['selling_price_usd'] - pc['base_freight_usd'] - pc['fuel_surcharge_usd'] - pc['port_charge_usd'] - pc['risk_surcharge_usd'], 2)
    rows = [["Item", "Per container", f"x {n} containers"], ["Base freight", f"${pc['base_freight_usd']:,.2f}", f"${pc['base_freight_usd']*n:,.2f}"],
            ["Fuel surcharge", f"${pc['fuel_surcharge_usd']:,.2f}", f"${pc['fuel_surcharge_usd']*n:,.2f}"], ["Port charges", f"${pc['port_charge_usd']:,.2f}", f"${pc['port_charge_usd']*n:,.2f}"],
            ["Risk surcharge", f"${pc['risk_surcharge_usd']:,.2f}", f"${pc['risk_surcharge_usd']*n:,.2f}"],
            ["Service fee and demand adjustment", f"${adj:,.2f}", f"${adj*n:,.2f}"],
            ["Freight price", f"${pc['selling_price_usd']:,.2f}", f"${bd['freight_total_usd']:,.2f}"]]
    if bd["offset_usd"]: rows.append([f"Green Offset ({bd['co2_total_t']} t CO2 x ${bd['offset_rate_usd_per_t']:.0f}/t)", "", f"${bd['offset_usd']:,.2f}"])
    rows.append(["TOTAL (USD)", "", f"${q['total_usd']:,.2f}"])
    y = _table(c, rows, 20 * mm, y, [100 * mm, 35 * mm, 35 * mm])
    y -= 8 * mm; c.setFillColor(colors.HexColor("#e8f5ee")); c.roundRect(20 * mm, y - 22 * mm, 170 * mm, 22 * mm, 3 * mm, fill=1, stroke=0)
    c.setFillColor(colors.HexColor("#1a7f4b")); c.setFont("Helvetica-Bold", 11); c.drawString(25 * mm, y - 7 * mm, "Carbon footprint certificate")
    c.setFont("Helvetica", 9); c.setFillColor(colors.HexColor("#1b2b34"))
    c.drawString(25 * mm, y - 13 * mm, f"Estimated emissions: {bd['co2_total_t']} t CO2  ({bd['co2_per_container_t']} t per container)")
    c.drawString(25 * mm, y - 18 * mm, "Green Offset purchased: YES - emissions are offset." if bd["offset_usd"] else "Green Offset: not selected.")
    y -= 30 * mm; c.setFillColor(NAVY); c.setFont("Helvetica-Bold", 12); c.drawString(20 * mm, y, "Customs checklist"); y -= 4 * mm
    cu = snap["customs"]; need = ["Commercial Invoice", "Packing List", "Certificate of Origin", "HS Code"]
    key = {"Commercial Invoice": "commercial_invoice", "Packing List": "packing_list", "Certificate of Origin": "certificate_of_origin", "HS Code": "hs_code"}
    rows = [["Document", "Status"]] + [[d, ("Provided" if docs.get(key[d]) else "Not yet provided") + ("  (was missing)" if d in cu["missing"] else "")] for d in need]
    y = _table(c, rows, 20 * mm, y, [100 * mm, 70 * mm])
    c.setFillColor(GREY); c.setFont("Helvetica", 8); c.drawString(20 * mm, y - 6 * mm, "Document status is recorded from the customer's checklist; it is not a legal compliance check.")
    img = qrcode.make(verify_url(q["ref"])); ib = io.BytesIO(); img.save(ib, format="PNG"); ib.seek(0)
    c.drawImage(ImageReader(ib), W - 55 * mm, 18 * mm, 35 * mm, 35 * mm)
    c.setFont("Helvetica-Bold", 8); c.setFillColor(NAVY); c.drawRightString(W - 20 * mm, 14 * mm, "Scan to verify this quote")
    c.setFont("Helvetica", 8); c.setFillColor(GREY)
    c.drawString(20 * mm, 24 * mm, "Prices in USD. Sea lanes and port congestion shown in the app are estimates.")
    c.drawString(20 * mm, 19 * mm, f"Admin remarks: {(q['admin_remarks'] or '-')[:90]}"); c.drawString(20 * mm, 14 * mm, "Tideline - freight intelligence")
    c.showPage(); c.save(); return buf.getvalue()
