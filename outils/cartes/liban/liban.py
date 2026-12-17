"""Carte « Le Liban » — Cave Les Papa. Charte des cartes de la cave (page de languedoc.jpg, comme la Provence).
Le Liban n'a pas d'appellations légales : les régions de production usuelles (Bekaa ouest, Zahlé, Baalbek, Batroun,
Mont-Liban, Jezzine) sont tracées par caza (district). Sources : cazas UNICEF / CDR Liban (COD-AB), relief NASA SRTM
(AWS Terrain Tiles z11), fond Natural Earth 10 m, domaines placés d'après OpenStreetMap (Nominatim).
Entrées : DL = Téléchargements (relief-liban-z11.png, S.geojson = cazas), /tmp/ne/geojson (Natural Earth),
cartes/languedoc.jpg (gabarit de page). Sortie : liban.jpg 1800 x 2250 et liban-mini.jpg 720 x 900."""
import json, math, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
DL = '/mnt/user-data/uploads/Downloads/'; NE = '/tmp/ne/geojson/'
OUT = os.environ.get('OUT', '/home/claude/liban'); os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, HERE); from etiquettes import suivre, rapport

L0, L1, T, B = 34.80, 36.84, 34.76, 32.98
W, H = 1620, 1702
OX, OY = 113, 458
def X(lon, s=1): return (lon - L0) / (L1 - L0) * W * s
def Y(lat, s=1): return (T - lat) / (T - B) * H * s
KM = W / ((L1 - L0) * 111.32 * math.cos(math.radians((T + B) / 2)))
SS = 2

# ---------- relief (Terrarium z11, tuiles x 1222-1233, y 812-825) ----------
a = cv2.imread(DL + 'relief-liban-z11.png', cv2.IMREAD_UNCHANGED).astype(np.float32)
dem = a[:, :, 2] * 256 + a[:, :, 1] + a[:, :, 0] / 256 - 32768
z, X0, Y0 = 11, 1222, 812
n = 2 ** z * 256
xs = np.arange(W) + 0.5; ys = np.arange(H) + 0.5
lon = L0 + xs / W * (L1 - L0); lat = T - ys / H * (T - B)
gx = (lon + 180) / 360 * n - X0 * 256
latr = np.radians(lat)
gy = (1 - np.log(np.tan(latr) + 1 / np.cos(latr)) / math.pi) / 2 * n - Y0 * 256
mx, my = np.meshgrid(gx - 0.5, gy - 0.5)
E = cv2.remap(dem, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_CUBIC)
px_m = (L1 - L0) * 111320 * math.cos(math.radians((T + B) / 2)) / W
Es = cv2.GaussianBlur(E, (0, 0), 0.8)
dzdx = cv2.Sobel(Es, cv2.CV_32F, 1, 0, ksize=3) / (8 * px_m)
dzdy = cv2.Sobel(Es, cv2.CV_32F, 0, 1, ksize=3) / (8 * px_m)
ex = 1.6   # relief plus marque qu'en Provence : on l'adoucit un peu
def shade(az, alt):
    az = math.radians(az); alt = math.radians(alt)
    lx, ly = math.sin(az), -math.cos(az)
    nx = -ex * dzdx; ny = -ex * dzdy
    nn = np.sqrt(nx * nx + ny * ny + 1); c = math.cos(alt)
    return (nx * lx * c + ny * ly * c + math.sin(alt)) / nn
Sh = 0.7 * shade(315, 45) + 0.3 * shade(270, 55)
flat = 0.7 * math.sin(math.radians(45)) + 0.3 * math.sin(math.radians(55))
f = np.clip(1 + 0.85 * (Sh - flat), 0.52, 1.08).astype(np.float32)

# ---------- vecteurs ----------
def rings(g):
    if g['type'] == 'Polygon': return g['coordinates']
    return [r for p in g['coordinates'] for r in p]
def poly_mask(geoms, s=SS):
    m = np.zeros((H * s, W * s), np.uint8); pts = []
    for gm in geoms:
        for r in rings(gm):
            arr = np.array(r); pts.append(np.stack([X(arr[:, 0], s), Y(arr[:, 1], s)], 1).round().astype(np.int32))
    cv2.fillPoly(m, pts, 255, cv2.LINE_AA); return m
