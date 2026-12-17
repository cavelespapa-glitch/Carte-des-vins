"""Carte « Les Vignobles d'Argentine » — Cave Les Papa.
Patron couleur et direction artistique : carte modèle de Julien (Chili-Argentine : terre ivoire, mer bleu pâle,
une famille pastel par grande région — Norte jaune-olive, Cuyo vert —, grands noms de régions en serif droit,
provinces en capitales espacées grises, rose des vents en haut à gauche) + corpus des cartes de la cave
(relief ombré, encart agrandi, index des appellations par région, cartouche crème à filet doré, Fraunces).
Sources : IG/DOC reconnues par l'INV (liste officielle) ; aires tracées par département (IGN Argentina, SIG 250,
via github.com/mgaitan/departamentos_argentina) ; IG de district = repères (OpenStreetMap / Nominatim) ;
relief NASA SRTM (AWS Terrain Tiles) ; fond Natural Earth. Python : numpy, OpenCV, Pillow."""
import json, math, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

DL = '/mnt/user-data/uploads/Downloads/'
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'out'); os.makedirs(OUT, exist_ok=True)
DEP = os.environ.get('DEP', '/tmp/da/departamentos-argentina.json')
FOND = os.path.join(HERE, 'work', 'fond-argentine.json')
W, H = 1800, 2250
FR = DL + 'Fraunces.ttf'; FRI = DL + 'Fraunces-Italic.ttf'
def font(sz, it=False, wght=450):
    f = ImageFont.truetype(FRI if it else FR, sz); f.set_variation_by_axes([min(144, max(9, sz)), wght, 0, 0]); return f
