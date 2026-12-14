# Codes INSEE de la liste INAO -> commune des contours (fusions, communes nouvelles, renumérotations).
# Parcours en largeur dans l'historique INSEE (COG) : commune parente, mouvements, puis renumérotations inverses.
import csv
from collections import deque
_rows = list(csv.DictReader(open('/tmp/dap/sources/communes.csv', encoding='utf-8')))
_fwd, _rev = {}, {}
for r in _rows:
    if r.get('TYPECOM') in ('COMD', 'COMA') and r.get('COMPARENT'): _fwd.setdefault(r['COM'], set()).add(r['COMPARENT'])
for r in csv.DictReader(open('/tmp/dap/sources/mouvements-communes.csv', encoding='utf-8')):
    a, b = r['COM_AV'], r['COM_AP']
    if a == b: continue
    _fwd.setdefault(a, set()).add(b)
    if r['TYPECOM_AV'] == 'COM' and r['TYPECOM_AP'] == 'COM': _rev.setdefault(b, set()).add(a)
def resolve(code, known):
    if code in known: return code
    seen = {code}; q = deque([code])
    while q:
        c = q.popleft()
        for n in sorted(_fwd.get(c, ())) + sorted(_rev.get(c, ())):
            if n in known: return n
            if n not in seen: seen.add(n); q.append(n)
    return None
