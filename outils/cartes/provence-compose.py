import json, math, numpy as np, cv2
from PIL import Image
L0, L1, T, B = 4.55, 7.40, 44.62, 42.455
W, H = 1620, 1702
def X(lon, s=1): return (lon - L0) / (L1 - L0) * W * s
def Y(lat, s=1): return (T - lat) / (T - B) * H * s

f = np.load('/tmp/work/f.npy'); land = np.load('/tmp/work/land.npy'); E = np.load('/tmp/work/E.npy')
lake = np.load('/tmp/work/lake.npy')
Az = np.load('/tmp/work/aires.npz')

PAPER = np.array([243, 237, 225], np.float32)
LANDC = np.array([238, 232, 221], np.float32)
# land: hillshade tint, slight cooling of high ground
hi = np.clip((E - 600) / 1800, 0, 1)[..., None]
landrgb = LANDC * f[..., None]
landrgb = landrgb * (1 - 0.06 * hi) + np.array([200, 196, 190]) * 0.06 * hi
# sea with coastal glow
seamask = (land < 0.5).astype(np.uint8)
d = cv2.distanceTransform(seamask, cv2.DIST_L2, 5)
glow = np.exp(-d / 16)[..., None] * 0.55 + np.exp(-d / 60)[..., None] * 0.18
GLOW = np.array([165, 212, 208], np.float32)
sea = PAPER * (1 - glow) + GLOW * glow
img = sea * (1 - land[..., None]) + landrgb * land[..., None]

COL = {
 "Coteaux d'Aix-en-Provence": (150, 188, 224),
 "Côtes de Provence": (241, 180, 205),
 "Coteaux Varois en Provence": (176, 206, 112),
 "Côtes de Provence Notre-Dame des Anges": (226, 130, 166),
 "Côtes de Provence Pierrefeu": (204, 108, 172),
 "Côtes de Provence la Londe": (166, 88, 146),
 "Côtes de Provence Fréjus": (236, 140, 118),
 "Côtes de Provence Sainte-Victoire": (192, 86, 120),
 "Bandol": (232, 182, 66),
 "Cassis": (96, 172, 146),
 "Palette": (238, 146, 52),
 "Les Baux de Provence": (146, 118, 190),
 "Pierrevert": (240, 208, 112),
 "Bellet": (196, 66, 74),
}
ORDER = [k for k in COL if k not in ('Palette','Bellet')]
fn = (np.clip(f, 0.6, 1.1) - 0.6) / 0.5  # 0..1
for k in ORDER:
    m = Az[k.replace("'", "_")] * land
    c = np.array(COL[k], np.float32)
    tint = c * (0.80 + 0.26 * fn[..., None])
    a = (m * 0.90)[..., None]
    img = img * (1 - a) + tint * a
    # border
    mb = (m > 0.5).astype(np.uint8)
    edge = cv2.morphologyEx(mb, cv2.MORPH_GRADIENT, np.ones((2, 2), np.uint8)).astype(np.float32)
    edge = cv2.GaussianBlur(edge, (0, 0), 0.6)[..., None] * 0.55
    img = img * (1 - edge) + (c * 0.62) * edge
img = np.clip(img, 0, 255)
# lakes
LK = np.array([178, 214, 210], np.float32)
img = img * (1 - lake[..., None]) + LK * lake[..., None]
# coastline stroke
lm = (land > 0.5).astype(np.uint8)
cst = cv2.morphologyEx(lm, cv2.MORPH_GRADIENT, np.ones((2, 2), np.uint8)).astype(np.float32)
cst = cv2.GaussianBlur(cst, (0, 0), 0.6)[..., None] * 0.6
img = img * (1 - cst) + np.array([118, 166, 162]) * cst

# rivers (2x then down)
rv = json.load(open('/tmp/work/rivers.json'))
S = 3
halo = np.zeros((H * S, W * S), np.uint8); core = np.zeros_like(halo)
for name, rank, l in rv:
    if name not in ('Rhône', 'Durance'): continue
    p = np.array(l); pts = np.stack([X(p[:, 0], S), Y(p[:, 1], S)], 1).round().astype(np.int32)
    w = 4 if name == 'Rhône' else 3
    cv2.polylines(halo, [pts], False, 255, (w + 5) * S, cv2.LINE_AA)
    cv2.polylines(core, [pts], False, 255, w * S, cv2.LINE_AA)
halo = cv2.resize(halo, (W, H), interpolation=cv2.INTER_AREA)[..., None] / 255 * 0.5
core = cv2.resize(core, (W, H), interpolation=cv2.INTER_AREA)[..., None] / 255
img = img * (1 - halo) + np.array([214, 236, 232]) * halo
img = img * (1 - core) + np.array([62, 140, 146]) * core
np.save('/tmp/work/map.npy', img.astype(np.float32))
Image.fromarray(img.astype(np.uint8)).save('/tmp/work/map_base.png')
