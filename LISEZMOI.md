# Carte des vins : Cave Les Papa

Site autonome : carte publique en temps réel + back office sommelier.

| Fichier | Rôle |
|---|---|
| `index.html` | Carte publique (pour les clients, QR code, impression / PDF) |
| `admin.html` | Back office sommelier (connexion obligatoire) |
| `config.js` | **À remplir** : adresse et clé Supabase |
| `common.js`, `carte.css` | Code partagé (ne pas modifier) |
| `supabase/schema.sql` | Création de la base (à exécuter une fois) |
| `supabase/donnees.sql` | Vos 232 vins et 9 sections (à exécuter une fois) |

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
  - Chaque modification apparaît en direct sur la carte ouverte chez les clients.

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
| Pas de mise à jour en direct | Rechargez la page ; vérifiez *Database › Publications › supabase_realtime* contient `vins` et `sections` |

Note : sur l'offre gratuite, Supabase met le projet en pause après 7 jours **sans aucune visite**. Une carte consultée régulièrement ne sera pas concernée ; sinon, un clic sur *Restore* dans Supabase le relance.
