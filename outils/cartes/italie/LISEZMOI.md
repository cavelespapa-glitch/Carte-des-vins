# Carte « Les Vignobles d'Italie »

Scripts Python (numpy, OpenCV, Pillow), sans SIG. À lancer dans cet ordre :

1. `python3 lire_gpkg.py EU_PDO.gpkg` → `work/zones-it.json` (408 aires AOP italiennes, reprojetées EPSG:3035 → lon/lat).
2. `python3 docg_match.py PDO_EU_id.csv` → `work/docg.json` (DOCG reconnues ; copie : `italie-docg.json`).
3. `python3 italie.py` → `out/italie.jpg` (1800 × 2250) et `out/italie-mini.jpg` (720 × 900).

Les chemins d'entrée par défaut pointent vers `/mnt/user-data/uploads/Downloads/` (Téléchargements du PC) : `EU_PDO.gpkg`, `PDO_EU_id.csv`, `relief-italie-z8-x132-141-y89-100.png`, `fond-italie.json`, `Fraunces.ttf`, `Fraunces-Italic.ttf`.

## Sources
- Aires AOP : EU_PDO.gpkg, Candiago et al. 2022, figshare 19312094 (CC0), d'après eAmbrosia.
- Noms : PDO_EU_id.csv, figshare 19312100 (CC0).
- Relief : SRTM via AWS Terrain Tiles (Terrarium, zoom 8).
- Fond : Natural Earth (domaine public).

## À contrôler (loi 2)
- Liste des DOCG contrôlée le 16/12/2026 (78 au total, Lison compté en Vénétie et au Frioul). Canelli (2023) absente des données : repère au bourg, aire à tracer.
- Chianti Classico recadré à la main (`CC_ZONE` dans `italie.py`).
