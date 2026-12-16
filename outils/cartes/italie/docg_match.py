"""Rapproche la liste des DOCG (docg_liste.py) des noms officiels du fichier PDO_EU_id.csv
(Candiago et al. 2022, figshare 19312100, CC0). Sortie : work/docg.json {docg:{PDOid:{nom,region}}, noms:{PDOid:nom}}"""
import csv, json, os, re, sys, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from docg_liste import DOCG
CSV = sys.argv[1] if len(sys.argv) > 1 else '/mnt/user-data/uploads/Downloads/PDO_EU_id.csv'
def n(s): s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower(); return re.sub(r'[^a-z]', '', s)
rows = [x for x in csv.DictReader(open(CSV, encoding='utf-8-sig')) if x['PDOid'].startswith('PDO-IT')]
noms = {x['PDOid']: x['PDOnam'] for x in rows}
ALIAS = {'Colli Bolognesi Pignoletto': 'Colli Bolognesi Classico Pignoletto'}  # nom actuel -> nom du jeu 2021
out, manque = {}, []
for reg, l in DOCG.items():
    for d in l:
        k = n(ALIAS.get(d, d))
        hits = [i for i, nm in noms.items() if any(n(p) == k for p in nm.split('/'))] or [i for i, nm in noms.items() if k in n(nm)]
        if len(hits) == 1: out[hits[0]] = {'nom': d, 'region': reg}
        else: manque.append(d)
os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'work'), exist_ok=True)
json.dump({'docg': out, 'noms': noms}, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'work', 'docg.json'), 'w'), ensure_ascii=False)
print(len(out), 'DOCG reconnues ; absentes des donnees :', manque)
