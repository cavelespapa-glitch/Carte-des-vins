# Carte des vins : Cave Les Papa

Site autonome : carte publique pour les clients + back office sommelier avec brouillon et publication.

## Mise à jour V3 (décembre 2026) : à faire une seule fois

Nouveautés : fiche vin enrichie (couleur, pays, cépages, classification, description, notes de dégustation, accords mets-vins), coups de cœur mis en avant, fiche détaillée au toucher sur la carte, brouillon + bouton **Publier**, versions publiées avec retour arrière, historique des modifications. Sécurité : le prix d'achat, le stock et les notes internes ne sont plus lisibles par le public.

1. **Base de données** : Supabase › **SQL Editor** › *New query* › collez tout `supabase/migration-v3.sql` › **Run** → « Success ».
   Vos 232 vins sont conservés ; couleur et pays sont préremplis d'après les sections et régions. La carte actuelle devient la première version publiée.
2. **Site** : sur GitHub, dépôt `carte-des-vins` › **Add file** › **Upload files** › glissez `index.html`, `admin.html`, `common.js`, `carte.css`, `LISEZMOI.md` (gardez votre `config.js` actuel) › **Commit changes**.
3. Patientez 1 à 2 minutes, puis rechargez la carte et le back office (sur téléphone, fermez et rouvrez l'onglet).

Faites les étapes 1 et 2 à la suite : entre les deux, l'ancienne carte publique ne peut plus lire la base.


| Fichier | Rôle |
|---|---|
| `index.html` | Carte publique (pour les clients, QR code, impression / PDF) |
| `admin.html` | Back office sommelier (connexion obligatoire) |
| `bar.html` | Back office du bar (produits, rayons, commandes ; connexion obligatoire) |
| `commande.js`, `export.js` | Mode commande fournisseurs (cave et bar) ; bouton « Exporter tout » (copie de secours) |
| `accords.js` | « Accords mets & vins » de la carte publique : bouton doré dans la barre du haut + encart « Que boire avec votre plat ? » ; ils ouvrent une fenêtre (plats par rubrique → jusqu'à 6 vins par plat → fiche du vin). Les plats viennent de la carte publiée (clé `accordsPlats`) : seuls les plats validés dans le back office y figurent ; tant qu'il n'y en a aucun, le bouton et l'encart sont cachés. Lien direct : `index.html#accords`. N'écrit rien dans la base. |
| `accords-admin.js` | Outil du back office « Accords mets & vins » (bouton dans l'en-tête) : plats par rubrique, jusqu'à 6 vins par plat dans l'ordre, case « Validé », note interne. Données dans la table privée `accords_plats` (admins seulement) ; les plats validés partent sur la carte au prochain « Publier ». |
| `config.js` | **À remplir** : adresse et clé Supabase |
| `common.js`, `carte.css` | Code partagé (ne pas modifier) |
| `supabase/schema.sql` | Schéma complet de la base (tables, sécurité, fonctions, droits), relevé le 13/12/2026 : suffit pour recréer la base dans un nouveau projet |
| `supabase/donnees.sql` | Vos 232 vins et 9 sections (installation initiale) |
| `supabase/migration-v3.sql` | Mise à jour V3 (à exécuter une fois, après les deux précédents) |
| `supabase/migration-bar.sql` | Tables du bar (bar_sections, bar_produits, bar_commandes), à exécuter après la V3 |
| `supabase/migration-paniers.sql` | Paniers de commande partagés entre appareils, à exécuter après migration-bar.sql |
| `spiritueux.html` | Carte publique des spiritueux (armagnacs au verre), alimentée par le bouton **Publier** du back office bar ; aperçu : `spiritueux.html?apercu=1` |
| `supabase/migration-spiritueux.sql` | Champs spiritueux du bar et table `spiritueux_publications`, à exécuter après migration-bar.sql (et après schema.sql lors d'une restauration) |
| `supabase/donnees-armagnacs.sql` | Les 76 premiers armagnacs de la carte, à exécuter une fois après migration-spiritueux.sql |
| `supabase/migration-accords.sql` | Table privée `accords_plats` + plats validés ajoutés à la carte publiée (fonction `_carte_brouillon`) + propositions de départ (non validées). À exécuter une fois, après les autres migrations |
| `outils/verifier.mjs`, `QUALITE.md` | Vérification automatique avant mise en ligne et registre qualité |

**Recréer la base après une perte** : nouveau projet Supabase › SQL Editor › `supabase/schema.sql` › Run, puis `donnees/restauration.sql` de la dernière copie « Exporter tout ». Procédure testée le 13/12/2026 (243 vins, bar, commandes et publications restaurés). `donnees.sql` et `migration-v3.sql` (installation d'origine) ne sont plus nécessaires.

Durée totale : environ 20 minutes. Tout est gratuit.

---

## Étape 1 : Créer la base de données (Supabase)

1. Allez sur **supabase.com** › *Start your project* › créez un compte (avec GitHub, c'est le plus simple).
2. *New project* :
   - Name : `cave-les-papa`
   - Database password : cliquez *Generate* et gardez-le de côté
   - Region : **West EU (Paris)**
   - *Create new project* (patientez ~2 minutes).
3. Ouvrez `supabase/schema.sql` dans un éditeur de texte. **Tout en bas**, remplacez `sommelier@exemple.fr` par **votre e-mail** (celui que vous utiliserez pour vous connecter au back office).
4. Dans Supabase, menu de gauche **SQL Editor** › *New query* › collez tout le contenu de `schema.sql` › **Run**. Vous devez voir « Success ».
5. *New query* à nouveau › collez tout `supabase/donnees.sql` › **Run**.
   Vérification : menu **Table Editor** › table `vins` → 232 lignes.

## Étape 2 : Créer votre compte sommelier

1. Menu **Authentication** › **Users** › *Add user* › *Create new user*.
2. Saisissez **le même e-mail** qu'à l'étape 1.3 et un mot de passe solide. Cochez **Auto Confirm User**. *Create user*.
3. Par sécurité : **Authentication** › **Sign In / Providers** (ou *Settings*) › désactivez **Allow new users to sign up** › *Save*.
   (Même sans cela, seuls les e-mails listés dans la table `admins` peuvent modifier la carte.)

## Étape 3 : Récupérer les clés et remplir `config.js`

1. Menu **Project Settings** (roue dentée) › **Data API** (ou **API**) : copiez **Project URL** (`https://xxxx.supabase.co`).
2. **API Keys** : copiez la clé **anon / public** (une longue chaîne qui commence souvent par `eyJ…`, ou `sb_publishable_…`).
   ⚠️ Ne copiez **jamais** la clé `service_role` / `secret`.
3. Ouvrez `config.js` et remplacez les deux valeurs :
   ```js
   supabaseUrl: "https://xxxx.supabase.co",
   supabaseAnonKey: "eyJhbGciOi...",
   ```
   Enregistrez.

## Étape 4 : Mettre en ligne sur GitHub Pages

1. Créez un compte sur **github.com** si besoin.
2. En haut à droite **+** › **New repository** :
   - Repository name : `carte-des-vins`
   - **Public** (obligatoire pour GitHub Pages gratuit)
   - *Create repository*.
3. Sur la page du dépôt vide, cliquez **uploading an existing file**.
4. Glissez **le contenu** du dossier `carte-des-vins` (les fichiers `index.html`, `admin.html`, `config.js`, `common.js`, `carte.css`, `LISEZMOI.md`). Le dossier `supabase` n'est pas nécessaire en ligne.
   › **Commit changes**.
5. **Settings** › **Pages** (menu de gauche) › *Source* : **Deploy from a branch** › Branch : **main** / **(root)** › **Save**.
6. Patientez 1 à 2 minutes puis rechargez : l'adresse s'affiche en haut, du type
   `https://VOTRE-NOM.github.io/carte-des-vins/`

## Étape 5 : Utiliser

- **Carte clients** : `https://VOTRE-NOM.github.io/carte-des-vins/`
  - Sans colonne à emporter : ajoutez `?emporter=0` à l'adresse
  - Sans millésimes : `?millesimes=0`
  - Bouton **Imprimer / PDF** → choisir « Enregistrer au format PDF » (A4, une section par page).
- **Back office** : `https://VOTRE-NOM.github.io/carte-des-vins/admin.html` → connexion avec le compte de l'étape 2.
  - Bouton **QR code** : QR à imprimer pour les tables.
  - **Brouillon** : chaque modification est enregistrée aussitôt, mais les clients ne la voient pas encore. Le bandeau indique le nombre de modifications à publier.
  - **Aperçu ↗** : la carte telle qu'elle sera publiée (visible uniquement une fois connecté).
  - **Publier** : affiche la liste des changements, puis met la carte clients à jour (en direct sur les téléphones déjà ouverts).
  - **Versions publiées** : les 50 dernières versions ; « Republier » remet une ancienne version en ligne sans toucher au brouillon.
  - **Règle du droit de bouchon** : dans la fiche, un avertissement orange signale un droit de bouchon différent de la règle de la maison (5 € si le prix à emporter est de 25 € ou moins, 8 € au-delà, 10 € pour un magnum). Il ne bloque rien. Les prix historiques voulus sont listés dans `PRIX_HISTORIQUES` (admin.html).
  - **Fiche** d'un vin › *Présentation aux clients* : description, dégustation, accords, coup de cœur. Le ♡ du tableau marque un coup de cœur en un clic.
  - Historique détaillé de chaque modification : Supabase › *Table Editor* › table `historique`.

## Photos d'étiquettes

Sur la carte clients, toucher un vin qui a une photo d'étiquette ouvre sa fiche avec la photo en haut.
Les photos sont dans le dossier `etiquettes/`, une par vin, nommée d'après l'identifiant du vin (`v003.jpg` pour le Morgon Côte de Py, par exemple).
Pour en ajouter une : déposez `vXXX.jpg` dans `etiquettes/`, ajoutez `"vXXX"` dans la liste `ETIQUETTES` de `common.js`, puis augmentez `ETQ_V`.
Les magnums reprennent la photo de la bouteille 75 cl (liste `ETQ_ALIAS` de `common.js`).

## Éviter les régressions

- **Vérification automatique** : à chaque envoi, GitHub lance `outils/verifier.mjs` (onglet *Actions*). Une croix rouge = un problème à corriger (erreur de syntaxe, image de carte ou d'étiquette manquante, fichier oublié, numéro `?v=` différent d'une page à l'autre). On peut aussi la lancer soi-même : `node outils/verifier.mjs`.
- **Numéros de version** : quand `common.js`, `commande.js`, `export.js`, `accords.js` ou `carte.css` change, augmentez son `?v=` **dans toutes les pages** qui l'appellent (sinon les téléphones gardent l'ancienne version en cache). Pour une carte refaite : `CARTES_V` dans `common.js`.
- **Temps réel** : les back offices appliquent directement chaque modification reçue, sans relire toute la base ; une relecture complète n'a lieu qu'après une coupure réseau.
- **Nouvelle carte de vignoble** : suivre le document « Méthode des cartes des vignobles » (images dans `cartes/`, `REG_COURT`, `REG_ART`, `CARTES`, `carteDe()` dans `common.js`, `ZONES` et la barre des régions dans `index.html`).

## Modifier le site plus tard

- Changer un fichier : dans GitHub, ouvrez le fichier › icône crayon › modifiez › *Commit changes*. En ligne en ~1 minute.
- Ajouter un autre sommelier : Supabase › *Authentication* › *Add user*, puis *SQL Editor* :
  `insert into public.admins (email) values ('autre@exemple.fr');`
- Nom de domaine perso (ex. `carte.cavelespapa.fr`) : GitHub › Settings › Pages › *Custom domain*, puis chez votre registrar un enregistrement **CNAME** vers `VOTRE-NOM.github.io`.

## En cas de souci

| Symptôme | Cause probable |
|---|---|
| « Site non configuré » | `config.js` pas rempli ou pas envoyé sur GitHub |
| Carte vide / « ne peut pas être chargée » | Étape 1.4 ou 1.5 non exécutée, ou mauvaise clé |
| Connexion refusée | E-mail / mot de passe, ou utilisateur non « confirmé » (étape 2.2) |
| « Ce compte n'est pas autorisé » | L'e-mail n'est pas dans la table `admins` (étape 1.3) |
| Pas de mise à jour en direct | Rechargez la page ; vérifiez *Database › Publications › supabase_realtime* contient `vins`, `sections` et `publications` |
| « État de publication inconnu » | `migration-v3.sql` non exécuté |
| Mes changements n'apparaissent pas chez les clients | Ils sont en brouillon : cliquez **Publier** |

Note : sur l'offre gratuite, Supabase met le projet en pause après 7 jours **sans aucune visite**. Une carte consultée régulièrement ne sera pas concernée ; sinon, un clic sur *Restore* dans Supabase le relance.