def down(m): return cv2.resize(m, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
pays = json.load(open(NE + 'ne_10m_admin_0_countries.geojson'))['features']
voisins = [ft for ft in pays if ft['properties']['ISO_A2'] in ('LB', 'SY', 'IL', 'JO', 'PS', 'CY', 'TR') or ft['properties']['ADMIN'] in ('Israel', 'Syria', 'Lebanon', 'Jordan', 'Palestine', 'Cyprus', 'Turkey')]
land_v = down(poly_mask([ft['geometry'] for ft in voisins]))
land_d = cv2.GaussianBlur((E > 0.5).astype(np.float32), (0, 0), 0.7)
land = np.maximum(land_v, land_d)
cz = json.load(open(DL + 'S.geojson'))['features']
liban = down(poly_mask([ft['geometry'] for ft in cz]))
CZ = {ft['properties']['k_ref_name']: ft['geometry'] for ft in cz}
REGIONS = [  # (nom, cazas, couleur) — regions de production usuelles, sans valeur d'appellation
    ('Bekaa ouest', ['West Bekaa'], (236, 140, 118)),
    ('Zahlé', ['Zahle'], (232, 182, 66)),
    ('Baalbek', ['Baalbek'], (176, 206, 112)),
    ('Batroun', ['El Batroun'], (150, 188, 224)),
    ('Mont-Liban', ['Jbeil', 'Kesrwane', 'El Meten', 'Baabda', 'Aley', 'Chouf'], (196, 170, 220)),
    ('Jezzine', ['Jezzine'], (110, 184, 156)),
]
masks = {nom: down(poly_mask([CZ[c] for c in cs])) for nom, cs, col in REGIONS}

# ---------- base (meme recette que provence-compose.py) ----------
PAPER = np.array([243, 237, 225], np.float32); LANDC = np.array([238, 232, 221], np.float32)
hi = np.clip((E - 900) / 2000, 0, 1)[..., None]
landrgb = LANDC * f[..., None]
landrgb = landrgb * (1 - 0.06 * hi) + np.array([200, 196, 190]) * 0.06 * hi
# hors du Liban : terre un peu plus pale (le pays reste lisible)
outside = (land * (1 - liban))[..., None]
landrgb = landrgb * (1 - 0.35 * outside) + PAPER * 0.35 * outside
seamask = (land < 0.5).astype(np.uint8)
d_ = cv2.distanceTransform(seamask, cv2.DIST_L2, 5)
glow = np.exp(-d_ / 16)[..., None] * 0.55 + np.exp(-d_ / 60)[..., None] * 0.18
GLOW = np.array([165, 212, 208], np.float32)
sea = PAPER * (1 - glow) + GLOW * glow
img = sea * (1 - land[..., None]) + landrgb * land[..., None]
fn_ = (np.clip(f, 0.6, 1.1) - 0.6) / 0.5
for nom, cs, col in REGIONS:
    m = masks[nom] * land; c = np.array(col, np.float32)
    tint = c * (0.80 + 0.26 * fn_[..., None]); a_ = (m * 0.86)[..., None]
    img = img * (1 - a_) + tint * a_
    mb = (m > 0.5).astype(np.uint8)
    edge = cv2.morphologyEx(mb, cv2.MORPH_GRADIENT, np.ones((2, 2), np.uint8)).astype(np.float32)
    edge = cv2.GaussianBlur(edge, (0, 0), 0.6)[..., None] * 0.55
    img = img * (1 - edge) + (c * 0.62) * edge
img = np.clip(img, 0, 255)
lm = (land > 0.5).astype(np.uint8)
cst = cv2.morphologyEx(lm, cv2.MORPH_GRADIENT, np.ones((2, 2), np.uint8)).astype(np.float32)
cst = cv2.GaussianBlur(cst, (0, 0), 0.6)[..., None] * 0.6
img = img * (1 - cst) + np.array([118, 166, 162]) * cst
# frontieres (trait brun pointille, a 3x puis reduit)
S3 = 3; fr = np.zeros((H * S3, W * S3), np.uint8)
for ft in voisins:
    for r in rings(ft['geometry']):
        p = np.array(r); pts = np.stack([X(p[:, 0], S3), Y(p[:, 1], S3)], 1)
        for i in range(len(pts) - 1):
            seg = np.linalg.norm(pts[i + 1] - pts[i])
            k = max(1, int(seg / (8 * S3)))
            for j in range(k):
                if j % 2: continue
                a0 = pts[i] + (pts[i + 1] - pts[i]) * j / k; a1 = pts[i] + (pts[i + 1] - pts[i]) * (j + 1) / k
                cv2.line(fr, tuple(a0.round().astype(int)), tuple(a1.round().astype(int)), 255, 2 * S3, cv2.LINE_AA)
fr = cv2.resize(fr, (W, H), interpolation=cv2.INTER_AREA)[..., None] / 255 * (land[..., None] > 0.5) * 0.75
# pres du Liban, on remplace la frontiere Natural Earth par le contour officiel des cazas
lb = (liban > 0.5).astype(np.uint8)
lbe = cv2.morphologyEx(lb, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8))
pres = cv2.dilate(lbe, np.ones((25, 25), np.uint8))[..., None].astype(np.float32)
fr = fr * (1 - pres)
cote = cv2.dilate(seamask, np.ones((7, 7), np.uint8))
lbe = (lbe * (1 - cote)).astype(np.float32)
pat = ((np.add.outer(np.arange(H), np.arange(W)) // 9) % 2 == 0).astype(np.float32)   # pointille
fr = np.maximum(fr, (cv2.GaussianBlur(lbe, (0, 0), 0.7) * pat * 0.85)[..., None])
img = img * (1 - fr) + np.array([122, 96, 70]) * fr
mp = np.clip(img, 0, 255).astype(np.uint8)

# ---------- page (gabarit languedoc.jpg, comme la Provence) ----------
FD = '/usr/share/fonts/truetype/'
SERIF = FD + 'liberation/LiberationSerif-Regular.ttf'; SERIF_I = FD + 'liberation/LiberationSerif-Italic.ttf'
MONT = FD + 'google-fonts/ofl/montserrat/Montserrat[wght].ttf'
def serif(s): return ImageFont.truetype(SERIF, s)
def serif_i(s): return ImageFont.truetype(SERIF_I, s)
def serif_bi(s): return ImageFont.truetype(FD + 'liberation/LiberationSerif-BoldItalic.ttf', s)
def mont(s, w=500):
    f_ = ImageFont.truetype(MONT, s)
    try: f_.set_variation_by_axes([w])
    except Exception: pass
    return f_
INK = (34, 30, 24); GREY = (105, 98, 88); TEAL = (70, 132, 132); HALO = (246, 242, 232)
GOLD = (128, 108, 50); BROWN = (80, 62, 36)
page = Image.open(os.path.join(REPO, 'cartes', 'languedoc.jpg')).convert('RGB')
P = np.asarray(page).copy()
band = P[368:400, 60:1740].copy()
for y0 in range(232, 372, 32):
    h = min(32, 372 - y0); P[y0:y0 + h, 60:1740] = band[:h]
P[OY:OY + H, OX:OX + W] = mp; P[OY + H, OX:OX + W] = mp[-1]
fy = OY + H + 22
P[fy - 12:fy + 13, 700:1720] = P[fy, 200]   # efface les credits du gabarit (fond de page uni, filets conserves)
page = Image.fromarray(P); d = ImageDraw.Draw(page); suivre(d)

d.text((900, 272), 'Le Liban', font=serif(104), fill=(40, 35, 28), anchor='mm')
d.text((900, 349), 'Carte de la cave des Papa · de Batroun à la Bekaa', font=serif_i(31), fill=(92, 84, 72), anchor='mm')

def P_(x, y): return (OX + x, OY + y)
def halo_text(xy, text, font, fill=INK, anchor='mm', halo=HALO, sw=3, spacing=4, align='center'):
    d.multiline_text(P_(*xy), text, font=font, fill=fill, anchor=anchor, stroke_width=sw, stroke_fill=halo, spacing=spacing, align=align)
def leader(a_, b_):
    d.line([P_(*a_), P_(*b_)], fill=(40, 36, 30), width=2)
    x, y = P_(*a_); d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(30, 26, 20))
def city(lon_, lat_, name, side='r', pref=False, dx=0, dy=0):
    x, y = X(lon_), Y(lat_); cx, cy = P_(x, y)
    if pref:
        d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=HALO, outline=(30, 26, 20), width=2)
        d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=(30, 26, 20))
    else:
        d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=HALO); d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=(30, 26, 20))
    txt = ' '.join(name.upper()); f_ = mont(19, 500); off = 16
    pos, anc = {'r': ((x + off + dx, y + dy), 'lm'), 'l': ((x - off + dx, y + dy), 'rm'),
                'b': ((x + dx, y + 22 + dy), 'mm'), 't': ((x + dx, y - 22 + dy), 'mm')}[side]
    halo_text(pos, txt, f_, anchor=anc, sw=3)

