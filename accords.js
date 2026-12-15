/* Onglet « Accords mets-vins » — Cave Les Papa
   Fichier autonome, chargé par index.html après common.js. Il n'écrit rien dans la base.
   - Les accords sont ci-dessous (ACCORDS) : une rubrique de la carte du restaurant, ses plats,
     et pour chaque plat 2 ou 3 vins désignés par leur identifiant (v001…).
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
  const apercu = new URLSearchParams(location.search).get('accords') === 'apercu';
  let carte = null, filtre = 'tout', vue = 'carte';

  /* ---------- styles (limités à l'onglet) ---------- */
  const css = document.createElement('style');
  css.textContent = `
.onglets{max-width:820px;margin:0 auto 12px;display:flex;gap:4px;border-bottom:1px solid rgba(229,178,0,.35);font:14px "Montserrat",system-ui,sans-serif}
.onglets button{min-height:44px;padding:0 16px;border:0;background:none;color:#b3aa9c;font:inherit;cursor:pointer;border-bottom:3px solid transparent;margin-bottom:-1px}
.onglets button[aria-selected="true"]{color:#F5EFE4;border-bottom-color:#E5B200}
.onglets button:focus-visible{outline:2px solid #E5B200;outline-offset:2px}
.acc .acc-t{font-family:"Fraunces",Georgia,serif;font-weight:500;font-size:clamp(32px,7vw,44px);line-height:1.05;color:var(--c-acc);text-align:center;margin:0 0 8px}
.acc .acc-i{text-align:center;color:var(--c-soft);font-size:13px;margin:0 0 20px}
.acc .acc-f{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;margin:0 0 28px}
.acc .acc-f button{min-height:40px;padding:0 14px;border-radius:99px;border:1px solid rgba(229,178,0,.45);background:transparent;color:var(--c-ink);font:13px "Montserrat",system-ui,sans-serif;cursor:pointer}
.acc .acc-f button[aria-pressed="true"]{background:#E5B200;border-color:#E5B200;color:#111111;font-weight:500}
.acc .acc-f button:focus-visible{outline:2px solid #E5B200;outline-offset:2px}
.acc .acc-r{margin:0 0 30px}
.acc .acc-r>h2{font-family:"Fraunces",Georgia,serif;font-weight:500;font-size:26px;color:var(--c-acc);text-align:center;margin:0 0 14px}
.acc .acc-p{background:var(--c-card);border:1px solid var(--c-rule);border-radius:4px;padding:14px 16px;margin:0 0 12px}
.acc .acc-p h3{font-family:"Fraunces",Georgia,serif;font-weight:500;font-size:19px;margin:0 0 8px;color:var(--c-ink)}
.acc .acc-p.non h3::after{content:"à valider";display:inline-block;white-space:nowrap;margin-left:.6em;font:500 9px "Montserrat",sans-serif;letter-spacing:.14em;text-transform:uppercase;color:#111111;background:#E5B200;border-radius:99px;padding:2px 7px;vertical-align:.25em}
.acc .acc-v{display:flex;justify-content:space-between;gap:12px;width:100%;text-align:left;background:none;border:0;border-top:1px dotted var(--c-rule);padding:9px 0;color:inherit;font:inherit;cursor:pointer}
.acc .acc-v:first-of-type{border-top:0}
.acc .acc-v:hover b,.acc .acc-v:hover .cu{color:var(--c-acc)}
.acc .acc-v:focus-visible{outline:1px solid var(--c-acc);outline-offset:2px}
.acc .acc-v .ap{display:block;font-size:11.5px;color:var(--c-soft);margin-top:2px}
.acc .acc-v .pr{white-space:nowrap;font-weight:500}
.acc .foot{margin-top:28px}
@media print{.onglets,#accordsVue{display:none!important}}`;
  document.head.appendChild(css);

  /* ---------- données ---------- */
  const parId = () => new Map((carte && carte.vins || []).filter(w => w.actif !== false).map(w => [String(w.id), w]));
  function rubriquesVisibles() {
    const vins = parId();
    return ACCORDS.rubriques.map(r => ({
      ...r,
      plats: r.plats.filter(p => apercu || p.ok)
        .map(p => ({ ...p, liste: p.vins.map(id => vins.get(id)).filter(Boolean) }))
        .filter(p => p.liste.length)
    })).filter(r => r.plats.length);
  }

  /* ---------- rendu ---------- */
  function ligneVin(w) {
    const titre = `<b>${esc(w.producteur || w.cuvee)}</b>${w.producteur && w.cuvee ? ` <span class="cu">${esc(w.cuvee)}</span>` : ''}`;
    const ap = [w.appellation, w.couleur, /magnum/i.test(w.format || '') ? 'Magnum' : '', w.millesime].filter(Boolean).map(esc).join(' · ');
    return `<button type="button" class="acc-v" data-vin="${esc(w.id)}" aria-haspopup="dialog"><span>${titre}<span class="ap">${ap}</span></span><span class="pr">${priceTxt(w.prixTable)} €</span></button>`;
  }
  function render() {
    const box = document.getElementById('accordsCorps'); if (!box) return;
    const rs = rubriquesVisibles();
    if (!rs.some(r => r.id === filtre)) filtre = 'tout';
    const chips = [{ id: 'tout', nom: 'Tout' }, ...rs].map(r =>
      `<button type="button" data-filtre="${esc(r.id)}" aria-pressed="${r.id === filtre}">${esc(r.id === 'tout' ? 'Tout' : titreSection(r.nom))}</button>`).join('');
    const corps = rs.filter(r => filtre === 'tout' || r.id === filtre).map(r =>
      `<section class="acc-r"><h2>${esc(titreSection(r.nom))}</h2>${r.plats.map(p =>
        `<div class="acc-p${p.ok ? '' : ' non'}"><h3>${esc(p.nom)}</h3>${p.liste.map(ligneVin).join('')}</div>`).join('')}</section>`).join('');
    box.innerHTML = `<h1 class="acc-t">Nos plats, nos vins</h1>
      <p class="acc-i">Pour chaque plat de la carte, la sélection de la maison. Touchez un vin pour découvrir sa fiche.</p>
      ${apercu ? '<p class="acc-i" style="color:#E5B200">Aperçu : les accords marqués « à valider » ne sont pas encore visibles des clients.</p>' : ''}
      <div class="acc-f">${chips}</div>${corps}
      <div class="foot">Prix sur place, en euros · Accords mis à jour le ${esc(ACCORDS.maj)} · Votre serveur peut aussi vous conseiller</div>`;
  }

  /* ---------- onglets ---------- */
  function montrer(v, push) {
    vue = v;
    const nav = document.getElementById('onglets'), carteVue = document.querySelector('main.paper'), accVue = document.getElementById('accordsVue');
    if (!nav || !carteVue || !accVue) return;
    nav.querySelectorAll('[data-vue]').forEach(b => b.setAttribute('aria-selected', String(b.dataset.vue === v)));
    carteVue.hidden = v !== 'carte'; accVue.hidden = v !== 'accords';
    if (v === 'accords') render();
    if (push) history.replaceState(null, '', v === 'accords' ? '#accords' : location.pathname + location.search);
    scrollTo(0, 0);
  }
  function mount() {
    const ref = document.querySelector('main.paper');
    if (!ref || document.getElementById('onglets')) return;
    const nav = document.createElement('nav');
    nav.className = 'onglets'; nav.id = 'onglets'; nav.setAttribute('role', 'tablist'); nav.setAttribute('aria-label', 'Rubriques'); nav.hidden = true;
    nav.innerHTML = '<button type="button" role="tab" data-vue="carte" aria-selected="true">La carte des vins</button><button type="button" role="tab" data-vue="accords" aria-selected="false">Accords mets-vins</button>';
    ref.before(nav);
    const acc = document.createElement('main');
    acc.className = 'paper'; acc.id = 'accordsVue'; acc.hidden = true;
    acc.innerHTML = '<div class="carte acc" id="accordsCorps"></div>';
    ref.after(acc);
    nav.addEventListener('click', e => { const b = e.target.closest('[data-vue]'); if (b) montrer(b.dataset.vue, true) });
    acc.addEventListener('click', e => {
      const f = e.target.closest('[data-filtre]'); if (f) { filtre = f.dataset.filtre; render(); return }
      const b = e.target.closest('[data-vin]'); if (!b || !carte) return;
      const w = carte.vins.find(v => String(v.id) === b.dataset.vin); if (!w) return;
      const fiche = document.getElementById('fiche'), corps = document.getElementById('ficheCorps'); if (!fiche || !corps) return;
      corps.innerHTML = ficheHTML(w, carte.sections.find(x => x.id === w.section), { out: true, mil: true });
      fiche.showModal(); corps.scrollTop = 0;
    });
    // Imprimer / PDF imprime toujours la carte des vins
    addEventListener('beforeprint', () => { if (vue === 'accords') { ref.hidden = false; acc.hidden = true } });
    addEventListener('afterprint', () => { if (vue === 'accords') montrer('accords') });
    maj();
  }

  // La carte (publiée ou aperçu du brouillon) est transmise par index.html à chaque affichage.
  // Elle peut arriver avant ou après la mise en place de l'onglet : maj() est appelé dans les deux cas.
  document.addEventListener('cave:carte', e => { carte = e.detail || null; maj() });
  function maj() {
    const nav = document.getElementById('onglets'); if (!nav || !carte) return;
    const visible = rubriquesVisibles().length > 0;
    nav.hidden = !visible;
    if (!visible) { if (vue === 'accords') montrer('carte'); return }
    if (vue === 'accords') render();
    else if (location.hash === '#accords') montrer('accords');
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mount); else mount();
  window.CaveAccords = { ACCORDS };
})();
