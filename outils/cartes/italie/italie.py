"""Carte « Les Vignobles d'Italie » — Cave Les Papa.
Sources : aires AOP EU_PDO (Candiago et al. 2022, CC0, d'apres eAmbrosia), relief SRTM (AWS Terrarium z8),
fond Natural Earth (domaine public). Python : numpy, OpenCV, Pillow. Sortie 1800x2250 + mini 720x900.
Lois des cartes : mer bleu pale, terre presque blanche, une couleur pastel par appellation (voisines differentes),
noms des DOCG ecrits sur la carte (jamais de numeros), DOC sans nom, index des DOCG par region."""
import json, math, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

DL = '/mnt/user-data/uploads/Downloads/'
HERE = os.path.dirname(os.path.abspath(__file__)); WORK = os.path.join(HERE, 'work'); OUT = os.path.join(HERE, 'out')
os.makedirs(OUT, exist_ok=True)
W, H = 1800, 2250
S = 186.0; LON0 = 6.0; LAT1 = 47.3; C = math.cos(math.radians(41.5))
def P(lon, lat): return ((lon - LON0) * S * C, (LAT1 - lat) * S)
def inv(x, y): return (LON0 + x / (S * C), LAT1 - y / S)

FR = DL + 'Fraunces.ttf'; FRI = DL + 'Fraunces-Italic.ttf'
def font(sz, it=False, wght=450):
    f = ImageFont.truetype(FRI if it else FR, sz)
    f.set_variation_by_axes([min(144, max(9, sz)), wght, 0, 0])
    return f

