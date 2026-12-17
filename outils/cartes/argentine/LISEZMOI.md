# Carte « Les Vignobles d'Argentine »

`python3 argentine.py` → `out/argentine.jpg` (1800 × 2250) et `out/argentine-mini.jpg` (720 × 900).

Patron couleur et mise en page : carte modèle Chili-Argentine fournie par Julien (familles Norte jaune-olive, Cuyo vert ; Patagonia rose et Centre-Atlantique bleu ajoutés), habillage du corpus de la cave (relief, encart, index, cartouche, Fraunces).

## Entrées
- `/mnt/user-data/uploads/Downloads/` : `relief-argentine-z7.png` (tuiles Terrarium z7, x 37-46, y 71-83), `relief-mendoza-z10.png` (z10, x 313-318, y 609-616), `Fraunces.ttf`, `Fraunces-Italic.ttf`.
- `work/fond-argentine.json` : extrait Natural Earth 10 m (pays, provinces, rivières, lacs, villes), via `git clone --sparse` de nvkelso/natural-earth-vector.
- Départements : `departamentos-argentina.json` de github.com/mgaitan/departamentos_argentina (IGN Argentina, SIG 250) ; chemin dans la variable `DEP`.

## Contrôle (17/12/2026)
- Liste des IG/DOC : INV, « Indicaciones geográficas y denominaciones de origen reconocidas » ; 2 DOC (Luján de Cuyo, San Rafael).
- 19 IG de district en repères (Nominatim / OpenStreetMap), chacun vérifié dans son département.
- 0 chevauchement d'étiquettes (contrôle intégré au script).
- Manquent, faute de position sûre : Canota, Valle de Pucará (2025), Valles Templados (2025).
