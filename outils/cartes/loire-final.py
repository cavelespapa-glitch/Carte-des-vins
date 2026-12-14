import math, numpy as np
from PIL import Image, ImageDraw, ImageFont

L0, L1, T, B = -2.40, 3.50, 49.61, 45.42
W, H = 1620, 1702
OX, OY = 113, 458
def X(lon): return (lon - L0) / (L1 - L0) * W
def Y(lat): return (T - lat) / (T - B) * H
KM = W / ((L1 - L0) * 111.32 * math.cos(math.radians((T + B) / 2)))

FD = '/usr/share/fonts/truetype/'
SERIF = FD + 'liberation/LiberationSerif-Regular.ttf'
SERIF_I = FD + 'liberation/LiberationSerif-Italic.ttf'
MONT = FD + 'google-fonts/ofl/montserrat/Montserrat[wght].ttf'
def serif(s): return ImageFont.truetype(SERIF, s)
def serif_i(s): return ImageFont.truetype(SERIF_I, s)
def mont(s, w=500):
    f = ImageFont.truetype(MONT, s)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f

INK = (34, 30, 24); GREY = (105, 98, 88); TEAL = (70, 132, 132); HALO = (246, 242, 232)
GOLD = (128, 108, 50); BROWN = (80, 62, 36)

# ---------- page from template ----------
page = Image.open('/tmp/cave/carte-des-vins/cartes/languedoc.jpg').convert('RGB')
P = np.asarray(page).copy()
band = P[368:400, 60:1740].copy()
for y0 in range(232, 372, 32):
    h = min(32, 372 - y0)
    P[y0:y0 + h, 60:1740] = band[:h]
mp = np.load('/tmp/lo/map.npy').clip(0, 255).astype(np.uint8)
P[OY:OY + H, OX:OX + W] = mp
P[OY + H, OX:OX + W] = mp[-1]
page = Image.fromarray(P)
d = ImageDraw.Draw(page)
import sys; sys.path.insert(0, '/tmp/data'); from etiquettes import suivre, rapport; suivre(d)

# title
d.text((900, 272), 'Le Val de Loire', font=serif(104), fill=(40, 35, 28), anchor='mm')
d.text((900, 349), 'Carte de la cave des Papa · du Pays nantais aux collines du Sancerrois', font=serif_i(31),
       fill=(92, 84, 72), anchor='mm')

# ---------- map overlay (drawn on page with offset) ----------
def P_(x, y): return (OX + x, OY + y)

def halo_text(xy, text, font, fill=INK, anchor='mm', halo=HALO, sw=3, spacing=4, align='center'):
    d.multiline_text(P_(*xy), text, font=font, fill=fill, anchor=anchor, stroke_width=sw, stroke_fill=halo,
                     spacing=spacing, align=align)

def spaced(text, n):
    return (' ' if n else '').join(text) if n else text

def leader(a, b):
    d.line([P_(*a), P_(*b)], fill=(40, 36, 30), width=2)
    x, y = P_(*a); d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(30, 26, 20))

def city(lon, lat, name, side='r', pref=False, dx=0, dy=0, small=False):
    x, y = X(lon), Y(lat); cx, cy = P_(x, y)
    if pref:
        d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=HALO, outline=(30, 26, 20), width=2)
        d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=(30, 26, 20))
    else:
        d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=HALO)
        d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=(30, 26, 20))
    if small:
        f = serif_i(21); txt = name
    else:
        f = mont(19, 500); txt = ' '.join(name.upper())
    off = 16
    if side == 'r': pos, anc = (x + off + dx, y + dy), 'lm'
    elif side == 'l': pos, anc = (x - off + dx, y + dy), 'rm'
    elif side == 'b': pos, anc = (x + dx, y + 22 + dy), 'mm'
    else: pos, anc = (x + dx, y - 22 + dy), 'mm'
    halo_text(pos, txt, f, anc and INK, anchor=anc, sw=3)



# grandes régions (comme la carte modèle)
for (lon, lat, t, s) in [(-1.75, 47.80, 'Pays nantais', 40), (-0.80, 47.98, 'Anjou\n& Saumur', 40), (0.95, 47.05, 'Touraine', 40),
                         (2.55, 47.62, 'Centre', 40), (-1.25, 46.35, 'Fiefs Vendéens', 32), (2.25, 45.62, 'Auvergne', 34)]:
    halo_text((X(lon), Y(lat)), t, serif(s), fill=(52, 46, 38), sw=3)
for (lon, lat, t, s) in [(-1.2, 48.55, 'Bretagne', 26), (-0.6, 48.90, 'Normandie', 26), (1.6, 48.35, 'Beauce', 26),
                         (2.05, 46.25, 'Berry', 24), (0.9, 45.75, 'Limousin', 24), (1.9, 47.45, 'Sologne', 24)]:
    halo_text((X(lon), Y(lat)), t, serif_i(s), fill=GREY, sw=2)
