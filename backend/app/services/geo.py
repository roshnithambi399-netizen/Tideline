"""Estimated sea lanes for the map.

routes.csv has no coordinates and no port-by-port track, so lanes here are ESTIMATED
from a small waypoint graph (Suez, Malacca, Cape, Panama ...). They are not live
vessel tracks and they are labelled "estimated" in the UI.
"""
import heapq, math, hashlib

PORTS = {
 "Antwerp": (51.23, 4.40), "Brisbane": (-27.38, 153.17), "Busan": (35.10, 129.04), "Cape Town": (-33.91, 18.43),
 "Chennai": (13.10, 80.30), "Colombo": (6.95, 79.85), "Dubai": (25.00, 55.06), "Durban": (-29.87, 31.03),
 "Hamburg": (53.54, 9.97), "Hong Kong": (22.30, 114.15), "Jeddah": (21.48, 39.17), "Kochi": (9.97, 76.26),
 "Los Angeles": (33.73, -118.26), "Melbourne": (-37.84, 144.92), "Mombasa": (-4.06, 39.67), "Mumbai": (18.95, 72.84),
 "Mundra": (22.74, 69.70), "New York": (40.67, -74.04), "Ningbo": (29.87, 121.95), "Perth": (-32.05, 115.74),
 "Port Klang": (3.00, 101.37), "Rotterdam": (51.95, 4.10), "Santos": (-23.98, -46.30), "Shanghai": (31.23, 121.80),
 "Shenzhen": (22.50, 113.90), "Singapore": (1.26, 103.82), "Sydney": (-33.97, 151.22), "Tokyo": (35.62, 139.78),
 "Valparaiso": (-33.04, -71.63), "Yokohama": (35.45, 139.65), "Barcelona": (41.35, 2.17), "Buenos Aires": (-34.60, -58.37),
 "Felixstowe": (51.96, 1.33), "Genoa": (44.41, 8.92), "Savannah": (32.08, -81.09), "Vancouver": (49.29, -123.11),
}

