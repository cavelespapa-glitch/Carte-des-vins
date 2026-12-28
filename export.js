/* Exporter tout — Cave Les Papa
   Crée une copie de secours complète dans un dossier du PC (Chrome / Edge),
   ou un fichier .zip sur les autres navigateurs. Contenu :
   - Carte hors ligne.html : la carte publiée, consultable sans internet ni Supabase
   - site/ : les fichiers du site, pour le remettre en ligne ailleurs
   - donnees/ : toutes les tables (JSON), le catalogue (CSV) et le script de restauration SQL */
(function () {
  if (!window.Cave) return;
  const { sb, state, C } = Cave;
  const $ = s => document.querySelector(s);
  const today = () => new Date().toISOString().slice(0, 10);
  const enc = new TextEncoder();
  // Listes tirées de common.js : une nouvelle carte ou étiquette est sauvegardée sans retoucher ce fichier (audit)
  const CARTES_F = Object.keys(Cave.CARTES).flatMap(k => [`cartes/${k}.jpg`, `cartes/${k}-mini.jpg`]);
  const SITE = [...CARTES_F, ...(Cave.etiquettesListe ? Cave.etiquettesListe() : []), 'index.html', 'admin.html', 'bar.html', 'spiritueux.html', 'common.js', 'carte.css', 'config.js', 'commande.js', 'export.js', 'accords.js', 'accords-admin.js', 'logo-papa.png', 'LISEZMOI.md'];
  const TABLES = ['admins', 'sections', 'vins', 'publications', 'commande_fournisseurs', 'commandes', 'historique', 'bar_sections', 'bar_produits', 'bar_commandes', 'paniers', 'accords_plats', 'spiritueux_publications'];
  const RESTORE_ORDER = ['admins', 'sections', 'vins', 'commande_fournisseurs', 'commandes', 'publications', 'bar_sections', 'bar_produits', 'bar_commandes', 'paniers', 'accords_plats', 'spiritueux_publications'];

  /* ---------- lecture ---------- */
  async function readTable(t) {
    const out = [];
    for (let from = 0; ; from += 1000) {
      const pk = t === 'commande_fournisseurs' ? 'nom' : t === 'paniers' ? 'cote' : t === 'admins' ? 'email' : 'id';
      const r = await sb.from(t).select('*').order(pk).range(from, from + 999); // ordre stable entre les pages
      if (r.error) return { error: r.error.message, rows: out };
      out.push(...(r.data || []));
      if (!r.data || r.data.length < 1000) return { rows: out };
    }
  }
  async function fetchBytes(path) {
    const r = await fetch(path + '?export=' + Date.now(), { cache: 'no-store' });
    if (!r.ok) throw new Error(path + ' : ' + r.status);
    return new Uint8Array(await r.arrayBuffer());
  }
  const b64 = u8 => { let s = ''; for (let i = 0; i < u8.length; i += 0x8000) s += String.fromCharCode.apply(null, u8.subarray(i, i + 0x8000)); return btoa(s) };
  const txt = u8 => new TextDecoder().decode(u8);

  /* ---------- carte hors ligne ---------- */
  function offlineCarte(site, carte) {
    const logo = 'data:image/png;base64,' + b64(site['logo-papa.png']);
    let h = txt(site['index.html']);
    const css = txt(site['carte.css']);
    const common = txt(site['common.js']).replace(/<\/script/gi, '<\\/script');
    const data = JSON.stringify(carte).replace(/</g, '\\u003c');
    h = h.replace(/<link rel="stylesheet" href="carte\.css[^"]*">/, () => `<style>\n${css}\n</style>`);
    h = h.replace(/<link rel="icon"[^>]*>/, () => `<link rel="icon" type="image/png" href="${logo}">`);
    h = h.replace(/<script src="https:\/\/cdn\.jsdelivr\.net\/npm\/@supabase[^>]*><\/script>\s*/, '');
    h = h.replace(/<script src="config\.js[^"]*"><\/script>/, () => `<script>window.CAVE_CONFIG=${JSON.stringify({ nomCave: C.nomCave || 'Cave Les Papa' })};<\/script>`);
    h = h.replace(/<script src="common\.js[^"]*"><\/script>/, () => `<script>\n${common}\n<\/script>`);
    const pub = carte.publieLe ? new Date(carte.publieLe).toLocaleString('fr-FR') : 'date inconnue';
    const app = `<script>
(function(){
  const carte=${data};
  const params=new URLSearchParams(location.search);
  const opt={out:params.get('emporter')!=='0',mil:params.get('millesimes')!=='0',interactive:true};
  const el=document.getElementById('carte'),fiche=document.getElementById('fiche');
  el.classList.toggle('no-out',!opt.out);
  el.innerHTML=Cave.carteHTML(carte,opt);
  el.querySelectorAll('img[src="logo-papa.png"]').forEach(i=>i.src=${JSON.stringify(logo)});
  document.getElementById('printBtn').onclick=()=>window.print();
  el.addEventListener('click',e=>{const b=e.target.closest('[data-vin]');if(!b)return;
    const w=carte.vins.find(v=>String(v.id)===b.dataset.vin);if(!w)return;
    const s=carte.sections.find(x=>x.id===w.section);
    document.getElementById('ficheCorps').innerHTML=Cave.ficheHTML(w,s,opt);fiche.showModal();});
  document.getElementById('ficheFermer').onclick=()=>fiche.close();
  fiche.addEventListener('click',e=>{if(e.target===fiche)fiche.close()});
})();
<\/script>`;
    h = h.replace(/<script>\s*\(function\(\)\{[\s\S]*<\/script>\s*<\/body>/, () => app + '\n</body>');
    h = h.replace('<div class="apercu" id="apercuBar" hidden><b>Aperçu du brouillon</b>', `<div class="apercu" id="apercuBar"><b>Copie hors ligne</b>`)
      .replace(/<span id="apercuTxt">[^<]*<\/span>/, `<span id="apercuTxt">Carte publiée le ${pub}, sauvegardée le ${new Date().toLocaleDateString('fr-FR')}. Fonctionne sans internet.</span>`);
    h = h.replace(/<title>[^<]*<\/title>/, '<title>La cave (copie hors ligne) — Cave Les Papa</title>');
    return h;
  }

  /* ---------- restauration SQL ---------- */
  function restoreSQL(tables) {
    const q = s => "'" + String(s).replace(/'/g, "''") + "'";
    let s = `-- Restauration des données — Cave Les Papa — sauvegarde du ${today()}
-- À exécuter dans Supabase › SQL Editor, sur une base dont la structure existe déjà
-- (installation : schema.sql puis migrations). Les lignes existantes de même id sont conservées.
begin;
`;
    for (const t of RESTORE_ORDER) {
      if (!tables[t] || tables[t].error) { s += `\n-- ${t} : NON EXPORTÉE (${tables[t] ? tables[t].error : 'absente'}), rien à restaurer\n`; continue } // pas de table tronquée (audit)
      const rows = tables[t].rows;
      if (!rows || !rows.length) continue;
      const pk = t === 'commande_fournisseurs' ? 'nom' : t === 'paniers' ? 'cote' : t === 'admins' ? 'email' : 'id';
      s += `\n-- ${t} : ${rows.length} ligne(s)\ninsert into public.${t}\n  select * from jsonb_populate_recordset(null::public.${t}, ${q(JSON.stringify(rows))}::jsonb)\non conflict (${pk}) do nothing;\n`;
      if (t === 'commandes' || t === 'publications' || t === 'bar_commandes' || t === 'accords_plats' || t === 'spiritueux_publications') s += `select setval(pg_get_serial_sequence('public.${t}','id'), (select coalesce(max(id),1) from public.${t}));\n`;
    }
    return s + '\ncommit;\n';
  }

  function readme(tables, carte) {
    const n = t => tables[t] ? (tables[t].error ? 'non exportée (' + tables[t].error + ')' : tables[t].rows.length + ' ligne(s)') : '—';
    return `CAVE LES PAPA — COPIE DE SECOURS DU ${new Date().toLocaleString('fr-FR')}
==========================================================

1. « Carte hors ligne.html »
   Double-cliquez : la carte publiée s'ouvre dans le navigateur, sans internet
   et sans Supabase (fiches détaillées et impression comprises).
   À utiliser si le site ou la base est indisponible pendant le service.
   Carte publiée le : ${carte && carte.publieLe ? new Date(carte.publieLe).toLocaleString('fr-FR') : 'inconnu'} — ${carte ? carte.vins.length : 0} vins.

2. Dossier « site »
   Copie des fichiers du site. Pour le remettre en ligne : déposer ces fichiers
   sur un nouveau dépôt GitHub (Pages activé) ou tout autre hébergement statique.
   Il reste relié à la même base Supabase (config.js).

3. Dossier « donnees »
   - une copie JSON de chaque table :
       sections ${n('sections')}, vins ${n('vins')}, publications ${n('publications')},
       commande_fournisseurs ${n('commande_fournisseurs')}, commandes ${n('commandes')},
       historique ${n('historique')}
   - catalogue.csv : le catalogue complet, lisible dans Excel
     (prix d'achat, fournisseurs, stock et notes internes compris).
   - restauration.sql : recharge toutes les données dans une base Supabase
     dont la structure a été créée (schema.sql puis les scripts de migration).

ATTENTION : ce dossier contient des données privées (prix d'achat, fournisseurs,
commandes). Gardez-le sur votre PC ou un support personnel, ne le publiez pas.
`;
  }

  /* ---------- zip (sans compression) ---------- */
  const CRC = (() => { const t = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0 } return t })();
  const crc32 = u8 => { let c = 0xFFFFFFFF; for (let i = 0; i < u8.length; i++) c = CRC[(c ^ u8[i]) & 0xFF] ^ (c >>> 8); return (c ^ 0xFFFFFFFF) >>> 0 };
  function zip(files) {
    const parts = [], central = []; let off = 0;
    const d = new Date(), dt = ((d.getHours() << 11) | (d.getMinutes() << 5) | (d.getSeconds() >> 1)) & 0xFFFF, dd = (((d.getFullYear() - 1980) << 9) | ((d.getMonth() + 1) << 5) | d.getDate()) & 0xFFFF;
    for (const [name, data] of files) {
      const nm = enc.encode(name), crc = crc32(data);
      const h = new DataView(new ArrayBuffer(30));
      h.setUint32(0, 0x04034b50, true); h.setUint16(4, 20, true); h.setUint16(6, 0x0800, true); h.setUint16(8, 0, true);
      h.setUint16(10, dt, true); h.setUint16(12, dd, true); h.setUint32(14, crc, true); h.setUint32(18, data.length, true); h.setUint32(22, data.length, true);
      h.setUint16(26, nm.length, true); h.setUint16(28, 0, true);
      parts.push(new Uint8Array(h.buffer), nm, data);
      const c = new DataView(new ArrayBuffer(46));
      c.setUint32(0, 0x02014b50, true); c.setUint16(4, 20, true); c.setUint16(6, 20, true); c.setUint16(8, 0x0800, true); c.setUint16(10, 0, true);
      c.setUint16(12, dt, true); c.setUint16(14, dd, true); c.setUint32(16, crc, true); c.setUint32(20, data.length, true); c.setUint32(24, data.length, true);
      c.setUint16(28, nm.length, true); c.setUint32(42, off, true);
      central.push(new Uint8Array(c.buffer), nm);
      off += 30 + nm.length + data.length;
    }
    const csize = central.reduce((s, p) => s + p.length, 0);
    const e = new DataView(new ArrayBuffer(22));
    e.setUint32(0, 0x06054b50, true); e.setUint16(8, files.length, true); e.setUint16(10, files.length, true); e.setUint32(12, csize, true); e.setUint32(16, off, true);
    return new Blob([...parts, ...central, new Uint8Array(e.buffer)], { type: 'application/zip' });
  }

  /* ---------- écriture ---------- */
  async function writeToFolder(root, folder, files) {
    const base = await root.getDirectoryHandle(folder, { create: true });
    for (const [path, data] of files) {
      const segs = path.split('/'); let dir = base;
      for (const s of segs.slice(0, -1)) dir = await dir.getDirectoryHandle(s, { create: true });
      const fh = await dir.getFileHandle(segs[segs.length - 1], { create: true });
      const w = await fh.createWritable(); await w.write(data); await w.close();
    }
  }
  const toast = t => { const el = $('#toast'); if (!el) return alert(t); el.textContent = t; el.hidden = false; clearTimeout(toast.t); toast.t = setTimeout(() => el.hidden = true, 5000) };

  async function exportAll(btn) {
    const folder = `Cave Les Papa - sauvegarde ${today()}`;
    let root = null;
    if (window.showDirectoryPicker) {
      try { root = await window.showDirectoryPicker({ id: 'papa-sauvegarde', mode: 'readwrite', startIn: 'documents' }) }
      catch (e) { if (e && e.name === 'AbortError') return; root = null }
    }
    const label = btn.textContent; btn.disabled = true; btn.textContent = 'Export en cours…';
    try {
      const site = {};
      const manquants = [];
      for (const f of SITE) { try { site[f] = await fetchBytes(f) } catch (e) { manquants.push(f) } } // signalés, plus avalés (audit)
      const tables = {};
      for (const t of TABLES) tables[t] = await readTable(t);
      let carte = null; try { carte = await Cave.loadPublished() } catch (e) { manquants.push('carte publiée (Carte hors ligne.html)') }
      const files = [];
      const add = (p, v) => files.push([p, typeof v === 'string' ? enc.encode(v) : v]);
      add('LISEZMOI.txt', readme(tables, carte).replace(/\n/g, '\r\n'));
      if (carte && site['index.html'] && site['common.js'] && site['carte.css'] && site['logo-papa.png']) add('Carte hors ligne.html', offlineCarte(site, carte));
      for (const [f, d] of Object.entries(site)) { add('site/' + f, d); if (/^(cartes|etiquettes)\//.test(f)) add(f, d) }
      for (const [t, r] of Object.entries(tables)) if (!r.error) add(`donnees/${t}.json`, JSON.stringify(r.rows, null, 1));
      if (typeof window.__papaCSV === 'function') add('donnees/catalogue.csv', '﻿' + window.__papaCSV());
      add('donnees/restauration.sql', restoreSQL(tables));
      const nb = tables.vins.rows.length, errs = Object.entries(tables).filter(([, r]) => r.error).map(([t]) => t).concat(manquants);
      if (manquants.length) add('MANQUANTS.txt', 'Fichiers non sauvegardés :\r\n' + manquants.join('\r\n'));
      if (root) {
        await writeToFolder(root, folder, files);
        toast(`Copie enregistrée dans « ${root.name} / ${folder} » : ${files.length} fichiers, ${nb} vins.` + (errs.length ? ` Non exporté : ${errs.join(', ')}.` : ''));
      } else {
        const url = URL.createObjectURL(zip(files.map(([p, d]) => [folder + '/' + p, d])));
        const a = document.createElement('a'); a.href = url; a.download = folder + '.zip'; document.body.appendChild(a); a.click(); a.remove();
        setTimeout(() => URL.revokeObjectURL(url), 600000); // 10 min : laisse le temps de répondre à la fenêtre « Enregistrer sous »
        toast(`Sauvegarde téléchargée (${folder}.zip) : ${nb} vins.` + (errs.length ? ` Non exporté : ${errs.join(', ')}.` : ' Décompressez-la dans le dossier de votre choix.'));
      }
      try { localStorage.setItem('papa.export.last', new Date().toISOString()) } catch (e) {}
    } catch (e) {
      toast('Export interrompu : ' + (e && e.message || e));
    } finally { btn.disabled = false; btn.textContent = label }
  }

  function mount() {
    const ref = $('#exportBtn'); if (!ref || $('#exportAllBtn')) return;
    const b = document.createElement('button');
    b.className = 'btn'; b.id = 'exportAllBtn'; b.type = 'button';
    b.textContent = 'Exporter tout (copie de secours)';
    let last = null; try { last = localStorage.getItem('papa.export.last') } catch (e) {}
    b.title = last ? 'Dernière copie : ' + new Date(last).toLocaleString('fr-FR') : 'Aucune copie faite depuis cet appareil';
    ref.after(b);
    b.addEventListener('click', () => { const m = $('#toolsMenu'); if (m) m.open = false; exportAll(b) });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mount); else mount();
})();