def hexc(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
INK = hexc('#2B2620'); OR = hexc('#8A6C00'); NOIR = hexc('#111111'); CREME = hexc('#F5EFE4')
MER = np.array(hexc('#D9EAF1'), np.float32); TERRE = np.array(hexc('#FBFAF6'), np.float32)
VOISIN = np.array(hexc('#EFEDE8'), np.float32)
# pastels (une par appellation, voisines differentes)
PAL = ['#F4B6B0', '#F7D59C', '#C9E2A8', '#A9D8D0', '#B9C8EE', '#D8BEE8', '#F3C2DA', '#E8D9A6', '#B5DDB6', '#F6C7A1', '#C6D3DD', '#E4B7C1']
PAL = [np.array(hexc(c), np.float32) for c in PAL]

fond = json.load(open(DL + 'fond-italie.json'))
zones = json.load(open(os.path.join(WORK, 'zones-it.json')))
meta = json.load(open(os.path.join(WORK, 'docg.json')))
DOCG = meta['docg']; NOMS = meta['noms']

def rings_of(geom):
    t = geom['type']; c = geom['coordinates']
    if t == 'Polygon': return [c]
    if t == 'MultiPolygon': return c
    return []
SH = 4  # sous-pixel cv2
def pts(r): return (np.array([P(x, y) for x, y in r]) * (1 << SH)).astype(np.int32)
def fill(mask, polys, val=255):
    for poly in polys:
        cv2.fillPoly(mask, [pts(r) for r in poly], val, cv2.LINE_AA, SH)

# ---------- relief ----------
print('relief…')
rel = cv2.imread(DL + 'relief-italie-z8-x132-141-y89-100.png', cv2.IMREAD_UNCHANGED).astype(np.float32)
elev = rel[:, :, 2] * 256 + rel[:, :, 1] + rel[:, :, 0] / 256 - 32768
xs, ys = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
lon = LON0 + xs / (S * C); lat = LAT1 - ys / S
mx = ((lon + 180) / 360 * 256 * 256 - 132 * 256).astype(np.float32)
la = np.radians(lat); my = ((1 - np.log(np.tan(la) + 1 / np.cos(la)) / np.pi) / 2 * 256 * 256 - 89 * 256).astype(np.float32)
z = cv2.remap(elev, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
del xs, ys, lon, lat, la, mx, my, rel, elev
z = np.maximum(z, 0)
px = 111320 / S
gx = cv2.Sobel(z, cv2.CV_32F, 1, 0, ksize=3) / (8 * px * C); gy = cv2.Sobel(z, cv2.CV_32F, 0, 1, ksize=3) / (8 * px)
ex = 2.0; az = math.radians(315); alt = math.radians(45)
slope = np.arctan(ex * np.hypot(gx, gy)); aspect = np.arctan2(-gx, gy)
shade = np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect - math.pi / 2 * 0)
shade = np.clip(shade, 0, 1); shade = shade / max(1e-3, math.sin(alt))  # 1 = plat
del gx, gy, slope, aspect

# ---------- terres ----------
land = np.zeros((H, W), np.uint8); ita = np.zeros((H, W), np.uint8)
for f in fond['pays']['features']:
    polys = rings_of(f['geometry'])
    fill(land, polys)
    if f['properties']['ISO_A2'] in ('IT',) : fill(ita, polys)
for f in fond['pays']['features']:
    if f['properties']['NAME'] in ('San Marino', 'Vatican'): fill(ita, rings_of(f['geometry']))
lake = np.zeros((H, W), np.uint8)
for f in fond['lacs']['features']: fill(lake, rings_of(f['geometry']))
landf = land.astype(np.float32) / 255; itaf = ita.astype(np.float32) / 255; lakef = lake.astype(np.float32) / 255
base = MER[None, None, :] * (1 - landf[..., None]) + (VOISIN * (1 - itaf[..., None]) + TERRE * itaf[..., None]) * landf[..., None]
# ombrage : multiplie sur la terre (plus doux hors d'Italie)
hs = np.clip(shade, 0.35, 1.25)
k = (0.55 * itaf + 0.40 * (1 - itaf)) * landf
mult = 1 + (hs - 1) * k
tint = np.array([0.97, 0.955, 0.93], np.float32)  # gris-beige dans les ombres
img = base * mult[..., None]
img = img * (1 - (1 - mult[..., None]).clip(0, 1) * (1 - tint))
img = img * (1 - lakef[..., None]) + MER * lakef[..., None]
# degrade de mer pres des cotes
dist = cv2.distanceTransform((255 - land), cv2.DIST_L2, 5)
glow = np.exp(-dist / 40)[..., None] * (1 - landf[..., None])
img = img * (1 - 0.35 * glow) + np.array(hexc('#EEF6F8'), np.float32) * 0.35 * glow
del dist, glow, base, mult, hs, k, z, shade

# ---------- aires ----------
print('aires…')
def area_px(k):
    s = 0
    for poly in zones[k]:
        for j, r in enumerate(poly):
            a = 0
            for i in range(len(r) - 1):
                (x1, y1), (x2, y2) = r[i], r[i + 1]; a += x1 * y2 - x2 * y1
            s += abs(a) / 2 * (1 if j == 0 else -1)
    return s * (111.32 ** 2) * math.cos(math.radians(42))
AREA = {k: area_px(k) for k in zones}
# Chianti Classico : l'aire du jeu de donnees reprend les communes du Chianti -> recadree sur la zone historique (a controler, loi 2)
CC_ZONE = [(11.13, 43.73), (11.33, 43.74), (11.45, 43.63), (11.55, 43.45), (11.47, 43.31), (11.30, 43.34), (11.15, 43.45), (11.09, 43.60), (11.13, 43.73)]
SEUIL_DOC = 3000  # km2 : au-dela, appellation "parapluie" (Sicilia, delle Venezie...) non coloriee
drawn = [k for k in zones if k in DOCG or AREA[k] < SEUIL_DOC]
masks = {}
for k in drawn:
    m = np.zeros((H, W), np.uint8); fill(m, zones[k])
    if DOCG.get(k, {}).get('nom') == 'Chianti Classico':
        c = np.zeros((H, W), np.uint8); fill(c, [[CC_ZONE]]); m = cv2.min(m, c)
    ys_, xs_ = np.nonzero(m > 127)
    if len(xs_) == 0: continue
    bb = (max(0, xs_.min() - 3), max(0, ys_.min() - 3), min(W, xs_.max() + 4), min(H, ys_.max() + 4))
    masks[k] = (bb, m[bb[1]:bb[3], bb[0]:bb[2]].copy())
drawn = [k for k in drawn if k in masks]
# voisinage (a 1/4) puis coloriage glouton
q = 4; small = {}
for k in drawn:
    (x0, y0, x1, y1), m = masks[k]
    s = np.zeros((H // q + 2, W // q + 2), np.uint8)
    mm = cv2.resize(m, ((x1 - x0 + q - 1) // q, (y1 - y0 + q - 1) // q), interpolation=cv2.INTER_AREA)
    mm = cv2.dilate((mm > 40).astype(np.uint8), np.ones((3, 3), np.uint8))
    s[y0 // q:y0 // q + mm.shape[0], x0 // q:x0 // q + mm.shape[1]] = mm[:s.shape[0] - y0 // q, :s.shape[1] - x0 // q]
    small[k] = s
nb = {k: set() for k in drawn}
bbs = {k: masks[k][0] for k in drawn}
for i, a in enumerate(drawn):
    for b in drawn[i + 1:]:
        A_, B_ = bbs[a], bbs[b]
        if A_[0] > B_[2] + 8 or B_[0] > A_[2] + 8 or A_[1] > B_[3] + 8 or B_[1] > A_[3] + 8: continue
        if (small[a] & small[b]).any(): nb[a].add(b); nb[b].add(a)
col = {}
for k in sorted(drawn, key=lambda k: (-(k in DOCG), -len(nb[k]))):
    used = {col[n] for n in nb[k] if n in col}
    free = [i for i in range(len(PAL)) if i not in used]
    free = free or list(range(len(PAL)))
    cnt = [sum(1 for v in col.values() if v == i) for i in range(len(PAL))]
    col[k] = min(free, key=lambda i: (cnt[i], i))
# rotation douce pour eviter que tout tombe sur la couleur 0
order = sorted(drawn, key=lambda k: -AREA[k])
def comp(k, alpha, darken=None):
    (x0, y0, x1, y1), m = masks[k]
    a = (m.astype(np.float32) / 255 * alpha)[..., None]
    c = PAL[col[k]]
    sub = img[y0:y1, x0:x1]
    sub[:] = sub * (1 - a) + c * a
    if darken is not None:
        e = cv2.morphologyEx(m, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)).astype(np.float32) / 255
        e = (e * darken)[..., None]
        sub[:] = sub * (1 - e) + (c * 0.62) * e
for k in order:
    if k not in DOCG: comp(k, 0.50)
for k in order:
    if k in DOCG: comp(k, 0.82, darken=0.9)

# ---------- regions (limites + noms) ----------
REG_IT = {'Apulia': 'Puglia', 'Sicily': 'Sicilia'}
rid = np.zeros((H, W), np.uint16); rnames = []
for f in fond['regions']['features']:
    r = REG_IT.get(f['properties']['region'], f['properties']['region'])
    if r not in rnames: rnames.append(r)
    m = np.zeros((H, W), np.uint8); fill(m, rings_of(f['geometry']))
    rid[m > 127] = rnames.index(r) + 1
edge = np.zeros((H, W), np.uint8)
for dy, dx in ((0, 1), (1, 0)):
    a = rid[:H - dy, :W - dx]; b = rid[dy:, dx:]
    e = (a != b) & (a > 0) & (b > 0)
    edge[:H - dy, :W - dx] |= e.astype(np.uint8)
edge = cv2.GaussianBlur(edge.astype(np.float32), (3, 3), 0.6)[..., None].clip(0, 1) * 0.55
img = img * (1 - edge) + np.array(hexc('#9A9183'), np.float32) * edge
# trait de cote
coast = cv2.morphologyEx(land, cv2.MORPH_GRADIENT, np.ones((2, 2), np.uint8)).astype(np.float32)[..., None] / 255 * 0.45
img = img * (1 - coast) + np.array(hexc('#8FAFC0'), np.float32) * coast

im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); del img
dr = ImageDraw.Draw(im)

# rivieres
for key, wdt in (('rivieres', 2), ('rivieres_europe', 1)):
    for f in fond[key]['features']:
        g = f['geometry']; ls = g['coordinates'] if g['type'] == 'MultiLineString' else [g['coordinates']]
        for l in ls:
            p = [P(x, y) for x, y in l]
            dr.line(p, fill=hexc('#8DB6CB'), width=wdt, joint='curve')

# ---------- habillage : zones reservees ----------
TITRE = (1130, 22, 1782, 318)
PANA = (18, 1650, 880, 2228)       # index, mer Tyrrhenienne / sud Sardaigne
PANB = (1392, 1770, 1782, 2228)    # index, mer Ionienne
boxes = [TITRE, PANA, PANB]
def inter(a, b): return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])

# villes
VILLES = ['Roma', 'Milano', 'Napoli', 'Torino', 'Firenze', 'Palermo', 'Genova', 'Bari', 'Bologna', 'Venezia', 'Verona', 'Cagliari', 'Catania', 'Perugia', 'Ancona', 'Pescara', 'Trento', 'Sassari', 'Reggio Calabria', 'Lecce', 'Potenza', 'Siena']
fV = font(17)
vpts = []
for f in fond['villes']['features']:
    p = f['properties']
    if p['ISO_A2'] == 'IT' and p['NAME_IT'] in VILLES:
        x, y = P(*f['geometry']['coordinates']); vpts.append((p['NAME_IT'], x, y))
for n, x, y in vpts:
    dr.ellipse((x - 4, y - 4, x + 4, y + 4), fill=CREME, outline=NOIR, width=2)
    boxes.append((x - 6, y - 6, x + 6, y + 6))

# noms de regions (capitales espacees, or fonce)
fR = font(22, wght=520)
def spaced(t): return ' '.join(t.upper())
rlab = {}
for i, r in enumerate(rnames):
    m = ((rid == i + 1).astype(np.uint8))
    d = cv2.distanceTransform(m, cv2.DIST_L2, 3)
    y, x = np.unravel_index(np.argmax(d), d.shape); rlab[r] = (x, y)
REG_POS = {  # ajustements a la main (lon, lat) pour degager les aires
    'Piemonte': (7.55, 44.45), "Valle d'Aosta": (7.35, 45.83), 'Lombardia': (9.95, 46.25), 'Trentino-Alto Adige': (11.35, 46.62),
    'Veneto': (12.05, 45.95), 'Friuli-Venezia Giulia': (12.9, 46.45), 'Liguria': (8.6, 44.0), 'Emilia-Romagna': (10.95, 44.35),
    'Toscana': (11.0, 43.05), 'Umbria': (12.6, 42.95), 'Marche': (13.05, 43.55), 'Lazio': (12.55, 42.1), 'Abruzzo': (13.95, 42.15),
    'Molise': (14.55, 41.62), 'Campania': (14.95, 40.75), 'Puglia': (16.4, 41.0), 'Basilicata': (16.05, 40.35), 'Calabria': (16.35, 39.25),
    'Sicilia': (14.1, 37.55), 'Sardegna': (9.0, 40.1)}
for r, (lo, la_) in REG_POS.items():
    x, y = P(lo, la_); t = spaced(r)
    bb = dr.textbbox((x, y), t, font=fR, anchor='mm')
    dr.text((x, y), t, font=fR, anchor='mm', fill=hexc('#A08F68'), stroke_width=2, stroke_fill=hexc('#FBFAF6'))
    boxes.append(bb)

# ---------- etiquettes DOCG ----------
print('etiquettes…')
fL = font(16, it=True, wght=560)
anch = {}
for k in DOCG:
    if k not in masks: continue
    (x0, y0, x1, y1), m = masks[k]
    d = cv2.distanceTransform((m > 127).astype(np.uint8), cv2.DIST_L2, 3)
    y, x = np.unravel_index(np.argmax(d), d.shape); anch[k] = (x0 + x, y0 + y)
docgmask = np.zeros((H, W), np.uint8)
for k in anch:
    (x0, y0, x1, y1), m = masks[k]; docgmask[y0:y1, x0:x1] = np.maximum(docgmask[y0:y1, x0:x1], m)
integ = cv2.integral((docgmask > 127).astype(np.uint8))
def covered(b):
    x0, y0, x1, y1 = [int(round(v)) for v in b]; x0 = max(0, x0); y0 = max(0, y0); x1 = min(W, x1); y1 = min(H, y1)
    if x1 <= x0 or y1 <= y0: return 0
    return integ[y1, x1] - integ[y0, x1] - integ[y1, x0] + integ[y0, x0]
def crowd(k): ax, ay = anch[k]; return sum(1 for j in anch if math.hypot(anch[j][0] - ax, anch[j][1] - ay) < 140)
placed = []
for k in sorted(anch, key=crowd, reverse=True):
    t = DOCG[k]['nom']; ax, ay = anch[k]
    tw = dr.textlength(t, font=fL); th = 18
    best = None
    for r in (0, 24, 40, 60, 85, 115, 150, 190, 235, 285, 340):
        for i in range(24 if r else 1):
            th_ = 2 * math.pi * i / 24
            cx, cy = ax + r * math.cos(th_) * 1.25, ay + r * math.sin(th_)
            b = (cx - tw / 2 - 3, cy - th / 2 - 1, cx + tw / 2 + 3, cy + th / 2 + 1)
            if b[0] < 6 or b[1] < 6 or b[2] > W - 6 or b[3] > H - 6: continue
            if any(inter(b, o) for o in boxes): continue
            # ne pas cacher les ancres des autres DOCG
            if any(b[0] - 4 < anch[j][0] < b[2] + 4 and b[1] - 4 < anch[j][1] < b[3] + 4 for j in anch if j != k): continue
            cost = r + 0.06 * covered(b)
            if best is None or cost < best[0]: best = (cost, b, r)
        if best and best[2] == r and r <= 40: break
    if best is None: print('  pas de place :', t); continue
    _, b, r = best
    boxes.append(b); placed.append((k, t, b, r))
for k, t, b, r in placed:
    ax, ay = anch[k]
    if r > 0:
        cx = min(max(ax, b[0]), b[2]); cy = min(max(ay, b[1]), b[3])
        dr.line((ax, ay, cx, cy), fill=hexc('#6E6352'), width=1)
        dr.ellipse((ax - 2.5, ay - 2.5, ax + 2.5, ay + 2.5), fill=INK)
    dr.text(((b[0] + b[2]) / 2, (b[1] + b[3]) / 2), t, font=fL, anchor='mm', fill=INK, stroke_width=3, stroke_fill=hexc('#FDFCF8'))

# villes (noms) apres les DOCG
for n, x, y in vpts:
    for dx, dy, anc in ((8, -2, 'ls'), (-8, -2, 'rs'), (8, 14, 'ls'), (-8, 14, 'rs'), (0, -9, 'ms'), (0, 22, 'ms')):
        bb = dr.textbbox((x + dx, y + dy), n, font=fV, anchor=anc)
        if not any(inter(bb, o) for o in boxes[3:] if not (o[0] > x - 7 and o[2] < x + 7 and o[1] > y - 7 and o[3] < y + 7)):
            break
    dr.text((x + dx, y + dy), n, font=fV, anchor=anc, fill=hexc('#4A4438'), stroke_width=2, stroke_fill=hexc('#FBFAF6'))
    boxes.append(bb)

# ---------- cartouche titre ----------
def panel(b, a=232):
    ov = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    d.rounded_rectangle(b, 6, fill=CREME + (a,), outline=OR + (255,), width=2)
    im.paste(Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB'))
panel(TITRE)
dr = ImageDraw.Draw(im)
x0, y0, x1, y1 = TITRE
dr.text(((x0 + x1) / 2, y0 + 62), "Les Vignobles d'Italie", font=font(54, wght=600), anchor='mm', fill=NOIR)
dr.text(((x0 + x1) / 2, y0 + 112), 'du Piémont à la Sicile', font=font(26, it=True), anchor='mm', fill=OR)
dr.line((x0 + 60, y0 + 140, x1 - 60, y0 + 140), fill=OR, width=1)
fl = font(17)
yy = y0 + 168
dr.rectangle((x0 + 40, yy - 9, x0 + 70, yy + 9), fill=tuple(int(v) for v in PAL[3]), outline=tuple(int(v * .62) for v in PAL[3]), width=2)
dr.text((x0 + 82, yy), 'DOCG : nom écrit sur la carte et liste en bas', font=fl, anchor='lm', fill=INK)
yy += 32
c = PAL[3] * 0.5 + TERRE * 0.5
dr.rectangle((x0 + 40, yy - 9, x0 + 70, yy + 9), fill=tuple(int(v) for v in c))
dr.text((x0 + 82, yy), 'DOC : aire teintée, sans nom', font=fl, anchor='lm', fill=INK)
yy += 32
dr.text((x0 + 40, yy), f'{len(placed)} DOCG · {len([k for k in zones if k not in DOCG])} DOC (aires tracées par commune)', font=font(15, it=True), anchor='lm', fill=hexc('#6E6352'))

# ---------- index des DOCG par region ----------
ORDRE = ['Piemonte', 'Lombardia', 'Veneto', 'Friuli-Venezia Giulia', 'Emilia-Romagna', 'Toscana', 'Umbria', 'Marche', 'Lazio', 'Abruzzo', 'Campania', 'Puglia', 'Basilicata', 'Sicilia', 'Sardegna']
lines = []
for reg in ORDRE:
    ks = sorted([k for k in DOCG if DOCG[k]['region'] == reg and k in masks], key=lambda k: DOCG[k]['nom'])
    if not ks: continue
    lines.append(('H', reg, None))
    for k in ks: lines.append(('E', DOCG[k]['nom'], k))
panel(PANA); panel(PANB)
dr = ImageDraw.Draw(im)
fH = font(15, wght=650); fE = font(15)
LH = 19.5
cols = [(PANA[0] + 18, PANA[1] + 44), (PANA[0] + 302, PANA[1] + 44), (PANA[0] + 586, PANA[1] + 44), (PANB[0] + 18, PANB[1] + 16)]
colw = [270, 270, 262, 360]
dr.text(((PANA[0] + PANA[2]) / 2, PANA[1] + 22), 'Les DOCG, région par région', font=font(24, wght=600), anchor='mm', fill=NOIR)
ci = 0; x, y = cols[0]
bottom = lambda ci: (PANA[3] if ci < 3 else PANB[3]) - 14
for i, (kind, t, k) in enumerate(lines):
    need = LH * (2 if kind == 'H' else 1)
    if y + need > bottom(ci) or (kind == 'H' and y + LH * 2.2 > bottom(ci)) or (kind == 'H' and t == 'Abruzzo' and ci < 3):
        ci += 1; x, y = cols[ci]
    if kind == 'H':
        if y > cols[ci][1] + 1: y += 4
        if t == 'Abruzzo': ci, (x, y) = 3, cols[3]
        dr.text((x, y), spaced(t) if len(t) < 12 else t.upper(), font=fH, anchor='lt', fill=OR); y += LH
    else:
        c = PAL[col[k]]
        dr.rectangle((x, y + 3, x + 16, y + 14), fill=tuple(int(v) for v in c), outline=tuple(int(v * .62) for v in c))
        f = fE; sz = 14
        while dr.textlength(t, font=f) > colw[ci] - 26 and sz > 12: sz -= 1; f = font(sz)
        dr.text((x + 24, y + 1), t, font=f, anchor='lt', fill=INK); y += LH
print('index : colonnes utilisees', ci + 1, 'derniere y', y)

# ---------- rose des vents et echelle ----------
def rose(cx, cy, r=42):
    dr.polygon([(cx, cy - r), (cx - 9, cy), (cx, cy + r), (cx + 9, cy)], fill=CREME, outline=NOIR)
    dr.polygon([(cx, cy - r), (cx + 9, cy), (cx, cy)], fill=NOIR)
    dr.polygon([(cx - r * .7, cy), (cx, cy - 7), (cx + r * .7, cy), (cx, cy + 7)], fill=CREME, outline=NOIR)
    dr.text((cx, cy - r - 6), 'N', font=font(20), anchor='ms', fill=NOIR)
rose(*P(16.8, 43.75))
sx, sy = P(10.6, 40.2); km = S / 111.32  # px par km (nord-sud)
seg = 25 * km
for i in range(4):
    dr.rectangle((sx + i * seg, sy, sx + (i + 1) * seg, sy + 7), fill=NOIR if i % 2 == 0 else CREME, outline=NOIR)
for i, v in enumerate((0, 25, 50, 75, 100)):
    dr.text((sx + i * seg, sy + 12), str(v) + (' km' if v == 100 else ''), font=font(13), anchor='mt', fill=INK)
dr.text((W - 12, H - 6), 'Aires AOP : EU_PDO, Candiago et al. 2022 (CC0, d’après eAmbrosia) · relief SRTM · fond Natural Earth · Cave Les Papa',
        font=font(12, it=True), anchor='rs', fill=hexc('#6E6352'))

im.save(os.path.join(OUT, 'italie.jpg'), quality=88)
im.resize((720, 900), Image.LANCZOS).save(os.path.join(OUT, 'italie-mini.jpg'), quality=88)
print('ok', len(placed), 'DOCG etiquetees')