# waypoint -> (lat, lon, friendly name or None)
N = {
 "BOB": (11, 84, None), "SLS": (5.3, 80.5, None), "AND": (6.8, 94, "Andaman Sea"), "MLN": (5.2, 97.5, None),
 "MLC": (3.8, 99.2, "Strait of Malacca"), "KLG": (2.9, 100.6, None), "SGP": (1.1, 104.2, None),
 "ARBN": (19, 69, None), "MUM": (18.6, 71.2, None), "KER": (9.5, 75, None), "ARB": (14, 64, "Arabian Sea"),
 "ADEN": (12.3, 48, "Gulf of Aden"), "BAB": (12.6, 43.4, "Bab-el-Mandeb"), "RSS": (18, 40.5, "Red Sea"),
 "JED": (21.2, 38.9, None), "RSN": (27, 34.5, None), "SUEZ": (29.9, 32.55, "Suez Canal"), "PSD": (31.6, 32.4, None),
 "HOR": (25.8, 56.8, "Strait of Hormuz"), "GOO": (24, 59.5, None), "SOM": (5, 49, None),
 "MOM": (-4, 40.8, None), "MOZN": (-12, 43.5, None), "MOZ": (-20, 41.5, None), "MOZS": (-27, 34, None), "DUR": (-30, 31.6, None),
 "AGU": (-35.6, 22.5, "Cape of Good Hope"), "CTN": (-34, 17.6, None), "IOW": (-37, 60, "Southern Indian Ocean"),
 "IOS": (-36, 95, None), "IOE": (-26, 108, None), "SND": (-6.5, 105.5, "Sunda Strait"), "JVS": (-3, 107, None),
 "PER": (-32.3, 114.9, None), "SWA": (-35.3, 114.5, None), "GAB": (-38, 130, "Great Australian Bight"), "KGI": (-39.6, 143, None),
 "MEL": (-38.3, 144.8, None), "BASS": (-39.3, 147.5, None), "EAC": (-37.5, 150.4, None), "SYD": (-34, 152, None),
 "BNE": (-27.4, 153.9, None), "CRL": (-22, 155, "Coral Sea"), "SOL": (-10, 156, None), "PNG": (0, 150, None),
 "PHS": (12, 132, "Philippine Sea"), "LUZ": (20.5, 123, "Luzon Strait"), "SCS": (8, 110, "South China Sea"),
 "HKG": (20.5, 115.5, None), "TWS": (24.5, 119.5, "Taiwan Strait"), "ECS": (29, 123.5, "East China Sea"),
 "SHA": (31.2, 122.6, None), "NGB": (29.9, 122.6, None), "KOR": (33.8, 128.5, "Korea Strait"), "JPS": (31, 133, None),
 "TOK": (34.8, 139.9, None), "PAC1": (36, 150, None), "PAC2": (42, 175, "North Pacific"), "PAC3": (45, -160, None),
 "PAC4": (47, -130, None), "PAC5": (36, -140, None), "CAL": (35.5, -125, None), "LAX": (33.4, -118.6, None),
 "VAN": (48.3, -125.5, None), "TAS": (-35, 165, "Tasman Sea"), "SPC": (-22, -170, "South Pacific"), "HAW": (18, -150, None),
 "AT1": (-22, 8, "South Atlantic"), "AT2": (-8, 3, None), "AT3": (2, -5, None), "AT4": (5, -14, None), "AT5": (14, -20, None),
 "AT6": (25, -18, None), "AT7": (35, -11, None), "GIB": (35.95, -5.7, "Strait of Gibraltar"), "ALB": (36.1, -2.5, None),
 "MD5": (37.2, 0, None), "MD4": (38.3, 6, None), "SCH": (37.3, 11.7, "Sicily Channel"), "MD2": (35.8, 17, None),
 "MD1": (34.5, 25, "Eastern Mediterranean"), "BAL": (40.9, 5, None), "BCN": (41.2, 2.6, None), "LIG2": (41.2, 6, None),
 "LIG": (43.3, 8.2, None), "GEN": (44.1, 8.9, None), "FIN": (43.6, -10, None), "BIS": (47, -7, "Bay of Biscay"),
 "USH": (48.8, -5.8, None), "CHL": (50, -2, "English Channel"), "DVR": (51, 1.6, "Dover Strait"), "FEL": (51.9, 1.5, None),
 "NSE": (52.5, 3.6, None), "ROT": (52, 3.9, None), "ANT": (51.45, 3.5, None), "NS2": (54.2, 4.5, "North Sea"),
 "HE1": (54.2, 7, None), "ELB": (53.95, 8.3, None), "NA1": (46, -30, "North Atlantic"), "NA2": (41, -50, None),
 "NY2": (39.5, -68, None), "NYA": (40.4, -73.8, None), "HAT": (34.5, -74.5, None), "SAV": (31.8, -80.5, None),
 "FLS": (27, -77, "Florida Strait"), "WIN": (20, -74, None), "CAR": (14, -70, "Caribbean Sea"), "PNA": (9.6, -79.8, None),
 "PNP": (7.8, -79.3, "Panama Canal"), "MX1": (11, -93, None), "MX2": (20, -107, None), "BAJ": (22, -112, None), "BAJ2": (30, -119, None),
 "PE1": (-5, -83, None), "CH1": (-20, -75, None), "VLP": (-33, -72.6, None), "CHS": (-45, -77, None), "HRN": (-57, -68, "Cape Horn"),
 "HR2": (-56, -58, None), "ARG": (-46, -55, None), "URU": (-35.5, -51, None), "BAG": (-35.2, -56, None), "URS": (-30, -47, None),
 "SAN": (-24.5, -45.5, None), "BR1": (-15, -37, None), "BR2": (-5, -33, None), "BR3": (8, -45, None), "ATA": (18, -62, None),
 "ATB": (28, -70, None), "ATM": (10, -25, None),
}
E_ = """BOB-SLS BOB-AND SLS-AND AND-MLN MLN-MLC MLC-KLG KLG-SGP SGP-JVS SLS-KER KER-MUM MUM-ARBN ARBN-ARB KER-ARB SLS-ARB
ARB-ADEN ARB-HOR HOR-GOO GOO-ARB ADEN-BAB BAB-RSS RSS-JED RSS-RSN RSN-SUEZ SUEZ-PSD PSD-MD1 MD1-MD2 MD2-SCH SCH-MD4 MD4-MD5 MD5-ALB ALB-GIB
MD4-LIG2 LIG2-LIG LIG-GEN MD4-BAL BAL-BCN GIB-AT7 AT7-FIN AT7-AT6 AT6-AT5 AT5-AT4 AT4-AT3 AT3-AT2 AT2-AT1 AT1-CTN CTN-AGU
FIN-BIS BIS-USH USH-CHL CHL-DVR DVR-NSE NSE-ROT NSE-ANT DVR-FEL NSE-NS2 NS2-HE1 HE1-ELB
ADEN-SOM SOM-MOM MOM-MOZN MOZN-MOZ MOZ-MOZS MOZS-DUR DUR-AGU DUR-IOW AGU-IOW IOW-IOS IOS-SWA SWA-PER PER-IOE IOE-IOS IOE-SND SND-JVS
SWA-GAB GAB-KGI KGI-MEL MEL-BASS BASS-EAC EAC-SYD SYD-BNE BNE-CRL CRL-SOL SOL-PNG PNG-PHS PHS-LUZ LUZ-HKG LUZ-ECS SGP-SCS SCS-HKG HKG-TWS TWS-ECS
ECS-SHA ECS-NGB ECS-KOR ECS-JPS KOR-JPS JPS-TOK TOK-PAC1 PAC1-PAC2 PAC2-PAC3 PAC3-PAC4 PAC4-VAN PAC3-PAC5 PAC5-CAL CAL-LAX CAL-PAC4 PAC5-HAW HAW-LAX
SYD-TAS TAS-SPC SPC-HAW CRL-SPC PHS-SCS
BIS-NA1 NA1-NA2 NA2-NY2 NY2-NYA NYA-HAT HAT-SAV SAV-FLS FLS-WIN WIN-CAR CAR-PNA PNA-PNP AT7-NA2 AT6-NY2 ATB-NY2 ATA-ATB ATA-CAR BR3-ATA WIN-ATB
PNP-PE1 PE1-CH1 CH1-VLP PNP-MX1 MX1-MX2 MX2-BAJ BAJ-BAJ2 BAJ2-LAX VLP-CHS CHS-HRN HRN-HR2 HR2-ARG ARG-URU URU-BAG URU-URS URS-SAN
SAN-BR1 BR1-BR2 BR2-BR3 BR2-AT4 BR2-AT3 BR2-ATM ATM-AT5 AGU-CTN""".split()
EDGES = [tuple(e.split("-")) for e in E_]
GATEWAY = {  # port -> waypoint(s) it joins
 "Antwerp": ["ANT"], "Rotterdam": ["ROT"], "Felixstowe": ["FEL"], "Hamburg": ["ELB"], "Genoa": ["GEN"], "Barcelona": ["BCN"],
 "Chennai": ["BOB"], "Colombo": ["SLS"], "Kochi": ["KER"], "Mumbai": ["MUM"], "Mundra": ["ARBN"], "Dubai": ["HOR"], "Jeddah": ["JED"],
 "Mombasa": ["MOM"], "Durban": ["DUR"], "Cape Town": ["CTN"], "Singapore": ["SGP"], "Port Klang": ["KLG"], "Hong Kong": ["HKG"],
 "Shenzhen": ["HKG"], "Shanghai": ["SHA"], "Ningbo": ["NGB"], "Busan": ["KOR"], "Tokyo": ["TOK"], "Yokohama": ["TOK"],
 "Perth": ["PER"], "Sydney": ["SYD"], "Melbourne": ["MEL"], "Brisbane": ["BNE"], "Los Angeles": ["LAX"], "Vancouver": ["VAN"],
 "New York": ["NYA"], "Savannah": ["SAV"], "Santos": ["SAN"], "Buenos Aires": ["BAG"], "Valparaiso": ["VLP"],
}
SUEZ_NODES = {"BAB", "RSS", "RSN", "SUEZ", "PSD", "JED", "MD1"}
HUBS = {  # transshipment hubs (major real container hubs), most important first
 "Colombo": (6.95, 79.85), "Singapore": (1.26, 103.82), "Port Klang": (3.00, 101.37), "Salalah": (16.95, 54.0),
 "Jebel Ali (Dubai)": (25.00, 55.06), "Jeddah": (21.48, 39.17), "Port Said": (31.26, 32.30), "Algeciras": (36.13, -5.43),
 "Tanger Med": (35.89, -5.50), "Valencia": (39.44, -0.32), "Hong Kong": (22.30, 114.15), "Kaohsiung": (22.62, 120.27), "Busan": (35.10, 129.04),
 "Balboa (Panama)": (8.95, -79.57), "Colon (Panama)": (9.35, -79.90), "Kingston (Caribbean)": (17.97, -76.80),
 "Freeport (Bahamas)": (26.5, -78.7), "Durban": (-29.87, 31.03), "Cape Town": (-33.91, 18.43), "Mombasa": (-4.06, 39.67),
 "Rotterdam": (51.95, 4.10),
}
def hav(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    d = math.sin((la2-la1)/2)**2 + math.cos(la1)*math.cos(la2)*math.sin((lo2-lo1)/2)**2
    return 3440.065 * 2 * math.asin(math.sqrt(d))   # nautical miles

def _graph(block_suez=False):
    g, pos, name = {}, {}, {}
    for k, (la, lo, nm) in N.items():
        pos[k] = (la, lo); name[k] = nm; g[k] = []
    for p, (la, lo) in PORTS.items():
        pos["P:"+p] = (la, lo); g["P:"+p] = []
    def add(a, b):
        w = hav(pos[a], pos[b]); g[a].append((b, w)); g[b].append((a, w))
    for a, b in EDGES:
        if block_suez and (a in SUEZ_NODES or b in SUEZ_NODES): continue
        add(a, b)
    for p, gws in GATEWAY.items():
        for gw in gws: add("P:"+p, gw)
    return g, pos, name

_G = {False: _graph(False), True: _graph(True)}

def _dijkstra(g, s, t):
    dist = {s: 0}; prev = {}; pq = [(0, s)]
    while pq:
        d, u = heapq.heappop(pq)
        if u == t: break
        if d > dist.get(u, 1e18): continue
        for v, w in g[u]:
            nd = d + w
            if nd < dist.get(v, 1e18): dist[v] = nd; prev[v] = u; heapq.heappush(pq, (nd, v))
    if t not in dist: return None, None
    path = [t]
    while path[-1] != s: path.append(prev[path[-1]])
    return path[::-1], dist[t]

def _unwrap(pts):
    out = [list(pts[0])]
    for la, lo in pts[1:]:
        prev = out[-1][1]
        while lo - prev > 180: lo -= 360
        while lo - prev < -180: lo += 360
        out.append([la, lo])
    return out

_CACHE = {}
def lane(origin, destination, variant="auto"):
    """variant: 'direct' (shortest) or 'cape' (avoids Suez)."""
    key = (origin, destination, variant)
    if key in _CACHE: return _CACHE[key]
    if origin not in PORTS or destination not in PORTS: return None
    g, pos, name = _G[variant == "cape"]
    path, nm = _dijkstra(g, "P:"+origin, "P:"+destination)
    if not path: return None
    pts = _unwrap([pos[n] for n in path])
    via = []
    for n in path:
        if name.get(n) and name[n] not in via: via.append(name[n])
    uses_cape = "AGU" in path and any(x in path for x in ("CTN", "DUR")) and ("SUEZ" not in path)
    uses_suez = "SUEZ" in path
    label = ("Suez Canal lane" if uses_suez else "Cape of Good Hope lane" if uses_cape else
             "Panama Canal lane" if "PNP" in path and "PNA" in path else "Direct ocean lane")
    res = {"points": [[round(a, 3), round(b, 3)] for a, b in pts], "length_nm": round(nm), "via": via, "label": label, "estimated": True}
    _CACHE[key] = res
    return res

def has_variants(origin, destination):
    a = lane(origin, destination, "direct"); b = lane(origin, destination, "cape")
    return bool(a and b and a["label"] != b["label"])

def densify(points, step_nm=80):
    out = []
    for a, b in zip(points, points[1:]):
        n = max(1, int(hav(a, b) / step_nm))
        for i in range(n): out.append((a[0] + (b[0]-a[0])*i/n, a[1] + (b[1]-a[1])*i/n))
    out.append(tuple(points[-1])); return out

def pick_hubs(points, n, origin, destination):
    """Pick n real hub ports that sit near the lane (most important hubs first), in sailing order."""
    if n <= 0: return []
    dens = densify(points)
    def collect(limit):
        out = []
        for rank, (hub, (la, lo)) in enumerate(HUBS.items()):
            if origin in hub or destination in hub: continue
            best = min(range(len(dens)), key=lambda i: hav(dens[i], (la, lo)))
            if hav(dens[best], (la, lo)) < limit: out.append((rank, best, hub, la, lo))
        return sorted(out)
    cands = collect(250)
    if len(cands) < n:   # open ocean lanes (e.g. trans-Pacific): look a little further for hubs
        cands = collect(600)
    chosen = sorted(cands[:n], key=lambda c: c[1])
    return [{"name": h, "lat": la, "lon": lo} for _, _, h, la, lo in chosen]

def estimated_congestion(hub, route_id):
    """Deterministic ESTIMATE (not live data) so the demo is repeatable."""
    h = int(hashlib.md5(f"{hub}|{route_id}".encode()).hexdigest()[:6], 16) % 100
    lvl = "Low" if h < 45 else "Moderate" if h < 80 else "High"
    wait = {"Low": 0.5 + (h % 10) / 10, "Moderate": 1.5 + (h % 10) / 6, "High": 3 + (h % 10) / 4}[lvl]
    return {"level": lvl, "avg_wait_days": round(wait, 1), "estimated": True}
