// Vérification automatique du site avant mise en ligne (aucune dépendance : node outils/verifier.mjs)
// Lancée par GitHub à chaque envoi (.github/workflows/verification.yml). Elle bloque les régressions
// les plus courantes : erreur de syntaxe JavaScript, fichier oublié, carte ou étiquette manquante,
// numéro de version (?v=) incohérent entre les pages.
import { readFileSync, existsSync, readdirSync } from 'node:fs';
import { Script } from 'node:vm';
import { createHash } from 'node:crypto';

const erreurs = [];
const err = m => erreurs.push(m);
const lire = f => readFileSync(f, 'utf8');
const pages = readdirSync('.').filter(f => f.endsWith('.html'));
const scripts = readdirSync('.').filter(f => f.endsWith('.js'));

// 1. Syntaxe de tous les scripts (fichiers .js et scripts intégrés aux pages)
const compile = (code, nom) => { try { new Script(code, { filename: nom }); } catch (e) { err(`${nom} : ${e.message}`); } };
for (const f of scripts) compile(lire(f), f);
for (const p of pages) {
  const html = lire(p); let i = 0;
  for (const m of html.matchAll(/<script(?![^>]*\bsrc=)([^>]*)>([\s\S]*?)<\/script>/g)) {
    i++; if (/type=["']?(application\/(ld\+)?json|module)/.test(m[1])) continue;
    compile(m[2], `${p} (script intégré n° ${i})`);
  }
}

// 2. Fichiers locaux appelés par les pages + même numéro de version partout
const versions = {};
for (const p of pages) {
  const html = lire(p);
  for (const m of html.matchAll(/(?:src|href)="([^":?#]+\.(?:js|css|png|jpg))(?:\?v=([\w.]+))?"/g)) {
    const [, f, v] = m;
    if (!existsSync(f)) err(`${p} appelle ${f}, absent du dépôt`);
    if (v) (versions[f] ||= {})[p] = v;
  }
}
for (const [f, par] of Object.entries(versions)) {
  if (new Set(Object.values(par)).size > 1) err(`${f} n'a pas le même ?v= partout : ${JSON.stringify(par)} (augmentez-le dans toutes les pages)`);
}

// 3. Cartes des vignobles : chaque carte déclarée a ses deux images, chaque zone/bouton une carte
const common = lire('common.js');
const bloc = nom => { const m = common.match(new RegExp(`const ${nom} = \\{([^}]*)\\}`)); return m ? [...m[1].matchAll(/(\w+):/g)].map(x => x[1]) : []; };
const cartes = bloc('CARTES');
if (!cartes.length) err('common.js : liste CARTES introuvable');
for (const k of cartes) for (const f of [`cartes/${k}.jpg`, `cartes/${k}-mini.jpg`]) if (!existsSync(f)) err(`carte ${k} : ${f} manquant`);
for (const k of bloc('REG_COURT')) if (!cartes.includes(k)) err(`REG_COURT.${k} sans carte dans CARTES`);
const index = lire('index.html');
const zones = (index.match(/const ZONES=\{([^;]*)\};/) || [, ''])[1];
for (const m of zones.matchAll(/(\w+):\[/g)) if (!cartes.includes(m[1])) err(`index.html ZONES.${m[1]} sans carte`);
for (const m of index.matchAll(/data-reg="(\w+)"/g)) if (!cartes.includes(m[1])) err(`index.html bouton ${m[1]} sans carte`);
for (const m of common.matchAll(/data-carte="(\w+)"/g)) if (!cartes.includes(m[1])) err(`common.js lien data-carte="${m[1]}" sans carte`);

// 4. Photos d'étiquettes déclarées
const etq = common.match(/const ETIQUETTES = new Set\(\[([^\]]*)\]\)/);
if (etq) for (const m of etq[1].matchAll(/"(\w+)"/g)) if (!existsSync(`etiquettes/${m[1]}.jpg`)) err(`étiquette ${m[1]} déclarée mais etiquettes/${m[1]}.jpg absent`);

// 5. Contrôle qualité : règles tirées des audits de décembre 2026 (voir QUALITE.md).
//    Chaque règle empêche le retour d'un défaut déjà corrigé.
const lireSi = f => existsSync(f) ? lire(f) : '';
const exportJs = lireSi('export.js');
const regle = (id, ok, m) => { if (!ok) err(`[${id}] ${m}`); };
// Q1 sauvegarde complète : toutes les pages et scripts, cartes tirées de common.js, étiquettes incluses
const SITE = (exportJs.match(/const SITE = \[([\s\S]*?)\];/) || [, ''])[1];
for (const f of [...pages, ...scripts, 'carte.css']) regle('Q1', SITE.includes(`'${f}'`), `export.js : ${f} absent de la sauvegarde (SITE)`);
regle('Q1', /Object\.keys\(Cave\.CARTES\)/.test(exportJs), 'export.js : la liste des cartes doit venir de Cave.CARTES, pas être recopiée');
regle('Q1', /etiquettesListe/.test(exportJs), 'export.js : les photos d’étiquettes doivent être sauvegardées');
// Q2 toutes les tables créées par les migrations sont exportées
const TABLES = (exportJs.match(/const TABLES = \[([^\]]*)\]/) || [, ''])[1];
if (existsSync('supabase')) for (const f of readdirSync('supabase').filter(x => x.endsWith('.sql')))
  for (const m of lire(`supabase/${f}`).matchAll(/create table (?:if not exists )?(?:public\.)?(\w+)/gi))
    regle('Q2', TABLES.includes(`'${m[1]}'`), `export.js : table ${m[1]} (supabase/${f}) absente de TABLES`);
// Q3 pas de table tronquée dans restauration.sql, pagination stable
regle('Q3', /tables\[t\]\.error/.test(exportJs.slice(exportJs.indexOf('function restoreSQL'), exportJs.indexOf('function readme'))), 'export.js : restoreSQL doit ignorer les tables en erreur');
regle('Q3', /\.order\([^)]*\)\.range\(/.test(exportJs), 'export.js : lecture paginée sans .order()');
for (const f of [...pages, ...scripts]) {
  const c = lire(f);
  // Q4 remplacements de modèle : pas de chaîne de remplacement (interprète $& et réinterprète les balises saisies)
  for (const m of c.matchAll(/\.replace\('\{\w+\}',\s*(?![^,)]*=>)/g)) err(`[Q4] ${f} : .replace('{…}', texte) : utiliser une fonction de remplacement`);
  // Q5 lien mailto : longueur contrôlée
  if (/location\.href\s*=\s*`mailto:/.test(c)) regle('Q5', /MAILTO_MAX/.test(c), `${f} : mailto sans contrôle de longueur (MAILTO_MAX)`);
  // Q6 fiches : pas d'envoi du formulaire entier, verrou contre le double envoi
  regle('Q6', !/\.update\(o\)/.test(c), `${f} : update(o) renvoie toute la fiche (écrase les modifications faites ailleurs) : n'envoyer que les champs modifiés`);
  if (/addEventListener\('submit'/.test(c) && /drawer/.test(c)) regle('Q6', /drawerBusy/.test(c), `${f} : fiche sans verrou contre le double envoi`);
  // Q7 suppression de section / rayon confirmée
  for (const l of c.split('\n')) if (/from\('(bar_)?sections'\)\.delete\(\)/.test(l)) regle('Q7', /confirm\(/.test(l), `${f} : suppression de section sans confirmation`);
  // Q8 écritures dont le résultat est ignoré (« await sb.from(...) » seul)
  c.split('\n').forEach((l, i) => { if (/^\s*(if \([^)]*\)\s*)?await sb\.(from|rpc)\(/.test(l)) err(`[Q8] ${f}:${i + 1} : résultat de l’écriture ignoré (tester {error})`); });
  // Q9 pas de secret côté navigateur
  regle('Q9', !/service_role|sb_secret_/.test(c.replace(/N'utilisez JAMAIS la clé "service_role"[^\n]*/g, '')), `${f} : clé secrète Supabase dans le code`);
}
// Q10 la documentation suit le dépôt : chaque page et chaque migration est citée dans LISEZMOI.md
const lisez = lireSi('LISEZMOI.md');
for (const f of [...pages, ...(existsSync('supabase') ? readdirSync('supabase').filter(x => x.endsWith('.sql')).map(x => `supabase/${x}`) : [])])
  regle('Q10', lisez.includes(f.replace('supabase/', '')), `LISEZMOI.md ne cite pas ${f}`);

// Q11 / Q12 : cartes dessinées à partir de l'INAO (outils/cartes) — contrôle des communes et des étiquettes
const sha = f => createHash('sha256').update(readFileSync(f)).digest('hex');
if (existsSync('outils/cartes')) for (const f of readdirSync('outils/cartes').filter(x => x.endsWith('-aires.json'))) {
  const k = f.replace('-aires.json', ''), dir = 'outils/cartes/';
  const inao = existsSync(dir + k + '-controle-inao.json') ? JSON.parse(lire(dir + k + '-controle-inao.json')) : null;
  regle('Q11', inao, `carte ${k} : contrôle INAO absent (${k}-controle-inao.json)`);
  if (inao) {
    regle('Q11', inao.aires_json_sha256 === sha(dir + f), `carte ${k} : la liste des communes a changé depuis le dernier contrôle INAO (relancer le contrôle)`);
    regle('Q11', inao.non_resolus === 0, `carte ${k} : ${inao.non_resolus} commune(s) INAO sans contour : l'aire serait trouée`);
  }
  const et = existsSync(dir + k + '-controle-etiquettes.json') ? JSON.parse(lire(dir + k + '-controle-etiquettes.json')) : null;
  regle('Q12', et, `carte ${k} : contrôle des étiquettes absent (${k}-controle-etiquettes.json)`);
  if (et) {
    regle('Q12', existsSync(`cartes/${k}.jpg`) && et.image_sha256 === sha(`cartes/${k}.jpg`), `carte ${k} : l'image a changé depuis le contrôle des étiquettes (relancer le contrôle)`);
    for (const c of et.chevauchements || []) err(`[Q12] carte ${k} : « ${c[0]} » chevauche « ${c[1]} »`);
  }
}

if (erreurs.length) { console.error(`✗ ${erreurs.length} problème(s) :\n- ` + erreurs.join('\n- ')); process.exit(1); }
console.log(`✓ Site vérifié : ${pages.length} pages, ${scripts.length} scripts, ${cartes.length} cartes, règles qualité Q1 à Q12 respectées.`);
