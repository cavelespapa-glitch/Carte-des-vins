import math, numpy as np
from PIL import Image, ImageDraw, ImageFont

L0, L1, T, B = -1.85, 3.20, 46.24, 42.45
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
mp = np.load('/tmp/so/map.npy').clip(0, 255).astype(np.uint8)
P[OY:OY + H, OX:OX + W] = mp
P[OY + H, OX:OX + W] = mp[-1]
page = Image.fromarray(P)
d = ImageDraw.Draw(page)
import sys; sys.path.insert(0, '/tmp/data'); from etiquettes import suivre, rapport; suivre(d)

# title
d.text((900, 272), 'Le Sud-Ouest', font=serif(104), fill=(40, 35, 28), anchor='mm')
d.text((900, 349), 'Carte de la cave des Papa · de Bergerac au Pays basque', font=serif_i(31),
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


# relief / pays
for (lon, lat, t, s, c) in [
    (0.55, 42.86, 'P  y  r  é  n  é  e  s', 30, GREY), (0.75, 42.56, 'E S P A G N E', 26, (150, 120, 115)),
    (1.53, 42.50, 'ANDORRE', 16, (150, 120, 115)), (2.25, 45.05, 'Massif\ncentral', 30, GREY),
    (-0.95, 44.20, 'Landes de\nGascogne', 28, GREY), 
    (0.25, 45.25, 'Périgord', 30, GREY), (1.70, 44.68, 'Quercy', 30, GREY),
    (-0.60, 45.22, 'Bordelais\n(voir sa carte)', 22, GREY), ]:
    halo_text((X(lon), Y(lat)), t, serif_i(s), fill=c, sw=2)
for (lon, lat, t) in [(0.85, 44.98, 'Dordogne'), (0.33, 44.38, 'Garonne'), (2.00, 44.56, 'Lot'),
                      (1.55, 43.83, 'Tarn'), (-0.85, 43.80, 'Adour')]:
    halo_text((X(lon), Y(lat)), t, serif_i(22), fill=TEAL, sw=2)
# océan, mer
lbl = Image.new('RGBA', (900, 60), (0, 0, 0, 0)); ImageDraw.Draw(lbl).text((450, 30), 'O C É A N    A T L A N T I Q U E', font=serif(24), fill=TEAL + (255,), anchor='mm')
lbl = lbl.rotate(90, expand=True); page.paste(lbl, P_(int(X(-1.62)) - 30, int(Y(44.30)) - 450), lbl)
halo_text((X(-1.62), Y(45.95)), 'Golfe de\nGascogne', serif_i(20), fill=TEAL, sw=0)

# villes
for (lon, lat, n, side, pref, dx, dy) in [
    (-0.5792, 44.8378, 'Bordeaux', 'b', True, 0, 0), (0.7184, 45.1846, 'Périgueux', 'r', True, 0, 0),
    (0.6176, 44.2033, 'Agen', 'r', True, 0, 0), (1.4416, 44.4475, 'Cahors', 'r', True, 0, -14), (1.3550, 44.0176, 'Montauban', 'b', True, 0, 0),
    (1.4442, 43.6047, 'Toulouse', 'b', True, 0, 0), (2.1480, 43.9289, 'Albi', 'r', True, 0, 10), (2.5753, 44.3506, 'Rodez', 'r', True, 0, 0),
    (0.5858, 43.6460, 'Auch', 'r', True, 0, 0), (-0.4999, 43.8936, 'Mont-de-Marsan', 'l', True, 0, 0), (-0.3708, 43.2951, 'Pau', 'b', True, 0, 0),
    (0.0781, 43.2328, 'Tarbes', 'r', True, 0, 0), (-1.4748, 43.4929, 'Bayonne', 'r', False, 0, 6), (0.1650, 44.4997, 'Marmande', 'b', False, 0, 0),
    (3.0780, 44.0980, 'Millau', 'l', False, 0, -14), (1.6050, 42.9650, 'Foix', 'r', True, 0, 0),
    (0.1560, 45.6480, 'Angoulême', 'r', True, 0, 0),
    (-0.0500, 43.0950, 'Lourdes', 'r', False, 0, 0)]:
    city(lon, lat, n, side, pref=pref, dx=dx, dy=dy)

# la cave des Papa (Angresse)
cx, cy = P_(X(-1.3790), Y(43.6600))
pts = [(cx + (15 if i % 2 == 0 else 6) * math.cos(math.radians(-90 + 36 * i)), cy + (15 if i % 2 == 0 else 6) * math.sin(math.radians(-90 + 36 * i))) for i in range(10)]
d.polygon(pts, fill=(196, 150, 30), outline=(90, 66, 20))
halo_text((X(-1.379) + 22, Y(43.66) - 2), 'La cave des Papa\nAngresse', serif_i(22), fill=(110, 80, 20), anchor='lm', sw=3, align='left')

# appellations
def lab(xy, t, s=26, anchor_pt=None, fill=INK):
    if anchor_pt: leader(anchor_pt, xy)
    halo_text(xy, t, serif_i(s), fill=fill)
lab((560, 560), 'Montravel', 22, anchor_pt=(625, 610))
lab((770, 545), 'Pécharmant', 22, anchor_pt=(760, 612))
lab((850, 590), 'Rosette', 20, anchor_pt=(772, 600))
lab((870, 650), 'Bergerac', 30)
lab((805, 690), 'Monbazillac', 22, anchor_pt=(742, 650))
lab((600, 680), 'Saussignac', 20, anchor_pt=(690, 650))
lab((760, 735), 'Côtes de Duras', 22, anchor_pt=(690, 700))
lab((470, 745), 'Côtes du\nMarmandais', 22, anchor_pt=(625, 770))
lab((560, 895), 'Buzet', 26, anchor_pt=(680, 905))
lab((830, 1010), 'Brulhois', 22, anchor_pt=(815, 966))
lab((1000, 760), 'Cahors', 30)
lab((1050, 930), 'Coteaux\ndu Quercy', 22)
lab((1090, 1140), 'Fronton', 24, anchor_pt=(1045, 1075))
lab((880, 1140), 'Saint-Sardos', 22, anchor_pt=(940, 1065))
lab((1230, 1000), 'Gaillac', 30)
lab((1300, 830), 'Marcillac', 22, anchor_pt=(1375, 800))
lab((1430, 650), 'Entraygues\nLe Fel', 20, anchor_pt=(1420, 705))
lab((1520, 740), 'Estaing', 20, anchor_pt=(1460, 752))
lab((1520, 1040), 'Côtes de\nMillau', 22, anchor_pt=(1540, 965))
lab((560, 1085), 'Saint-Mont', 24, anchor_pt=(615, 1155))
lab((600, 1300), 'Madiran\nPacherenc', 24, anchor_pt=(560, 1215))
lab((400, 1080), 'Tursan', 24, anchor_pt=(465, 1140))
lab((330, 1325), 'Béarn', 26, anchor_pt=(360, 1270))
lab((470, 1420), 'Jurançon', 26, anchor_pt=(435, 1345))
lab((240, 1480), 'Irouléguy', 26, anchor_pt=(195, 1385))
halo_text((800, 1060), 'Côtes de Gascogne', serif_i(26), fill=(100, 88, 160), sw=3)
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
compass(100, 520, 64)


# ---------- échelle ----------
sx, sy = 70, 1655
for k in [0, 25, 50, 75]:
    d.text(P_(sx + k * KM, sy - 24), (f'{k} km' if k == 75 else str(k)), font=mont(20, 450), fill=(50, 44, 36), anchor='mm')
x0 = P_(sx, sy)
d.rectangle([x0[0], x0[1], x0[0] + 75 * KM, x0[1] + 9], fill=BROWN)
d.rectangle([x0[0] + 25 * KM, x0[1] + 2, x0[0] + 50 * KM, x0[1] + 7], fill=(250, 246, 236))

# ---------- légende ----------
bx0, by0 = P_(1000, 14); bx1, by1 = P_(1604, 500)
d.rectangle([bx0, by0, bx1, by1], fill=(246, 241, 230), outline=GOLD, width=4)
d.rectangle([bx0 + 8, by0 + 8, bx1 - 8, by1 - 8], outline=(214, 196, 140), width=1)
d.text((bx0 + 24, by0 + 42), 'Les appellations', font=serif_i(36), fill=(40, 35, 28), anchor='lm')
C = [("Bergerac", (166, 206, 236)), ("Montravel", (120, 170, 222)), ("Pécharmant", (82, 132, 200)), ("Rosette", (150, 190, 240)),
     ("Saussignac", (110, 160, 214)), ("Monbazillac", (96, 148, 210)), ("Côtes de Duras", (240, 214, 110)), ("Côtes du Marmandais", (236, 200, 92)),
     ("Buzet", (226, 186, 70)), ("Brulhois", (214, 170, 66)), ("Saint-Sardos", (236, 206, 108)), ("Fronton", (222, 178, 74)),
     ("Gaillac", (240, 196, 86)),
     ("Cahors", (140, 186, 92)), ("Coteaux du Quercy", (186, 214, 126)), ("Marcillac", (226, 140, 160)), ("Entraygues – Le Fel", (238, 170, 184)),
     ("Estaing", (232, 156, 176)), ("Côtes de Millau", (240, 186, 196)), ("Saint-Mont", (160, 152, 218)), ("Tursan", (176, 170, 226)),
     ("Madiran, Pacherenc", (122, 108, 190)), ("Béarn", (196, 190, 236)), ("Jurançon", (146, 134, 206)), ("Irouléguy", (134, 112, 196)),
     ("Côtes de Gascogne (IGP)", None)]
fl = mont(16, 450)
for i, (name, col) in enumerate(C):
    c, r = divmod(i, 13)
    x = bx0 + 24 + c * 290; y = by0 + 84 + r * 27
    if col is None:
        d.rectangle([x, y - 10, x + 30, y + 10], fill=(232, 226, 236), outline=(120, 110, 175), width=1)
        for k in range(-20, 30, 7): d.line([(max(x, x + k), y + 10 - max(0, x - (x + k))), (min(x + 30, x + k + 20), y - 10 + max(0, (x + k + 20) - (x + 30)))], fill=(150, 140, 200), width=2)
    else:
        d.rectangle([x, y - 10, x + 30, y + 10], fill=col, outline=tuple(int(v * .7) for v in col), width=1)
    d.text((x + 42, y), name, font=fl, fill=(45, 40, 34), anchor='lm')
for i, t in enumerate(['Aires tracées par commune (INAO, aires géographiques des AOC et IGP, octobre 2025).',
                       'Hachures : IGP Côtes de Gascogne (vins de pays), sous les AOC.',
                       '     La cave des Papa, à Angresse.']):
    d.text((bx0 + 24, by0 + 432 + i * 20), t, font=serif_i(15), fill=(95, 88, 76), anchor='lm')

sx_, sy_ = bx0 + 34, by0 + 472
d.polygon([(sx_ + (9 if i % 2 == 0 else 4) * math.cos(math.radians(-90 + 36 * i)), sy_ + (9 if i % 2 == 0 else 4) * math.sin(math.radians(-90 + 36 * i))) for i in range(10)], fill=(196, 150, 30), outline=(90, 66, 20))
rapport('sudouest', '/tmp/so/sudouest-controle-etiquettes.json', (OX, OY, OX + W, OY + H + 2))
page.save('/tmp/so/sudouest.jpg', quality=90, subsampling=0)
page.resize((720, 900), Image.LANCZOS).save('/tmp/so/sudouest-mini.jpg', quality=88)
