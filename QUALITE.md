# Registre qualité : Cave Les Papa

Ce registre suit chaque défaut relevé par les audits du 13 décembre 2026 (admin.html, export.js, common.js, bar.html, commande.js, migrations, workflow). Il indique ce qui est corrigé, ce que la vérification automatique empêche de revenir, et ce qui reste à faire.

**Contrôle automatique** : `node outils/verifier.mjs`, lancé par GitHub à chaque envoi (onglet *Actions*). Les règles Q1 à Q10 ci-dessous font échouer l'envoi si un défaut déjà corrigé revient.

| Règle | Ce qu'elle bloque |
|---|---|
| Q1 | Sauvegarde incomplète : page, script, carte ou étiquette absente de « Exporter tout » |
| Q2 | Table créée dans `supabase/*.sql` mais absente de la sauvegarde |
| Q3 | Restauration SQL avec une table tronquée ; lecture paginée sans ordre stable |
| Q4 | Modèle de mail rempli par `.replace('{…}', texte)` (« $& » et balises saisies réinterprétés) |
| Q5 | Lien `mailto:` sans contrôle de longueur |
| Q6 | Fiche qui renvoie le formulaire entier (`update(o)`) ou sans verrou de double envoi |
| Q7 | Suppression de section ou de rayon sans confirmation |
| Q8 | Écriture Supabase dont le résultat `{error}` est ignoré |
| Q9 | Clé secrète Supabase dans le code du navigateur |
| Q10 | Page ou migration non citée dans LISEZMOI.md |
| Q11 | Carte INAO dont une commune n'a pas de contour (aire trouée), ou liste de communes modifiée sans nouveau contrôle |
| Q12 | Carte où un texte chevauche un autre texte, un filet de rappel ou un point de ville (ex. « Moulins » sur « Saint-Pourçain »), ou image modifiée sans nouveau contrôle |

S'y ajoutent les contrôles de base : syntaxe de tous les scripts, fichiers appelés présents, même `?v=` partout, chaque carte avec ses deux images.

## Contrôle des cartes (Q11, Q12)

Chaque carte dessinée à partir de l'INAO a deux rapports dans `outils/cartes/` :
- `<carte>-controle-inao.json` : pour chaque appellation, communes de la liste INAO, contours trouvés directement, communes fusionnées rattachées à leur commune nouvelle (code ancien → code actuel), communes sans contour (doit être 0). Le rattachement suit l'historique INSEE (`resolve.py`).
- `<carte>-controle-etiquettes.json` : nombre de textes et liste des chevauchements (doit être vide), produit par `etiquettes.py` pendant le dessin.