# paysages, pays, mer
for (lon_, lat_, t, s) in [(35.92, 34.35, 'Mont Liban', 30), (36.44, 33.86, 'Anti-Liban', 28), (36.14, 33.97, 'Plaine de\nla Bekaa', 24),
                         (35.57, 33.665, 'Chouf', 22)]:
    halo_text((X(lon_), Y(lat_)), t, serif_i(s), fill=GREY, sw=2)
for (lon_, lat_, t) in [(36.62, 34.66, 'SYRIE'), (36.55, 33.62, 'SYRIE'), (35.33, 33.03, 'ISRAËL')]:
    halo_text((X(lon_), Y(lat_)), '  '.join(t), mont(20, 500), fill=(120, 112, 100), sw=2)
halo_text((X(35.02), Y(33.62)), 'M E R\nM É D I T E R R A N É E', serif(26), fill=TEAL, sw=0, spacing=10)

# sommets
def sommet(lon_, lat_, nom, alt, side='r'):
    x, y = X(lon_), Y(lat_); cx, cy = P_(x, y)
    d.polygon([(cx, cy - 7), (cx - 7, cy + 5), (cx + 7, cy + 5)], fill=(90, 74, 54))
    halo_text((x + (12 if side == 'r' else -12), y), f'{nom}\n{alt} m', serif_i(19), fill=GREY, anchor='lm' if side == 'r' else 'rm', sw=2, align='left' if side == 'r' else 'right')
