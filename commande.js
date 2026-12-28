/* Mode commande — Cave Les Papa
   Panier par fournisseur, paliers de prix, mail pré-rempli, historique.
   Données : tables Supabase commande_fournisseurs / commandes (à créer dans Supabase, voir supabase/).
   Tant que le script n'est pas passé, tout est gardé sur cet appareil (localStorage). */
(function () {
  if (!window.Cave) return;
  const { sb, state, esc } = Cave;
  const $ = s => document.querySelector(s);
  // Réglages propres à chaque back office (vin par défaut ; le back office bar définit window.CMD_CONF)
  const K = Object.assign({ cote: 'cave', titre: 'Cave', table: 'commandes', cle: 'papa.cmd.', sujet: 'Commande Les Papa', horsListe: 'hors carte', seulActifs: 'Sur la carte seulement', recherche: 'Rechercher un vin, un producteur…', rien: 'Aucun vin trouvé.' }, window.CMD_CONF || {});
  // L'autre back office : ses commandes chez un fournisseur commun partent dans le même mail (bar d'abord, puis cave)
  const AUTRE = K.cote === 'bar' ? { cote: 'cave', titre: 'Cave', produits: 'vins', table: 'commandes' } : { cote: 'bar', titre: 'Bar', produits: 'bar_produits', table: 'bar_commandes' };
  const fromBar = p => ({ id: p.id, section: p.section, ordre: p.ordre, actif: p.actif, producteur: p.marque || '', cuvee: p.nom || '', appellation: p.categorie || '', millesime: p.millesime || p.age || '', format: p.contenance || '', couleur: null, fournisseur: p.fournisseur || '', prixAchat: p.prixAchat == null ? null : Number(p.prixAchat) });
  const fromVin = w => ({ ...w, prixAchat: w.prixAchat == null ? null : Number(w.prixAchat) });
  const LS = k => K.cle + k;
  const ls = {
    get(k, d) { try { const v = localStorage.getItem(LS(k)); return v ? JSON.parse(v) : d } catch (e) { return d } },
    set(k, v) { try { localStorage.setItem(LS(k), JSON.stringify(v)) } catch (e) {} }
  };
  const eur = n => n == null || isNaN(n) ? '' : n.toLocaleString('fr-FR', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + ' €';
  const SANS = '(sans fournisseur)';
  const DEF_PALIERS = [24, 60, 120, 300, 600];
  const DEF_MODELE = 'Bonjour, voici la commande de la semaine pour les Papa :\n\n{lignes}\n\nMerci beaucoup et bonne semaine';

  let cart = ls.get('panier', {});           // { vinId: qty }
  let notes = ls.get('notes', {});           // { fournisseur: note libre }
  let fourn = {};                            // { nom: {email, contact, modele, franco, paliers} }
  let hist = [];                             // commandes enregistrées
  let pushT = null;
  let autreCart = {}, autreItems = new Map(); // panier de l'autre back office (lecture seule ici)
  let paniersDb = true;                      // table paniers disponible ? (sinon panier gardé sur l'appareil)
  let db = true;                             // tables Supabase disponibles ?
  let view = 'panier', q = '', fF = '', onlyCarte = false;

  /* ---------- données ---------- */
  async function load() {
    try {
      const [a, b] = await Promise.all([
        sb.from('commande_fournisseurs').select('*'),
        sb.from(K.table).select('*').order('cree_le', { ascending: false }).limit(200)
      ]);
      if (a.error || b.error) throw a.error || b.error;
      db = true; fourn = {}; (a.data || []).forEach(r => fourn[r.nom] = r); hist = b.data || [];
    } catch (e) {
      // Mode « sur cet appareil » seulement si les tables n'existent pas ; une coupure réseau
      // ou une session expirée ne doit pas faire écrire les commandes en local sans le dire (audit I4)
      if (tableAbsente(e)) { db = false; fourn = ls.get('fourn', {}); hist = ls.get('hist', []); }
      else { db = true; toast('Commandes illisibles pour le moment : vérifiez la connexion, puis rouvrez.'); }
    }
    await loadPaniers();
  }
  // Paniers enregistrés dans la base : le même panier sur téléphone et PC, et visible de l'autre back office
  async function loadPaniers() {
    try {
      if (pushT) { clearTimeout(pushT); pushT = null; await pushCart() } // envoyer d'abord les derniers changements
      const r = await sb.from('paniers').select('*');
      if (r.error) throw r.error;
      paniersDb = true;
      const mine = (r.data || []).find(x => x.cote === K.cote), other = (r.data || []).find(x => x.cote === AUTRE.cote);
      // un envoi précédent a échoué : le panier de l'appareil est le plus récent, on ne l'écrase pas (audit I3)
      if (mine && !pushFail) cart = clean(mine.contenu); else if (Object.keys(cart).length) await pushCart();
      ls.set('panier', cart);
      autreCart = clean(other && other.contenu);
      const ids = Object.keys(autreCart); autreItems = new Map();
      if (ids.length) {
        const p = await sb.from(AUTRE.produits).select('*').in('id', ids);
        if (p.error) toast('Panier de l’autre back office illisible pour le moment');
        (p.data || []).forEach(x => autreItems.set(String(x.id), AUTRE.cote === 'bar' ? fromBar(x) : fromVin(x)));
      }
    } catch (e) { paniersDb = false; autreCart = {}; autreItems = new Map() }
  }
  const tableAbsente = e => !!e && (e.code === '42P01' || e.code === 'PGRST205' || /does not exist|schema cache|introuvable/i.test(e.message || ''));
  const clean = c => { const o = {}; for (const [k, v] of Object.entries(c || {})) if (Number(v) > 0) o[k] = Math.round(Number(v)); return o };
  let pushFail = false;
  const envoiEnCours = new Set();      // fournisseurs dont le mail est en cours de préparation
  const MAILTO_MAX = 1800;             // au-delà, certaines messageries tronquent le lien mailto
  async function pushPanier(cote, contenu) {
    if (!paniersDb) return true;
    const r = await sb.from('paniers').upsert({ cote, contenu, maj_le: new Date().toISOString() });
    if (r && r.error) { pushFail = true; toast('Panier non enregistré en ligne : il reste gardé sur cet appareil.'); return false }
    if (cote === K.cote) pushFail = false;
    return true;
  }
  const pushCart = () => pushPanier(K.cote, cart);
  const pushAutre = () => pushPanier(AUTRE.cote, autreCart);
  async function saveFourn(nom, patch) {
    const avant = fourn[nom];
    fourn[nom] = { ...(fourn[nom] || { nom }), ...patch, nom };
    if (db) { const r = await sb.from('commande_fournisseurs').upsert(fourn[nom]); if (r && r.error) { if (avant) fourn[nom] = avant; else delete fourn[nom]; toast('Réglage non enregistré'); return } }
    else ls.set('fourn', fourn);
  }
  async function saveCmd(c) {
    if (db) {
      const row = { cree_le: new Date().toISOString(), fournisseur: c.fournisseur, lignes: c.lignes, statut: c.statut, note: c.note || null, envoye_le: c.envoye_le || null };
      const r = await sb.from(K.table).insert(row);
      if (r && r.error) { toast('Commande non enregistrée'); return false }
      await load();
    } else { hist.unshift({ id: 'l' + Date.now(), cree_le: new Date().toISOString(), ...c }); ls.set('hist', hist) }
    return true;
  }
  async function setStatut(id, statut) {
    const h = hist.find(x => String(x.id) === String(id)); if (!h) return;
    const avant = { statut: h.statut, envoye_le: h.envoye_le };
    h.statut = statut; if (statut === 'envoyée' && !h.envoye_le) h.envoye_le = new Date().toISOString();
    if (db) { const r = await sb.from(K.table).update({ statut, envoye_le: h.envoye_le || null }).eq('id', h.id).select('id'); if (r.error || !(r.data || []).length) { Object.assign(h, avant); return false } }
    else ls.set('hist', hist);
    return true;
  }
  const persistCart = () => { ls.set('panier', cart); badge(); clearTimeout(pushT); pushT = setTimeout(() => { pushT = null; pushCart().catch(() => {}) }, 400) };
  async function insertCmd(table, c) {
    const row = { cree_le: new Date().toISOString(), fournisseur: c.fournisseur, lignes: c.lignes, statut: c.statut, note: c.note || null, envoye_le: null };
    const r = await sb.from(table).insert(row); return !(r && r.error);
  }

  /* ---------- calculs ---------- */
  const wines = () => [...state.wines.values()];
  const rawF = w => (w.fournisseur || '').trim() || SANS;
  // Fournisseur de commande : un fournisseur peut être « livré avec » un autre (ex. Lionel Osmin → Puyobrau)
  const fOf = w => { const r = rawF(w), v = ((fourn[r] || {}).livre_par || '').trim(); return v && v !== r ? v : r };
  const byF = (a, b) => (a === SANS) - (b === SANS) || a.localeCompare(b, 'fr');
  // Ordre de la carte : sections dans leur ordre, puis vins dans leur ordre ; les vins sans section à la fin
  function carteCmp() {
    const sr = new Map([...state.sections].sort((a, b) => (a.ordre ?? 0) - (b.ordre ?? 0)).map((x, i) => [x.id, i]));
    const r = w => sr.has(w.section) ? sr.get(w.section) : 1e6;
    return (a, b) => r(a) - r(b) || (a.ordre ?? 0) - (b.ordre ?? 0) || (a.producteur || '').localeCompare(b.producteur || '', 'fr');
  }
  const cfg = nom => fourn[nom] || {};
  const paliers = nom => { const p = cfg(nom).paliers; return Array.isArray(p) && p.length ? p.map(Number).filter(n => n > 0).sort((a, b) => a - b) : DEF_PALIERS };
  const franco = nom => cfg(nom).franco ?? 24;
  function groups() {
    const g = {};
    for (const [id, qty] of Object.entries(cart)) {
      const w = state.wines.get(id); if (!w || !(qty > 0)) continue;
      const k = fOf(w); (g[k] = g[k] || []).push({ w, qty });
    }
    const cmp = carteCmp();
    for (const k in g) g[k].sort((a, b) => cmp(a.w, b.w));
    return Object.entries(g).sort((a, b) => byF(a[0], b[0]));
  }
  function autreGroups() {
    const g = {};
    for (const [id, qty] of Object.entries(autreCart)) {
      const w = autreItems.get(String(id)); if (!w || !(qty > 0)) continue;
      const k = fOf(w); (g[k] = g[k] || []).push({ w, qty });
    }
    for (const k in g) g[k].sort((a, b) => String(a.w.section || '').localeCompare(String(b.w.section || '')) || (a.w.ordre ?? 0) - (b.w.ordre ?? 0));
    return g;
  }
  // Tous les fournisseurs ayant quelque chose à commander, d'un côté ou de l'autre
  function allGroups() {
    const mine = Object.fromEntries(groups()), other = autreGroups();
    return [...new Set([...Object.keys(mine), ...Object.keys(other)])].sort(byF).map(nom => ({ nom, mine: mine[nom] || [], other: other[nom] || [] }));
  }
  // Partie bar d'abord, puis partie cave
  const parts = g => K.cote === 'bar' ? [['Bar', g.mine], ['Cave', g.other]] : [['Bar', g.other], ['Cave', g.mine]];
  function palierTxt(nom, n) {
    const p = paliers(nom), fr = franco(nom);
    const atteint = p.filter(x => x <= n).pop(), next = p.find(x => x > n);
    let t = atteint ? `Palier ${atteint} bt atteint` : 'Aucun palier atteint';
    if (next) t += ` · encore ${next - n} bt pour le palier ${next}`;
    return { t, ok: n >= fr, fr };
  }
  const label = w => [w.producteur, w.cuvee, w.appellation, w.millesime, w.couleur].filter(Boolean).join(' — ') + (w.format && !/^bouteille/i.test(w.format) ? ` (${w.format})` : '');
  // Pastille de couleur du vin (rouge, blanc, rosé…) pour distinguer les cuvées de même nom
  const COUL = { rouge: '#8e1b2e', 'blanc': '#efd97a', 'rosé': '#f2a2b4', effervescent: '#d8c27a', 'sans alcool': '#9aa0a6' };
  const dot = w => { const c = (w.couleur || '').toLowerCase(), k = COUL[c]; return k ? `<i class="pastille" style="background:${k}" title="${esc(c)}"></i>` : '' };
  const lignesOf = items => items.map(({ w, qty }) => ({ id: w.id, qty, label: label(w), prixAchat: w.prixAchat ?? null }));
  function mailFor(nom, g, note) {
    const ps = parts(g).filter(([, items]) => items.length), deux = ps.length > 1;
    const n = ps.reduce((s, [, items]) => s + items.reduce((t, i) => t + i.qty, 0), 0);
    const bloc = items => lignesOf(items).map(l => `- ${l.qty} × ${l.label}`).join('\n');
    const txt = (deux ? ps.map(([t, items]) => `${t} :\n${bloc(items)}`).join('\n\n') : bloc(ps[0][1])) + (note ? `\n\nRemarque : ${note}` : '');
    const vals = { lignes: txt, bouteilles: String(n), fournisseur: nom, contact: cfg(nom).contact || '', date: new Date().toLocaleDateString('fr-FR') };
    // un seul passage, remplaçant en fonction : un « $& » ou un « {contact} » saisi n'est pas réinterprété
    const body = (cfg(nom).modele || DEF_MODELE).replace(/\{(lignes|bouteilles|fournisseur|contact|date)\}/g, (_, k) => vals[k]);
    const subject = `${deux ? 'Commande Les Papa (bar + cave)' : ps[0][0] === 'Bar' ? 'Commande bar Les Papa' : 'Commande Les Papa'} — ${new Date().toLocaleDateString('fr-FR')} — ${n} bt`;
    return { subject, body, to: cfg(nom).email || '' };
  }

  /* ---------- interface ---------- */
  const toast = t => { const el = $('#toast'); if (!el) return; el.textContent = t; el.hidden = false; clearTimeout(toast.t); toast.t = setTimeout(() => el.hidden = true, 2800) };
  function badge() { const n = Object.values(cart).reduce((s, v) => s + (v > 0 ? v : 0), 0); const b = $('#cmdBtn'); if (b) b.querySelector('span').textContent = n ? ` (${n})` : '' }

  function mount() {
    const top = $('header.top #addBtn'); if (!top || $('#cmdBtn')) return;
    const btn = document.createElement('button');
    btn.className = 'btn'; btn.id = 'cmdBtn'; btn.type = 'button'; btn.innerHTML = 'Commande<span></span>';
    top.before(btn); btn.addEventListener('click', open);
    const ov = document.createElement('div');
    ov.className = 'cmd-ov'; ov.id = 'cmdOv'; ov.hidden = true;
    ov.innerHTML = `<section class="cmd" role="dialog" aria-modal="true" aria-labelledby="cmdT">
      <header><h2 id="cmdT">Mode commande</h2>
        <div class="cmd-tabs" role="tablist">
          <button type="button" data-v="panier" role="tab">Panier</button>
          <button type="button" data-v="histo" role="tab">Historique</button>
          <button type="button" data-v="reglages" role="tab">Fournisseurs</button>
        </div>
        <button class="btn ghost" type="button" id="cmdClose" aria-label="Fermer">✕</button></header>
      <div class="cmd-info" id="cmdInfo" hidden></div>
      <div class="cmd-body" id="cmdBody"></div></section>`;
    document.body.appendChild(ov);
    ov.addEventListener('click', onClick); ov.addEventListener('input', onInput); ov.addEventListener('change', onChange);
    ov.addEventListener('focusin', e => { if (e.target.dataset && e.target.dataset.qi != null) setTimeout(() => e.target.select(), 0) });
    ov.addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.dataset && e.target.dataset.qi != null) e.target.blur() });
    document.addEventListener('keydown', e => { if (e.key === 'Escape' && !ov.hidden) close() });
    badge();
  }
  // Blocage du défilement de la page derrière la fenêtre (iPhone : position fixed, sinon la page remonte)
  let pageY = 0;
  function lockPage() { pageY = window.scrollY; Object.assign(document.body.style, { position: 'fixed', top: -pageY + 'px', left: '0', right: '0', overflow: 'hidden' }) }
  function unlockPage() { Object.assign(document.body.style, { position: '', top: '', left: '', right: '', overflow: '' }); window.scrollTo(0, pageY) }
  let busy = false;
  async function open() {
    if (busy || !$('#cmdOv').hidden) return; busy = true;
    try { await load() } finally { busy = false }
    $('#cmdOv').hidden = false; lockPage(); $('#cmdBody').scrollTop = 0; draw();
  }
  function close() { if ($('#cmdOv').hidden) return; $('#cmdOv').hidden = true; unlockPage() }

  // anchor : sélecteur d'un élément qui doit rester à la même place à l'écran après redessin
  function draw(anchor) {
    const body = $('#cmdBody'), top = body.scrollTop;
    let a = anchor && body.querySelector(anchor), y0 = a ? a.getBoundingClientRect().top : null;
    document.querySelectorAll('.cmd-tabs [data-v]').forEach(b => b.setAttribute('aria-selected', String(b.dataset.v === view)));
    const info = $('#cmdInfo');
    info.hidden = db; info.textContent = 'Les tables de commandes n’existent pas dans la base : les commandes sont gardées sur cet appareil uniquement.';
    body.innerHTML = view === 'panier' ? drawPanier() : view === 'histo' ? drawHisto() : drawReglages();
    body.scrollTop = top;
    if (y0 != null && (a = body.querySelector(anchor))) body.scrollTop += a.getBoundingClientRect().top - y0;
  }

  // Pas des boutons de quantité : cartons et fûts à l'unité, magnums par 1 et 3, bouteilles par 6 et 12
  const UNITE = /f[uû]ts?\b|carton|keg/i, MAGNUM = /magnum|150\s*cl|1[,.]5\s*l\b/i;
  const pas = w => UNITE.test(w.format || '') ? [1] : MAGNUM.test(w.format || '') ? [1, 3] : [6, 12];
  const qteTxt = (w, d) => UNITE.test(w.format || '') ? `${d} unité${d > 1 ? 's' : ''}` : MAGNUM.test(w.format || '') ? `${d} magnum${d > 1 ? 's' : ''}` : `${d} bouteilles`;

  function drawPanier() {
    const fs = [...new Set(wines().map(fOf))].sort(byF);
    const ql = q.toLowerCase();
    const list = wines().filter(w => (!fF || fOf(w) === fF) && (!onlyCarte || w.actif) &&
      (!ql || [w.producteur, w.cuvee, w.appellation, w.fournisseur, w.millesime, w.region].join(' ').toLowerCase().includes(ql)))
      .sort(carteCmp());
    const rows = list.slice(0, 250).map(w => {
      const n = cart[w.id] || 0;
      return `<li class="${n ? 'in' : ''}"><div class="nm"><b>${dot(w)}${esc([w.producteur, w.cuvee].filter(Boolean).join(' · '))}</b>
        <small>${esc([w.appellation, w.millesime, w.format].filter(Boolean).join(' · '))}${w.actif ? '' : ` · <em>${esc(K.horsListe)}</em>`}</small>
        <small class="fo">${esc(rawF(w))}${fOf(w) !== rawF(w) ? ' → commandé chez ' + esc(fOf(w)) : ''}${w.prixAchat != null ? ' · ' + eur(w.prixAchat) + ' HT' : ''}</small></div>
        <div class="qty">${pas(w).slice().reverse().map(d => `<button type="button" data-q="${esc(w.id)}" data-d="-${d}" aria-label="Retirer ${qteTxt(w, d)}">−${d}</button>`).join('')}
        <input type="text" inputmode="numeric" pattern="[0-9]*" enterkeyhint="done" data-qi="${esc(w.id)}" value="${n || ''}" placeholder="0" aria-label="Quantité (touchez pour saisir)">
        ${pas(w).map(d => `<button type="button" data-q="${esc(w.id)}" data-d="${d}" aria-label="Ajouter ${qteTxt(w, d)}">+${d}</button>`).join('')}</div></li>`;
    }).join('');
    const gs = allGroups();
    const cartH = gs.length ? gs.map(g => {
      const nom = g.nom, all = [...g.mine, ...g.other];
      const n = all.reduce((s, i) => s + i.qty, 0);
      const tot = all.every(i => i.w.prixAchat != null) ? all.reduce((s, i) => s + i.qty * i.w.prixAchat, 0) : null;
      const p = palierTxt(nom, n), c = cfg(nom), deux = g.mine.length && g.other.length;
      const ul = items => `<ul>${items.map(({ w, qty }) => `<li>${dot(w)}<span>${qty} ×</span> ${esc(label(w))}</li>`).join('')}</ul>`;
      const body = parts(g).filter(([, items]) => items.length).map(([t, items]) => {
        const autre = items === g.other;
        return (deux || autre ? `<p class="part"><b>${t}</b>${autre ? ` <small>(ajouté depuis le back office ${t === 'Bar' ? 'bar' : 'vin'})</small>` : ''}</p>` : '') + ul(items);
      }).join('');
      return `<article class="cg"><header><h3>${esc(nom)}</h3><span class="n">${n} bt</span></header>
        ${body}
        <p class="pal ${p.ok ? 'ok' : 'warn'}">${p.ok ? '' : `Franco non atteint (${p.fr} bt) · `}${esc(p.t)}${tot != null ? ` · ≈ ${eur(tot)} HT` : ''}</p>
        <label class="f">Remarque pour ce fournisseur<input data-note="${esc(nom)}" value="${esc(notes[nom] || '')}" placeholder="ex. livraison mardi, remplacer si rupture…"></label>
        ${c.email ? `<p class="to">À : ${esc(c.email)}</p>` : `<p class="to warn">Pas d’adresse e-mail : ajoutez-la dans l’onglet Fournisseurs (ou saisissez-la dans votre messagerie).</p>`}
        <div class="acts"><button class="btn primary" type="button" data-mail="${esc(nom)}">Préparer le mail</button>
          <button class="btn" type="button" data-copy="${esc(nom)}">Copier le texte</button>
          ${g.mine.length ? `<button class="btn ghost" type="button" data-empty="${esc(nom)}">Vider</button>` : ''}</div></article>`;
    }).join('') : '<div class="empty">Panier vide. Ajoutez des quantités avec les boutons + (6 et 12 pour les bouteilles, 1 et 3 pour les magnums, 1 pour les cartons et fûts), ou tapez le nombre voulu.</div>';
    return `<div class="cmd-grid"><div class="cmd-list">
      <div class="cmd-filters"><input type="search" id="cmdQ" placeholder="${esc(K.recherche)}" value="${esc(q)}" aria-label="Rechercher">
        <select id="cmdF" aria-label="Fournisseur"><option value="">Tous les fournisseurs</option>${fs.map(f => `<option${f === fF ? ' selected' : ''}>${esc(f)}</option>`).join('')}</select>
        <label class="chk"><input type="checkbox" id="cmdOnly"${onlyCarte ? ' checked' : ''}> ${esc(K.seulActifs)}</label>
        <button class="btn" type="button" id="cmdLast">Reprendre la dernière commande</button></div>
      <ul class="cmd-wines">${rows || `<li class="empty">${esc(K.rien)}</li>`}</ul>
      ${list.length > 250 ? '<p class="muted">250 premiers résultats : affinez la recherche.</p>' : ''}</div>
      <aside class="cmd-cart"><h3 class="ct">Panier par fournisseur</h3>${cartH}</aside></div>`;
  }

  function drawHisto() {
    if (!hist.length) return '<div class="empty">Aucune commande enregistrée. Une commande est ajoutée ici dès que vous préparez son mail.</div>';
    const ST = ['brouillon', 'envoyée', 'reçue', 'annulée'];
    return `<ul class="cmd-hist">${hist.map(h => {
      const ls_ = h.lignes || [], n = ls_.reduce((s, l) => s + (l.qty || 0), 0);
      return `<li><div><b>${esc(h.fournisseur)}</b> · ${n} bt · ${h.cree_le ? new Date(h.cree_le).toLocaleDateString('fr-FR') : 'aujourd’hui'}
        <small>${esc(ls_.map(l => `${l.qty} × ${l.label}`).join(' ; '))}</small>${h.note ? `<small><em>${esc(h.note)}</em></small>` : ''}</div>
        <div class="acts"><select data-st="${esc(h.id)}" aria-label="Statut">${ST.map(s => `<option${s === h.statut ? ' selected' : ''}>${s}</option>`).join('')}</select>
        <button class="btn" type="button" data-dup="${esc(h.id)}">Remettre au panier</button>
        <button class="btn danger" type="button" data-fin="${esc(h.id)}">Terminer</button></div></li>`;
    }).join('')}</ul>`;
  }

  function drawReglages() {
    const noms = [...new Set([...wines().map(rawF), ...Object.keys(fourn)])].filter(n => n !== SANS).sort((a, b) => a.localeCompare(b, 'fr'));
    return `<p class="muted">Pour chaque fournisseur : adresse de commande, paliers de prix (en bouteilles) et franco. Le modèle de mail accepte {lignes}, {bouteilles}, {contact}, {fournisseur}, {date}.</p>
      <div class="cmd-sets">${noms.map(nom => {
        const c = cfg(nom);
        return `<details class="set"><summary><b>${esc(nom)}</b> <small>${esc(c.email || 'pas d’e-mail')}</small></summary>
          <div class="sf"><label class="f">E-mail de commande<input type="email" data-set="${esc(nom)}" data-k="email" value="${esc(c.email || '')}"></label>
          <label class="f">Contact<input data-set="${esc(nom)}" data-k="contact" value="${esc(c.contact || '')}" placeholder="Prénom du commercial"></label>
          <label class="f">Livré avec<input data-set="${esc(nom)}" data-k="livre_par" value="${esc(c.livre_par || '')}" placeholder="Nom d’un autre fournisseur"></label>
          <label class="f">Franco (bt)<input inputmode="numeric" data-set="${esc(nom)}" data-k="franco" value="${esc(c.franco ?? 24)}"></label>
          <label class="f">Paliers (bt)<input data-set="${esc(nom)}" data-k="paliers" value="${esc(paliers(nom).join(', '))}"></label>
          <label class="f wide">Modèle de mail<textarea rows="8" data-set="${esc(nom)}" data-k="modele">${esc(c.modele || DEF_MODELE)}</textarea></label></div></details>`;
      }).join('')}</div>`;
  }

  /* ---------- actions ---------- */
  function setQty(id, n) { n = Math.max(0, Math.round(Number(n) || 0)); if (n) cart[id] = n; else delete cart[id]; persistCart() }
  async function onClick(e) {
    const t = e.target.closest('button'); if (!t) { if (e.target.id === 'cmdOv') close(); return }
    if (t.id === 'cmdClose') return close();
    if (t.dataset.v) { view = t.dataset.v; $('#cmdBody').scrollTop = 0; return draw() }
    if (t.dataset.q) { setQty(t.dataset.q, (cart[t.dataset.q] || 0) + Number(t.dataset.d)); return draw(`[data-qi="${CSS.escape(t.dataset.q)}"]`) }
    if (t.id === 'cmdLast') {
      const h = hist[0]; if (!h) return toast('Aucune commande précédente');
      return dup(h);
    }
    if (t.dataset.empty) { for (const [nom, items] of groups()) if (nom === t.dataset.empty) items.forEach(i => delete cart[i.w.id]); persistCart(); return draw() }
    const nom = t.dataset.mail || t.dataset.copy;
    if (nom) {
      const g = allGroups().find(x => x.nom === nom); if (!g) return;
      const m = mailFor(nom, g, notes[nom]);
      if (t.dataset.copy) {
        try { await navigator.clipboard.writeText(`Objet : ${m.subject}\n\n${m.body}`); toast('Texte copié') } catch (err) { toast('Copie impossible sur ce navigateur') }
        return;
      }
      // Verrou : un double clic ou un 2e appareil ne crée pas deux commandes (audit I1)
      if (envoiEnCours.has(nom)) return;
      if (g.other.length && !db) return toast('Commande bar + cave impossible sans la base : envoyez chaque partie depuis son back office.'); // audit I5
      envoiEnCours.add(nom); t.disabled = true;
      try {
        // Chaque partie va dans l'historique de son back office
        let ok = true;
        if (g.mine.length) ok = await saveCmd({ fournisseur: nom, lignes: lignesOf(g.mine), statut: 'brouillon', note: notes[nom] || null });
        if (ok && g.other.length) ok = await insertCmd(AUTRE.table, { fournisseur: nom, lignes: lignesOf(g.other), statut: 'brouillon', note: notes[nom] || null });
        // Le mail ne s'ouvre que si la commande est bien enregistrée (audit I2)
        if (!ok) { toast(g.mine.length && g.other.length ? 'Commande non enregistrée en entier : vérifiez l’historique avant de réessayer.' : 'Commande non enregistrée'); return }
        const enc = v => encodeURIComponent(v), base = `mailto:${enc(m.to)}?subject=${enc(m.subject)}`;
        const url = `${base}&body=${enc(m.body.replace(/\n/g, '\r\n'))}`;
        // Mail trop long pour certaines messageries : corps copié dans le presse-papiers (audit I9)
        if (url.length > MAILTO_MAX) {
          let copie = false; try { await navigator.clipboard.writeText(m.body); copie = true } catch (err) { }
          location.href = base;
          toast(copie ? 'Commande longue : collez le texte (déjà copié) dans le mail.' : 'Commande longue : utilisez « Copier le texte » pour le corps du mail.');
        } else location.href = url;
        g.mine.forEach(i => delete cart[i.w.id]); delete notes[nom]; ls.set('notes', notes); persistCart();
        if (g.other.length) { g.other.forEach(i => delete autreCart[i.w.id]); await pushAutre().catch(() => {}) }
        if (url.length <= MAILTO_MAX) toast(g.other.length ? 'Brouillon ouvert (bar + cave). Chaque partie est dans l’historique de son back office.' : 'Brouillon ouvert dans votre messagerie. Commande ajoutée à l’historique.');
        draw();
      } finally { envoiEnCours.delete(nom); t.disabled = false }
      return;
    }
    if (t.dataset.dup) { const h = hist.find(x => String(x.id) === t.dataset.dup); if (h) dup(h) }
    if (t.dataset.fin) {
      // 1er clic : demande confirmation ; 2e clic (dans les 4 s) : supprime la commande
      if (t.dataset.armed !== '1') {
        t.dataset.armed = '1'; t.textContent = 'Confirmer la suppression';
        clearTimeout(t._fin); t._fin = setTimeout(() => { t.dataset.armed = ''; t.textContent = 'Terminer' }, 4000);
        return;
      }
      clearTimeout(t._fin); t.disabled = true;
      if (await delCmd(t.dataset.fin)) { toast('Commande terminée et retirée de l’historique'); draw() }
      else { t.disabled = false; t.dataset.armed = ''; t.textContent = 'Terminer' }
    }
  }
  async function delCmd(id) {
    if (db) {
      const r = await sb.from(K.table).delete().eq('id', id);
      if (r && r.error) { toast('Suppression impossible'); return false }
    }
    hist = hist.filter(x => String(x.id) !== String(id));
    if (!db) ls.set('hist', hist);
    return true;
  }
  function dup(h) {
    let miss = 0;
    (h.lignes || []).forEach(l => { const q = Math.round(Number(l.qty)); if (!(q > 0)) return; if (state.wines.has(l.id)) cart[l.id] = (cart[l.id] || 0) + q; else miss++ });
    persistCart(); view = 'panier'; draw();
    toast(miss ? `${miss} vin(s) introuvable(s) dans la cave` : 'Commande remise au panier');
  }
  function onInput(e) {
    const t = e.target;
    if (t.id === 'cmdQ') { q = t.value; const pos = t.selectionStart; draw(); const n = $('#cmdQ'); n.focus(); n.setSelectionRange(pos, pos); return }
    if (t.dataset.note) { notes[t.dataset.note] = t.value; ls.set('notes', notes) }
  }
  async function onChange(e) {
    const t = e.target;
    if (t.id === 'cmdF') { fF = t.value; return draw() }
    if (t.id === 'cmdOnly') { onlyCarte = t.checked; return draw() }
    if (t.dataset.qi) { setQty(t.dataset.qi, t.value); return draw(`[data-qi="${CSS.escape(t.dataset.qi)}"]`) }
    if (t.dataset.st) { toast(await setStatut(t.dataset.st, t.value) ? 'Statut mis à jour' : 'Statut non enregistré'); return draw() }
    if (t.dataset.set) {
      const k = t.dataset.k; let v = t.value.trim();
      if (k === 'livre_par') v = v || null;
      if (k === 'franco') v = v === '' ? null : Math.max(0, parseInt(v, 10) || 0);
      if (k === 'paliers') v = v.split(/[^\d]+/).map(Number).filter(n => n > 0).sort((a, b) => a - b);
      await saveFourn(t.dataset.set, { [k]: v }); toast('Réglage enregistré');
    }
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mount); else mount();
})();