def hexc(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
INK = hexc('#2B2620'); OR = hexc('#8A6C00'); NOIR = hexc('#111111'); CREME = hexc('#F5EFE4')
MER = np.array(hexc('#D3E5EE'), np.float32); TERRE = np.array(hexc('#F7F1E1'), np.float32); VOISIN = np.array(hexc('#F3EFE6'), np.float32)
FAM = {  # familles de couleurs (modele) : aplat, variantes voisines
    'Norte': ['#ECE48F', '#E2D873', '#F1EAAE', '#D8CF6C'],
    'Cuyo': ['#BFE0A2', '#A4D28A', '#D2EABC', '#96C784', '#B3DAAE'],
    'Patagonia': ['#F0BDC9', '#E7A9BB', '#F5D0D8'],
    'Centro y Atlántico': ['#BBD3EE', '#A5C4E6', '#CFE0F2'],
}
fond = json.load(open(FOND))
deps = json.load(open(DEP))['features']
def norm(s):
    import unicodedata; return unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().upper().strip()
DEPS = {}
for f in deps:
    p = f['properties']; DEPS[(norm(p['provincia']), norm(p['departamento']))] = f['geometry']

# ---------- appellations : IG / DOC de l'INV, tracees par departement ----------
# (nom affiche, region, province, [departements], type)
IG = [
    ('Quebrada de Humahuaca', 'Norte', 'JUJUY', ['HUMAHUACA', 'TILCARA', 'TUMBAYA'], 'IG'),
    ('Cachi', 'Norte', 'SALTA', ['CACHI'], 'IG'),
    ('Molinos', 'Norte', 'SALTA', ['MOLINOS'], 'IG'),
    ('San Carlos', 'Norte', 'SALTA', ['SAN CARLOS'], 'IG'),
    ('Cafayate', 'Norte', 'SALTA', ['CAFAYATE'], 'IG'),
    ('Tafí', 'Norte', 'TUCUMAN', ['TAFI DEL VALLE'], 'IG'),
    ('Santa María', 'Norte', 'CATAMARCA', ['SANTA MARIA'], 'IG'),
    ('Belén', 'Norte', 'CATAMARCA', ['BELEN'], 'IG'),
    ('Tinogasta', 'Norte', 'CATAMARCA', ['TINOGASTA'], 'IG'),
    ('Pomán', 'Norte', 'CATAMARCA', ['POMAN'], 'IG'),
    ('Vinchina', 'Cuyo', 'LA RIOJA', ['VINCHINA'], 'IG'),
    ('Felipe Varela', 'Cuyo', 'LA RIOJA', ['CORONEL FELIPE VARELA'], 'IG'),
    ('General Lamadrid', 'Cuyo', 'LA RIOJA', ['GENERAL LAMADRID'], 'IG'),
    ('Famatina', 'Cuyo', 'LA RIOJA', ['FAMATINA'], 'IG'),
    ('Chilecito', 'Cuyo', 'LA RIOJA', ['CHILECITO'], 'IG'),
    ('San Blas de los Sauces', 'Cuyo', 'LA RIOJA', ['SAN BLAS DE LOS SAUCES'], 'IG'),
    ('Castro Barros', 'Cuyo', 'LA RIOJA', ['CASTRO BARROS'], 'IG'),
    ('Arauco', 'Cuyo', 'LA RIOJA', ['ARAUCO'], 'IG'),
    ('Sanagasta', 'Cuyo', 'LA RIOJA', ['SANAGASTA'], 'IG'),
    ('Iglesia', 'Cuyo', 'SAN JUAN', ['IGLESIA'], 'IG'),
    ('Jáchal', 'Cuyo', 'SAN JUAN', ['JACHAL'], 'IG'),
    ('Valle de Calingasta', 'Cuyo', 'SAN JUAN', ['CALINGASTA'], 'IG'),
    ('Ullum', 'Cuyo', 'SAN JUAN', ['ULLUM'], 'IG'),
    ('Valle de Zonda', 'Cuyo', 'SAN JUAN', ['ZONDA'], 'IG'),
    ('Valle del Tulum', 'Cuyo', 'SAN JUAN', ['CAPITAL', 'CHIMBAS', 'RAWSON', 'RIVADAVIA', 'SANTA LUCIA', 'POCITO', '9 DE JULIO', 'SAN MARTIN', 'ANGACO', 'ALBARDON', '25 DE MAYO'], 'IG'),
    ('Caucete', 'Cuyo', 'SAN JUAN', ['CAUCETE'], 'IG'),
    ('Sarmiento', 'Cuyo', 'SAN JUAN', ['SARMIENTO'], 'IG'),
    ('Valle Fértil', 'Cuyo', 'SAN JUAN', ['VALLE FERTIL'], 'IG'),
    ('Lavalle', 'Cuyo', 'MENDOZA', ['LAVALLE'], 'IG'),
    ('Las Heras', 'Cuyo', 'MENDOZA', ['LAS HERAS'], 'IG'),
    ('Godoy Cruz', 'Cuyo', 'MENDOZA', ['GODOY CRUZ'], 'IG'),
    ('Guaymallén', 'Cuyo', 'MENDOZA', ['GUAYMALLEN'], 'IG'),
    ('Luján de Cuyo', 'Cuyo', 'MENDOZA', ['LUJAN DE CUYO'], 'DOC'),
    ('Maipú', 'Cuyo', 'MENDOZA', ['MAIPU'], 'IG'),
    ('San Martín', 'Cuyo', 'MENDOZA', ['SAN MARTIN'], 'IG'),
    ('Junín', 'Cuyo', 'MENDOZA', ['JUNIN'], 'IG'),
    ('Rivadavia', 'Cuyo', 'MENDOZA', ['RIVADAVIA'], 'IG'),
    ('Santa Rosa', 'Cuyo', 'MENDOZA', ['SANTA ROSA'], 'IG'),
    ('La Paz', 'Cuyo', 'MENDOZA', ['LA PAZ'], 'IG'),
    ('Tupungato', 'Cuyo', 'MENDOZA', ['TUPUNGATO'], 'IG'),
    ('Tunuyán', 'Cuyo', 'MENDOZA', ['TUNUYAN'], 'IG'),
    ('San Carlos ', 'Cuyo', 'MENDOZA', ['SAN CARLOS'], 'IG'),
    ('San Rafael', 'Cuyo', 'MENDOZA', ['SAN RAFAEL'], 'DOC'),
    ('General Alvear', 'Cuyo', 'MENDOZA', ['GENERAL ALVEAR'], 'IG'),
    ('Añelo', 'Patagonia', 'NEUQUEN', ['ANELO'], 'IG'),
    ('Confluencia', 'Patagonia', 'NEUQUEN', ['CONFLUENCIA'], 'IG'),
    ('General Roca', 'Patagonia', 'RIO NEGRO', ['GENERAL ROCA'], 'IG'),
    ('Avellaneda', 'Patagonia', 'RIO NEGRO', ['AVELLANEDA'], 'IG'),
    ('General Conesa', 'Patagonia', 'RIO NEGRO', ['CONESA'], 'IG'),
    ('Pichimahuida', 'Patagonia', 'RIO NEGRO', ['PICHI MAHUIDA'], 'IG'),
    ('Trevelin', 'Patagonia', 'CHUBUT', ['FUTALEUFU'], 'IG'),
    ('Cruz del Eje', 'Centro y Atlántico', 'CORDOBA', ['CRUZ DEL EJE'], 'IG'),
    ('Colón', 'Centro y Atlántico', 'CORDOBA', ['COLON'], 'IG'),
    ('San Javier', 'Centro y Atlántico', 'CORDOBA', ['SAN JAVIER'], 'IG'),
    ('Victoria', 'Centro y Atlántico', 'ENTRE RIOS', ['VICTORIA'], 'IG'),
    ('Chapadmalal', 'Centro y Atlántico', 'BUENOS AIRES', ['GENERAL PUEYRREDON'], 'IG'),
    ('Villa Ventana', 'Centro y Atlántico', 'BUENOS AIRES', ['TORNQUIST'], 'IG'),
]
# IG de district : reperes (Nominatim / OSM ; Paraje Altamira et Pampa El Cepillo places au sud de La Consulta)
PTS = [
    ('Agrelo', 'Cuyo', -33.1185, -68.8859), ('Las Compuertas', 'Cuyo', -33.038, -68.9818), ('Lunlunta', 'Cuyo', -33.035, -68.8327),
    ('Russel', 'Cuyo', -33.0054, -68.7969), ('Barrancas', 'Cuyo', -33.0966, -68.7093), ('El Paraíso', 'Cuyo', -33.0518, -68.6804),
    ('Distrito Medrano', 'Cuyo', -33.1811, -68.6143), ('Reducción', 'Cuyo', -33.2023, -68.5979), ('La Consulta', 'Cuyo', -33.7363, -69.1181),
    ('Paraje Altamira', 'Cuyo', -33.79, -69.18), ('Pampa El Cepillo', 'Cuyo', -33.856, -69.125), ('Los Chacayes', 'Cuyo', -33.5908, -69.5634),
    ('San Pablo', 'Cuyo', -33.4576, -69.3023), ('Vista Flores', 'Cuyo', -33.6239, -69.1457),
    ('Barreal', 'Cuyo', -31.6447, -69.4722), ('Valle del Pedernal', 'Cuyo', -32.0676, -68.8066), ('Pozo de los Algarrobos', 'Cuyo', -31.6895, -68.2399),
    ('Valle de Chañarmuyo', 'Cuyo', -28.6032, -67.5833), ('Colonia Caroya', 'Centro y Atlántico', -31.0221, -64.0617),
]
DANS_ENCART = {'Luján de Cuyo', 'Maipú', 'Godoy Cruz', 'Guaymallén', 'San Martín', 'Junín', 'Rivadavia', 'Tupungato', 'Tunuyán', 'San Carlos '}
GROUPES = [  # grandes IG regionales : nom en italique espace, sans aplat
    ('Valles Calchaquíes', -66.25, -25.35), ('Valles del Famatina', -67.85, -28.75), ('Valle de Uco', -69.35, -33.62), ('Alto Valle del Río Negro', -67.6, -39.25)]

# ---------- rendu d'une vue (carte principale ou encart) ----------
def vue(ext, w, h, relief, tile, K=2):
    lon0, lat1, lon1, lat0 = ext   # ouest, nord, est, sud
    C = math.cos(math.radians((lat1 + lat0) / 2)); S = h / (lat1 - lat0)
    SR = S * K; WR, HR = w * K, h * K
    def PR(lon, lat): return ((lon - lon0) * SR * C, (lat1 - lat) * SR)
    def P(lon, lat): return ((lon - lon0) * S * C, (lat1 - lat) * S)
    SH = 4
    def pts(r): return (np.array([PR(x, y) for x, y in r]) * (1 << SH)).astype(np.int32)
    def polys(g):
        if g['type'] == 'Polygon': return [g['coordinates']]
        if g['type'] == 'MultiPolygon': return g['coordinates']
        return []
    def fill(m, g, v=255):
        for poly in polys(g): cv2.fillPoly(m, [pts(r) for r in poly], v, cv2.LINE_AA, SH)
    # relief (Terrarium, Mercator) -> projection plate
    z, tx0, ty0 = tile
    rel = cv2.imread(DL + relief, cv2.IMREAD_UNCHANGED).astype(np.float32)
    elev = rel[:, :, 2] * 256 + rel[:, :, 1] + rel[:, :, 0] / 256 - 32768; del rel
    xs, ys = np.meshgrid(np.arange(WR, dtype=np.float32), np.arange(HR, dtype=np.float32))
    lon = lon0 + xs / (SR * C); lat = lat1 - ys / SR
    n = 256 * 2 ** z
    mx = ((lon + 180) / 360 * n - tx0 * 256).astype(np.float32)
    la = np.radians(lat); my = ((1 - np.log(np.tan(la) + 1 / np.cos(la)) / np.pi) / 2 * n - ty0 * 256).astype(np.float32)
    zz = cv2.remap(elev, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); del xs, ys, lon, lat, la, mx, my, elev
    zz = np.maximum(zz, 0); px = 111320 / SR
    gx = cv2.Sobel(zz, cv2.CV_32F, 1, 0, ksize=3) / (8 * px * C); gy = cv2.Sobel(zz, cv2.CV_32F, 0, 1, ksize=3) / (8 * px)
    ex = 1.6 if K * S < 400 else 1.3
    slope = np.arctan(ex * np.hypot(gx, gy)); aspect = np.arctan2(-gx, gy)
    shade = (math.sin(math.radians(45)) * np.cos(slope) + math.cos(math.radians(45)) * np.sin(slope) * np.cos(math.radians(315) - aspect))
    shade = np.clip(shade / math.sin(math.radians(45)), 0.3, 1.25); del gx, gy, slope, aspect
    # terres
    land = np.zeros((HR, WR), np.uint8); arg = np.zeros((HR, WR), np.uint8)
    for f in fond['pays']['features']:
        fill(land, f['geometry'])
        if f['properties']['ISO_A2'] in ('AR', 'CL'): fill(arg, f['geometry'])
    lake = np.zeros((HR, WR), np.uint8)
    for f in fond['lacs']['features']: fill(lake, f['geometry'])
    lf = land.astype(np.float32)[..., None] / 255; af = arg.astype(np.float32)[..., None] / 255; kf = lake.astype(np.float32)[..., None] / 255
    img = MER * (1 - lf) + (VOISIN * (1 - af) + TERRE * af) * lf
    k = (0.5 * af + 0.35 * (1 - af)) * lf
    mult = 1 + (shade[..., None] - 1) * k
    img = img * mult
    img = img * (1 - kf) + MER * kf
    dist = cv2.distanceTransform(255 - land, cv2.DIST_L2, 5)
    glow = np.exp(-dist / (30 * K))[..., None] * (1 - lf)
    img = img * (1 - 0.4 * glow) + np.array(hexc('#EAF3F6'), np.float32) * 0.4 * glow
    del dist, glow, mult, shade, zz
    # aires
    masks = {}
    for nom, reg, prov, dl, typ in IG:
        m = np.zeros((HR, WR), np.uint8)
        for d in dl:
            g = DEPS.get((prov, d)) or DEPS.get((prov, norm(d)))
            if g is None: raise SystemExit(f'departement introuvable : {prov} / {d}')
            fill(m, g)
        ys_, xs_ = np.nonzero(m > 127)
        if len(xs_) == 0: continue
        bb = (max(0, xs_.min() - 3), max(0, ys_.min() - 3), min(WR, xs_.max() + 4), min(HR, ys_.max() + 4))
        masks[nom] = (bb, m[bb[1]:bb[3], bb[0]:bb[2]].copy())
    return dict(img=img, land=land, arg=arg, masks=masks, PR=PR, P=P, S=S, SR=SR, K=K, C=C, w=w, h=h, WR=WR, HR=HR, fill=fill, polys=polys, ext=ext)

def couleurs(V):
    """une teinte de la famille par appellation, jamais la meme pour deux voisines"""
    ks = list(V['masks']); q = 3 * V['K']; small = {}
    for kk in ks:
        (x0, y0, x1, y1), m = V['masks'][kk]
        s = np.zeros((V['HR'] // q + 2, V['WR'] // q + 2), np.uint8)
        mm = cv2.resize(m, ((x1 - x0 + q - 1) // q, (y1 - y0 + q - 1) // q), interpolation=cv2.INTER_AREA)
        mm = cv2.dilate((mm > 40).astype(np.uint8), np.ones((3, 3), np.uint8))
        s[y0 // q:y0 // q + mm.shape[0], x0 // q:x0 // q + mm.shape[1]] = mm[:s.shape[0] - y0 // q, :s.shape[1] - x0 // q]
        small[kk] = s
    reg = {i[0]: i[1] for i in IG}
    col = {}
    for kk in sorted(ks, key=lambda a: -int(small[a].sum())):
        used = {col[o] for o in ks if o in col and reg[o] == reg[kk] and (small[o] & small[kk]).any()}
        fam = FAM[reg[kk]]; free = [i for i in range(len(fam)) if i not in used] or list(range(len(fam)))
        cnt = [sum(1 for o in col if reg[o] == reg[kk] and col[o] == i) for i in range(len(fam))]
        col[kk] = min(free, key=lambda i: (cnt[i], i))
    return {kk: np.array(hexc(FAM[reg[kk]][col[kk]]), np.float32) for kk in ks}

def peindre(V, COL):
    img = V['img']
    for nom in sorted(V['masks'], key=lambda a: -int((V['masks'][a][1] > 127).sum())):
        (x0, y0, x1, y1), m = V['masks'][nom]; c = COL[nom]
        a = (m.astype(np.float32) / 255 * 0.80)[..., None]; sub = img[y0:y1, x0:x1]
        sub[:] = sub * (1 - a) + c * a
        e = cv2.morphologyEx(m, cv2.MORPH_GRADIENT, np.ones((2 * V['K'] + 1, 2 * V['K'] + 1), np.uint8)).astype(np.float32)[..., None] / 255 * 0.85
        sub[:] = sub * (1 - e) + (c * 0.66) * e
    # limites de provinces (pointille rose, modele) et frontieres
    K = V['K']; WR, HR = V['WR'], V['HR']
    pim = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(pim)
    def ligne(coords, fill, width, dash=None):
        p = [V['PR'](x, y) for x, y in coords]
        if not dash: d.line(p, fill=fill, width=width, joint='curve'); return
        on, off = dash; acc = 0; draw = True
        for (xa, ya), (xb, yb) in zip(p, p[1:]):
            L = math.hypot(xb - xa, yb - ya); t = 0
            while t < L:
                step = min((on if draw else off) - acc, L - t)
                if draw:
                    d.line((xa + (xb - xa) * t / L, ya + (yb - ya) * t / L, xa + (xb - xa) * (t + step) / L, ya + (yb - ya) * (t + step) / L), fill=fill, width=width)
                t += step; acc += step
                if acc >= (on if draw else off) - 1e-6: acc = 0; draw = not draw
    for f in fond['provinces']['features']:
        if f['properties']['iso_a2'] not in ('AR',): continue
        for poly in V['polys'](f['geometry']):
            ligne(poly[0], hexc('#C79AA3'), K + 1, dash=(5 * K, 4 * K))
    for f in fond['pays']['features']:
        for poly in V['polys'](f['geometry']):
            ligne(poly[0], hexc('#B98490'), 2 * K)
    for f in fond['rivieres']['features']:
        g = f['geometry']; ls = g['coordinates'] if g['type'] == 'MultiLineString' else [g['coordinates']]
        for l in ls:
            p = [V['PR'](x, y) for x, y in l]
            d.line(p, fill=hexc('#F4F7F6'), width=4 * K, joint='curve')
            d.line(p, fill=hexc('#7FAFC6'), width=max(2, int(1.4 * K)), joint='curve')
    return pim

def inter(a, b): return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])
def placer(dr, items, boxes, lim, fnt, radii, sx=1.3, obst=(), garde_filets=False):
    """items : [(cle, texte, (ax, ay))] ; place au plus pres, sans chevauchement"""
    out = []; anch = {k: a for k, t, a in items}
    def crowd(k): ax, ay = anch[k]; return sum(1 for j in anch if math.hypot(anch[j][0] - ax, anch[j][1] - ay) < 120)
    for k, t, (ax, ay) in sorted(items, key=lambda it: crowd(it[0]), reverse=True):
        tw = dr.textlength(t, font=fnt); th = fnt.size + 2; best = None
        for r in radii:
            for i in range(24 if r else 1):
                a = 2 * math.pi * i / 24; cx, cy = ax + r * math.cos(a) * sx, ay + r * math.sin(a)
                b = (cx - tw / 2 - 3, cy - th / 2 - 1, cx + tw / 2 + 3, cy + th / 2 + 1)
                if b[0] < lim[0] or b[1] < lim[1] or b[2] > lim[2] or b[3] > lim[3]: continue
                if any(inter(b, o) for o in boxes): continue
                if any(b[0] - 4 < anch[j][0] < b[2] + 4 and b[1] - 4 < anch[j][1] < b[3] + 4 for j in anch if j != k): continue
                if r > 0 and garde_filets:  # le filet de rappel ne doit traverser aucun autre nom
                    ex_ = min(max(ax, b[0]), b[2]); ey_ = min(max(ay, b[1]), b[3])
                    seg = [(ax + (ex_ - ax) * u / 12, ay + (ey_ - ay) * u / 12) for u in range(1, 12)]
                    if any(o[0] < px_ < o[2] and o[1] < py_ < o[3] for o in boxes for px_, py_ in seg): continue
                    if any(inter((min(ax, ex_), min(ay, ey_), max(ax, ex_) + 1, max(ay, ey_) + 1), pb) and any(pb[0] < px_ < pb[2] and pb[1] < py_ < pb[3] for px_, py_ in seg) for pb in []): continue
                c = r
                if best is None or c < best[0]: best = (c, b, r)
            if best and best[2] == r and r <= 30: break
        if best is None: print('  pas de place :', t); continue
        boxes.append(best[1]); out.append((k, t, best[1], best[2], (ax, ay)))
        if best[2] > 0 and garde_filets:
            bx = best[1]; ex_ = min(max(ax, bx[0]), bx[2]); ey_ = min(max(ay, bx[1]), bx[3])
            for u in range(1, 12):
                px_, py_ = ax + (ex_ - ax) * u / 12, ay + (ey_ - ay) * u / 12
                boxes.append((px_ - 1, py_ - 1, px_ + 1, py_ + 1))
    return out
def dessiner(dr, placed, fnt, halo=hexc('#FFFDF7')):
    for k, t, b, r, (ax, ay) in placed:
        if r > 0:
            cx = min(max(ax, b[0]), b[2]); cy = min(max(ay, b[1]), b[3])
            dr.line((ax, ay, cx, cy), fill=hexc('#6E6352'), width=1)
        dr.text(((b[0] + b[2]) / 2, (b[1] + b[3]) / 2), t, font=fnt, anchor='mm', fill=hexc('#1E1A14'), stroke_width=4, stroke_fill=halo)
def ancre(V, nom):
    (x0, y0, x1, y1), m = V['masks'][nom]
    mm = (m > 127).astype(np.uint8)
    # le bord de la vue compte comme une limite : l'ancre reste dans la partie visible de l'aire
    if x0 == 0: mm[:, 0] = 0
    if y0 == 0: mm[0, :] = 0
    if x1 >= V['WR']: mm[:, -1] = 0
    if y1 >= V['HR']: mm[-1, :] = 0
    d = cv2.distanceTransform(mm, cv2.DIST_L2, 3)
    y, x = np.unravel_index(np.argmax(d), d.shape); return ((x0 + x) / V['K'], (y0 + y) / V['K'])
def spaced(t, n=1): return (' ' * n).join(t.upper())

# ================= carte principale =================
EXT = (-76.0, -20.5, -50.0, -47.5)
print('carte principale…')
V = vue(EXT, W, H, 'relief-argentine-z7.png', (7, 37, 71))
COL = couleurs(V)
im2 = peindre(V, COL)
im = im2.resize((W, H), Image.LANCZOS); del im2
dr = ImageDraw.Draw(im); P = V['P']

# zones reservees
TITRE = (1150, 22, 1782, 262)
ENC_GEO = (-69.75, -32.6, -68.25, -34.15)
ENC = (936, 1688, 1380, 2232)
IDX = (1392, 1150, 1782, 2232)
boxes = [TITRE, ENC, IDX]
(fx0, fy0), (fx1, fy1) = P(ENC_GEO[0], ENC_GEO[1]), P(ENC_GEO[2], ENC_GEO[3])
boxes.append((fx0, fy0, fx1, fy1))

def panel(b, a=236):
    global im, dr
    ov = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    d.rounded_rectangle(b, 6, fill=CREME + (a,), outline=OR + (255,), width=2)
    im = Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB'); dr = ImageDraw.Draw(im)

# oceans, pays, provinces (gris espace, modele)
fO = font(19, wght=420)
for t, lo, la in (('Océano Pacífico', -74.2, -33.0), ('Océano Atlántico', -60.2, -40.3)):
    x, y = P(lo, la)
    for i, mot in enumerate(t.split()):
        bb = dr.textbbox((x, y + i * 28), spaced(mot, 1), font=fO, anchor='mm'); boxes.append(bb)
        dr.text((x, y + i * 28), spaced(mot, 1), font=fO, anchor='mm', fill=hexc('#6D97AE'))
fP = font(16, wght=460)
PAYS = [('CHILE', -71.2, -24.6), ('BOLIVIA', -64.6, -21.3), ('PARAGUAY', -56.9, -24.7), ('BRASIL', -53.2, -27.6), ('URUGUAY', -55.9, -32.7)]
for t, lo, la in PAYS:
    x, y = P(lo, la); bb = dr.textbbox((x, y), spaced(t, 2), font=font(20, wght=500), anchor='mm'); boxes.append(bb)
    dr.text((x, y), spaced(t, 2), font=font(20, wght=500), anchor='mm', fill=hexc('#7C746A'))
PROV = [('JUJUY', -66.2, -22.6), ('SALTA', -64.3, -24.0), ('TUCUMÁN', -64.6, -27.35), ('CATAMARCA', -66.8, -27.0), ('SANTIAGO DEL ESTERO', -63.3, -28.0),
        ('LA RIOJA', -66.6, -29.8), ('SAN JUAN', -68.0, -30.25), ('CÓRDOBA', -63.6, -32.3), ('SAN LUIS', -66.0, -33.4), ('MENDOZA', -67.7, -35.6),
        ('LA PAMPA', -65.6, -37.2), ('NEUQUÉN', -70.0, -38.2), ('RÍO NEGRO', -66.2, -40.6), ('CHUBUT', -68.6, -44.1), ('SANTA CRUZ', -69.8, -47.0),
        ('BUENOS AIRES', -60.3, -36.3), ('SANTA FE', -61.0, -30.3), ('ENTRE RÍOS', -59.4, -31.6), ('CHACO', -60.8, -26.2), ('FORMOSA', -59.9, -24.7),
        ('CORRIENTES', -58.0, -28.9), ('MISIONES', -54.7, -26.8)]
for t, lo, la in PROV:
    x, y = P(lo, la); bb = dr.textbbox((x, y), spaced(t), font=fP, anchor='mm'); boxes.append(bb)
    dr.text((x, y), spaced(t), font=fP, anchor='mm', fill=hexc('#7E766A'), stroke_width=3, stroke_fill=hexc('#F7F1E1'))

# grands noms de regions (serif droit, modele)
fG = font(44, wght=560)
for t, lo, la in (('Norte', -64.2, -25.55), ('Cuyo', -66.2, -31.6), ('Patagonia', -66.5, -42.4)):
    x, y = P(lo, la); bb = dr.textbbox((x, y), t, font=fG, anchor='mm'); boxes.append(bb)
    dr.text((x, y), t, font=fG, anchor='mm', fill=NOIR, stroke_width=3, stroke_fill=hexc('#F7F1E1'))
fGI = font(19, it=True, wght=520)
for t, lo, la in GROUPES:
    if t == 'Valle de Uco': continue
    x, y = P(lo, la); bb = dr.textbbox((x, y), t, font=fGI, anchor='mm'); boxes.append(bb)
    dr.text((x, y), t, font=fGI, anchor='mm', fill=hexc('#5E5340'), stroke_width=3, stroke_fill=hexc('#F7F1E1'))

# villes
VILLES = {'Buenos Aires', 'Córdoba', 'Rosario', 'Mendoza', 'Tucumán', 'Salta', 'San Juan', 'San Luis', 'Neuquén', 'La Rioja', 'Catamarca', 'Santiago',
          'Valparaíso', 'Mar del Plata', 'Bahía Blanca', 'San Salvador de Jujuy', 'Santa Rosa', 'Viedma', 'Montevideo', 'Asunción', 'Rawson', 'Santa Fe', 'Paraná'}
fV = font(17, wght=520); vp = []
for f in fond['villes']['features']:
    p = f['properties']
    if p['name'] in VILLES and p['adm0name'] in ('Argentina', 'Chile', 'Uruguay', 'Paraguay') and p['pop_max'] > 40000:
        if p['name'] in [v[0] for v in vp]: continue
        x, y = P(*f['geometry']['coordinates']); vp.append((p['name'], x, y))
for n, x, y in vp:
    dr.ellipse((x - 4, y - 4, x + 4, y + 4), fill=CREME, outline=NOIR, width=2); boxes.append((x - 6, y - 6, x + 6, y + 6))
for n, x, y in vp:
    nn = 'S. S. de Jujuy' if n == 'San Salvador de Jujuy' else n
    for dx, dy, anc in ((8, -1, 'ls'), (-8, -1, 'rs'), (8, 13, 'ls'), (-8, 13, 'rs'), (0, -8, 'ms'), (0, 21, 'ms')):
        bb = dr.textbbox((x + dx, y + dy), nn, font=fV, anchor=anc)
        if not any(inter(bb, o) for o in boxes): break
    else: continue
    dr.text((x + dx, y + dy), nn, font=fV, anchor=anc, fill=hexc('#2F2A22'), stroke_width=3, stroke_fill=hexc('#F7F1E1')); boxes.append(bb)

# reperes des IG de district hors encart
fL = font(18, it=True, wght=640)
def dans(lo, la, g): return g[0] <= lo <= g[2] and g[3] <= la <= g[1]
items = []
for nom, reg, la, lo in PTS:
    if dans(lo, la, ENC_GEO): continue
    x, y = P(lo, la); c = tuple(int(v * 0.55) for v in hexc(FAM[reg][1]))
    dr.ellipse((x - 4, y - 4, x + 4, y + 4), fill=hexc(FAM[reg][1]), outline=c, width=2); boxes.append((x - 5, y - 5, x + 5, y + 5))
    items.append(('p:' + nom, nom, (x, y)))
for nom, reg, prov, dl, typ in IG:
    if nom not in V['masks']: continue
    ax, ay = ancre(V, nom); lo = EXT[0] + ax / (V['S'] * V['C']); la = EXT[1] - ay / V['S']
    if dans(lo, la, ENC_GEO) or nom in DANS_ENCART: continue
    items.append((nom, nom.strip() + (' (DOC)' if typ == 'DOC' else ''), (ax, ay)))
placed = placer(dr, items, boxes, (6, 6, W - 6, H - 6), fL, (0, 20, 34, 50, 70, 95, 125, 160, 200, 245))
dessiner(dr, placed, fL)
dr.rectangle((fx0, fy0, fx1, fy1), outline=OR, width=2)
dr.text((fx1 + 5, fy1 + 3), 'voir l’encart', font=font(14, it=True), anchor='lt', fill=OR, stroke_width=2, stroke_fill=hexc('#F7F1E1'))

# ================= encart : Mendoza, Luján, Maipú et Valle de Uco =================
print('encart…')
ew, eh = 424, 446
V2 = vue((ENC_GEO[0], ENC_GEO[1], ENC_GEO[2], ENC_GEO[3]), ew, eh, 'relief-mendoza-z10.png', (10, 313, 609))
pe = peindre(V2, {k: COL[k] for k in V2['masks']}).resize((ew, eh), Image.LANCZOS)
panel(ENC)
dr.text(((ENC[0] + ENC[2]) / 2, ENC[1] + 20), 'Mendoza : Luján, Maipú et Valle de Uco', font=font(20, wght=620), anchor='mm', fill=NOIR)
mx0, my0 = ENC[0] + (ENC[2] - ENC[0] - ew) // 2, ENC[1] + 38
im.paste(pe, (mx0, my0)); dr = ImageDraw.Draw(im)
dr.rectangle((mx0 - 1, my0 - 1, mx0 + ew, my0 + eh), outline=hexc('#8A7F6A'), width=1)
P2 = V2['P']; bE = []
fLE = font(15, it=True, wght=640)
itE = []
for nom, reg, la, lo in PTS:
    if not dans(lo, la, ENC_GEO): continue
    x, y = P2(lo, la); x += mx0; y += my0
    c = tuple(int(v * 0.5) for v in hexc(FAM[reg][3]))
    dr.ellipse((x - 3.5, y - 3.5, x + 3.5, y + 3.5), fill=hexc('#7FB77E'), outline=c, width=1); bE.append((x - 4, y - 4, x + 4, y + 4))
    itE.append(('p:' + nom, nom, (x, y)))
for nom, reg, prov, dl, typ in IG:
    if nom not in V2['masks'] or prov != 'MENDOZA': continue
    ax, ay = ancre(V2, nom); ax += mx0; ay += my0
    if not (mx0 + 8 < ax < mx0 + ew - 8 and my0 + 8 < ay < my0 + eh - 8):
        print('  encart, ancre hors cadre :', nom, round(ax - mx0), round(ay - my0)); continue
    itE.append((nom, nom.strip() + (' (DOC)' if typ == 'DOC' else ''), (ax, ay)))
x, y = P2(-68.8458, -32.8895); x += mx0; y += my0   # Mendoza (ville)
dr.ellipse((x - 4, y - 4, x + 4, y + 4), fill=CREME, outline=NOIR, width=2); bE.append((x - 5, y - 5, x + 5, y + 5))
bb = dr.textbbox((x + 7, y - 2), 'Mendoza', font=font(14, wght=520), anchor='ls'); dr.text((x + 7, y - 2), 'Mendoza', font=font(14, wght=520), anchor='ls', fill=NOIR, stroke_width=2, stroke_fill=hexc('#F7F1E1')); bE.append(bb)
x, y = P2(-69.38, -33.42); x += mx0; y += my0
t = 'V a l l e   d e   U c o'; bb = dr.textbbox((x, y), t, font=font(15, it=True, wght=560), anchor='mm'); bE.append(bb)
dr.text((x, y), t, font=font(15, it=True, wght=560), anchor='mm', fill=hexc('#5E5340'), stroke_width=3, stroke_fill=hexc('#F7F1E1'))
bE.append((mx0, my0 + eh + 6, mx0 + 120, my0 + eh + 24))
# Paraje Altamira (au nord) et Pampa El Cepillo (au sud) sont voisins : noms poses a la main, l'un au-dessus a gauche, l'autre dessous
_fix = [i for i in itE if i[0] in ('p:Pampa El Cepillo', 'p:Paraje Altamira')]
itE = [i for i in itE if i not in _fix]
pre = []
for k_, t_, (ax_, ay_) in _fix:
    tw_ = dr.textlength(t_, font=fLE)
    b_ = (ax_ - 12 - tw_, ay_ - 17, ax_ - 6, ay_) if 'Paraje' in k_ else (ax_ - tw_ / 2 - 3, ay_ + 7, ax_ + tw_ / 2 + 3, ay_ + 24)
    bE.append(b_); pre.append((k_, t_, b_, 1, (ax_, ay_)))
pE = pre + placer(dr, itE, bE, (ENC[0] + 4, my0 + 2, ENC[2] - 4, ENC[3] - 4), fLE, (0, 16, 28, 42, 58, 76, 96, 120, 150, 185), sx=1.5, garde_filets=False)
dessiner(dr, pE, fLE)
sk = V2['S'] / 111.32; ex_, ey_ = mx0 + 6, my0 + eh + 12
for i in range(2): dr.rectangle((ex_ + i * 10 * sk, ey_, ex_ + (i + 1) * 10 * sk, ey_ + 5), fill=NOIR if i == 0 else CREME, outline=NOIR)
dr.text((ex_ + 20 * sk + 6, ey_ + 3), '20 km', font=font(12), anchor='lm', fill=INK)

# ================= cartouche titre =================
panel(TITRE)
x0, y0, x1, y1 = TITRE
dr.text(((x0 + x1) / 2, y0 + 60), "Les Vignobles d'Argentine", font=font(48, wght=600), anchor='mm', fill=NOIR)
dr.text(((x0 + x1) / 2, y0 + 106), 'de la Quebrada de Humahuaca à la Patagonie', font=font(22, it=True), anchor='mm', fill=OR)
dr.line((x0 + 60, y0 + 132, x1 - 60, y0 + 132), fill=OR, width=1)
yy = y0 + 160; fl = font(16)
for i, (reg, lab) in enumerate((('Norte', 'Norte'), ('Cuyo', 'Cuyo'), ('Patagonia', 'Patagonia'), ('Centro y Atlántico', 'Centre et Atlantique'))):
    xx = x0 + 40 + (i % 2) * 300; y_ = yy + (i // 2) * 28
    c = hexc(FAM[reg][0]); dr.rectangle((xx, y_ - 8, xx + 26, y_ + 8), fill=c, outline=tuple(int(v * .66) for v in c), width=2)
    dr.text((xx + 36, y_), lab, font=fl, anchor='lm', fill=INK)
dr.text(((x0 + x1) / 2, yy + 66), 'IG et DOC reconnues par l’INV · aires tracées par département', font=font(14, it=True), anchor='mm', fill=hexc('#6E6352'))

# ================= index des appellations =================
panel(IDX)
dr.text(((IDX[0] + IDX[2]) / 2, IDX[1] + 24), 'Les appellations', font=font(24, wght=600), anchor='mm', fill=NOIR)
dr.text(((IDX[0] + IDX[2]) / 2, IDX[1] + 50), 'IG, sauf mention DOC ;     IG de district', font=font(13, it=True), anchor='mm', fill=hexc('#6E6352'))
_tw = dr.textlength('IG, sauf mention DOC ;     IG de district', font=font(13, it=True)); _px = (IDX[0] + IDX[2]) / 2 - _tw / 2 + dr.textlength('IG, sauf mention DOC ;  ', font=font(13, it=True)) + 4
dr.ellipse((_px - 3.5, IDX[1] + 46.5, _px + 3.5, IDX[1] + 53.5), fill=hexc('#7FB77E'), outline=hexc('#3F6B3E'))
x, y = IDX[0] + 16, IDX[1] + 74; LH = 19; fH = font(15, wght=700); fE = font(15, wght=480)
col2 = IDX[0] + 200
lignes = []
for reg in ('Norte', 'Cuyo', 'Patagonia', 'Centro y Atlántico'):
    lignes.append(('H', reg if reg != 'Centro y Atlántico' else 'Centre et Atlantique', reg))
    provs = []
    for nom, r, prov, dl, typ in IG:
        if r == reg and prov not in provs: provs.append(prov)
    for prov in provs:
        lignes.append(('P', prov.title().replace('Rio', 'Río').replace('Tucuman', 'Tucumán').replace('Neuquen', 'Neuquén').replace('Cordoba', 'Córdoba').replace('Entre Rios', 'Entre Ríos'), reg))
        for nom, r, pv, dl, typ in IG:
            if r == reg and pv == prov: lignes.append(('E', nom.strip() + (' (DOC)' if typ == 'DOC' else ''), nom))
        for nom, r2, la, lo in PTS:
            pv = {'Barreal': 'SAN JUAN', 'Valle del Pedernal': 'SAN JUAN', 'Pozo de los Algarrobos': 'SAN JUAN', 'Valle de Chañarmuyo': 'LA RIOJA', 'Colonia Caroya': 'CORDOBA'}.get(nom, 'MENDOZA')
            if r2 == reg and pv == prov: lignes.append(('D', nom, None))
cx = x; top = y; lastP = None
for kind, t, ref in lignes:
    if kind == 'P': lastP = t
    if y + LH > IDX[3] - 10:
        cx = col2; y = top
        if kind in ('E', 'D') and lastP:
            dr.text((cx, y), lastP + ' (suite)', font=font(13, it=True, wght=520), anchor='lt', fill=hexc('#6E6352')); y += LH - 1
    if kind == 'H':
        if y > top: y += 4
        dr.text((cx, y), spaced(t) if len(t) < 12 else t.upper(), font=fH if len(t) < 12 else font(13, wght=700), anchor='lt', fill=OR); y += LH
    elif kind == 'P':
        dr.text((cx, y), t, font=font(13, it=True, wght=520), anchor='lt', fill=hexc('#6E6352')); y += LH - 1
    elif kind == 'E':
        c = COL.get(ref); c = tuple(int(v) for v in c) if c is not None else (220, 220, 220)
        dr.rectangle((cx + 4, y + 3, cx + 18, y + 13), fill=c, outline=tuple(int(v * .66) for v in c))
        f = fE; sz = 14
        while dr.textlength(t, font=f) > 160 and sz > 12: sz -= 1; f = font(sz, wght=480)
        dr.text((cx + 24, y + 1), t, font=f, anchor='lt', fill=INK); y += LH
    else:
        dr.ellipse((cx + 8, y + 5, cx + 15, y + 12), fill=hexc('#7FB77E'), outline=hexc('#3F6B3E'))
        dr.text((cx + 24, y + 1), t, font=font(14, it=True, wght=520), anchor='lt', fill=INK); y += LH
_fn = font(12, it=True); _lines = []
for t_ in ('Valle del Tulum regroupe 11 IG départementales de San Juan.', 'Luján de Cuyo et San Rafael sont IG et DOC.', 'IG provinciales et régionales (Cuyo, Patagonia…) non tracées.'):
    cur = '* '
    for w_ in t_.split():
        if dr.textlength(cur + w_, font=_fn) > IDX[2] - col2 - 10: _lines.append(cur.rstrip()); cur = '   '
        cur += w_ + ' '
    _lines.append(cur.rstrip())
for i_, l_ in enumerate(_lines):
    dr.text((col2, IDX[3] - 12 - (len(_lines) - i_) * 15), l_, font=_fn, anchor='lt', fill=hexc('#6E6352'))
print('index : derniere y', y, 'colonne', 'droite' if cx == col2 else 'gauche')

# ================= rose des vents (haut gauche, modele) et echelle =================
def rose(cx, cy, r=58):
    dr.ellipse((cx - r * .78, cy - r * .78, cx + r * .78, cy + r * .78), outline=OR, width=2)
    dr.ellipse((cx - r * .70, cy - r * .70, cx + r * .70, cy + r * .70), outline=OR, width=1)
    for k in range(8):
        a = k * math.pi / 4; L = r if k % 2 == 0 else r * .55
        tip = (cx + L * math.sin(a), cy - L * math.cos(a)); l = (cx + 8 * math.sin(a - math.pi / 2), cy - 8 * math.cos(a - math.pi / 2)); rr = (cx + 8 * math.sin(a + math.pi / 2), cy - 8 * math.cos(a + math.pi / 2))
        dr.polygon([tip, l, (cx, cy)], fill=OR if k % 2 == 0 else hexc('#C9A93C')); dr.polygon([tip, rr, (cx, cy)], fill=CREME, outline=OR)
    dr.ellipse((cx - 5, cy - 5, cx + 5, cy + 5), fill=NOIR)
    dr.text((cx, cy - r - 6), 'N', font=font(20, wght=600), anchor='ms', fill=NOIR)
rcx, rcy = P(-74.4, -21.6); rose(rcx, rcy + 20)
sx, sy = P(-75.4, -45.6); km = V['S'] / 111.32; seg = 100 * km
for i in range(3): dr.rectangle((sx + i * seg, sy, sx + (i + 1) * seg, sy + 7), fill=NOIR if i % 2 == 0 else CREME, outline=NOIR)
for i, v in enumerate((0, 100, 200, 300)): dr.text((sx + i * seg, sy + 12), str(v) + (' km' if v == 300 else ''), font=font(13), anchor='mt', fill=INK)
dr.text((12, H - 8), 'Aires IG/DOC : INV (liste officielle), tracées par département (IGN Argentina) · repères de district : OpenStreetMap · relief SRTM · fond Natural Earth · Cave Les Papa',
        font=font(12, it=True), anchor='ls', fill=hexc('#5E5446'), stroke_width=2, stroke_fill=hexc('#F7F1E1'))

allb = [b for k, t, b, r, a in placed] + [b for k, t, b, r, a in pE]
chev = [(placed[i][1], placed[j][1]) for i in range(len(placed)) for j in range(i + 1, len(placed)) if inter(placed[i][2], placed[j][2])]
chev += [(pE[i][1], pE[j][1]) for i in range(len(pE)) for j in range(i + 1, len(pE)) if inter(pE[i][2], pE[j][2])]
print('controle : chevauchements entre noms =', chev)
print('encart :', len(pE)); print('reperes sans nom :', [n for n, *_ in PTS if 'p:' + n not in {k for k, t, b, r, a in placed + pE}])
manq = [n for n, *_ in IG if n not in {k for k, t, b, r, a in placed + pE}]
print('IG sans nom sur la carte :', manq)
im.save(os.path.join(OUT, 'argentine.jpg'), quality=88)
im.resize((720, 900), Image.LANCZOS).save(os.path.join(OUT, 'argentine-mini.jpg'), quality=88)
print('ok', len(placed), 'noms sur la carte,', len(pE), 'dans l’encart')
