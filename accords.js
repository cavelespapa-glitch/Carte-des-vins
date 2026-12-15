/* Accords mets & vins — Cave Les Papa
   Fichier autonome, chargé par index.html après common.js. Il n'écrit rien dans la base.
   Sur la carte : un bouton doré « Accords mets & vins » dans la barre du haut et un encart
   « Que boire avec votre plat ? » sous la dégustation en cave ; les deux ouvrent la même fenêtre.
   - Les accords sont ci-dessous (ACCORDS) : une rubrique de la carte du restaurant, ses plats,
     et pour chaque plat jusqu'à 6 vins désignés par leur identifiant (v001…), dans l'ordre voulu.
   - Prix, noms et fiches viennent de la carte publiée : un vin retiré de la carte disparaît
     de lui-même des accords ; un prix modifié est à jour sans rien toucher ici.
   - Seuls les plats marqués ok: true sont montrés aux clients. Tant qu'aucun ne l'est,
     l'onglet n'apparaît pas : le site reste identique.
   - Aperçu de tous les accords, validés ou non : ajouter ?accords=apercu à l'adresse. */
(function () {
  if (!window.Cave) return;

  const ACCORDS = {
    maj: '15/12/2026', // carte du restaurant d'octobre 2026
    rubriques: [
      { id: 'merveilles', nom: 'Nos petites merveilles', plats: [
        { nom: 'Filets d’anchois de Mutriku et piquillos', vins: ['v192', 'v148', 'v193'], ok: false },
        { nom: 'Foie gras mi-cuit', vins: ['v139', 'v141'], ok: false },
        { nom: 'Rillettes de sardines', vins: ['v138', 'v192', 'v148'], ok: false },
        { nom: 'L’œuf parfait de Caplanne', vins: ['v118', 'v117'], ok: false },
        { nom: 'Txistorra de Navarre cuite au cidre', vins: ['v090', 'v166', 'v096'], ok: false },
        { nom: 'Omelette de saison', vins: ['v002', 'v118', 'v081'], ok: false }
      ] },
      { id: 'viandes', nom: 'Nos viandes', plats: [
        { nom: 'Tartare de bœuf', vins: ['v002', 'v079', 'v077'], ok: false },
        { nom: 'Côte de cochon de Teruel', vins: ['v177', 'v179', 'v003'], ok: false },
        { nom: 'Magret de canard', vins: ['v087', 'v103', 'v107'], ok: false },
        { nom: 'Pièce de bœuf', vins: ['v010', 'v096', 'v054'], ok: false },
        { nom: 'Côte de bœuf', vins: ['v175', 'v098', 'v107'], ok: false },
        { nom: 'Côte de bœuf vitrine', vins: ['v183', 'v045', 'v028'], ok: false }
      ] },
      { id: 'poissons', nom: 'Nos poissons', plats: [
        { nom: 'Filet de merlu à l’espagnole', vins: ['v148', 'v193', 'v133'], ok: false },
        { nom: 'Gambas façon Lulu', vins: ['v192', 'v167', 'v134'], ok: false },
        { nom: 'Thon mi-cuit', vins: ['v079', 'v161', 'v162'], ok: false },
        { nom: 'Pavé de truite des Pyrénées', vins: ['v118', 'v193', 'v191'], ok: false },
        { nom: 'Bar entier à l’espagnole', vins: ['v116', 'v134', 'v121'], ok: false },
        { nom: 'Chipirons du chef', vins: ['v192', 'v166', 'v096'], ok: false }
      ] },
      { id: 'vegetarien', nom: 'Plat végétarien', plats: [
        { nom: 'Curry de légumes', vins: ['v144', 'v190', 'v191'], ok: false }
      ] },
      { id: 'gourmandises', nom: 'Nos gourmandises', plats: [
        { nom: 'Tourtière landaise', vins: ['v139', 'v141'], ok: false },
        { nom: 'Riz au lait comme une crème brûlée', vins: ['v141'], ok: false },
        { nom: 'Fromage de brebis', vins: ['v141', 'v096'], ok: false }
      ] },
      { id: 'menus', nom: 'Nos menus', plats: [
        { nom: 'Menu Cidrerie traditionnel', vins: ['v103', 'v096', 'v193'], ok: false },
        { nom: 'Menu Cidrerie 5 étoiles', vins: ['v141', 'v219', 'v098'], ok: false }
      ] }
    ]
  };

  const { esc, priceTxt, ficheHTML, titreSection } = Cave;
  const MAX_VINS = 6;
  const apercu = new URLSearchParams(location.search).get('accords') === 'apercu';
  let carte = null, filtre = 'tout', plat = null;

  /* ---------- styles ---------- */
  const css = document.createElement('style');
  css.textContent = `
.tools .acc-btn{background:#E5B200;color:#111111;border-color:#E5B200;font-weight:500}
.tools .acc-btn:hover{background:#f0c21a}
.carte .acc-encart{margin:-14px auto 34px;max-width:34em;padding:18px clamp(18px,5vw,30px);border:1px dashed color-mix(in srgb,var(--c-acc) 60%,transparent);border-radius:4px;text-align:center}
.carte .acc-encart h2{font-family:"Fraunces",Georgia,serif;font-weight:500;font-size:20px;color:var(--c-acc);margin:0 0 6px}
.carte .acc-encart p{margin:0 0 14px;font-size:13.5px;line-height:1.5}
.carte .acc-encart button,.accords-dlg .acc-go{min-height:44px;padding:0 20px;border-radius:99px;border:1px solid #E5B200;background:#E5B200;color:#111111;font:500 14px "Montserrat",system-ui,sans-serif;cursor:pointer}
.accords-dlg .fiche-in{padding-top:30px}
.accords-dlg h2{font-family:"Fraunces",Georgia,serif;font-weight:500;font-size:28px;line-height:1.1;margin:0 0 6px;color:var(--c-acc)}
.accords-dlg .acc-i{margin:0 0 18px;font-size:13px;color:var(--c-soft)}
.accords-dlg .acc-f{display:flex;gap:8px;overflow-x:auto;padding:2px 2px 10px;margin:0 -2px 12px;scrollbar-width:thin}
.accords-dlg .acc-f button{flex:none;min-height:38px;padding:0 14px;border-radius:99px;border:1px solid rgba(229,178,0,.45);background:transparent;color:var(--c-ink);font:13px "Montserrat",system-ui,sans-serif;cursor:pointer}
.accords-dlg .acc-f button[aria-pressed="true"]{background:#E5B200;border-color:#E5B200;color:#111111;font-weight:500}
.accords-dlg .acc-r h3{font:500 10px "Montserrat",sans-serif;letter-spacing:.22em;text-transform:uppercase;color:var(--c-acc);margin:16px 0 6px}
.accords-dlg .acc-p{display:flex;justify-content:space-between;align-items:center;gap:12px;width:100%;text-align:left;min-height:48px;padding:10px 4px;background:none;border:0;border-top:1px dotted var(--c-rule);color:inherit;font:15px "Fraunces",Georgia,serif;cursor:pointer}
.accords-dlg .acc-p:hover,.accords-dlg .acc-v:hover b{color:var(--c-acc)}
.accords-dlg .acc-p small{font:12px "Montserrat",sans-serif;color:var(--c-soft);white-space:nowrap}
.accords-dlg .acc-back{min-height:40px;padding:0;border:0;background:none;color:var(--c-acc);font:13px "Montserrat",sans-serif;cursor:pointer;margin:0 0 6px}
.accords-dlg .acc-v{display:flex;justify-content:space-between;gap:12px;width:100%;text-align:left;min-height:48px;padding:10px 4px;background:none;border:0;border-top:1px dotted var(--c-rule);color:inherit;font:14px "Montserrat",sans-serif;cursor:pointer}
.accords-dlg .acc-v .ap{display:block;font-size:11.5px;color:var(--c-soft);margin-top:2px}
.accords-dlg .acc-v .cu{font-family:"Fraunces",Georgia,serif;font-style:italic}
.accords-dlg .acc-v .pr{white-space:nowrap;font-weight:500}
.accords-dlg .acc-non{display:inline-block;white-space:nowrap;margin-left:.5em;font:500 9px "Montserrat",sans-serif;letter-spacing:.12em;text-transform:uppercase;color:#111111;background:#E5B200;border-radius:99px;padding:2px 7px;vertical-align:.2em}
.accords-dlg .acc-pied{margin:18px 0 0;font-size:11px;color:var(--c-soft);text-align:center}
.accords-dlg :is(button):focus-visible{outline:2px solid #E5B200;outline-offset:2px}
@media (max-width:640px){dialog.accords-dlg{width:100vw;max-width:100vw;max-height:92dvh;margin:auto 0 0;border-radius:14px 14px 0 0}}
@media print{.tools .acc-btn,.carte .acc-encart,dialog.accords-dlg{display:none!important}}`;
  document.head.appendChild(css);

  /* ---------- données ---------- */
  const parId = () => new Map((carte && carte.vins || []).filter(w => w.actif !== false).map(w => [String(w.id), w]));
  function rubriquesVisibles() {
    const vins = parId();
    return ACCORDS.rubriques.map(r => ({
      ...r,
      plats: r.plats.filter(p => apercu || p.ok)
        .map(p => ({ ...p, liste: p.vins.map(id => vins.get(id)).filter(Boolean).slice(0, MAX_VINS) }))
        .filter(p => p.liste.length)
    })).filter(r => r.plats.length);
  }

  /* ---------- fenêtre ---------- */
  let dlg = null;
  function ligneVin(w) {
    const titre = `<b>${esc(w.producteur || w.cuvee)}</b>${w.producteur && w.cuvee ? ` <span class="cu">${esc(w.cuvee)}</span>` : ''}`;
    const ap = [w.appellation, w.couleur, /magnum/i.test(w.format || '') ? 'Magnum' : '', w.millesime].filter(Boolean).map(esc).join(' · ');
    return `<button type="button" class="acc-v" data-vin="${esc(w.id)}" aria-haspopup="dialog"><span>${titre}<span class="ap">${ap}</span></span><span class="pr">${priceTxt(w.prixTable)} €</span></button>`;
  }
  function render() {
    if (!dlg) return;
    const box = dlg.querySelector('.fiche-in'), rs = rubriquesVisibles();
    const tous = rs.flatMap(r => r.plats.map(p => ({ ...p, r })));
    const p = plat && tous.find(x => x.nom === plat);
    const pied = `<p class="acc-pied">Prix sur place · Touchez un vin pour découvrir sa fiche · Votre serveur peut aussi vous conseiller</p>`;
    if (p) {
      box.innerHTML = `<button type="button" class="acc-back" data-retour>‹ Tous les plats</button>
        <h2 id="accordsTitre">${esc(p.nom)}${p.ok ? '' : '<span class="acc-non">à valider</span>'}</h2>
        <p class="acc-i">${esc(titreSection(p.r.nom))} · ${p.liste.length} vin${p.liste.length > 1 ? 's' : ''} conseillé${p.liste.length > 1 ? 's' : ''}</p>
        ${p.liste.map(ligneVin).join('')}${pied}`;
      return;
    }
    if (!rs.some(r => r.id === filtre)) filtre = 'tout';
    const chips = [{ id: 'tout', nom: 'Tout' }, ...rs].map(r =>
      `<button type="button" data-filtre="${esc(r.id)}" aria-pressed="${r.id === filtre}">${esc(r.id === 'tout' ? 'Tout' : titreSection(r.nom))}</button>`).join('');
    const liste = rs.filter(r => filtre === 'tout' || r.id === filtre).map(r =>
      `<section class="acc-r"><h3>${esc(titreSection(r.nom))}</h3>${r.plats.map(x =>
        `<button type="button" class="acc-p" data-plat="${esc(x.nom)}"><span>${esc(x.nom)}${x.ok ? '' : '<span class="acc-non">à valider</span>'}</span><small>${x.liste.length} vin${x.liste.length > 1 ? 's' : ''} ›</small></button>`).join('')}</section>`).join('');
    box.innerHTML = `<h2 id="accordsTitre">Que boire avec votre plat ?</h2>
      <p class="acc-i">Choisissez un plat de notre carte : le sommelier vous propose les vins qui l’accompagnent.${apercu ? ' <b style="color:#E5B200">Aperçu : les plats « à valider » ne sont pas visibles des clients.</b>' : ''}</p>
      <div class="acc-f" role="group" aria-label="Rubriques">${chips}</div>${liste}${pied}`;
  }
  function ouvrir() {
    if (!dlg) return;
    plat = null; render();
    if (!dlg.open) dlg.showModal();
    dlg.querySelector('.fiche-in').scrollTop = 0;
  }
  function creerDialogue() {
    dlg = document.createElement('dialog');
    dlg.className = 'fiche accords-dlg'; dlg.id = 'accordsDlg'; dlg.setAttribute('aria-labelledby', 'accordsTitre');
    dlg.innerHTML = '<button type="button" class="fermer" data-fermer aria-label="Fermer">×</button><div class="fiche-in"></div>';
    document.body.appendChild(dlg);
    dlg.addEventListener('click', e => {
      if (e.target === dlg || e.target.closest('[data-fermer]')) { dlg.close(); return }
      const f = e.target.closest('[data-filtre]'); if (f) { filtre = f.dataset.filtre; render(); return }
      const pl = e.target.closest('[data-plat]'); if (pl) { plat = pl.dataset.plat; render(); dlg.querySelector('.fiche-in').scrollTop = 0; return }
      if (e.target.closest('[data-retour]')) { plat = null; render(); return }
      const b = e.target.closest('[data-vin]'); if (!b || !carte) return;
      const w = carte.vins.find(v => String(v.id) === b.dataset.vin); if (!w) return;
      const fiche = document.getElementById('fiche'), corps = document.getElementById('ficheCorps'); if (!fiche || !corps) return;
      corps.innerHTML = ficheHTML(w, carte.sections.find(x => x.id === w.section), { out: true, mil: true });
      fiche.showModal(); corps.scrollTop = 0; // la fiche s'ouvre par-dessus ; la fermer ramène aux accords
    });
    dlg.addEventListener('close', () => { if (location.hash === '#accords') history.replaceState(null, '', location.pathname + location.search) });
  }

  /* ---------- points d'entrée sur la carte ---------- */
  function mount() {
    if (document.getElementById('accordsBtn')) return;
    const tools = document.querySelector('.tools'), print = document.getElementById('printBtn');
    if (tools) {
      const b = document.createElement('button');
      b.type = 'button'; b.id = 'accordsBtn'; b.className = 'acc-btn'; b.hidden = true;
      b.setAttribute('aria-haspopup', 'dialog'); b.textContent = 'Accords mets & vins';
      tools.insertBefore(b, print || null);
      b.addEventListener('click', ouvrir);
    }
    creerDialogue();
    document.getElementById('carte')?.addEventListener('click', e => { if (e.target.closest('[data-accords]')) ouvrir() });
    maj();
  }
  function encart() {
    const el = document.getElementById('carte'); if (!el || el.querySelector('.acc-encart')) return;
    const apres = el.querySelector('.degust') || el.querySelector('.cv'); if (!apres) return;
    const s = document.createElement('section');
    s.className = 'acc-encart'; s.setAttribute('aria-labelledby', 'accEncartT');
    s.innerHTML = '<h2 id="accEncartT">Que boire avec votre plat ?</h2><p>Choisissez un plat de notre carte : le sommelier vous propose les vins qui l’accompagnent.</p><button type="button" data-accords aria-haspopup="dialog">Trouver un accord</button>';
    apres.after(s);
  }

  // La carte (publiée ou aperçu du brouillon) est transmise par index.html à chaque affichage ;
  // elle peut arriver avant ou après mount() : maj() est appelé dans les deux cas.
  document.addEventListener('cave:carte', e => { carte = e.detail || null; maj() });
  function maj() {
    const b = document.getElementById('accordsBtn'); if (!b || !carte) return;
    const visible = rubriquesVisibles().length > 0;
    b.hidden = !visible;
    if (!visible) { if (dlg && dlg.open) dlg.close(); return }
    encart();
    if (dlg && dlg.open) render();
    else if (location.hash === '#accords') ouvrir();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mount); else mount();
  window.CaveAccords = { ACCORDS, MAX_VINS };
})();
