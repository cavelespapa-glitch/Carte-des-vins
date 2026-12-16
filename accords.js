/* Accords mets & vins — Cave Les Papa
   Fichier autonome, chargé par index.html après common.js. Il n'écrit rien dans la base.
   Sur la carte : un bouton doré « Accords mets & vins » dans la barre du haut et un encart
   « Que boire avec votre plat ? » sous la dégustation en cave ; les deux ouvrent la même fenêtre.
   - Les plats et leurs vins se gèrent dans le back office (Outils › Accords mets & vins) :
     table privée accords_plats, comme les fournisseurs. Seuls les plats VALIDÉS partent dans
     la carte publiée (clé accordsPlats), au moment où l'on clique sur Publier.
   - Prix, noms et fiches viennent de la carte publiée : un vin retiré de la carte disparaît
     de lui-même des accords ; 6 vins au plus par plat.
   - Tant qu'aucun plat validé n'est publié, le bouton et l'encart restent cachés. */
(function () {
  if (!window.Cave) return;

  const { esc, priceTxt, ficheHTML, titreSection } = Cave;
  const MAX_VINS = 6;
  const apercu = false;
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
html.acc-ouverte{overflow:hidden}
html.acc-ouverte body{position:fixed;left:0;right:0;width:100%;overflow:hidden}
.accords-dlg .fiche-in{overscroll-behavior:contain}
@media print{.tools .acc-btn,.carte .acc-encart,dialog.accords-dlg{display:none!important}}`;
  document.head.appendChild(css);

  /* ---------- données ---------- */
  const parId = () => new Map((carte && carte.vins || []).filter(w => w.actif !== false).map(w => [String(w.id), w]));
  const slug = t => String(t).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
  function rubriquesVisibles() {
    const vins = parId(), rs = [], idx = new Map();
    for (const p of (carte && carte.accordsPlats) || []) {
      const liste = (p.vins || []).map(id => vins.get(String(id))).filter(Boolean).slice(0, MAX_VINS);
      if (!liste.length) continue;
      const nom = p.rubrique || 'Nos plats';
      if (!idx.has(nom)) { idx.set(nom, { id: slug(nom), nom, plats: [] }); rs.push(idx.get(nom)); }
      idx.get(nom).plats.push({ nom: p.nom, ok: true, liste });
    }
    return rs;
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
  // Page derrière immobile tant que la fenêtre est ouverte (sinon le menu « saute » sur téléphone)
  let pageY = 0;
  function bloquer() {
    const h = document.documentElement; if (h.classList.contains('acc-ouverte')) return;
    pageY = window.scrollY; document.body.style.top = -pageY + 'px'; h.classList.add('acc-ouverte');
  }
  function debloquer() {
    const h = document.documentElement; if (!h.classList.contains('acc-ouverte')) return;
    h.classList.remove('acc-ouverte'); document.body.style.top = ''; window.scrollTo(0, pageY);
  }
  function ouvrir() {
    if (!dlg) return;
    plat = null; render();
    if (!dlg.open) { dlg.showModal(); bloquer(); }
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
    dlg.addEventListener('close', () => { debloquer(); if (location.hash === '#accords') history.replaceState(null, '', location.pathname + location.search) });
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
  window.CaveAccords = { MAX_VINS };
})();