Corrigé le 14/12/2026 : Loire (15 communes perdues, Anjou et Muscadet troués), Sud-Ouest (Marcillac), chevauchements sur les trois cartes (Moulins / Saint-Pourçain, Aix / Coteaux d'Aix, Bourges, Le Mans, Poitiers…).

## Constats importants

| Réf. | Constat | État | Règle |
|---|---|---|---|
| Bar I1 | « Préparer le mail » sans verrou : double clic = deux commandes | Corrigé : verrou par fournisseur, bouton désactivé | — |
| Bar I2 | Mail ouvert même si l'enregistrement échoue | Corrigé : mail seulement si la commande est enregistrée ; message si enregistrement partiel | — |
| Bar I3 | Erreurs d'envoi du panier ignorées, panier local écrasé | Corrigé : erreur signalée, panier de l'appareil conservé tant que l'envoi échoue | Q8 |
| Bar I4 | Toute erreur de lecture bascule en mode local sans le dire | Corrigé : mode local seulement si les tables n'existent pas, sinon message | — |
| Bar I5 | Commande mixte en mode local : la partie de l'autre back office disparaît | Corrigé : envoi mixte refusé sans la base | — |
| Bar I6, Admin 4 | Fiche enregistrée depuis un formulaire périmé (écrase les modifications des autres) | Corrigé : seuls les champs modifiés sont envoyés | Q6 |
| Bar I7, Admin mineur | Double envoi de fiche = produit ou vin en double | Corrigé : verrou + bouton désactivé | Q6 |
| Bar I8 | Schéma de la base absent du dépôt : reconstruction impossible | Corrigé : `supabase/schema.sql` relevé sur la base en service ; recréation + restauration testées | Q2 |
| Bar I9 | Mail long tronqué par certaines messageries | Corrigé : au-delà de 1800 caractères, corps copié dans le presse-papiers | Q5 |
| Admin 1 | Sauvegarde sans Corse, Languedoc, étiquettes | Corrigé : listes tirées de common.js, étiquettes incluses | Q1 |
| Admin 2 | Tables du bar et paniers absentes de la sauvegarde | Déjà corrigé avant l'audit (vérifié) | Q2 |
| Admin 3 | Table en erreur restaurée tronquée ; pagination instable | Corrigé | Q3 |
| Admin 5 | Publication d'une modification faite pendant la confirmation | Corrigé : relecture juste avant de publier ; nouvelle confirmation si la liste a changé | — |
| Admin 6 | Suppression de section sans confirmation | Corrigé (cave et bar) | Q7 |

## Constats mineurs

| Réf. | Constat | État |
|---|---|---|
| Bar 1 | `.replace` du modèle de mail | Corrigé (Q4) |
| Bar 2 | Quantité non numérique en dupliquant une commande | Corrigé |
| Bar 4 | Lecture de l'autre catalogue en erreur ignorée | Corrigé : message |
| Bar 5 | Changement de statut annoncé même en cas d'échec | Corrigé : état restauré, message d'échec |
| Bar 6 | Réglage fournisseur gardé localement malgré l'échec | Corrigé : retour en arrière |
| Bar 13, Admin « loadAll » | Relecture complète à chaque événement temps réel | Corrigé : modification appliquée directement |
| Admin « est_admin » | Erreur du contrôle d'accès ignorée | Corrigé : accès refusé si le contrôle échoue |
| Admin « export » | Fichiers manquants avalés en silence | Corrigé : listés dans `MANQUANTS.txt` et dans le message |
| Bar 20 | LISEZMOI incomplet | Corrigé (Q10) |
| Bar 3, 7, 8, 9, 10, 11, 12, 14, 15, 16, 17, 18, 19 ; Admin prix cave négatif, millésime vide, ordre, statut hors ligne, maintenabilité | Ouverts, faible gravité | Voir actions |

## Actions restantes

| Action | Pourquoi | Qui |
|---|---|---|
| ~~A1~~ Schéma de la base dans le dépôt | **Fait le 13/12/2026** : `supabase/schema.sql`. Sécurité vérifiée : RLS active sur les 11 tables ; seule `publications` est lisible sans connexion ; prix d'achat, stock et notes absents de la carte publiée (`_carte_brouillon`) | — |
| A6 Retirer les droits par défaut inutiles (`revoke truncate, trigger, references on all tables in schema public from anon;`) et la fonction `is_admin()` qui n'est plus appelée | Hygiène : ces droits ne sont pas utilisables depuis le site, mais n'ont pas lieu d'être | Optionnel, après relecture |
| A7 Relever à nouveau le schéma après toute modification de la base | Garder `schema.sql` fidèle | À chaque migration |
| **A2** Sauvegarder aussi les tables privées (brouillon, bar, commandes) : bouton « Exporter tout » au moins une fois par semaine | La sauvegarde quotidienne GitHub ne copie que la carte publiée | Sommelier |
| A3 | Réordonnancement en une seule requête (fonction SQL) | Après A1 |
| A4 | Contrôle du droit de bouchon dans la fiche | **Fait le 15/12/2026** : avertissement selon la règle de la maison (5 / 8 / 10 €), prix historiques exclus (`PRIX_HISTORIQUES`) |
| A5 | Sortir le JavaScript intégré d'admin.html et bar.html dans des fichiers communs | Maintenabilité |
