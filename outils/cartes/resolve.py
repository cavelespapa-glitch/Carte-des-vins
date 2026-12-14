# Codes INSEE anciens (INAO) -> commune actuelle des contours (communes nouvelles, fusions)
import csv
_rows = list(csv.DictReader(open('/tmp/dap/sources/communes.csv', encoding='utf-8')))
_par = {r['COM']: r['COMPARENT'] for r in _rows if r.get('TYPECOM') in ('COMD', 'COMA') and r.get('COMPARENT')}
_mv = {}
for r in csv.DictReader(open('/tmp/dap/sources/mouvements-communes.csv', encoding='utf-8')):
    if r['COM_AV'] != r['COM_AP']: _mv.setdefault(r['COM_AV'], r['COM_AP'])
def resolve(code, known):
    seen = set(); c = code
    while c not in known and c not in seen:
        seen.add(c); c = _par.get(c) or _mv.get(c) or c
    return c if c in known else None
