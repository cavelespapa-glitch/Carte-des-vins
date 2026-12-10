// Données partagées par la carte publique (index.html) et le back office (admin.html)
(function () {
  const C = window.CAVE_CONFIG || {};
  const configured = !!(C.supabaseUrl && C.supabaseAnonKey && !/VOTRE/.test(C.supabaseUrl + C.supabaseAnonKey));
  const sb = configured && window.supabase ? window.supabase.createClient(C.supabaseUrl, C.supabaseAnonKey) : null;

  const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const toNum = v => (v === null || v === undefined || v === '') ? null : Number(v);
  const NUMF = ['prixTable', 'droitBouchon', 'prixAchat', 'stock', 'seuil'];

  const state = { wines: new Map(), sections: [] };

  function normWine(w) { const o = { ...w }; for (const f of NUMF) o[f] = toNum(o[f]); return o; }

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

  // Écoute les changements et recharge (232 lignes : rechargement complet, simple et sûr)
  function live(onChange, onStatus) {
    let t;
    const reload = () => { clearTimeout(t); t = setTimeout(async () => { try { await loadAll(); onChange(); } catch (e) { onStatus && onStatus('error'); } }, 250); };
    sb.channel('cave-live')
      .on('postgres_changes', { event: '*', schema: 'public', table: 'vins' }, reload)
      .on('postgres_changes', { event: '*', schema: 'public', table: 'sections' }, reload)
      .subscribe(st => { onStatus && onStatus(st === 'SUBSCRIBED' ? 'live' : (st === 'CLOSED' || st === 'CHANNEL_ERROR' || st === 'TIMED_OUT') ? 'offline' : 'connecting'); if (st === 'SUBSCRIBED') reload(); });
  }

  const sortedIn = sec => [...state.wines.entries()].filter(([, w]) => w.section === sec).sort((a, b) => (a[1].ordre ?? 0) - (b[1].ordre ?? 0));
  const cave = w => w.prixTable != null && w.droitBouchon != null ? w.prixTable - w.droitBouchon : null;
  const priceTxt = n => n == null ? '' : (Number.isInteger(n) ? String(n) : n.toFixed(2).replace('.', ','));

  function carteHTML(opt) {
    opt = Object.assign({ out: true, mil: true }, opt || {});
    let h = `<div class="cv"><div class="house">${esc(C.nomCave || 'Cave')}</div><h1>Carte des vins</h1><div class="orn">❦</div></div>`;
    let any = false;
    for (const s of state.sections) {
      if (s.visible === false) continue;
      const list = sortedIn(s.id).map(([, w]) => w).filter(w => w.actif);
      if (!list.length) continue; any = true;
      const groups = []; const idx = {};
      for (const w of list) { const k = w.sousSection || w.region || ''; if (!(k in idx)) { idx[k] = groups.length; groups.push({ k, items: [] }); } groups[idx[k]].items.push(w); }
      const titre = s.nom.replace(/^Nos\s+/i, '').replace(/^./, c => c.toUpperCase());
      h += `<section class="csec"><h2>${esc(titre)}</h2>
        <div class="cols colhead"><span></span><span>${opt.mil ? 'Millésime' : ''}</span><span>Sur place</span><span class="out">À emporter</span></div>`;
      for (const g of groups) {
        h += `<div class="grp">${g.k ? `<h3>${esc(g.k)}</h3>` : ''}`;
        for (const w of g.items) {
          const ap = [w.appellation, (w.sousSection && w.region) ? w.region : ''].filter(Boolean).join(' · ');
          const fmt = /magnum/i.test(w.format || '') && !/magnum/i.test(s.nom) ? ' · Magnum' : '';
          h += `<div class="wl cols"><div class="nm"><span class="t"><b>${esc(w.producteur || w.cuvee)}</b>${w.producteur && w.cuvee ? ` <span class="cu">${esc(w.cuvee)}</span>` : ''}</span></div>
            <div class="mi">${opt.mil ? esc(w.millesime || '') : ''}</div><div class="pr">${priceTxt(w.prixTable)}</div><div class="pr out">${priceTxt(cave(w))}</div>
            ${ap || fmt ? `<div class="ap">${esc(ap)}${fmt}</div>` : ''}</div>`;
        }
        h += `</div>`;
      }
      h += `</section>`;
    }
    if (!any) h += `<p class="emptycarte">La carte est en cours de préparation.</p>`;
    h += `<div class="foot">Prix en euros${opt.out ? ' · Le prix à emporter s’entend hors droit de bouchon' : ''}</div>`;
    return h;
  }

  window.Cave = { C, sb, configured, state, esc, loadAll, live, sortedIn, cave, priceTxt, carteHTML, NUMF };
})();
