"""Ajoute les domaines de la cave (fiabilite 9/9) sur la carte d'Espagne deja publiee.
Le script d'origine de la carte n'est pas dans le depot : on part de l'image publiee (espagne-base.jpg) et on la
georeference par ses points de villes (projection plate, ajustement lineaire, ecart moyen < 2 px).
Etoile doree + nom du domaine seul, en gras."""
import math, os, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
BASE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'espagne-base.jpg')
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, 'espagne.jpg')
# georeference (12 villes : Saint-Jacques, Logrono, Valladolid, Saragosse, Barcelone, Porto, Madrid, Palma, Valence, Lisbonne, Murcie, Seville)
def X(lon): return 114.21187543 * lon + 1193.28262889
def Y(lat): return -149.02957293 * lat + 6924.27711904
FD = '/usr/share/fonts/truetype/liberation/'
fB = ImageFont.truetype(FD + 'LiberationSerif-BoldItalic.ttf', 19)
fL = ImageFont.truetype(FD + 'LiberationSerif-Italic.ttf', 16)
INK = (30, 24, 12); HALO = (250, 246, 236); OR = (201, 162, 39); BR = (74, 54, 8)
# (nom, lat, lon, position du nom (x, y, ancre))  — fiabilite 9 (voir module cartes-vignobles)
DOM = [
    ('Viñedos de Páganos', 42.55596, -2.60273, (820, 570, 'rm')),
    ('Bodegas Roda', 42.58519, -2.84669, (820, 546, 'rm')),
    ('Telmo Rodríguez', 42.54706, -2.50731, (820, 594, 'rm')),   # Calle El Monte s/n, Lanciego ; Plus Code GFWV+R3 Lanciego
    ('Bodegas Montecillo', 42.44199, -2.57137, (820, 618, 'rm')),
    ('Artuke', 42.52956, -2.68156, (820, 642, 'rm')),   # Baños de Ebro ; Plus Code G8H9+R9 Baños de Ebro/Mañueta
    ('Bodegas Borsao', 41.83206, -1.52724, (1030, 738, 'lm')),
    ('Acústic Celler', 41.12681, 0.79631, (1404, 842, 'lm')),   # Ctra TV-3002 km 3, Marçà ; Plus Code 4QGW+PG Marçà
    ('Teso La Monja', 41.45519, -5.44681, (528, 706, 'rm')),   # cadastre Pol. 1 Parc. 1416 Valdefinjas + Plus Code FH43+37 (ecart 23 m)
]
import itertools
GRAPPE = [i for i, dm in enumerate(DOM) if dm[3][0] == 820]
rangs = [540 + 24 * k for k in range(len(GRAPPE))]
def coupe(p1, p2):
    (h1, x1, y1), (h2, x2, y2) = p1, p2
    xm = min(x1, x2)
    ya = h1 + (y1 - h1) * (xm - 820) / (x1 - 820); yb = h2 + (y2 - h2) * (xm - 820) / (x2 - 820)
    return (h1 - h2) * (ya - yb) < 0
best = None
for perm in itertools.permutations(GRAPPE):
    segs = [(rangs[k], X(DOM[i][2]), Y(DOM[i][1])) for k, i in enumerate(perm)]
    n = sum(coupe(segs[a_], segs[b_]) for a_ in range(len(segs)) for b_ in range(a_ + 1, len(segs)))
    L = sum(math.hypot(sx - 820, sy - h) for h, sx, sy in segs)
    if best is None or (n, L) < best[0]: best = ((n, L), perm)
print('filets croises dans la grappe de Rioja :', best[0][0])
for k, i in enumerate(best[1]):
    nom, la, lo, (tx, ty, anc) = DOM[i]; DOM[i] = (nom, la, lo, (812, rangs[k], anc))
im = Image.open(BASE).convert('RGB'); d = ImageDraw.Draw(im)
def etoile(cx, cy, r=8):
    pts = [(cx + r * (1 if k % 2 == 0 else .45) * math.cos(math.radians(-90 + 36 * k)), cy + r * (1 if k % 2 == 0 else .45) * math.sin(math.radians(-90 + 36 * k))) for k in range(10)]
    d.polygon(pts, fill=OR, outline=BR)
boites = []
for nom, la, lo, (tx, ty, anc) in DOM:
    x, y = X(lo), Y(la)
    b = d.textbbox((tx, ty), nom, font=fB, anchor=anc)
    ex = b[2] + 2 if anc == 'rm' else b[0] - 2
    d.line((x, y, ex, ty), fill=BR, width=1)
    boites.append(b)
for nom, la, lo, (tx, ty, anc) in DOM:
    etoile(X(lo), Y(la), 6 if tx == 812 else 8)
for nom, la, lo, (tx, ty, anc) in DOM:
    d.text((tx, ty), nom, font=fB, anchor=anc, fill=INK, stroke_width=3, stroke_fill=HALO)
# legende (sous les notes de l'index)
noms = [n for n, *_ in DOM]; moitie = 3
etoile(1196, 2159, 8)   # en fin des deux lignes de notes de l'index
d.text((1210, 2159), 'Nos domaines : ' + ', '.join(noms[:moitie]) + ',', font=fL, anchor='lm', fill=(95, 88, 76))
d.text((1026, 2185), ', '.join(noms[moitie:]), font=fL, anchor='lm', fill=(95, 88, 76))
ch = [(boites[i], boites[j]) for i in range(len(boites)) for j in range(i + 1, len(boites)) if not (boites[i][2] <= boites[j][0] or boites[j][2] <= boites[i][0] or boites[i][3] <= boites[j][1] or boites[j][3] <= boites[i][1])]
print('chevauchements entre noms :', len(ch))
im.save(OUT, quality=90, subsampling=0)
im.resize((720, 900), Image.LANCZOS).save(OUT.replace('.jpg', '-mini.jpg'), quality=88)
print('ok')
