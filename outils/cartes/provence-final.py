import math, numpy as np
from PIL import Image, ImageDraw, ImageFont

L0, L1, T, B = 4.55, 7.40, 44.62, 42.455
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
mp = np.load('/tmp/work/map.npy').clip(0, 255).astype(np.uint8)
P[OY:OY + H, OX:OX + W] = mp
P[OY + H, OX:OX + W] = mp[-1]
page = Image.fromarray(P)
d = ImageDraw.Draw(page)
import sys; sys.path.insert(0, '/tmp/data'); from etiquettes import suivre, rapport; suivre(d)

# title
d.text((900, 272), 'La Provence', font=serif(104), fill=(40, 35, 28), anchor='mm')
d.text((900, 349), 'Carte de la cave des Papa · des Baux-de-Provence à Bellet', font=serif_i(31),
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

# landscape names
for (lon, lat, t, s) in [
    (6.58, 44.47, 'Alpes-de-\nHaute-Provence', 30), (6.95, 44.05, 'Préalpes\nde Grasse', 26),
    (6.17, 43.96, 'Plateau de\nValensole', 26), (4.72, 43.53, 'Camargue', 26),
    (5.33, 43.80, 'Luberon', 24), 
    (6.38, 43.215, 'Massif des Maures', 22), (5.24, 44.20, 'Mont Ventoux', 24),
    (6.32, 43.78, 'Gorges du Verdon', 22)]:
    halo_text((X(lon), Y(lat)), t, serif_i(s), fill=GREY, sw=2)

# rivers names
halo_text((X(4.76), Y(44.25)), 'Rhône', serif_i(24), fill=TEAL, sw=2)
halo_text((X(5.80), Y(43.79)), 'Durance', serif_i(22), fill=TEAL, sw=2)

# sea
halo_text((X(6.80), Y(42.72)), 'M E R   M É D I T E R R A N É E', serif(30), fill=TEAL, sw=0)
halo_text((X(4.95), Y(43.27)), 'Golfe du Lion', serif_i(24), fill=TEAL, sw=0)
halo_text((X(5.10), Y(43.395)), 'Étang\nde Berre', serif_i(20), fill=TEAL, sw=2)
halo_text((1040, 1322), 'Îles d’Hyères', serif_i(21), fill=TEAL, sw=0)

# cities
city(5.3698, 43.2965, 'Marseille', 'l', pref=True, dy=0)
city(5.9280, 43.1242, 'Toulon', 'b', pref=True)
city(7.2620, 43.7102, 'Nice', 'r', pref=True, dy=12)
city(4.8055, 43.9493, 'Avignon', 'r', pref=True)
city(6.2356, 44.0925, 'Digne-les-Bains', 'r', pref=True)
city(5.4474, 43.5297, 'Aix-en-Provence', 't', dy=-2)
city(4.6278, 43.6766, 'Arles', 'r')
city(6.0614, 43.4058, 'Brignoles', 'l')
city(6.4646, 43.5366, 'Draguignan', 't')
city(6.7370, 43.4330, 'Fréjus', 'r')
city(6.6400, 43.2700, 'Saint-Tropez', 'r')
city(6.1286, 43.1204, 'Hyères', 'r')
city(7.0174, 43.5528, 'Cannes', 'r')
city(5.7860, 43.8340, 'Manosque', 'r')
city(5.0380, 43.8375, 'Cavaillon', 'r')
city(5.9430, 44.1950, 'Sisteron', 'r')
city(5.0970, 43.6400, 'Salon-de-Pce', 'r')

# point appellations
def dot(lon, lat, col):
    x, y = P_(X(lon), Y(lat))
    d.ellipse([x - 13, y - 13, x + 13, y + 13], fill=HALO)
    d.ellipse([x - 10, y - 10, x + 10, y + 10], fill=col, outline=tuple(int(c * .6) for c in col), width=2)
dot(5.497, 43.508, (238, 146, 52))
dot(7.205, 43.735, (196, 66, 74))

# AOC labels
A = lambda s: serif_i(s)
def lab(xy, t, s=30, anchor_pt=None, fill=INK):
    if anchor_pt: leader(anchor_pt, (xy[0], xy[1]))
    halo_text(xy, t, A(s), fill=fill)
lab((1235, 760), 'Côtes de\nProvence', 38)
lab((1215, 905), 'Fréjus', 26)
lab((1042, 965), 'Notre-Dame\ndes Anges', 24)
lab((640, 900), 'Sainte-\nVictoire', 24)
lab((1170, 1210), 'La Londe', 26, anchor_pt=(1030, 1168))
lab((895, 1068), 'Pierrefeu', 24)
lab((420, 695), 'Coteaux\nd’Aix-en-Provence', 34)
lab((815, 905), 'Coteaux Varois\nen Provence', 28)
lab((720, 1240), 'Bandol', 32, anchor_pt=(705, 1135))
lab((520, 1225), 'Cassis', 30, anchor_pt=(566, 1100))
lab((470, 960), 'Palette', 28, anchor_pt=(X(5.497) - 2, Y(43.508) + 2))
lab((1470, 610), 'Bellet', 30, anchor_pt=(X(7.205) - 2, Y(43.735) - 2))
lab((150, 590), 'Les Baux-\nde-Provence', 28, anchor_pt=(150, 690))
lab((600, 540), 'Pierrevert', 30, anchor_pt=(680, 610))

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
compass(1480, 175)

# ---------- scale ----------
sx, sy = 1250, 1625
for i, k in enumerate([0, 10, 20, 30]):
    d.text(P_(sx + k * KM, sy - 24), (f'{k} km' if k == 30 else str(k)), font=mont(20, 450), fill=(50, 44, 36), anchor='mm' if k < 30 else 'lm' if False else 'mm')
x0 = P_(sx, sy)
d.rectangle([x0[0], x0[1], x0[0] + 30 * KM, x0[1] + 9], fill=BROWN)
d.rectangle([x0[0] + 10 * KM, x0[1] + 2, x0[0] + 20 * KM, x0[1] + 7], fill=(250, 246, 236))

# ---------- legend ----------
lx0, ly0, lx1, ly1 = 28, 1298, 960, 1690
bx0, by0 = P_(lx0, ly0); bx1, by1 = P_(lx1, ly1)
d.rectangle([bx0, by0, bx1, by1], fill=(246, 241, 230), outline=GOLD, width=4)
d.rectangle([bx0 + 8, by0 + 8, bx1 - 8, by1 - 8], outline=(214, 196, 140), width=1)
d.text((bx0 + 28, by0 + 48), 'Les appellations', font=serif_i(40), fill=(40, 35, 28), anchor='lm')
C = {
 "Côtes de Provence": (241, 180, 205), "Côtes de Provence Sainte-Victoire": (192, 86, 120),
 "Côtes de Provence Notre-Dame des Anges": (226, 130, 166), "Côtes de Provence Pierrefeu": (204, 108, 172),
 "Côtes de Provence La Londe": (166, 88, 146), "Côtes de Provence Fréjus": (236, 140, 118),
 "Coteaux Varois en Provence": (176, 206, 112),
 "Coteaux d’Aix-en-Provence": (150, 188, 224), "Les Baux-de-Provence": (146, 118, 190),
 "Bandol": (232, 182, 66), "Cassis": (96, 172, 146), "Palette (point)": (238, 146, 52),
 "Bellet (point)": (196, 66, 74), "Pierrevert": (240, 208, 112)}
items = list(C.items())
fl = mont(18, 450)
for i, (name, col) in enumerate(items):
    c, r = divmod(i, 7)
    x = bx0 + 28 + c * 480; y = by0 + 96 + r * 31
    if '(point)' in name:
        d.ellipse([x + 7, y - 10, x + 27, y + 10], fill=col, outline=tuple(int(v * .6) for v in col), width=2)
        name = name.replace(' (point)', '')
    else:
        d.rectangle([x, y - 11, x + 34, y + 11], fill=col, outline=tuple(int(v * .7) for v in col), width=1)
    d.text((x + 48, y), name, font=fl, fill=(45, 40, 34), anchor='lm')
fn = serif_i(18)
notes = ['Aires tracées par commune (INAO, aires géographiques des AOC, octobre 2025).',
         'Les dénominations des Côtes de Provence se superposent à leur appellation mère.',
         'Palette et Bellet, quelques dizaines d’hectares chacune, sont signalées par un point.']
for i, t in enumerate(notes):
    d.text((bx0 + 28, by0 + 320 + i * 23), t, font=fn, fill=(95, 88, 76), anchor='lm')

rapport('provence', '/tmp/work/provence-controle-etiquettes.json', (OX, OY, OX + W, OY + H + 2))
page.save('/tmp/work/provence.jpg', quality=90, subsampling=0)
page.resize((720, 900), Image.LANCZOS).save('/tmp/work/provence-mini.jpg', quality=88)
