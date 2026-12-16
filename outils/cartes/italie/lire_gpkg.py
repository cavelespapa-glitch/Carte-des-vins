"""Lit EU_PDO.gpkg (Candiago 2022, CC0) sans SIG : en-tete GPKG + WKB,
reprojection EPSG:3035 (LAEA Europe) -> lon/lat WGS84, garde les PDO italiennes.
Sortie : work/zones-it.json  {PDOid: [[[lon,lat],...] anneaux...] par polygone}"""
import sqlite3, struct, json, math, sys, os

SRC = sys.argv[1] if len(sys.argv) > 1 else '/mnt/user-data/uploads/Downloads/EU_PDO.gpkg'
OUT = os.path.join(os.path.dirname(__file__), 'work', 'zones-it.json')

# --- LAEA inverse, ellipsoide GRS80 (EPSG guidance note 7-2) ---
a = 6378137.0; f = 1 / 298.257222101; e2 = 2 * f - f * f; e = math.sqrt(e2)
lat0 = math.radians(52); lon0 = math.radians(10); FE = 4321000.0; FN = 3210000.0
def q(phi):
    s = math.sin(phi)
    return (1 - e2) * (s / (1 - e2 * s * s) - (1 / (2 * e)) * math.log((1 - e * s) / (1 + e * s)))
qP = q(math.pi / 2); q0 = q(lat0)
Rq = a * math.sqrt(qP / 2); beta0 = math.asin(q0 / qP)
D = a * (math.cos(lat0) / math.sqrt(1 - e2 * math.sin(lat0) ** 2)) / (Rq * math.cos(beta0))
def inv(x, y):
    X = x - FE; Y = y - FN
    rho = math.hypot(X / D, D * Y)
    C = 2 * math.asin(rho / (2 * Rq))
    if rho == 0: return math.degrees(lon0), math.degrees(lat0)
    beta = math.asin(math.cos(C) * math.sin(beta0) + (D * Y * math.sin(C) * math.cos(beta0)) / rho)
    lon = lon0 + math.atan2(X * math.sin(C), D * rho * math.cos(beta0) * math.cos(C) - D * D * Y * math.sin(beta0) * math.sin(C))
    phi = beta + (e2 / 3 + 31 * e2**2 / 180 + 517 * e2**3 / 5040) * math.sin(2 * beta) \
        + (23 * e2**2 / 360 + 251 * e2**3 / 3780) * math.sin(4 * beta) + (761 * e2**3 / 45360) * math.sin(6 * beta)
    return round(math.degrees(lon), 5), round(math.degrees(phi), 5)

# --- WKB ---
def wkb(b, o=0):
    bo = '<' if b[o] == 1 else '>'
    t, = struct.unpack_from(bo + 'I', b, o + 1); o += 5
    dims = 2
    if t > 1000: dims = 3 if t // 1000 in (1, 2) else 4; t %= 1000
    if t & 0x80000000: dims = 3; t &= 0xFF
    def ring(o):
        n, = struct.unpack_from(bo + 'I', b, o); o += 4
        pts = []
        for i in range(n):
            x, y = struct.unpack_from(bo + 'dd', b, o); o += 8 * dims
            pts.append(inv(x, y))
        return pts, o
    if t == 3:
        n, = struct.unpack_from(bo + 'I', b, o); o += 4; rings = []
        for i in range(n):
            r, o = ring(o); rings.append(r)
        return [rings], o
    if t == 6:
        n, = struct.unpack_from(bo + 'I', b, o); o += 4; polys = []
        for i in range(n):
            p, o = wkb(b, o); polys += p
        return polys, o
    raise ValueError('type WKB %d' % t)

def gpkg_geom(b):
    flags = b[3]; env = (flags >> 1) & 7
    n = {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}[env]
    return wkb(b, 8 + n)[0]

c = sqlite3.connect(SRC)
res = {}
for pid, g in c.execute("select PDOid, Shape from EU_PDO where PDOid like 'PDO-IT-%'"):
    res[pid] = gpkg_geom(g)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(res, open(OUT, 'w'), separators=(',', ':'))
npts = sum(len(r) for p in res.values() for poly in p for r in poly)
print(len(res), 'PDO italiennes,', npts, 'points ->', OUT)