for (lon, lat, t) in [(-0.95, 47.30, 'Loire'), (1.55, 47.22, 'Cher'), (0.55, 46.85, 'Vienne'), (3.32, 46.70, 'Allier'),
                      (-0.05, 47.72, 'Sarthe')]:
    halo_text((X(lon), Y(lat)), t, serif_i(22), fill=TEAL, sw=2)
halo_text((X(-2.05), Y(45.75)), 'O C É A N\nA T L A N T I Q U E', serif(24), fill=TEAL, sw=0)
halo_text((X(-1.6), Y(49.45)), 'M  A  N  C  H  E', serif(24), fill=TEAL, sw=0)

for (lon, lat, n, side, pref, dx, dy) in [
    (-1.5536, 47.2184, 'Nantes', 'b', True, 0, 0), (-0.5632, 47.4784, 'Angers', 't', True, 0, -4),
    (0.6848, 47.3941, 'Tours', 't', True, 0, 0), (1.3359, 47.5861, 'Blois', 't', True, 0, 0), (1.9093, 47.9030, 'Orléans', 't', True, 0, -4),
    (2.3984, 47.0810, 'Bourges', 'l', True, 0, -6), (3.1590, 46.9908, 'Nevers', 'b', True, 0, 0),
    (1.0656, 47.7929, 'Vendôme', 'r', False, 0, 0), (0.1996, 48.0061, 'Le Mans', 'l', True, 0, 0), (0.3404, 46.5802, 'Poitiers', 'r', True, 0, 0),
    (-1.4260, 46.6705, 'La Roche-sur-Yon', 'r', True, 0, 0), (-0.8790, 47.0600, 'Cholet', 'b', False, 0, 0), 
    (3.0870, 45.7790, 'Clermont-Fd', 'l', True, 0, 0), (3.3330, 46.5660, 'Moulins', 'l', True, 0, 0),
    (1.6900, 46.8100, 'Châteauroux', 'r', True, 0, 0), (-2.2137, 47.2735, 'St-Nazaire', 'r', False, 0, -18), (-1.6778, 48.1173, 'Rennes', 'r', True, 0, 0),
    (-0.4592, 46.3237, 'Niort', 'r', True, 0, 0), (-1.1511, 46.1603, 'La Rochelle', 'r', True, 0, 0)]:
    city(lon, lat, n, side, pref=pref, dx=dx, dy=dy)

def lab(xy, t, s=22, anchor_pt=None, fill=INK):
    if anchor_pt: leader(anchor_pt, xy)
    halo_text(xy, t, serif_i(s), fill=fill)
lab((250, 1170), 'Sèvre et Maine', 22, anchor_pt=(315, 1000))
lab((295, 810), 'Coteaux\nde la Loire', 20, anchor_pt=(345, 900))
lab((110, 1150), 'Côtes de\nGrandlieu', 20, anchor_pt=(200, 1050))
lab((420, 820), 'Savennières', 20, anchor_pt=(475, 893))
lab((470, 1110), 'Coteaux\ndu Layon', 22, anchor_pt=(505, 985))
lab((620, 800), 'Aubance', 20, anchor_pt=(560, 915))
lab((600, 1110), 'Saumur', 24, anchor_pt=(610, 1030))
lab((674, 1052), 'Saumur-\nChampigny', 20, anchor_pt=(650, 975))
lab((790, 840), 'Bourgueil', 20, anchor_pt=(720, 930))
lab((722, 700), 'St-Nicolas-\nde-Bourgueil', 18, anchor_pt=(698, 935))
lab((785, 1095), 'Chinon', 26, anchor_pt=(745, 1000))
lab((880, 820), 'Vouvray', 22)
lab((960, 960), 'Montlouis', 20, anchor_pt=(905, 908))
lab((1080, 900), 'Cheverny', 22)
lab((820, 650), 'Coteaux\ndu Loir', 20, anchor_pt=(790, 760))
lab((975, 640), 'Coteaux du\nVendômois', 20, anchor_pt=(905, 740))
lab((1235, 780), 'Orléans', 22, anchor_pt=(1180, 720))
lab((1450, 760), 'Coteaux du\nGiennois', 20)
lab((1420, 1035), 'Sancerre', 26, anchor_pt=(1420, 950))
lab((1555, 880), 'Pouilly-\nFumé', 22, anchor_pt=(1485, 930))
lab((1330, 1080), 'Menetou-\nSalon', 22, anchor_pt=(1355, 975))
lab((1185, 960), 'Quincy', 20, anchor_pt=(1243, 995))
lab((1195, 1105), 'Reuilly', 20, anchor_pt=(1225, 1048))
lab((1290, 1300), 'Châteaumeillant', 20, anchor_pt=(1285, 1245))
lab((1430, 1360), 'Saint-\nPourçain', 22, anchor_pt=(1530, 1320))
lab((1420, 1665), 'Côtes d’Auvergne', 22, anchor_pt=(1530, 1640))
lab((640, 1265), 'Haut-Poitou', 24, anchor_pt=(700, 1200))
# ---------- compass ----------
def compass(cx, cy, r=78):
    cx, cy = P_(cx, cy)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=BROWN, width=2)
    for a in range(0, 360, 6):
        t = math.radians(a)
        d.point((cx + (r - 12) * math.cos(t), cy + (r - 12) * math.sin(t)), fill=BROWN)
    L, w = r + 22, 13
    for ang, col in [(0, (60, 46, 26)), (90, (150, 122, 58)), (180, (60, 46, 26)), (270, (150, 122, 58))]:
        t = math.radians(ang - 90)
        tip = (cx + L * math.cos(t), cy + L * math.sin(t))
        l1 = (cx + w * math.cos(t - math.pi / 2), cy + w * math.sin(t - math.pi / 2))
        l2 = (cx + w * math.cos(t + math.pi / 2), cy + w * math.sin(t + math.pi / 2))
        d.polygon([tip, l1, (cx, cy)], fill=col); d.polygon([tip, l2, (cx, cy)], fill=(201, 170, 96) if col[0] < 100 else (98, 78, 40))
    d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=(176, 140, 40), outline=(60, 46, 26))
    d.text((cx, cy - L - 22), 'N', font=serif(34), fill=(40, 34, 26), anchor='mm')
