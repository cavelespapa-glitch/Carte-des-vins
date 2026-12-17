// Code partagé par la carte publique (index.html) et le back office (admin.html)
//
// Deux sources de données :
//  - le BROUILLON (tables vins et sections) : lu et modifié par le back office, réservé aux admins ;
//  - la CARTE PUBLIÉE (table publications) : instantané figé par le bouton « Publier »,
//    seule source de la carte clients. Il ne contient que des champs publics.
(function () {
  const C = window.CAVE_CONFIG || {};
  const configured = !!(C.supabaseUrl && C.supabaseAnonKey && !/VOTRE/.test(C.supabaseUrl + C.supabaseAnonKey));
  const sb = configured && window.supabase ? window.supabase.createClient(C.supabaseUrl, C.supabaseAnonKey) : null;

  const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const toNum = v => (v === null || v === undefined || v === '') ? null : Number(v);
  const NUMF = ['prixTable', 'droitBouchon', 'prixAchat', 'stock', 'seuil'];
  const COULEURS = ['rouge', 'blanc', 'rosé', 'orange', 'effervescent', 'moelleux', 'sans alcool'];
  // Champs affichés dans la fiche détaillée côté client
  const DETAILS = ['description', 'degustation', 'accords', 'cepages', 'classification'];

  const state = { wines: new Map(), sections: [] };

  function normWine(w) { const o = { ...w }; for (const f of NUMF) if (f in o) o[f] = toNum(o[f]); return o; }

  /* ---------- Brouillon (back office) ---------- */
  async function loadAll() {
    const [v, s] = await Promise.all([
      sb.from('vins').select('*'),
      sb.from('sections').select('*').order('ordre', { ascending: true })
    ]);
    if (v.error) throw v.error;
    if (s.error) throw s.error;
    state.wines = new Map(v.data.map(w => [w.id, normWine(w)]));
    state.sections = s.data.map(x => ({ ...x }));
  }

  // Temps réel : chaque modification reçue est appliquée directement à l'état local
  // (plus de relecture complète de la base à chaque frappe). Relecture complète seulement
  // après une reconnexion, pour rattraper ce qui a pu être manqué hors ligne.
  function applyChange(list, p, norm) {
    if (p.eventType === 'DELETE') { const id = p.old && p.old.id; if (id != null) list.delete(id); return }
    // fusion avec la ligne connue : un long texte inchangé peut manquer dans le message temps réel
    if (p.new && p.new.id != null) list.set(p.new.id, norm({ ...(list.get(p.new.id) || {}), ...p.new }));
  }
  function live(onChange, onStatus) {
    let t, wasLive = false, lost = false;
    const later = () => { clearTimeout(t); t = setTimeout(onChange, 120); };
    const reload = () => { clearTimeout(t); t = setTimeout(async () => { try { await loadAll(); onChange(); } catch (e) { onStatus && onStatus('error'); } }, 250); };
    sb.channel('cave-brouillon')
      .on('postgres_changes', { event: '*', schema: 'public', table: 'vins' }, p => { applyChange(state.wines, p, normWine); later(); })
      .on('postgres_changes', { event: '*', schema: 'public', table: 'sections' }, p => {
        const m = new Map(state.sections.map(x => [x.id, x]));
        applyChange(m, p, x => ({ ...x }));
        state.sections = [...m.values()].sort((a, b) => (a.ordre ?? 0) - (b.ordre ?? 0));
        later();
      })
      .subscribe(st => {
        onStatus && onStatus(st === 'SUBSCRIBED' ? 'live' : (st === 'CLOSED' || st === 'CHANNEL_ERROR' || st === 'TIMED_OUT') ? 'offline' : 'connecting');
        if (st === 'SUBSCRIBED') { if (wasLive && lost) reload(); wasLive = true; lost = false; } else lost = true;
      });
  }

  /* ---------- Carte publiée / aperçu ---------- */
  function normCarte(d) {
    d = d || {};
    return { sections: d.sections || [], vins: (d.vins || []).map(normWine), accordsPlats: d.accordsPlats || [] };
  }
  async function loadPublished() {
    const r = await sb.from('publications').select('id,donnees,publie_le').order('id', { ascending: false }).limit(1);
    if (r.error) throw r.error;
    const row = r.data[0];
    return row ? { id: row.id, publieLe: row.publie_le, ...normCarte(row.donnees) } : null;
  }
  async function loadPreview() {
    const r = await sb.rpc('apercu_carte');
    if (r.error) throw r.error;
    return normCarte(r.data);
  }
  function livePublished(onChange) {
    sb.channel('cave-publication')
      .on('postgres_changes', { event: 'INSERT', schema: 'public', table: 'publications' }, () => onChange())
      .subscribe();
  }

  /* ---------- Calculs et mise en forme ---------- */
  const sortedIn = sec => [...state.wines.entries()].filter(([, w]) => w.section === sec).sort((a, b) => (a[1].ordre ?? 0) - (b[1].ordre ?? 0));
  const cave = w => w.prixTable != null && w.droitBouchon != null ? w.prixTable - w.droitBouchon : null;
  const priceTxt = n => n == null ? '' : (Number.isInteger(n) ? String(n) : n.toFixed(2).replace('.', ','));
  const hasDetails = w => DETAILS.some(f => w[f] && String(w[f]).trim());

  // Photos d'étiquettes (dossier etiquettes/, une image par vin : <id>.jpg)
  const ETQ_V = '5'; // à augmenter quand une photo est remplacée
  const ETIQUETTES = new Set(["x04", "v001", "v002", "v003", "v005", "v012", "v013", "v014", "v015", "v016", "v017", "v018", "v019", "v020", "v021", "v023", "v025", "v026", "v027", "v028", "v029", "v031", "v032", "v033", "v034", "v035", "v037", "v038", "v039", "v040", "v041", "v042", "v044", "v045", "v046", "v047", "v048", "v049", "v050", "v052", "v053", "v054", "v055", "v056", "v058", "v059", "v061", "v062", "v063", "v064", "v065", "v066", "v067", "v069", "v070", "v071", "v072", "v073", "v074", "v075", "v076", "v077", "v078", "v079", "v080", "v081", "v082", "v083", "v084", "v085", "v086", "v088", "v089", "v090", "v091", "v092", "v093", "v094", "v096", "v097", "v098", "v099", "v100", "v103", "v104", "v105", "v107", "v108", "v110"]);
  // Magnums : même étiquette que la bouteille 75 cl
  const ETQ_ALIAS = { v202: 'v026', v203: 'v037', v208: 'v041', v209: 'v045', v210: 'v046', v212: 'v050', v214: 'v052', v216: 'v055', v218: 'v093' };
  function etiquetteDe(w) {
    const id = String(w && w.id || '');
    const k = ETIQUETTES.has(id) ? id : ETQ_ALIAS[id];
    return k && ETIQUETTES.has(k) ? 'etiquettes/' + k + '.jpg?v=' + ETQ_V : null;
  }
  const aFiche = w => hasDetails(w) || !!etiquetteDe(w);
  const titreSection = nom => String(nom || '').replace(/^Nos\s+/i, '').replace(/^./, c => c.toUpperCase());
  const nomVin = w => [w.producteur, w.cuvee].filter(Boolean).join(' · ');

  function wineLine(w, s, opt) {
    const ap = [w.appellation, (w.sousSection && w.region) ? w.region : ''].filter(Boolean).join(' · ');
    const fmt = /magnum/i.test(w.format || '') && !/magnum/i.test(s.nom) ? ' · Magnum' : '';
    const nm = `<b>${esc(w.producteur || w.cuvee)}</b>${w.producteur && w.cuvee ? ` <span class="cu">${esc(w.cuvee)}</span>` : ''}`;
    const cdc = w.coupDeCoeur ? `<span class="cdc" title="Le choix des Papa">Choix des Papa</span>` : '';
    const name = `<span class="t">${nm}${opt.interactive ? '<span class="plus" aria-hidden="true">+</span>' : ''}</span>`;
    const clic = opt.interactive ? ` data-vin="${esc(w.id)}" role="button" tabindex="0" aria-haspopup="dialog"` : '';
    return `<div class="wl cols${w.coupDeCoeur ? ' is-cdc' : ''}${opt.interactive ? ' clic' : ''}"${clic}><div class="nm">${name}</div>
      <div class="mi">${opt.mil ? esc(w.millesime || '') : ''}</div><div class="pr">${priceTxt(w.prixTable)}</div><div class="pr out">${priceTxt(cave(w))}</div>
      ${ap || fmt || cdc ? `<div class="ap">${esc(ap)}${fmt}${cdc}</div>` : ''}</div>`;
  }

  // carte = { sections:[{id,nom,ordre,visible?}], vins:[...] }
  function carteHTML(carte, opt) {
    opt = Object.assign({ out: true, mil: true, interactive: false }, opt || {});
    const secs = [...carte.sections].filter(s => s.visible !== false).sort((a, b) => (a.ordre ?? 0) - (b.ordre ?? 0));
    const bySec = new Map();
    for (const w of carte.vins) {
      if (w.actif === false) continue;
      if (!bySec.has(w.section)) bySec.set(w.section, []);
      bySec.get(w.section).push(w);
    }
    for (const l of bySec.values()) l.sort((a, b) => (a.ordre ?? 0) - (b.ordre ?? 0));

    let h = `<div class="cv"><img class="logo" src="logo-papa.png" alt="Les Papa" width="285" height="420"><div class="house">${esc(C.nomCave || 'Cave')}</div><h1>La cave</h1><div class="sig">Pensée par des amis, pour des amis</div></div>`;

    // Dégustation en cave : sur demande auprès de l'équipe de salle (aucune référence citée)
    if (carte.vins.some(w => w.actif !== false)) h += `<section class="degust" aria-labelledby="degustTitre"><h2 id="degustTitre">Choisir sa bouteille en cave</h2>
      <p>Chaque jour, le sommelier ouvre quelques crus sur la table centrale de la cave. Pour vous aider à choisir votre bouteille, demandez la dégustation en cave à votre serveur ou serveuse&nbsp;: le sommelier viendra vous y accompagner.</p></section>`;

    // Les vignobles de France : carte cliquable (écran uniquement)
    // Ordre des cartes régionales : celui de leur première apparition dans la carte des vins
    const regOrdre = [];
    for (const sc of secs) for (const w of (bySec.get(sc.id) || [])) { const k = carteDe(w.region); if (k && k !== 'france' && !ETRANGER.includes(k) && !regOrdre.includes(k)) regOrdre.push(k) }
    for (const k of ['loire', 'bordelais', 'sudouest', 'bourgogne', 'beaujolais', 'rhone', 'provence', 'languedoc', 'corse']) if (!regOrdre.includes(k)) regOrdre.push(k);
    if (opt.interactive && carte.vins.some(w => w.actif !== false)) h += `<section class="vignobles" aria-labelledby="vignTitre"><h2 id="vignTitre">Les vignobles de France</h2>
      <p>Touchez ${regOrdre.map(k => REG_ART[k]).join(', ').replace(/, ([^,]*)$/, ' ou $1')} pour ouvrir leur carte détaillée. Dans la carte des vins, le nom de ces régions ouvre aussi leur carte.</p>
      <div class="fr-map"><button type="button" class="fr-open" data-carte="france" aria-haspopup="dialog" aria-label="Agrandir la carte des vignobles de France"><img src="cartes/france-mini.jpg?v=${CARTES_V}" alt="Carte des vignobles de France" width="720" height="900" loading="lazy"></button>
      <button type="button" class="hot" data-carte="bordelais" aria-haspopup="dialog" aria-label="Carte du Bordelais" style="left:18%;top:61%;width:19%;height:11%"></button>
      <button type="button" class="hot" data-carte="bourgogne" aria-haspopup="dialog" aria-label="Carte de la Bourgogne" style="left:54%;top:45%;width:19%;height:11%"></button>
      <button type="button" class="hot" data-carte="rhone" aria-haspopup="dialog" aria-label="Carte de la vallée du Rhône" style="left:63%;top:61%;width:18%;height:15%"></button>
      <button type="button" class="hot" data-carte="loire" aria-haspopup="dialog" aria-label="Carte du Val de Loire" style="left:25%;top:37%;width:29%;height:10%"></button>
      <button type="button" class="hot" data-carte="sudouest" aria-haspopup="dialog" aria-label="Carte du Sud-Ouest" style="left:24%;top:72%;width:16%;height:7%"></button>
      <button type="button" class="hot" data-carte="provence" aria-haspopup="dialog" aria-label="Carte de la Provence" style="left:65%;top:76%;width:15%;height:5%"></button>
      <button type="button" class="hot" data-carte="beaujolais" aria-haspopup="dialog" aria-label="Carte du Beaujolais" style="left:51%;top:56%;width:12%;height:7%"></button>
      <button type="button" class="hot" data-carte="languedoc" aria-haspopup="dialog" aria-label="Carte du Languedoc-Roussillon" style="left:40%;top:73%;width:22%;height:13%"></button>
      <button type="button" class="hot" data-carte="corse" aria-haspopup="dialog" aria-label="Carte de la Corse" style="left:87%;top:78%;width:11%;height:19%"></button></div>
      <div class="reg-chips">${regOrdre.map(k => `<button type="button" data-carte="${k}">${REG_COURT[k]}</button>`).join('')}</div></section>`;
    // Les vignobles du monde : une vignette par pays qui a sa carte (rangés après la France)
    const etr = ETRANGER.filter(k => CARTES[k]);
    if (opt.interactive && etr.length && carte.vins.some(w => w.actif !== false)) {
      const appel = k => [...new Set(carte.vins.filter(w => w.actif !== false && carteDe(w.region) === k).map(w => w.appellation).filter(Boolean))];
      h += `<section class="vignobles monde" aria-labelledby="mondeTitre"><h2 id="mondeTitre">Les vignobles du monde</h2>
      <p>Nos vins d’ailleurs, pays par pays : touchez une carte pour l’ouvrir.</p>
      <div class="pays">${etr.map(k => { const a = appel(k); return `<button type="button" class="pays-c" data-carte="${k}" aria-haspopup="dialog"><img src="cartes/${k}-mini.jpg?v=${CARTES_V}" alt="" width="720" height="900" loading="lazy"><b>${esc(REG_COURT[k])}</b><small>${esc(a.slice(0, 3).join(', '))}${a.length > 3 ? '…' : ''}</small></button>` }).join('')}</div></section>`;
    }

    let any = false;
    for (const s of secs) {
      const list = bySec.get(s.id) || [];
      if (!list.length) continue; any = true;
      const groups = []; const idx = {};
      for (const w of list) { const k = w.sousSection || w.region || ''; if (!(k in idx)) { idx[k] = groups.length; groups.push({ k, items: [] }); } groups[idx[k]].items.push(w); }
      h += `<section class="csec" id="sec-${esc(s.id)}"><h2>${esc(titreSection(s.nom))}</h2>
        <div class="cols colhead"><span></span><span${opt.mil ? ' data-court="Mill."' : ''}>${opt.mil ? 'Millésime' : ''}</span><span>Sur place</span><span class="out">Prix cave</span></div>`;
      for (const g of groups) {
        const ck = opt.interactive ? carteDe(g.k) : null;
        h += `<div class="grp">${g.k ? (ck ? `<h3><button type="button" class="reg-map" data-carte="${ck}" aria-haspopup="dialog" title="Voir la carte : ${esc(CARTES[ck])}">${esc(g.k)}${ICO_CARTE}</button></h3>` : `<h3>${esc(g.k)}</h3>`) : ''}`;
        for (const w of g.items) h += wineLine(w, s, opt);
        h += `</div>`;
      }
      h += `</section>`;
    }
    if (!any) h += `<p class="emptycarte">La carte est en cours de préparation.</p>`;
    // La cave secrète des Papa : encart de fin de carte, sans aucune référence citée
    else h += `<section class="secret" aria-labelledby="secretTitre"><p class="secret-k">Hors carte</p><h2 id="secretTitre">La cave secrète des Papa</h2>
      <p class="secret-txt">Quelques flacons rares, jamais plus de trois bouteilles, qui changent au fil des arrivages.</p>
      <p class="secret-cta">Demandez au Sommelier</p></section>`;
    h += `<div class="foot">Prix en euros${opt.out ? ' · Prix cave : prix de vente à emporter, hors droit de bouchon' : ''}${opt.interactive ? '<span class="screen-only"> · Touchez un vin pour découvrir sa fiche</span>' : ''}</div>`;
    return h;
  }

  // Cartes des vignobles (images dans cartes/) : région de la carte → carte à ouvrir
  const REG_COURT = { loire: 'Loire', bordelais: 'Bordelais', sudouest: 'Sud-Ouest', bourgogne: 'Bourgogne', beaujolais: 'Beaujolais', rhone: 'Vallée du Rhône', provence: 'Provence', languedoc: 'Languedoc-Roussillon', corse: 'Corse', espagne: 'Espagne', italie: 'Italie', argentine: 'Argentine', liban: 'Liban' };
  const REG_ART = { loire: 'le Val de Loire', bordelais: 'le Bordelais', sudouest: 'le Sud-Ouest', bourgogne: 'la Bourgogne', beaujolais: 'le Beaujolais', rhone: 'la vallée du Rhône', provence: 'la Provence', languedoc: 'le Languedoc-Roussillon', corse: 'la Corse', espagne: 'l\'Espagne', italie: 'l\'Italie', argentine: 'l\'Argentine', liban: 'le Liban' };
  const ETRANGER = ['espagne', 'italie', 'argentine', 'liban']; // cartes des pays étrangers, dans l'ordre d'affichage (section « Les vignobles du monde »)
  const CARTES_V = '21'; // à augmenter quand une carte est refaite (force le rafraîchissement)
  const CARTES = { france: 'Les Vignobles de France', loire: 'Le Val de Loire', bordelais: 'Le Bordelais', sudouest: 'Le Sud-Ouest', bourgogne: 'La Bourgogne', rhone: 'La Vallée du Rhône', provence: 'La Provence', beaujolais: 'Le Beaujolais', languedoc: 'Le Languedoc-Roussillon', corse: 'La Corse', espagne: 'L\'Espagne', italie: 'L\'Italie', argentine: 'L\'Argentine', liban: 'Le Liban' };
  function carteDe(region) {
    const r = String(region || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
    if (!r) return null;
    if (/bordeaux|bordelais|medoc|graves|saint-emilion|pomerol/.test(r)) return 'bordelais';
    if (/bourgogne|chablis|maconnais|cote de beaune|cote de nuits/.test(r)) return 'bourgogne';
    if (/rhone/.test(r)) return 'rhone';
    if (/beaujolais/.test(r)) return 'beaujolais';
    if (/corse|ajaccio|patrimonio/.test(r)) return 'corse';
    if (/languedoc|roussillon/.test(r)) return 'languedoc';
    if (/loire|sancerre|chinon|saumur|bourgueil|vouvray|muscadet|anjou|touraine|pouilly.?fum|menetou|quincy|reuilly|cheverny|savenni/.test(r)) return 'loire';
    if (/sud.?ouest|gascogne|madiran|pacherenc|irouleguy|jurancon|bearn|tursan|cahors|bergerac|gaillac|fronton|marcillac|marmandais|tolosan|landes/.test(r)) return 'sudouest';
    if (/provence|bandol|cassis|bellet|palette|pierrevert/.test(r)) return 'provence';
    if (/espagne|spain/.test(r)) return 'espagne';
    if (/italie|italy|italia/.test(r)) return 'italie';
    if (/argentin|mendoza|salta|cafayate|patagoni/.test(r)) return 'argentine';
    if (/liban|bekaa/.test(r)) return 'liban';
    return null; // Alsace, Champagne, Jura… : cartes à venir
  }
  const ICO_CARTE = '<svg class="map-ic" viewBox="0 0 16 16" width="13" height="13" aria-hidden="true"><path d="M1.5 3.5l4-1.5 5 1.5 4-1.5v10l-4 1.5-5-1.5-4 1.5z M5.5 2v10 M10.5 3.5v10" fill="none" stroke="currentColor" stroke-width="1.2" stroke-linejoin="round"/></svg>';

  // Fiche détaillée d'un vin (fenêtre côté client)
  function ficheHTML(w, s, opt) {
    opt = Object.assign({ out: true, mil: true }, opt || {});
    const lieu = [w.appellation, w.region && w.region !== w.pays ? w.region : '', w.pays].filter(Boolean).join(' · ');
    const meta = [w.couleur ? w.couleur.charAt(0).toUpperCase() + w.couleur.slice(1) : '', w.classification, opt.mil ? w.millesime : '', w.format].filter(Boolean);
    const bloc = (t, v) => v && String(v).trim() ? `<div class="fb"><h3>${t}</h3><p>${esc(v)}</p></div>` : '';
    const c = cave(w);
    const etq = etiquetteDe(w);
    const nom = [w.producteur, w.cuvee].filter(Boolean).join(' ');
    return `${etq ? `<figure class="f-etq"><img src="${esc(etq)}" alt="Étiquette : ${esc(nom)}" loading="lazy" decoding="async"></figure>` : ''}<p class="f-sec">${esc(titreSection(s ? s.nom : ''))}${w.coupDeCoeur ? ' · <span class="cdc">Le choix des Papa</span>' : ''}</p>
      <h2 id="ficheTitre">${esc(w.producteur || w.cuvee)}${w.producteur && w.cuvee ? `<span>${esc(w.cuvee)}</span>` : ''}</h2>
      ${lieu ? `<p class="f-lieu">${esc(lieu)}</p>` : ''}
      ${meta.length ? `<p class="f-meta">${meta.map(esc).join(' · ')}</p>` : ''}
      ${bloc('Cépages', w.cepages)}${bloc('Le vin', w.description)}${bloc('À la dégustation', w.degustation)}${bloc('Accords', w.accords)}
      <dl class="f-prix"><div><dt>Sur place</dt><dd>${priceTxt(w.prixTable)} €</dd></div>${opt.out && c != null ? `<div><dt>Prix cave</dt><dd>${priceTxt(c)} €</dd></div>` : ''}</dl>`;
  }

  const etiquettesListe = () => [...ETIQUETTES].map(k => 'etiquettes/' + k + '.jpg');
  window.Cave = { etiquettesListe, C, sb, configured, state, esc, loadAll, live, loadPublished, loadPreview, livePublished, sortedIn, cave, priceTxt, carteHTML, ficheHTML, CARTES, CARTES_V, carteDe, hasDetails, etiquetteDe, aFiche, nomVin, titreSection, NUMF, COULEURS };
})();
