/* Accords mets & vins — outil du back office (Cave Les Papa)
   Chargé par admin.html après commande.js. Bouton « Accords mets & vins » dans l'en-tête.
   Données : table privée Supabase accords_plats (admins seulement, comme les fournisseurs) —
   voir supabase/migration-accords.sql. Chaque plat : rubrique, nom, jusqu'à 6 vins dans l'ordre,
   « validé » oui/non, note interne. Seuls les plats validés partent sur la carte publique,
   au prochain clic sur « Publier » (fonction publier → clé accordsPlats). */
(function () {
  if (!window.Cave) return;
  const { sb, state, esc } = Cave;
  const $ = s => document.querySelector(s);
  const MAX = 6;
  let plats = [], dispo = true, busy = false, ouvert = false;

  const css = document.createElement('style');
  css.textContent = `
.acc-adm-info{padding:10px 18px;font-size:13.5px;border-bottom:1px solid var(--line);display:flex;flex-wrap:wrap;gap:8px 18px;align-items:center}
.acc-adm-info b{color:var(--ink)}
.acc-adm-body{overflow:auto;padding:8px 18px 40px;flex:1}
.acc-adm-rub{display:flex;align-items:center;gap:10px;margin:22px 0 8px}
.acc-adm-rub h3{font-family:var(--f-display);font-size:1.15rem;margin:0}
.acc-adm-plat{border:1px solid var(--line);border-radius:10px;padding:12px;margin:0 0 10px;background:var(--panel)}
.acc-adm-plat.ok{border-color:#2e7d4f;box-shadow:inset 4px 0 0 #2e7d4f}
.acc-adm-l1{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.acc-adm-l1 input[data-f=nom]{flex:1 1 220px;font-weight:600}
.acc-adm-val{display:inline-flex;align-items:center;gap:6px;font-size:13px;white-space:nowrap}
.acc-adm-badge{font-size:11px;padding:2px 8px;border-radius:99px;background:#E5B200;color:#111;white-space:nowrap}
.acc-adm-plat.ok .acc-adm-badge{background:#2e7d4f;color:#fff}
.acc-adm-vins{list-style:none;margin:10px 0 0;padding:0;display:flex;flex-direction:column;gap:4px}
.acc-adm-vins li{display:flex;align-items:center;gap:8px;font-size:13.5px;padding:4px 6px;border-radius:6px;background:var(--bg)}
.acc-adm-vins li .n{width:1.4em;text-align:right;color:var(--muted,#888)}
.acc-adm-vins li .t{flex:1;min-width:0}
.acc-adm-vins li .t small{color:var(--muted,#888)}
.acc-adm-vins li.off .t{color:#b3261e}
.acc-adm-vins button,.acc-adm-l1 button{min-width:32px}
.acc-adm-add{display:flex;gap:8px;margin-top:8px}
.acc-adm-add input{flex:1}
.acc-adm-note{width:100%;margin-top:8px;font-size:13px;min-height:2.2em}
.acc-adm-vide{padding:30px;text-align:center}
`;
  document.head.appendChild(css);

  /* ---------- données ---------- */
  const tri = (a, b) => (a.rubrique_ordre - b.rubrique_ordre) || String(a.rubrique).localeCompare(String(b.rubrique)) || (a.ordre - b.ordre) || (a.id - b.id);
  async function load() {
    const r = await sb.from('accords_plats').select('*');
    if (r.error) { dispo = false; console.warn('accords_plats', r.error); plats = []; return; }
    dispo = true; plats = r.data.map(p => ({ ...p, vins: Array.isArray(p.vins) ? p.vins.map(String) : [] })).sort(tri);
  }
  async function save(fn, msg) {
    const r = await fn();
    if (r && r.error) { console.error(r.error); info(`<b style="color:#b3261e">Échec de l'enregistrement.</b> Vérifiez la connexion et réessayez.`); await load(); render(); return false; }
    document.dispatchEvent(new CustomEvent('cave:brouillon'));
    if (msg) info(msg);
    return true;
  }
  const maj = (p, ch) => { Object.assign(p, ch); return save(() => sb.from('accords_plats').update({ ...ch, maj_le: new Date().toISOString() }).eq('id', p.id)); };

  /* ---------- vins ---------- */
  const vin = id => state.wines.get(id) || state.wines.get(Number(id)) || [...state.wines.values()].find(w => String(w.id) === String(id));
  const prix = w => w && w.prixTable != null ? ` · ${Cave.priceTxt(w.prixTable)} €` : '';
  const libVin = w => `${Cave.nomVin(w)}${w.millesime ? ' ' + w.millesime : ''} — ${w.appellation || w.region || ''}${/magnum/i.test(w.format || '') ? ' · Magnum' : ''}${prix(w)}`;
  function datalist() {
    const actifs = [...state.wines.values()].filter(w => w.actif !== false).sort((a, b) => Cave.nomVin(a).localeCompare(Cave.nomVin(b)));
    return `<datalist id="accVinsList">${actifs.map(w => `<option value="${esc(libVin(w))} [${esc(w.id)}]"></option>`).join('')}</datalist>`;
  }

  /* ---------- affichage ---------- */
  let infoTxt = '';
  function info(t) { infoTxt = t; const el = $('#accAdmMsg'); if (el) el.innerHTML = t; }
  function render() {
    const body = $('#accAdmBody'); if (!body) return;
    if (!dispo) {
      body.innerHTML = `<div class="acc-adm-vide"><h3>La table des accords n'existe pas encore</h3><p>Exécutez une fois le fichier <code>supabase/migration-accords.sql</code> dans Supabase › SQL Editor, puis rouvrez cet outil.</p></div>`;
      $('#accAdmStat').textContent = ''; return;
    }
    const nOk = plats.filter(p => p.valide).length;
    $('#accAdmStat').innerHTML = `<b>${plats.length}</b> plats · <b>${nOk}</b> validé${nOk > 1 ? 's' : ''} (visibles sur la carte après « Publier »)`;
    let h = datalist(), rub = null;
    plats.forEach((p, i) => {
      if (p.rubrique !== rub) {
        rub = p.rubrique;
        h += `<div class="acc-adm-rub"><h3>${esc(rub)}</h3><button type="button" class="btn ghost" data-a="renRub" data-r="${esc(rub)}" title="Renommer la rubrique">✎</button><button type="button" class="btn ghost" data-a="addPlat" data-r="${esc(rub)}">+ Plat</button></div>`;
      }
      const lst = p.vins.map((id, k) => {
        const w = vin(id), off = !w || w.actif === false;
        return `<li class="${off ? 'off' : ''}"><span class="n">${k + 1}</span><span class="t">${w ? esc(libVin(w)) : 'Vin introuvable (' + esc(id) + ')'}${off ? ' <small>— retiré de la carte : non affiché</small>' : ''}</span>
          <button type="button" class="btn ghost" data-a="vUp" data-i="${i}" data-k="${k}" aria-label="Monter" ${k === 0 ? 'disabled' : ''}>↑</button>
          <button type="button" class="btn ghost" data-a="vDown" data-i="${i}" data-k="${k}" aria-label="Descendre" ${k === p.vins.length - 1 ? 'disabled' : ''}>↓</button>
          <button type="button" class="btn ghost" data-a="vDel" data-i="${i}" data-k="${k}" aria-label="Retirer ce vin">✕</button></li>`;
      }).join('');
      h += `<div class="acc-adm-plat${p.valide ? ' ok' : ''}">
        <div class="acc-adm-l1">
          <input data-f="nom" data-i="${i}" value="${esc(p.nom)}" aria-label="Nom du plat" maxlength="120">
          <span class="acc-adm-badge">${p.valide ? 'Validé' : 'Proposition à valider'}</span>
          <label class="acc-adm-val"><input type="checkbox" data-f="valide" data-i="${i}" ${p.valide ? 'checked' : ''}> Validé</label>
          <button type="button" class="btn ghost" data-a="pUp" data-i="${i}" aria-label="Monter le plat">↑</button>
          <button type="button" class="btn ghost" data-a="pDown" data-i="${i}" aria-label="Descendre le plat">↓</button>
          <button type="button" class="btn ghost" data-a="pDel" data-i="${i}" aria-label="Supprimer le plat">🗑</button>
        </div>
        <ol class="acc-adm-vins">${lst || '<li><span class="t"><small>Aucun vin : ajoutez-en ci-dessous.</small></span></li>'}</ol>
        ${p.vins.length < MAX ? `<div class="acc-adm-add"><input data-f="ajout" data-i="${i}" list="accVinsList" placeholder="Ajouter un vin (${p.vins.length}/${MAX}) : tapez un producteur, une cuvée…" aria-label="Ajouter un vin"></div>` : `<p class="hint" style="margin:8px 0 0">${MAX} vins : maximum atteint.</p>`}
        <textarea class="acc-adm-note" data-f="note" data-i="${i}" placeholder="Note interne (jamais publiée)" aria-label="Note interne">${esc(p.note || '')}</textarea>
      </div>`;
    });
    if (!plats.length) h += `<div class="acc-adm-vide"><p>Aucun plat pour l'instant. Commencez par « + Rubrique ».</p></div>`;
    body.innerHTML = h;
    info(infoTxt);
  }

  /* ---------- actions ---------- */
  async function onClick(e) {
    if (e.target.closest('#accAdmClose') || e.target.id === 'accAdmOv') { close(); return; }
    const b = e.target.closest('[data-a]'); if (!b || b.disabled) return;
    const a = b.dataset.a, i = +b.dataset.i, k = +b.dataset.k, p = plats[i];
    if (a === 'addRub' || a === 'addPlat') {
      let rub = b.dataset.r;
      if (a === 'addRub') { rub = (prompt('Nom de la nouvelle rubrique (ex. « Nos desserts ») :') || '').trim(); if (!rub) return; }
      const nom = (prompt(`Nom du plat (rubrique « ${rub} ») :`) || '').trim(); if (!nom) return;
      const memes = plats.filter(x => x.rubrique === rub);
      const ro = memes.length ? memes[0].rubrique_ordre : Math.max(0, ...plats.map(x => x.rubrique_ordre)) + 10;
      const o = memes.length ? Math.max(...memes.map(x => x.ordre)) + 10 : 10;
      const r = await sb.from('accords_plats').insert({ rubrique: rub, rubrique_ordre: ro, nom, ordre: o, vins: [] }).select().single();
      if (r.error) { console.error(r.error); info('<b style="color:#b3261e">Plat non ajouté.</b>'); return; }
      plats.push({ ...r.data, vins: [] }); plats.sort(tri); document.dispatchEvent(new CustomEvent('cave:brouillon'));
      info(`Plat « ${esc(nom)} » ajouté : choisissez ses vins.`); render(); return;
    }
    if (a === 'renRub') {
      const anc = b.dataset.r, nv = (prompt('Nouveau nom de la rubrique :', anc) || '').trim(); if (!nv || nv === anc) return;
      plats.filter(x => x.rubrique === anc).forEach(x => x.rubrique = nv); render();
      await save(() => sb.from('accords_plats').update({ rubrique: nv }).eq('rubrique', anc), 'Rubrique renommée.'); return;
    }
    if (!p) return;
    if (a === 'pDel') {
      if (!confirm(`Supprimer le plat « ${p.nom} » et ses accords ?`)) return;
      plats.splice(i, 1); render(); await save(() => sb.from('accords_plats').delete().eq('id', p.id), 'Plat supprimé.'); return;
    }
    if (a === 'pUp' || a === 'pDown') {
      const j = a === 'pUp' ? i - 1 : i + 1, q = plats[j];
      if (!q || q.rubrique !== p.rubrique) return;
      const op = p.ordre, oq = q.ordre === op ? op + (a === 'pUp' ? -1 : 1) : q.ordre;
      p.ordre = oq; q.ordre = op; plats.sort(tri); render();
      await save(async () => { const r = await sb.from('accords_plats').update({ ordre: oq }).eq('id', p.id); if (r.error) return r; return sb.from('accords_plats').update({ ordre: op }).eq('id', q.id); });
      return;
    }
    if (a === 'vDel' || a === 'vUp' || a === 'vDown') {
      const v = [...p.vins];
      if (a === 'vDel') v.splice(k, 1);
      else { const j = a === 'vUp' ? k - 1 : k + 1; [v[k], v[j]] = [v[j], v[k]]; }
      render(); await maj(p, { vins: v }); render();
    }
  }
  async function onChange(e) {
    const t = e.target, f = t.dataset && t.dataset.f; if (!f) return;
    const p = plats[+t.dataset.i]; if (!p) return;
    if (f === 'nom') { const v = t.value.trim(); if (!v || v === p.nom) { t.value = p.nom; return; } await maj(p, { nom: v }); return; }
    if (f === 'note') { const v = t.value.trim(); if (v === (p.note || '')) return; await maj(p, { note: v || null }); return; }
    if (f === 'valide') {
      if (t.checked && !p.vins.some(id => { const w = vin(id); return w && w.actif !== false; })) { t.checked = false; info('Ajoutez au moins un vin de la carte avant de valider ce plat.'); return; }
      await maj(p, { valide: t.checked }); info(t.checked ? `« ${esc(p.nom)} » validé : il apparaîtra sur la carte après « Publier ».` : `« ${esc(p.nom)} » repassé en proposition.`); render(); return;
    }
    if (f === 'ajout') {
      const m = /\[([^\]]+)\]\s*$/.exec(t.value); if (!m) return;
      const id = m[1];
      if (!vin(id)) { info('Vin introuvable : choisissez-le dans la liste proposée.'); return; }
      if (p.vins.includes(id)) { info('Ce vin est déjà proposé pour ce plat.'); t.value = ''; return; }
      if (p.vins.length >= MAX) { info(`${MAX} vins au maximum par plat.`); return; }
      await maj(p, { vins: [...p.vins, id] }); render();
      const nxt = document.querySelector(`.acc-adm-add input[data-i="${t.dataset.i}"]`); if (nxt) nxt.focus();
    }
  }
  function onInput(e) { if (e.target.dataset && e.target.dataset.f === 'ajout' && /\[[^\]]+\]\s*$/.test(e.target.value)) onChange(e); }

  /* ---------- fenêtre ---------- */
  let pageY = 0;
  async function open() {
    if (busy || ouvert) return; busy = true;
    try { await load(); } finally { busy = false; }
    ouvert = true; $('#accAdmOv').hidden = false;
    pageY = window.scrollY; Object.assign(document.body.style, { position: 'fixed', top: -pageY + 'px', left: '0', right: '0', overflow: 'hidden' });
    infoTxt = 'Les plats validés passent sur la carte publique au prochain « Publier ». Les propositions et les notes restent privées.';
    render();
  }
  function close() {
    ouvert = false; $('#accAdmOv').hidden = true;
    Object.assign(document.body.style, { position: '', top: '', left: '', right: '', overflow: '' }); window.scrollTo(0, pageY);
  }
  function mount() {
    const top = $('header.top #addBtn'); if (!top || $('#accAdmBtn')) return;
    const btn = document.createElement('button');
    btn.className = 'btn'; btn.id = 'accAdmBtn'; btn.type = 'button'; btn.textContent = 'Accords mets & vins';
    top.before(btn); btn.addEventListener('click', open);
    const ov = document.createElement('div');
    ov.className = 'cmd-ov'; ov.id = 'accAdmOv'; ov.hidden = true;
    ov.innerHTML = `<section class="cmd" role="dialog" aria-modal="true" aria-labelledby="accAdmT">
      <header><h2 id="accAdmT">Accords mets &amp; vins</h2>
        <button type="button" class="btn" data-a="addRub">+ Rubrique</button>
        <span style="flex:1"></span>
        <button class="btn ghost" type="button" id="accAdmClose" aria-label="Fermer">✕</button></header>
      <div class="acc-adm-info"><span id="accAdmStat"></span><span id="accAdmMsg"></span></div>
      <div class="acc-adm-body" id="accAdmBody"></div></section>`;
    document.body.appendChild(ov);
    ov.addEventListener('click', onClick); ov.addEventListener('change', onChange); ov.addEventListener('input', onInput);
    document.addEventListener('keydown', e => { if (e.key === 'Escape' && ouvert) close(); });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mount); else mount();
})();
