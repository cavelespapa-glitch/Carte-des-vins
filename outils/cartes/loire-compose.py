import json, math, numpy as np, cv2
from PIL import Image
L0, L1, T, B = -2.40, 3.50, 49.61, 45.42
W, H = 1620, 1702
def X(lon, s=1): return (lon - L0) / (L1 - L0) * W * s
def Y(lat, s=1): return (T - lat) / (T - B) * H * s

f = np.load('/tmp/lo/f.npy'); land = np.load('/tmp/lo/land.npy'); E = np.load('/tmp/lo/E.npy')
fr = np.load('/tmp/lo/france.npy')
Az = np.load('/tmp/lo/aires.npz')

PAPER = np.array([243, 237, 225], np.float32)
LANDC = np.array([238, 232, 221], np.float32)
hi = np.clip((E - 600) / 1800, 0, 1)[..., None]
landrgb = LANDC * f[..., None]
landrgb = landrgb * (1 - 0.06 * hi) + np.array([200, 196, 190]) * 0.06 * hi
seamask = (land < 0.5).astype(np.uint8)
d = cv2.distanceTransform(seamask, cv2.DIST_L2, 5)
glow = np.exp(-d / 16)[..., None] * 0.55 + np.exp(-d / 60)[..., None] * 0.18
GLOW = np.array([165, 212, 208], np.float32)
sea = PAPER * (1 - glow) + GLOW * glow
img = sea * (1 - land[..., None]) + landrgb * land[..., None]

yy, xx = np.mgrid[0:H, 0:W]
# Familles de couleurs reprises de la carte modèle
COL = {
 "Muscadet": (198, 226, 142), "Muscadet Sèvre et Maine": (140, 196, 110), "Muscadet Coteaux de la Loire": (112, 172, 98),
 "Muscadet Côtes de Grandlieu": (204, 216, 112), "Fiefs Vendéens": (178, 212, 150),
 "Anjou": (244, 198, 182), "Coteaux de l'Aubance": (238, 168, 158), "Coteaux du Layon": (230, 146, 148), "Savennières": (192, 66, 78),
 "Saumur": (242, 172, 192), "Saumur-Champigny": (198, 58, 90),
 "Touraine": (176, 216, 212), "Coteaux du Vendômois": (204, 228, 216), "Coteaux du Loir": (188, 220, 204), "Cheverny": (150, 190, 222),
 "Vouvray": (138, 196, 186), "Montlouis-sur-Loire": (108, 180, 170), "Chinon": (88, 158, 170), "Bourgueil": (120, 176, 198),
 "Saint-Nicolas-de-Bourgueil": (68, 128, 170),
 "Orléans": (234, 192, 216), "Coteaux du Giennois": (244, 202, 222), "Châteaumeillant": (210, 122, 162), "Reuilly": (226, 160, 200),
 "Quincy": (238, 186, 214), "Menetou-Salon": (232, 150, 196), "Pouilly-Fumé": (224, 128, 184), "Sancerre": (210, 86, 148),
 "Haut-Poitou": (196, 172, 222), "Saint-Pourçain": (232, 202, 120), "Côtes d'Auvergne": (214, 180, 110),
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
rv = json.load(open('/tmp/lo/rivers.json'))
S = 3
halo = np.zeros((H * S, W * S), np.uint8); core = np.zeros_like(halo)
MAIN = {'Loire': 4, 'Cher': 3, 'Vienne': 3, 'Allier': 3, 'Seine': 3, 'Sarthe': 2, 'Mayenne': 2, 'Creuse': 2, 'Vilaine': 2, 'Yonne': 2, 'Eure': 2, 'Charente': 2}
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
np.save('/tmp/lo/map.npy', img.astype(np.float32))
Image.fromarray(img.astype(np.uint8)).save('/tmp/lo/map_base.png')
Image.fromarray(img.astype(np.uint8)).resize((810, 851)).save('/tmp/lo/prev.png')