sommet(36.1172, 34.3069, 'Qornet es-Saouda', 3088, 'l')
sommet(35.8572, 33.4161, 'Mont Hermon', 2814, 'r')

# villes
city(35.5018, 33.8938, 'Beyrouth', 'l', pref=True)
city(35.8497, 34.4367, 'Tripoli', 'r', pref=True)
city(35.3729, 33.5571, 'Saïda', 'l')
city(35.1939, 33.2705, 'Tyr', 'l')
city(35.9025, 33.8477, 'Zahlé', 'r', pref=True, dx=4)
city(36.2117, 34.0097, 'Baalbek', 'r')
city(35.6494, 34.1237, 'Byblos', 'l')
city(35.6589, 34.2549, 'Batroun', 'l')
city(35.5844, 33.5439, 'Jezzine', 'b')
city(36.2913, 33.5138, 'Damas', 'b', pref=True)

# domaines (OpenStreetMap) ; Domaine des Tourelles = notre vin
OR = (176, 140, 40)
def domaine(lon_, lat_, nom, pos, notre=False):
    x, y = X(lon_), Y(lat_); cx, cy = P_(x, y)
    if notre:
        pts = [(cx + 13 * math.cos(math.radians(-90 + k * 36)) * (1 if k % 2 == 0 else .45), cy + 13 * math.sin(math.radians(-90 + k * 36)) * (1 if k % 2 == 0 else .45)) for k in range(10)]
        d.polygon(pts, fill=OR, outline=(80, 62, 36))
    else:
        d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=(128, 30, 50), outline=HALO, width=2)
    tx, ty = pos
    d.line([P_(x, y), P_(tx, ty)], fill=(70, 60, 48), width=1)
    halo_text((tx, ty), nom, serif_bi(24) if notre else serif_i(20), fill=(70, 20, 30) if not notre else (40, 28, 6), sw=4 if notre else 3)
domaine(35.84894, 33.81744, 'Domaine des Tourelles', (X(35.56), Y(33.745)), notre=True)
domaine(35.8923, 33.8263, 'Château Ksara', (X(36.13), Y(33.74)))
domaine(35.7375, 33.6661, 'Château Kefraya', (X(35.95), Y(33.60)))
domaine(35.6637, 34.0165, 'Château Musar (Ghazir)', (X(35.40), Y(33.99)))
domaine(35.7065, 34.2368, 'IXSIR (Basbina)', (X(35.45), Y(34.185)))

# noms des regions de production
def lab(xy, t, s=30):
    halo_text(xy, t, serif_i(s))
lab((X(35.78), Y(33.57)), 'Bekaa\nouest', 32)
lab((X(36.0), Y(33.715)), 'Zahlé', 30)
lab((X(36.30), Y(34.16)), 'Baalbek', 32)
lab((X(35.83), Y(34.205)), 'Batroun', 30)
lab((X(35.73), Y(33.98)), 'Mont-Liban', 32)
lab((X(35.55), Y(33.42)), 'Jezzine', 28)

