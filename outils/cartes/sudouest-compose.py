import json, math, numpy as np, cv2
from PIL import Image
L0, L1, T, B = -1.85, 3.20, 46.24, 42.45
W, H = 1620, 1702
def X(lon, s=1): return (lon - L0) / (L1 - L0) * W * s
def Y(lat, s=1): return (T - lat) / (T - B) * H * s

f = np.load('/tmp/so/f.npy'); land = np.load('/tmp/so/land.npy'); E = np.load('/tmp/so/E.npy')
fr = np.load('/tmp/so/france.npy')
Az = np.load('/tmp/so/aires.npz')

PAPER = np.array([243, 237, 225], np.float32)
LANDC = np.array([238, 232, 221], np.float32)
hi = np.clip((E - 600) / 1800, 0, 1)[..., None]
landrgb = LANDC * f[..., None]
landrgb = landrgb * (1 - 0.06 * hi) + np.array([200, 196, 190]) * 0.06 * hi
# Espagne / Andorre : terre hors France, voile rosé comme sur la carte modèle, plus discret
abroad = np.clip(land - cv2.GaussianBlur(fr, (0, 0), 1.0), 0, 1)[..., None]
landrgb = landrgb * (1 - 0.22 * abroad) + np.array([236, 205, 200]) * 0.22 * abroad
seamask = (land < 0.5).astype(np.uint8)
d = cv2.distanceTransform(seamask, cv2.DIST_L2, 5)
glow = np.exp(-d / 16)[..., None] * 0.55 + np.exp(-d / 60)[..., None] * 0.18
GLOW = np.array([165, 212, 208], np.float32)
sea = PAPER * (1 - glow) + GLOW * glow
img = sea * (1 - land[..., None]) + landrgb * land[..., None]

# IGP Côtes de Gascogne : hachures lavande sous les AOC
g = Az['Côtes de Gascogne (IGP)'] * land
yy, xx = np.mgrid[0:H, 0:W]
hatch = ((xx + yy) % 14 < 3).astype(np.float32)
ga = (g * (0.10 + 0.22 * hatch))[..., None]
img = img * (1 - ga) + np.array([150, 140, 200]) * ga
mb = (g > 0.5).astype(np.uint8)
edge = cv2.morphologyEx(mb, cv2.MORPH_GRADIENT, np.ones((2, 2), np.uint8)).astype(np.float32)
edge = cv2.GaussianBlur(edge, (0, 0), 0.7)[..., None] * 0.45
img = img * (1 - edge) + np.array([120, 110, 175]) * edge

# Familles de couleurs reprises de la carte modèle
COL = {
 "Bergerac": (166, 206, 236), "Montravel": (120, 170, 222), "Pécharmant": (82, 132, 200),
 "Rosette": (150, 190, 240), "Saussignac": (110, 160, 214), "Monbazillac": (96, 148, 210),
 "Côtes de Duras": (240, 214, 110), "Côtes du Marmandais": (236, 200, 92),
 "Buzet": (226, 186, 70), "Brulhois": (214, 170, 66), "Saint-Sardos": (236, 206, 108),
 "Fronton": (222, 178, 74), "Gaillac": (240, 196, 86),
 "Coteaux du Quercy": (186, 214, 126), "Cahors": (140, 186, 92),
 "Marcillac": (226, 140, 160), "Entraygues - Le Fel": (238, 170, 184), "Estaing": (232, 156, 176),
 "Côtes de Millau": (240, 186, 196),
 "Béarn": (196, 190, 236), "Tursan": (176, 170, 226), "Saint-Mont": (160, 152, 218),
 "Madiran": (122, 108, 190), "Jurançon": (146, 134, 206), "Irouléguy": (134, 112, 196),
}
fn = (np.clip(f, 0.6, 1.1) - 0.6) / 0.5
for k in COL:
    m = Az[k.replace("'", "_")] * land
    c = np.array(COL[k], np.float32)
    tint = c * (0.80 + 0.26 * fn[..., None])
    a = (m * 0.90)[..., None]
    img = img * (1 - a) + tint * a
    mb = (m > 0.5).astype(np.uint8)
    edge = cv2.morphologyEx(mb, cv2.MORPH_GRADIENT, np.ones((2, 2), np.uint8)).astype(np.float32)
    edge = cv2.GaussianBlur(edge, (0, 0), 0.6)[..., None] * 0.55
    img = img * (1 - edge) + (c * 0.62) * edge
img = np.clip(img, 0, 255)
lm = (land > 0.5).astype(np.uint8)
cst = cv2.morphologyEx(lm, cv2.MORPH_GRADIENT, np.ones((2, 2), np.uint8)).astype(np.float32)
cst = cv2.GaussianBlur(cst, (0, 0), 0.6)[..., None] * 0.6
img = img * (1 - cst) + np.array([118, 166, 162]) * cst
# frontière (France / étranger) en pointillé discret
frb = (cv2.GaussianBlur(fr, (0, 0), 1.0) > 0.5).astype(np.uint8)
bd = cv2.morphologyEx(frb, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)).astype(np.float32) * (land > 0.5) * (cv2.erode(lm, np.ones((9, 9), np.uint8)) > 0)
dash = (((xx // 6) + (yy // 6)) % 2).astype(np.float32)
bd = (bd * dash)[..., None] * 0.5
img = img * (1 - bd) + np.array([120, 100, 100]) * bd

rv = json.load(open('/tmp/so/rivers.json'))
S = 3
halo = np.zeros((H * S, W * S), np.uint8); core = np.zeros_like(halo)
MAIN = {'Garonne': 4, 'Dordogne': 4, 'Lot': 3, 'Tarn': 3, 'Adour': 3, 'Aveyron': 2, 'Le gave de Pau': 2, 'Ariège': 2, 'Charente': 2, 'Vienne': 2}
for name, rank, l in rv:
    if name not in MAIN: continue
    p = np.array(l); pts = np.stack([X(p[:, 0], S), Y(p[:, 1], S)], 1).round().astype(np.int32)
    w = MAIN[name]
    cv2.polylines(halo, [pts], False, 255, (w + 5) * S, cv2.LINE_AA)
    cv2.polylines(core, [pts], False, 255, w * S, cv2.LINE_AA)
halo = cv2.resize(halo, (W, H), interpolation=cv2.INTER_AREA)[..., None] / 255 * 0.5
core = cv2.resize(core, (W, H), interpolation=cv2.INTER_AREA)[..., None] / 255
img = img * (1 - halo) + np.array([214, 236, 232]) * halo
img = img * (1 - core) + np.array([62, 140, 146]) * core
np.save('/tmp/so/map.npy', img.astype(np.float32))
Image.fromarray(img.astype(np.uint8)).save('/tmp/so/map_base.png')
Image.fromarray(img.astype(np.uint8)).resize((810, 851)).save('/tmp/so/prev.png')
