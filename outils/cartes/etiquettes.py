# Contrôle qualité des cartes : relève la boîte de chaque texte dessiné et signale les chevauchements.
import json
BOITES = []
TRAITS = []   # filets de rappel
POINTS = []   # points de ville / d'appellation
def suivre(d):
    t0, m0 = d.text, d.multiline_text
    prof = [0]
    def _rec(fn_bbox, xy, text, kw):
        k = {x: kw[x] for x in ('font', 'anchor', 'spacing', 'align', 'stroke_width') if x in kw}
        try: b = fn_bbox(xy, text, **k)
        except Exception: return
        if str(text).strip(): BOITES.append((str(text).replace('\n', ' '), b))
    def _appel(fn, bbox, xy, text, a, kw):
        if prof[0] == 0: _rec(bbox, xy, text, kw)   # Pillow se rappelle lui-même (contour, lignes) : on ne compte que l'appel extérieur
        prof[0] += 1
        try: return fn(xy, text, *a, **kw)
        finally: prof[0] -= 1
    def text(xy, text, *a, **kw):
        return _appel(t0, d.multiline_textbbox if '\n' in str(text) else d.textbbox, xy, text, a, kw)
    def mtext(xy, text, *a, **kw):
        return _appel(m0, d.multiline_textbbox, xy, text, a, kw)
    d.text, d.multiline_text = text, mtext
    l0, e0 = d.line, d.ellipse
    def line(xy, *a, **kw):
        if prof[0] == 0 and len(xy) == 2: TRAITS.append((tuple(xy[0]), tuple(xy[1])))
        return l0(xy, *a, **kw)
    def ellipse(xy, *a, **kw):
        (x0, y0), (x1, y1) = (xy[0], xy[1]) if len(xy) == 2 else ((xy[0], xy[1]), (xy[2], xy[3]))
        if prof[0] == 0 and x1 - x0 <= 30: POINTS.append(((x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2))
        return e0(xy, *a, **kw)
    d.line, d.ellipse = line, ellipse
def chevauchements(marge=1, zone=None):
    out = []
    bs = [b for b in BOITES if zone is None or (b[1][0] >= zone[0] and b[1][1] >= zone[1] and b[1][2] <= zone[2] and b[1][3] <= zone[3])]
    for i in range(len(bs)):
        for j in range(i + 1, len(bs)):
            (ta, a), (tb, b) = bs[i], bs[j]
            if a[0] < b[2] - marge and b[0] < a[2] - marge and a[1] < b[3] - marge and b[1] < a[3] - marge:
                out.append((ta, tb))
    return out
def _dans(p, b, m=0): return b[0] - m <= p[0] <= b[2] + m and b[1] - m <= p[1] <= b[3] + m
def croisements(zone):
    out = []
    bs = [b for b in BOITES if b[1][0] >= zone[0] and b[1][1] >= zone[1] and b[1][2] <= zone[2] and b[1][3] <= zone[3]]
    for t, b in bs:
        for a, c in TRAITS:
            cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
            if any(abs(p[0] - cx) < 6 and abs(p[1] - cy) < 6 for p in (a, c)): continue   # filet de cette étiquette (il finit en son centre)
            if any(_dans((a[0] + (c[0] - a[0]) * k / 40, a[1] + (c[1] - a[1]) * k / 40), b, -1) for k in range(41)):
                out.append((t, 'filet de rappel'))
        for x, y, r in POINTS:
            if b[0] - r < x < b[2] + r and b[1] - r < y < b[3] + r: out.append((t, 'point de ville ou d’appellation'))
    return out
def rapport(nom, chemin, zone):
    ch = chevauchements(zone=zone) + croisements(zone)
    json.dump({'carte': nom, 'etiquettes': len(BOITES), 'chevauchements': [list(x) for x in ch]}, open(chemin, 'w'), ensure_ascii=False, indent=1)
    print(f'{nom} : {len(BOITES)} textes, {len(ch)} chevauchement(s)'); [print('  -', a, '×', b) for a, b in ch]
