import json, math, numpy as np, cv2
from PIL import Image

L0, L1, T, B = -1.85, 3.20, 46.24, 42.45
W, H = 1620, 1702
SS = 2  # supersample for vectors

def X(lon, s=1): return (lon - L0) / (L1 - L0) * W * s
def Y(lat, s=1): return (T - lat) / (T - B) * H * s

# ---------- DEM -> grid ----------
a = np.asarray(Image.open('/mnt/user-data/uploads/Downloads/relief-sudouest.png').convert('RGB')).astype(np.float32)
dem = a[..., 0] * 256 + a[..., 1]
z, X0, Y0 = 9, 253, 181
n = 2 ** z * 256
xs = np.arange(W) + 0.5; ys = np.arange(H) + 0.5
lon = L0 + xs / W * (L1 - L0); lat = T - ys / H * (T - B)
gx = (lon + 180) / 360 * n - X0 * 256
latr = np.radians(lat)
gy = (1 - np.log(np.tan(latr) + 1 / np.cos(latr)) / math.pi) / 2 * n - Y0 * 256
mx, my = np.meshgrid(gx - 0.5, gy - 0.5)
E = cv2.remap(dem, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_CUBIC)
np.save('/tmp/so/E.npy', E)

# ---------- hillshade ----------
px_m = (L1 - L0) * 111320 * math.cos(math.radians((T+B)/2)) / W
Es = cv2.GaussianBlur(E, (0, 0), 0.8)
dzdx = cv2.Sobel(Es, cv2.CV_32F, 1, 0, ksize=3) / (8 * px_m)
dzdy = cv2.Sobel(Es, cv2.CV_32F, 0, 1, ksize=3) / (8 * px_m)
ex = 2.2
def shade(az, alt):
    az = math.radians(az); alt = math.radians(alt)
    sl = np.arctan(ex * np.hypot(dzdx, dzdy))
    asp = np.arctan2(-dzdy, dzdx)  # y down
    # light vector: from az (clockwise from north)
    lx, ly = math.sin(az), -math.cos(az)  # image coords (y down)
    nx = -ex * dzdx; ny = -ex * dzdy; nz = 1.0
    nn = np.sqrt(nx * nx + ny * ny + 1)
    lz = math.sin(alt); c = math.cos(alt)
    return (nx * lx * c + ny * ly * c + nz * lz) / nn
S = 0.7 * shade(315, 45) + 0.3 * shade(270, 55)
flat = 0.7 * math.sin(math.radians(45)) + 0.3 * math.sin(math.radians(55))
f = np.clip(1 + 0.85 * (S - flat), 0.52, 1.08).astype(np.float32)
np.save('/tmp/so/f.npy', f)

# ---------- vectors ----------
DEPS = sorted(__import__('os').listdir('/tmp/data/fg/departements'))
communes = {}
for d in DEPS:
    g = json.load(open(f'/tmp/data/fg/departements/{d}/communes-{d}.geojson'))
    for ft in g['features']:
        communes[ft['properties']['code']] = (ft['properties']['nom'], ft['geometry'])

def rings(geom):
    if geom['type'] == 'Polygon': return geom['coordinates']
    return [r for p in geom['coordinates'] for r in p]

def poly_mask(geoms, s=SS):
    m = np.zeros((H * s, W * s), np.uint8)
    pts = []
    for gm in geoms:
        for r in rings(gm):
            arr = np.array(r)
            pts.append(np.stack([X(arr[:, 0], s), Y(arr[:, 1], s)], 1).round().astype(np.int32))
    # even-odd for holes handled by drawing outer then holes? use fillPoly (even-odd style per call)
    cv2.fillPoly(m, pts, 255, cv2.LINE_AA)
    return m

def down(m): return cv2.resize(m, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255

land_c = down(poly_mask([g for _, g in communes.values()]))
np.save('/tmp/so/france.npy', land_c)
land_d = cv2.GaussianBlur((E > 0.5).astype(np.float32), (0, 0), 0.7)
land = np.maximum(land_c, land_d)
# lakes
lk = json.load(open('/tmp/data/ne/geojson/ne_10m_lakes.geojson'))
lakes = [ft['geometry'] for ft in lk['features']
         if any(L0 - 0.5 < c[0] < L1 + 0.5 and B - 0.5 < c[1] < T + 0.5 for r in rings(ft['geometry']) for c in r[:50])]
print('lakes', [ft['properties'].get('name') for ft in lk['features'] if ft['geometry'] in lakes])
lake = down(poly_mask(lakes)) if lakes else np.zeros_like(land)
np.save('/tmp/so/land.npy', land); np.save('/tmp/so/lake.npy', lake)

A = json.load(open('/tmp/so/aires.json'))
masks = {}
for k, codes in A.items():
    cl = [c for c in communes if c.startswith('32')] + codes[1:] if codes[0] == '32*' else codes
    import sys; sys.path.insert(0, '/tmp/data'); from resolve import resolve
    perdus = [c for c in cl if resolve(c, communes) is None]
    cl = sorted({resolve(c, communes) for c in cl} - {None})
    masks[k] = down(poly_mask([communes[c][1] for c in cl if c in communes]))
    print(k, len(cl), 'non résolus :', perdus)
np.savez('/tmp/so/aires.npz', **{k.replace("'", "_"): v for k, v in masks.items()})
json.dump({c: communes[c][0] for c in communes}, open('/tmp/so/names.json', 'w'), ensure_ascii=False)

# rivers
rv = []
for fn in ['ne_10m_rivers_lake_centerlines', 'ne_10m_rivers_europe']:
    g = json.load(open(f'/tmp/data/ne/geojson/{fn}.geojson'))
    for ft in g['features']:
        gm = ft['geometry']
        lines = gm['coordinates'] if gm['type'] == 'MultiLineString' else [gm['coordinates']]
        for l in lines:
            if any(L0 - 0.2 < c[0] < L1 + 0.2 and B < c[1] < T + 0.2 for c in l):
                rv.append((ft['properties'].get('name'), ft['properties'].get('scalerank'), l))
print('rivers', sorted(set(r[0] for r in rv if r[0])))
json.dump(rv, open('/tmp/so/rivers.json', 'w'))
