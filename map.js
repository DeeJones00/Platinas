// Aba "Mapa": mapa interativo de GTA VI (Leonida) com filtros por categoria.
// Mapa, marcadores e textos em ingles: MapGenie (https://mapgenie.io/grand-theft-auto-6/maps/leonida). Nomes em PT vem de data/leonida.json.
// Usa os globais do app.js (get, put, esc, toast, $, route) e o Leaflet carregado sob demanda.
// PERFORMANCE: so existem no DOM os marcadores dentro da vista (com margem). Se passar de MAX_VIEW (450), faz-se um
// "afinamento" por grade (um marcador por celula de ~34px, priorizando o mais perto do centro) e, se ainda sobrar, corta nos
// MAX_VIEW mais proximos do centro. Ao aproximar o zoom aparecem todos. Marcadores ja criados sao reaproveitados (diff por id).
(() => {
  const MAX_VIEW = 450, CELL = 34;
  const DEFAULT_GROUPS = [27138, 27141, 27137, 27127]; // Cartas colecionaveis, Tesouros de Kenton, Exploracao, Acrobacias
  let D = null, byCat = null, locById = null, catGroup = null;
  let active = new Set(), hideFound = false, found = {};
  let map = null, root = null, markers = new Map(), thinned = false, tilesOk = true;
  let selId = null, saveTimer = 0;
  const ui = { sec: null, q: '', open: {} };
  const rm = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  async function loadData() {
    if (D) return;
    // Os dados do mapa não vão para o repositório: ficam só no aparelho (importados uma vez).
    let d = await get('meta', 'mapdata').catch(() => null);
    if (!d) {
      const r = await fetch('data/leonida.json').catch(() => null);
      if (!r || !r.ok) return;
      d = await r.json();
    }
    byCat = new Map(); locById = new Map(); catGroup = new Map();
    d.locs.forEach((l) => {
      locById.set(l[0], l);
      if (!byCat.has(l[1])) byCat.set(l[1], []);
      byCat.get(l[1]).push(l);
    });
    d.groups.forEach((g) => g.c.forEach((c) => catGroup.set(c, g)));
    ui.sec = d.sections[0].id;
    d.groups.forEach((g) => { if (!Object.keys(ui.open).some((k) => d.groups.find((x) => x.id == k).s === g.s)) ui.open[g.id] = true; });
    D = d;
  }
  const cat = (id) => D.cats[id];
  const catName = (id) => (cat(id) ? cat(id).t : '');

  // ---- icones (sprite atlas) ----
  function iconStyle(catId) {
    const c = cat(catId), m = c && D.markers[c.m];
    if (!m) return '';
    const [x, y, w, h, r] = m;
    return `width:${w / r}px;height:${h / r}px;background-image:url(${D.atlas.url});background-size:${D.atlas.w / r}px ${D.atlas.h / r}px;background-position:-${x / r}px -${y / r}px`;
  }
  const iconHtml = (catId, cls = '') => `<i class="mpin ${cls}" style="${iconStyle(catId)}" aria-hidden="true"></i>`;
  const lIcon = (catId, isFound, sel) => L.divIcon({
    className: `mk${isFound ? ' found' : ''}${sel ? ' sel' : ''}`,
    html: iconHtml(catId) + (isFound ? '<b class="mchk" aria-hidden="true">✓</b>' : ''),
    iconSize: [34, 34], iconAnchor: [17, 17],
  });

  // ---- persistencia (IndexedDB meta) ----
  async function loadState() {
    const f = await get('meta', 'mapfilt').catch(() => null);
    if (f && Array.isArray(f.a)) { active = new Set(f.a.filter((id) => D.cats[id])); hideFound = !!f.hide; }
    else { active = new Set(); DEFAULT_GROUPS.forEach((gid) => { const g = D.groups.find((x) => x.id === gid); if (g) g.c.forEach((c) => active.add(c)); }); }
    found = (await get('meta', 'mapfound').catch(() => null)) || {};
  }
  function saveFilt() {
    clearTimeout(saveTimer);
    saveTimer = setTimeout(() => put('meta', 'mapfilt', { a: [...active], hide: hideFound }).catch(() => {}), 250);
  }
  async function setFound(id, on) {
    // merge: relê do banco antes de gravar, para nunca sobrescrever dados mais novos
    let cur = {};
    try { cur = (await get('meta', 'mapfound')) || {}; } catch { cur = { ...found }; }
    if (on) cur[id] = 1; else delete cur[id];
    found = cur;
    try { await put('meta', 'mapfound', cur); } catch { toast('Não foi possível salvar.'); }
  }

  // ---- texto seguro ----
  function inline(t) {
    let s = esc(t);
    s = s.replace(/\[([^\]]+)\]\([^)]*\)/g, '$1').replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>').replace(/(^|[\s(])_([^_]+)_(?=[\s).,;:!?]|$)/g, '$1<i>$2</i>').replace(/(^|[\s(])\*([^*\s][^*]*)\*(?=[\s).,;:!?]|$)/g, '$1<i>$2</i>');
    return s;
  }
  function md(src) {
    const out = []; let list = null;
    String(src || '').split(/\r?\n/).forEach((ln) => {
      const m = /^\s*[-*]\s+(.*)$/.exec(ln);
      if (m) { if (!list) { list = []; } list.push(`<li>${inline(m[1])}</li>`); return; }
      if (list) { out.push(`<ul>${list.join('')}</ul>`); list = null; }
      if (ln.trim()) out.push(`<p>${inline(ln)}</p>`);
    });
    if (list) out.push(`<ul>${list.join('')}</ul>`);
    return out.join('');
  }

  // ---- marcadores na vista ----
  function refresh() {
    if (!map) return;
    const b = map.getBounds().pad(0.25), c = map.getCenter();
    const vis = [];
    active.forEach((cid) => (byCat.get(cid) || []).forEach((l) => {
      if (hideFound && found[l[0]] && l[0] !== selId) return;
      if (l[2] >= b.getSouth() && l[2] <= b.getNorth() && l[3] >= b.getWest() && l[3] <= b.getEast()) vis.push(l);
    }));
    let list = vis;
    thinned = false;
    if (vis.length > MAX_VIEW) {
      const d2 = (l) => (l[2] - c.lat) ** 2 + (l[3] - c.lng) ** 2;
      vis.sort((a, z) => d2(a) - d2(z));
      const seen = new Set(), keep = [];
      vis.forEach((l) => {
        const p = map.project([l[2], l[3]]);
        const k = Math.floor(p.x / CELL) + ',' + Math.floor(p.y / CELL);
        if (l[0] === selId || !seen.has(k)) { seen.add(k); keep.push(l); }
      });
      list = keep.slice(0, MAX_VIEW);
      thinned = true;
    }
    const want = new Set(list.map((l) => l[0]));
    markers.forEach((mk, id) => { if (!want.has(id)) { map.removeLayer(mk); markers.delete(id); } });
    list.forEach((l) => {
      if (markers.has(l[0])) return;
      const mk = L.marker([l[2], l[3]], { icon: lIcon(l[1], !!found[l[0]], l[0] === selId), keyboard: false, title: '' });
      mk.on('click', () => openCard(l[0]));
      mk.addTo(map);
      markers.set(l[0], mk);
    });
    const hint = $('#maphint');
    if (hint) hint.hidden = !thinned;
  }
  const restyle = (id) => { const mk = markers.get(id), l = locById.get(id); if (mk && l) mk.setIcon(lIcon(l[1], !!found[id], id === selId)); };
  let rt = 0;
  const refreshSoon = () => { cancelAnimationFrame(rt); rt = requestAnimationFrame(refresh); };

  // ---- cartao do local ----
  function openCard(id, fly) {
    const l = locById.get(id); if (!l) return;
    const prev = selId; selId = id;
    if (prev && prev !== id) restyle(prev);
    if (fly) {
      const z = Math.max(map.getZoom(), 15);
      if (rm()) map.setView([l[2], l[3]], z, { animate: false }); else map.flyTo([l[2], l[3]], z, { duration: 0.8 });
    } else {
      // evita o cartao cobrir o marcador: sobe o ponto um pouco
      const sz = map.getSize(), p = map.latLngToContainerPoint([l[2], l[3]]);
      if (p.y > sz.y - 280 || p.y < 70) map.panBy([0, p.y - sz.y * 0.3], { animate: !rm() });
    }
    drawCard();
    refresh(); restyle(id);
  }
  function closeCard() {
    const prev = selId; selId = null;
    const el = $('#mapcard'); if (el) el.hidden = true;
    if (prev) restyle(prev);
  }
  function drawCard() {
    const l = locById.get(selId), el = $('#mapcard');
    if (!l || !el) return;
    const ids = byCat.get(l[1]) || [], nf = ids.filter((x) => found[x[0]]).length, fd = !!found[l[0]];
    const desc = md(l[5]);
    el.hidden = false;
    el.innerHTML = `<div class="mc-top">${iconHtml(l[1], 'big')}<div class="mc-ti"><b>${esc(l[4] || catName(l[1]))}</b><span>${esc(catName(l[1]))}</span></div><button class="mc-x" aria-label="Fechar">✕</button></div>
      ${desc ? `<div class="mc-desc">${desc}</div>` : ''}
      <button class="primary mc-found${fd ? ' on' : ''}" aria-pressed="${fd}">${fd ? '✓ Encontrado · Desmarcar' : 'Marcar como encontrado'}</button>
      <div class="mc-prog"><span>${esc(catName(l[1]))}: <b>${nf}/${ids.length}</b> encontrados</span><div class="thin"><i style="width:${ids.length ? Math.round((nf / ids.length) * 100) : 0}%"></i></div></div>`;
    el.querySelector('.mc-x').onclick = closeCard;
    el.querySelector('.mc-found').onclick = async () => {
      await setFound(l[0], !fd);
      drawCard(); restyle(l[0]); refresh(); if (!$('#mapfilt').hidden) drawFilters(true);
    };
  }

  // ---- busca de locais ----
  const norm = (s) => String(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  let searchIdx = null;
  function searchLocs(q) {
    if (!searchIdx) searchIdx = D.locs.map((l) => [l, norm(`${l[4]} ${catName(l[1])} ${cat(l[1]) ? cat(l[1]).en : ''}`)]);
    const t = norm(q).split(/\s+/).filter(Boolean);
    if (!t.length) return [];
    const out = [];
    for (const [l, s] of searchIdx) { if (t.every((w) => s.includes(w))) { out.push(l); if (out.length >= 30) break; } }
    return out;
  }
  function drawResults() {
    const box = $('#mapres'), q = $('#mapq').value.trim();
    if (q.length < 2) { box.hidden = true; box.innerHTML = ''; return; }
    const rs = searchLocs(q);
    box.hidden = false;
    box.innerHTML = rs.length ? rs.map((l) => `<button data-id="${l[0]}">${iconHtml(l[1])}<span><b>${esc(l[4] || catName(l[1]))}</b><em>${esc(catName(l[1]))}</em></span></button>`).join('') : '<p class="mres-empty">Nenhum local encontrado.</p>';
    box.querySelectorAll('button').forEach((b) => (b.onclick = () => {
      const id = +b.dataset.id, l = locById.get(id);
      box.hidden = true; $('#mapq').blur();
      // ativa a categoria se estava desligada, para o marcador aparecer
      if (!active.has(l[1])) { active.add(l[1]); saveFilt(); updFab(); }
      openCard(id, true);
    }));
  }

  // ---- filtros ----
  const updFab = () => { const n = $('#mapfabn'); if (n) n.textContent = active.size; };
  const nLocs = (cid) => (byCat.get(cid) || []).length;
  const nFound = (cid) => (byCat.get(cid) || []).filter((l) => found[l[0]]).length;
  function setCats(ids, on) {
    ids.forEach((c) => (on ? active.add(c) : active.delete(c)));
    saveFilt(); updFab(); refresh(); drawFilters(true);
  }
  function drawFilters(keep) {
    const body = $('#mfbody'); if (!body) return;
    const top = keep ? body.scrollTop : 0;
    const q = norm(ui.q.trim());
    const groups = D.groups.filter((g) => q || g.s === ui.sec);
    let html = '';
    groups.forEach((g) => {
      let cs = g.c.filter((c) => D.cats[c]);
      if (q) cs = cs.filter((c) => norm(cat(c).t + ' ' + cat(c).en).includes(q));
      if (!cs.length) return;
      const all = g.c.filter((c) => D.cats[c]), na = all.filter((c) => active.has(c)).length, open = q || ui.open[g.id];
      const sec = q ? D.sections.find((s) => s.id === g.s).t + ' · ' : '';
      html += `<section class="mg${open ? ' open' : ''}"><div class="mgh"><button class="mgt" data-g="${g.id}" aria-expanded="${!!open}"><span class="chev" aria-hidden="true">›</span><b>${esc(sec + g.t)}</b><em>${na}/${all.length}</em></button><button class="mgsw" data-gs="${g.id}" role="switch" aria-checked="${na === all.length}" aria-label="Ligar ou desligar o grupo ${esc(g.t)}"><span class="sw${na === all.length ? ' on' : na ? ' part' : ''}"></span></button></div>`;
      if (open) html += '<div class="mgb">' + cs.map((c) => { const on = active.has(c), n = nLocs(c); return `<button class="mrow" data-c="${c}" role="switch" aria-checked="${on}">${iconHtml(c)}<span class="mn"><b>${esc(cat(c).t)}</b><em>${nFound(c)}/${n} encontrados</em></span><span class="sw${on ? ' on' : ''}"></span></button>`; }).join('') + '</div>';
      html += '</section>';
    });
    body.innerHTML = html || '<p class="mres-empty">Nenhuma categoria encontrada.</p>';
    body.scrollTop = top;
    const tabs = $('#mftabs');
    tabs.hidden = !!q;
    tabs.querySelectorAll('button').forEach((b) => { const on = +b.dataset.s === ui.sec; b.classList.toggle('on', on); b.setAttribute('aria-selected', on); });
    const hf = $('#mfhide'); hf.setAttribute('aria-checked', hideFound); hf.querySelector('.sw').classList.toggle('on', hideFound);
    $('#mfcount').textContent = `${active.size} de ${D.groups.reduce((a, g) => a + g.c.length, 0)} categorias ativas`;
  }
  function buildFilters() {
    const el = document.createElement('div');
    el.id = 'mapfilt'; el.className = 'mapfilt-bg'; el.hidden = true;
    el.innerHTML = `<div class="mapfilt" role="dialog" aria-label="Filtros do mapa" aria-modal="true">
      <div class="mf-h"><h3>Filtros</h3><span id="mfcount"></span><button id="mfclose" class="mf-x" aria-label="Fechar filtros">✕</button></div>
      <input id="mfq" type="search" placeholder="Buscar categoria…" aria-label="Buscar categoria" autocomplete="off">
      <div id="mftabs" role="tablist">${D.sections.map((s) => `<button role="tab" data-s="${s.id}">${esc(s.t)}</button>`).join('')}</div>
      <div class="mf-tools"><button id="mfall">Mostrar tudo</button><button id="mfnone">Limpar</button></div>
      <button id="mfhide" class="mrow hide" role="switch" aria-checked="false"><span class="mn"><b>Ocultar encontrados</b></span><span class="sw"></span></button>
      <div id="mfbody"></div>
      <p class="mf-cred">Mapa e dados: <a href="https://mapgenie.io/grand-theft-auto-6/maps/leonida" target="_blank" rel="noopener">MapGenie</a></p></div>`;
    root.appendChild(el);
    const close = () => { el.hidden = true; $('#mapfab').focus(); };
    el.onclick = (e) => { if (e.target === el) close(); };
    el.onkeydown = (e) => { if (e.key === 'Escape') close(); };
    $('#mfclose').onclick = close;
    $('#mfq').oninput = (e) => { ui.q = e.target.value; drawFilters(); };
    $('#mftabs').onclick = (e) => { const b = e.target.closest('button'); if (b) { ui.sec = +b.dataset.s; drawFilters(); } };
    $('#mfall').onclick = () => setCats(D.groups.flatMap((g) => g.c).filter((c) => D.cats[c]), true);
    $('#mfnone').onclick = () => setCats([...active], false);
    $('#mfhide').onclick = () => { hideFound = !hideFound; saveFilt(); refresh(); drawFilters(true); };
    $('#mfbody').onclick = (e) => {
      const gt = e.target.closest('[data-g]'), gs = e.target.closest('[data-gs]'), r = e.target.closest('[data-c]');
      if (gt) { ui.open[gt.dataset.g] = !ui.open[gt.dataset.g]; drawFilters(true); }
      else if (gs) { const g = D.groups.find((x) => x.id == gs.dataset.gs), ids = g.c.filter((c) => D.cats[c]); setCats(ids, !ids.every((c) => active.has(c))); }
      else if (r) { const c = +r.dataset.c; setCats([c], !active.has(c)); }
    };
  }
  function openFilters() {
    const el = $('#mapfilt'); el.hidden = false;
    drawFilters();
    $('#mfclose').focus();
  }

  // ---- montagem ----
  const okData = (d) => d && Array.isArray(d.locs) && d.locs.length && d.cats && d.markers && Array.isArray(d.groups) && Array.isArray(d.sections) && Array.isArray(d.start)
    && /^https:\/\/tiles\.mapgenie\.io\/[\w\-./{}]+$/.test(d.tiles) && /^https:\/\/media\.mapgenie\.io\/[\w\-./]+$/.test(d.atlas && d.atlas.url);
  function askData(view) {
    view.innerHTML = `<div class="empty mapimport"><h2>Falta o arquivo do mapa</h2>
      <p>Carregue uma vez o arquivo <b>leonida.json</b>. Ele fica guardado só neste aparelho.</p>
      <label class="primary">Escolher arquivo<input id="mapfile" type="file" accept=".json,application/json" hidden></label></div>`;
    $('#mapfile').onchange = async (e) => {
      const f = e.target.files[0]; if (!f) return;
      try {
        const d = JSON.parse(await f.text());
        if (!okData(d)) throw new Error('formato');
        await put('meta', 'mapdata', d);
      } catch { toast('Arquivo inválido: use o leonida.json.'); e.target.value = ''; return; }
      start(view);
    };
  }

  async function start(view) {
    stop();
    view.innerHTML = '<p class="empty maploading">Carregando mapa…</p>';
    await loadData();
    if (!(route.name === 'home' && route.tab === 'mapa')) return;
    if (!D) return askData(view);
    await loadState();
    if (!(route.name === 'home' && route.tab === 'mapa')) return;
    view.innerHTML = `<div class="mapwrap" id="mapwrap"><div id="lmap" aria-label="Mapa de Leonida (GTA VI)"></div>
      <div class="maptop"><input id="mapq" type="search" placeholder="Buscar local…" aria-label="Buscar local no mapa" autocomplete="off"><div id="mapres" hidden></div></div>
      <button id="mapfab" class="primary" aria-haspopup="dialog">${'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16M7 12h10M10 18h4"/></svg>'}Filtros <b id="mapfabn">${active.size}</b></button>
      <p id="maphint" hidden>Muitos pontos: aproxime o zoom para ver todos</p>
      <div id="maptileerr" hidden>Sem conexão: mostrando só as áreas já vistas</div>
      <div id="mapcard" hidden></div></div>`;
    root = $('#mapwrap');
    let start = D.start;
    try { const v = JSON.parse(localStorage.getItem('mapview') || 'null'); if (v && v.length === 3 && v.every(Number.isFinite)) start = v; } catch { /* sem storage */ }
    map = L.map('lmap', { center: [start[0], start[1]], zoom: start[2], minZoom: D.minZoom, maxZoom: D.maxZoom, zoomControl: false, attributionControl: false, zoomSnap: 0.5, zoomAnimation: !rm(), fadeAnimation: !rm(), markerZoomAnimation: !rm(), preferCanvas: false, maxBounds: [[0.1, -1.3], [1.3, -0.1]], maxBoundsViscosity: 0.8 });
    L.control.zoom({ position: 'topright', zoomInTitle: 'Aproximar', zoomOutTitle: 'Afastar' }).addTo(map);
    L.control.attribution({ position: 'bottomright', prefix: false }).addTo(map).addAttribution('<a href="https://mapgenie.io/grand-theft-auto-6/maps/leonida" target="_blank" rel="noopener">Mapa e dados: MapGenie</a>');
    const tl = L.tileLayer(D.tiles, { minZoom: D.minZoom, maxZoom: D.maxZoom, maxNativeZoom: D.nativeZoom, tileSize: 256, crossOrigin: false, keepBuffer: 3, updateWhenIdle: true });
    let errs = 0;
    tl.on('tileerror', () => { if (++errs > 3) { const e = $('#maptileerr'); if (e) e.hidden = false; } });
    tl.on('tileload', () => { if (errs) { errs = 0; const e = $('#maptileerr'); if (e) e.hidden = true; } });
    tl.addTo(map);
    map.on('moveend zoomend', refreshSoon);
    map.on('moveend', () => { const c = map.getCenter(); try { localStorage.setItem('mapview', JSON.stringify([c.lat, c.lng, map.getZoom()])); } catch { /* sem storage */ } });
    map.on('click', () => { const r = $('#mapres'); if (r) r.hidden = true; if (selId) closeCard(); });
    buildFilters();
    $('#mapfab').onclick = openFilters;
    $('#mapq').oninput = drawResults;
    $('#mapq').onfocus = drawResults;
    L.DomEvent.disableClickPropagation($('#mapcard'));
    L.DomEvent.disableClickPropagation($('#mapfab'));
    refresh();
    setTimeout(() => map && map.invalidateSize(), 150);
  }
  function stop() {
    cancelAnimationFrame(rt); clearTimeout(saveTimer);
    if (D && active.size >= 0 && map) put('meta', 'mapfilt', { a: [...active], hide: hideFound }).catch(() => {});
    if (map) { map.remove(); map = null; }
    markers = new Map(); selId = null; root = null;
  }
  window.mapaStart = start; window.mapaStop = stop;
})();