# rose des vents
def compass(cx, cy, r=70):
    cx, cy = P_(cx, cy)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=BROWN, width=2)
    for a_ in range(0, 360, 6):
        t_ = math.radians(a_); d.point((cx + (r - 12) * math.cos(t_), cy + (r - 12) * math.sin(t_)), fill=BROWN)
    L, w = r + 22, 13
    for ang, col in [(0, (60, 46, 26)), (90, (150, 122, 58)), (180, (60, 46, 26)), (270, (150, 122, 58))]:
        t_ = math.radians(ang - 90)
        tip = (cx + L * math.cos(t_), cy + L * math.sin(t_))
        l1 = (cx + w * math.cos(t_ - math.pi / 2), cy + w * math.sin(t_ - math.pi / 2)); l2 = (cx + w * math.cos(t_ + math.pi / 2), cy + w * math.sin(t_ + math.pi / 2))
        d.polygon([tip, l1, (cx, cy)], fill=col); d.polygon([tip, l2, (cx, cy)], fill=(201, 170, 96) if col[0] < 100 else (98, 78, 40))
    d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=(176, 140, 40), outline=(60, 46, 26))
    d.text((cx, cy - L - 22), 'N', font=serif(34), fill=(40, 34, 26), anchor='mm')
compass(165, 200)

# echelle 0-10-20-30 km
sx, sy = 40, 1640
for k in (0, 10, 20, 30):
    d.text(P_(sx + k * KM, sy - 24), f'{k} km' if k == 30 else str(k), font=mont(20, 450), fill=(50, 44, 36), anchor='mm')
x0 = P_(sx, sy)
d.rectangle([x0[0], x0[1], x0[0] + 30 * KM, x0[1] + 9], fill=BROWN)
d.rectangle([x0[0] + 10 * KM, x0[1] + 2, x0[0] + 20 * KM, x0[1] + 7], fill=(250, 246, 236))

# legende
lx0, ly0, lx1, ly1 = 760, 1318, 1592, 1690
bx0, by0 = P_(lx0, ly0); bx1, by1 = P_(lx1, ly1)
d.rectangle([bx0, by0, bx1, by1], fill=(246, 241, 230), outline=GOLD, width=4)
d.rectangle([bx0 + 8, by0 + 8, bx1 - 8, by1 - 8], outline=(214, 196, 140), width=1)
d.text((bx0 + 28, by0 + 46), 'Les régions de production', font=serif_i(38), fill=(40, 35, 28), anchor='lm')
fl = mont(18, 450)
for i, (nom, cs, col) in enumerate(REGIONS):
    c_, r_ = divmod(i, 3); x = bx0 + 28 + c_ * 400; y = by0 + 94 + r_ * 31
    d.rectangle([x, y - 11, x + 34, y + 11], fill=col, outline=tuple(int(v * .7) for v in col), width=1)
    d.text((x + 48, y), nom, font=fl, fill=(45, 40, 34), anchor='lm')
y = by0 + 94 + 3 * 31
x = bx0 + 28
pts = [(x + 17 + 11 * math.cos(math.radians(-90 + k * 36)) * (1 if k % 2 == 0 else .45), y + 11 * math.sin(math.radians(-90 + k * 36)) * (1 if k % 2 == 0 else .45)) for k in range(10)]
d.polygon(pts, fill=OR, outline=(80, 62, 36)); d.text((x + 48, y), 'Domaine des Tourelles', font=mont(18, 700), fill=(30, 26, 20), anchor='lm')
x = bx0 + 428
d.ellipse([x + 11, y - 6, x + 23, y + 6], fill=(128, 30, 50), outline=HALO, width=2); d.text((x + 48, y), 'Autres grands domaines', font=fl, fill=(45, 40, 34), anchor='lm')
notes = ['Le Liban n’a pas d’appellations légales : ces régions sont des zones de production',
         'usuelles, tracées par caza (district ; limites UNICEF / CDR Liban). La Bekaa donne',
         'l’essentiel des vins ; les cazas entiers dépassent les zones plantées.']
for i, t in enumerate(notes):
    d.text((bx0 + 28, by0 + 268 + i * 23), t, font=serif_i(18), fill=(95, 88, 76), anchor='lm')
d.text((OX + W - 10, OY + H + 22), 'Cazas UNICEF / CDR Liban · relief SRTM · fond Natural Earth · domaines OpenStreetMap', font=mont(17, 400), fill=(110, 102, 92), anchor='rm')

rapport('liban', os.path.join(OUT, 'liban-controle-etiquettes.json'), (OX, OY, OX + W, OY + H + 2))
page.save(os.path.join(OUT, 'liban.jpg'), quality=90, subsampling=0)
page.resize((720, 900), Image.LANCZOS).save(os.path.join(OUT, 'liban-mini.jpg'), quality=88)
print('ok')