compass(150, 1470, 64)



sx, sy = 40, 1665
for k in [0, 25, 50, 75]:
    d.text(P_(sx + k * KM, sy - 24), (f'{k} km' if k == 75 else str(k)), font=mont(20, 450), fill=(50, 44, 36), anchor='mm')
x0 = P_(sx, sy)
d.rectangle([x0[0], x0[1], x0[0] + 75 * KM, x0[1] + 9], fill=BROWN)
d.rectangle([x0[0] + 25 * KM, x0[1] + 2, x0[0] + 50 * KM, x0[1] + 7], fill=(250, 246, 236))

bx0, by0 = P_(610, 14); bx1, by1 = P_(1604, 430)
d.rectangle([bx0, by0, bx1, by1], fill=(246, 241, 230), outline=GOLD, width=4)
d.rectangle([bx0 + 8, by0 + 8, bx1 - 8, by1 - 8], outline=(214, 196, 140), width=1)
d.text((bx0 + 24, by0 + 40), 'Les appellations', font=serif_i(36), fill=(40, 35, 28), anchor='lm')
C = [("Muscadet", (198, 226, 142)), ("Muscadet Sèvre et Maine", (140, 196, 110)), ("Muscadet Coteaux de la Loire", (112, 172, 98)),
     ("Muscadet Côtes de Grandlieu", (204, 216, 112)), ("Fiefs Vendéens", (178, 212, 150)), ("Anjou", (244, 198, 182)),
     ("Coteaux de l’Aubance", (238, 168, 158)), ("Coteaux du Layon", (230, 146, 148)), ("Savennières", (192, 66, 78)),
     ("Saumur", (242, 172, 192)), ("Saumur-Champigny", (198, 58, 90)),
     ("Touraine", (176, 216, 212)), ("Chinon", (88, 158, 170)), ("Bourgueil", (120, 176, 198)), ("St-Nicolas-de-Bourgueil", (68, 128, 170)),
     ("Vouvray", (138, 196, 186)), ("Montlouis-sur-Loire", (108, 180, 170)), ("Cheverny", (150, 190, 222)), ("Coteaux du Loir", (188, 220, 204)),
     ("Coteaux du Vendômois", (204, 228, 216)), ("Haut-Poitou", (196, 172, 222)), ("Orléans", (234, 192, 216)),
     ("Coteaux du Giennois", (244, 202, 222)), ("Sancerre", (210, 86, 148)), ("Pouilly-Fumé", (224, 128, 184)),
     ("Menetou-Salon", (232, 150, 196)), ("Quincy", (238, 186, 214)), ("Reuilly", (226, 160, 200)), ("Châteaumeillant", (210, 122, 162)),
     ("Saint-Pourçain", (232, 202, 120)), ("Côtes d’Auvergne", (214, 180, 110))]
fl = mont(15, 450)
for i, (name, col) in enumerate(C):
    c, r = divmod(i, 11)
    x = bx0 + 22 + c * 325; y = by0 + 80 + r * 26
    d.rectangle([x, y - 9, x + 28, y + 9], fill=col, outline=tuple(int(v * .7) for v in col), width=1)
    d.text((x + 38, y), name, font=fl, fill=(45, 40, 34), anchor='lm')
for i, t in enumerate(['Aires tracées par commune (INAO, aires géographiques des AOC, octobre 2025) ; communes fusionnées tracées entières.',
                       'Côte roannaise et Côtes du Forez, plus à l’est, ne figurent pas sur cette carte.']):
    d.text((bx0 + 22, by0 + 375 + i * 20), t, font=serif_i(15), fill=(95, 88, 76), anchor='lm')

rapport('loire', '/tmp/lo/loire-controle-etiquettes.json', (OX, OY, OX + W, OY + H + 2))
page.save('/tmp/lo/loire.jpg', quality=90, subsampling=0)
page.resize((720, 900), Image.LANCZOS).save('/tmp/lo/loire-mini.jpg', quality=88)
