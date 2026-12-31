// Mapa interativo de um jogo, com filtros por categoria e marcacao do que ja foi coletado ou feito.
// Dados por jogo em data/mapa-<chave>.json (ver tools/build_mapa_*.py: fontes e licencas).
// Regiao sem mapa ('lista'): os locais viram uma lista para marcar. Regiao com imagem unica: campo 'imagem' no lugar de 'tiles'.
// Jogos com varias regioes tem um arquivo por regiao; os filtros sao comuns (campo 'filtro').
// Marcacoes: IndexedDB meta 'mapfound-<chave>' = { idDoLocal: 1 }. Filtros: meta 'mapfilt-<chave>'.
// Usa os globais do app.js (get, put, esc, toast, $, route) e o Leaflet carregado sob demanda.
// PERFORMANCE: so existem no DOM os marcadores dentro da vista (com margem). Se passar de MAX_VIEW, fica um marcador por
// celula de ~34px (o mais perto do centro) e, se ainda sobrar, os MAX_VIEW mais proximos do centro.
(() => {
  const MAX_VIEW = 450, CELL = 34;
  let key = '';
  let D = null, byCat = null, locById = null;
  let active = new Set(), hideFound = false, found = {};
  let map = null, root = null, markers = new Map(), thinned = false, tilesOk = true;
  let selId = null, saveTimer = 0;
  let extra = new Set(); // locais abertos pela busca: aparecem mesmo com a categoria desligada, sem mexer nos filtros
  let outras = [], alvo = null; // outras regioes do mesmo jogo, para a busca; e o local a abrir depois de trocar de regiao
  let ui = { sec: null, q: '', open: {} };
  const rm = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  async function loadData(k) {
    if (D && key === k) return;
    const r = await fetch(`data/mapa-${k}.json`);
    if (!r.ok) throw new Error('dados');
    const d = await r.json();
    byCat = new Map(); locById = new Map(); searchIdx = vocab = null;
    d.locs.forEach((l) => {
      locById.set(l[0], l);
      if (!byCat.has(l[1])) byCat.set(l[1], []);
      byCat.get(l[1]).push(l);
    });
    ui = { sec: d.sections[0].id, q: '', open: {} };
    D = d; key = k;
  }
  const cat = (id) => D.cats[id];
  const catName = (id) => (cat(id) ? cat(id).t : '');

  // ---- icones: pino da categoria ou circulo colorido com o emoji dela ----
  const iconHtml = (cid, cls = '', d = D) => {
    const c = d.cats[cid]; if (!c) return '';
    return c.p ? `<img class="mpin ${cls}" src="${d.pins}${c.p}.${d.ext || 'webp'}" alt="" width="30" height="34">` : `<i class="mpin mdot ${cls}" style="--c:${c.c}" aria-hidden="true">${c.e}</i>`;
  };
  const lIcon = (cid, isFound, sel) => L.divIcon({
    className: `mk${isFound ? ' found' : ''}${sel ? ' sel' : ''}`,
    html: iconHtml(cid) + (isFound ? '<b class="mchk" aria-hidden="true">✓</b>' : ''),
    iconSize: [34, 36], iconAnchor: cat(cid).p && !D.centro ? [17, 35] : [17, 18],
  });

  // ---- persistencia (IndexedDB meta) ----
  async function loadState() {
    const f = await get('meta', 'mapfilt-' + (D.filtro || key)).catch(() => null);
    if (f && Array.isArray(f.a)) { active = new Set(f.a.filter((id) => D.cats[id])); hideFound = !!f.hide; }
    else { active = new Set(D.groups.filter((g) => g.d).flatMap((g) => g.c)); hideFound = false; }
    found = (await get('meta', 'mapfound-' + key).catch(() => null)) || {};
  }
  function saveFilt() {
    clearTimeout(saveTimer);
    saveTimer = setTimeout(() => put('meta', 'mapfilt-' + (D.filtro || key), { a: [...active], hide: hideFound }).catch(() => {}), 250);
  }
  async function setFound(id, on) {
    // merge: relê do banco antes de gravar, para nunca sobrescrever dados mais novos
    try {
      const cur = (await get('meta', 'mapfound-' + key)) || {};
      if (on) cur[id] = 1; else delete cur[id];
      await put('meta', 'mapfound-' + key, cur);
      found = cur;
    } catch { toast('Não salvou! Libere espaço no iPhone.', null, 15000); }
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
    const soltos = [...extra].map((id) => locById.get(id)).filter((l) => !active.has(l[1]));
    [...[...active].map((cid) => byCat.get(cid) || []), soltos].forEach((ls) => ls.forEach((l) => {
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
        if (l[0] === selId || extra.has(l[0]) || !seen.has(k)) { seen.add(k); keep.push(l); }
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
      const z = Math.max(map.getZoom(), D.foco || D.nativeZoom);
      // centro um pouco abaixo do ponto: ele fica na parte de cima, livre do cartao
      const c = map.unproject(map.project([l[2], l[3]], z).add([0, map.getSize().y * 0.25]), z);
      if (rm()) map.setView(c, z, { animate: false }); else map.flyTo(c, z, { duration: 0.8 });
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
    el.innerHTML = `<div class="mc-top">${iconHtml(l[1], 'big')}<div class="mc-ti"><b>${esc(l[4] || catName(l[1]))}</b><span>${esc(catName(l[1]))}${l[7] ? ' · ' + esc(l[7]) : ''}</span></div><button class="mc-x" aria-label="Fechar">✕</button></div>
      ${desc ? `<div class="mc-desc">${desc}</div>` : ''}
      ${l[6] ? `<img class="mc-foto" src="${D.fotos}${esc(l[6])}" alt="Foto do local" crossorigin="anonymous" loading="lazy" onerror="this.remove()">` : ''}
      <button class="primary mc-found${fd ? ' on' : ''}" aria-pressed="${fd}">${fd ? '✓ Feito · Desmarcar' : 'Marcar como coletado / feito'}</button>
      <div class="mc-prog"><span>${esc(catName(l[1]))}: <b>${nf}/${ids.length}</b> feitos</span><div class="thin"><i style="width:${ids.length ? Math.round((nf / ids.length) * 100) : 0}%"></i></div></div>`;
    el.querySelector('.mc-x').onclick = closeCard;
    el.querySelector('.mc-found').onclick = async () => {
      await setFound(l[0], !fd);
      drawCard(); restyle(l[0]); refresh(); updProg(); if (!$('#mapfilt').hidden) drawFilters(true);
    };
  }

  // ---- busca de locais ----
  // Sem acento, apostrofo, hifen nem maiuscula. Palavra com 5 letras ou mais ignora espacos: "peewee" acha "Pee Wee".
  const norm = (s) => String(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/['’`´]/g, '').replace(/[^a-z0-9]+/g, ' ').trim();
  // Nomes em portugues e em ingles valem igual (os titulos do mapa misturam os dois).
  const SINON = [['outdoor', 'billboard'], ['assalto', 'heist', 'robbery'], ['ponte', 'bridge'], ['barco', 'boat'], ['cassino', 'casino'], ['cofre', 'safe'], ['telhado', 'roof', 'rooftop'], ['arma', 'weapon', 'gun'],
    ['carro', 'car'], ['corrida', 'race'], ['praia', 'beach'], ['igreja', 'church'], ['escultura', 'sculpture'], ['monumento', 'landmark'], ['curiosidade', 'curiosity'], ['cartao', 'card'], ['revista', 'magazine'],
    ['tatuagem', 'tattoo'], ['loja', 'shop', 'store'], ['caverna', 'cave'], ['ilha', 'island'], ['farol', 'lighthouse'], ['estatua', 'statue'], ['garagem', 'garage'], ['hospital', 'clinic'], ['caixa', 'box', 'crate']];
  // formas da palavra: como foi escrita, no singular e os sinonimos
  function formas(w) {
    const f = new Set([w]);
    if (w.length > 3) {
      if (/(oes|aes)$/.test(w)) f.add(w.slice(0, -3) + 'ao');
      if (/ies$/.test(w)) f.add(w.slice(0, -3) + 'y');
      if (/s$/.test(w)) f.add(w.slice(0, -1));
    }
    SINON.forEach((g) => { if (g.some((x) => f.has(x))) g.forEach((x) => f.add(x)); });
    return [...f].map((x) => [x, x.length > 4 ? new RegExp(' ' + [...x].join(' ?')) : null]);
  }
  const termos = (q) => norm(q).split(' ').filter(Boolean).map(formas);
  // nota de uma palavra num texto ' normalizado': 0 comeca palavra, 1 no meio, null nao tem
  const nota = (fs, t) => {
    if (fs.some(([w, re]) => (re ? re.test(t) : t.includes(' ' + w)))) return 0;
    return fs.some(([w]) => w.length > 2 && t.includes(w)) ? 1 : null;
  };
  const achaCat = (c, ts) => { const t = ' ' + norm(cat(c).t + ' ' + (cat(c).en || '')); return ts.every((fs) => nota(fs, t) != null); };
  let searchIdx = null, vocab = null;
  // Regioes procuradas: a aberta primeiro, depois as outras do mesmo jogo.
  function indice() {
    if (!searchIdx) searchIdx = [{ k: key, d: D }, ...outras].flatMap((r) => r.d.locs.map((l) => { const c = r.d.cats[l[1]]; return [l, ' ' + norm(l[4] || ''), ' ' + norm(`${l[7] || ''} ${c ? c.t + ' ' + (c.en || '') : ''}`), ' ' + norm(l[5] || ''), r]; }));
    return searchIdx;
  }
  async function carregaOutras(regioes) {
    const aqui = key;
    const rs = await Promise.all(regioes.filter((x) => x[1] !== aqui).map(async ([t, k]) => {
      try {
        const velha = outras.find((o) => o.k === k), d = velha ? velha.d : await (await fetch(`data/mapa-${k}.json`)).json();
        return { k, t, d, found: (await get('meta', 'mapfound-' + k)) || {} };
      } catch { return null; } // sem rede: procura so nas que abriram
    }));
    if (key !== aqui) return;
    outras = rs.filter(Boolean); searchIdx = vocab = null;
    const q = $('#mapq'); if (q && document.activeElement === q) drawResults();
  }
  // Locais que tem todas as palavras, do melhor para o pior: nome, depois categoria, depois descricao.
  function procura(ts) {
    const out = [];
    for (const [l, n, c, d, r] of indice()) {
      let p = 0;
      for (const fs of ts) {
        let v = nota(fs, n);
        if (v == null) { v = nota(fs, c); v = v == null ? null : v + 2; }
        if (v == null) { v = nota(fs, d); v = v == null ? null : v + 10; }
        if (v == null) { p = -1; break; }
        p += v;
      }
      if (p >= 0) out.push([l, p, r]);
    }
    return out.sort((x, y) => x[1] - y[1]);
  }
  // letras trocadas, faltando ou sobrando entre duas palavras
  function distancia(a, b) {
    let p2 = null, p = Array.from({ length: b.length + 1 }, (_, i) => i);
    for (let i = 1; i <= a.length; i++) {
      const c = [i];
      for (let j = 1; j <= b.length; j++) {
        c[j] = Math.min(p[j] + 1, c[j - 1] + 1, p[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
        if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) c[j] = Math.min(c[j], p2[j - 2] + 1);
      }
      p2 = p; p = c;
    }
    return p[b.length];
  }
  // Palavra que nao existe no mapa: troca pela mais parecida (1 letra; 2 nas longas).
  function parecida(w) {
    if (w.length < 4 || /^\d/.test(w)) return null;
    if (!vocab) { vocab = new Map(); indice().forEach(([, n, c]) => (n + c).split(' ').forEach((x) => { if (x.length > 3) vocab.set(x, (vocab.get(x) || 0) + 1); })); }
    let m = null;
    vocab.forEach((q, x) => {
      if (x.length < w.length - 2) return;
      const inteira = distancia(w, x), comeco = x.length > w.length ? distancia(w, x.slice(0, w.length + 1)) : 9;
      const v = Math.min(inteira, comeco + 0.5);
      if (Math.floor(v) <= (w.length > 7 ? 2 : 1) && (!m || v < m[1] || (v === m[1] && q > m[2]))) m = [x, v, q];
    });
    return m && m[0];
  }
  function searchLocs(q) {
    const ts = termos(q);
    if (!ts.length) return [];
    const rs = procura(ts);
    if (rs.length) return rs;
    let trocou = false;
    const ws = norm(q).split(' ').map((w) => { if (procura(termos(w)).length) return w; const x = parecida(w); if (x) trocou = true; return x || w; });
    if (!trocou) return rs;
    const nv = procura(termos(ws.join(' '))); nv.aprox = ws.join(' ');
    return nv;
  }
  const PAG = 40;
  const linhas = (rs, n) => rs.slice(0, n).map(([l, , r]) => {
    const c = r.d.cats[l[1]]?.t || '';
    return `<button data-id="${esc(l[0])}" data-r="${r.k}">${iconHtml(l[1], '', r.d)}<span><b>${esc(l[4] || c)}${(r.found || found)[l[0]] ? ' ✓' : ''}</b><em>${r.t ? `<strong>${esc(r.t)}</strong> · ` : ''}${esc(c)}${l[5] ? ' · ' + esc(String(l[5]).replace(/\]\([^)]*\)|[*_[\]]/g, '').slice(0, 120)) : ''}</em></span></button>`;
  }).join('') + (rs.length > n ? `<button class="mais" data-mais="${n + PAG}">Mostrar mais (${rs.length - n})</button>` : '');
  const conta = (rs) => `<p class="mres-n">${rs.length} ${rs.length === 1 ? 'local' : 'locais'}${rs.aprox ? ` parecidos com “${esc(rs.aprox)}”` : ''}</p>`;
  function irPara(id, k) {
    if (k && k !== key) { // outra regiao do mesmo jogo: troca e abre la
      alvo = { k, id };
      const s = $('#mapreg'); s.value = k; s.onchange({ target: s });
      return;
    }
    if (D.lista) {
      const b = [...document.querySelectorAll('#maplista .mlrow')].find((x) => x.dataset.id === id);
      if (b) { b.scrollIntoView({ block: 'center' }); b.classList.add('achado'); setTimeout(() => b.classList.remove('achado'), 2500); }
      return;
    }
    extra.add(id);
    openCard(id, true);
  }
  function drawResults(ev, n = PAG) {
    const box = $('#mapres'), q = $('#mapq').value.trim();
    if (q.length < 2) { box.hidden = true; box.innerHTML = ''; return; }
    const rs = searchLocs(q), top = n > PAG ? box.scrollTop : 0;
    box.hidden = false;
    box.innerHTML = rs.length ? conta(rs) + linhas(rs, n) : '<p class="mres-empty">Nenhum local encontrado.</p>';
    box.scrollTop = top;
    box.onclick = (e) => {
      const b = e.target.closest('button'); if (!b) return;
      if (b.dataset.mais) return drawResults(null, +b.dataset.mais);
      box.hidden = true; $('#mapq').blur();
      irPara(b.dataset.id, b.dataset.r);
    };
  }

  // ---- filtros ----
  const updProg = () => { const p = $('#mapprog'); if (p) p.textContent = `${Object.keys(found).filter((id) => locById.has(id)).length} feitos`; };
  const usadas = (g) => g.c.filter((c) => byCat.has(c)); // so as categorias que existem nesta regiao
  const ativas = () => [...active].filter((c) => byCat.has(c)).length;
  const updFab = () => { const n = $('#mapfabn'); if (n) n.textContent = ativas(); };
  const nLocs = (cid) => (byCat.get(cid) || []).length;
  const nFound = (cid) => (byCat.get(cid) || []).filter((l) => found[l[0]]).length;
  function setCats(ids, on) {
    ids.forEach((c) => (on ? active.add(c) : active.delete(c)));
    saveFilt(); updFab(); refresh(); drawFilters(true);
  }
  function drawFilters(keep) {
    const body = $('#mfbody'); if (!body) return;
    const top = keep ? body.scrollTop : 0;
    const ts = termos(ui.q), q = ts.length > 0;
    const groups = D.groups.filter((g) => q || g.s === ui.sec);
    let html = '';
    groups.forEach((g) => {
      let cs = usadas(g);
      if (q) cs = cs.filter((c) => achaCat(c, ts));
      if (!cs.length) return;
      const all = usadas(g), na = all.filter((c) => active.has(c)).length, open = q || ui.open[g.id];
      const sec = q ? D.sections.find((s) => s.id === g.s).t + ' · ' : '';
      html += `<section class="mg${open ? ' open' : ''}"><div class="mgh"><button class="mgt" data-g="${g.id}" aria-expanded="${!!open}"><span class="chev" aria-hidden="true">›</span><b>${esc(sec + g.t)}</b><em>${all.reduce((s, c) => s + nFound(c), 0)}/${all.reduce((s, c) => s + nLocs(c), 0)}</em></button><button class="mgsw" data-gs="${g.id}" role="switch" aria-checked="${na === all.length}" aria-label="Ligar ou desligar o grupo ${esc(g.t)}"><span class="sw${na === all.length ? ' on' : na ? ' part' : ''}"></span></button></div>`;
      if (open) html += '<div class="mgb">' + cs.map((c) => { const on = active.has(c), n = nLocs(c); return `<button class="mrow" data-c="${c}" role="switch" aria-checked="${on}">${iconHtml(c)}<span class="mn"><b>${esc(cat(c).t)}</b><em>${nFound(c)}/${n} feitos</em></span><span class="sw${on ? ' on' : ''}"></span></button>`; }).join('') + '</div>';
      html += '</section>';
    });
    // a busca daqui tambem acha locais, abaixo das categorias
    const rs = ui.q.trim().length > 1 ? searchLocs(ui.q) : [];
    if (rs.length) html += conta(rs) + `<div class="mflocs">${linhas(rs, ui.n || PAG)}</div>`;
    body.innerHTML = html || '<p class="mres-empty">Nada encontrado.</p>';
    body.scrollTop = top;
    const tabs = $('#mftabs');
    tabs.hidden = !!q;
    tabs.querySelectorAll('button').forEach((b) => { const on = b.dataset.s === ui.sec; b.classList.toggle('on', on); b.setAttribute('aria-selected', on); });
    const hf = $('#mfhide'); hf.setAttribute('aria-checked', hideFound); hf.querySelector('.sw').classList.toggle('on', hideFound);
    $('#mfcount').textContent = `${ativas()} de ${byCat.size} categorias ativas`;
  }
  function buildFilters() {
    const el = document.createElement('div');
    el.id = 'mapfilt'; el.className = 'mapfilt-bg'; el.hidden = true;
    el.innerHTML = `<div class="mapfilt" role="dialog" aria-label="Filtros do mapa" aria-modal="true">
      <div class="mf-h"><h3>Filtros</h3><span id="mfcount"></span><button id="mfclose" class="mf-x" aria-label="Fechar filtros">✕</button></div>
      <input id="mfq" type="search" placeholder="Buscar categoria ou local…" aria-label="Buscar categoria ou local" autocomplete="off">
      <div id="mftabs" role="tablist">${D.sections.map((s) => `<button role="tab" data-s="${s.id}">${esc(s.t)}</button>`).join('')}</div>
      <div class="mf-tools"><button id="mfall">Mostrar tudo</button><button id="mfnone">Limpar</button></div>
      <button id="mfhide" class="mrow hide" role="switch" aria-checked="false"><span class="mn"><b>Ocultar os que já fiz</b></span><span class="sw"></span></button>
      <div id="mfbody"></div>
      <p class="mf-cred">Mapa e dados: <a href="${esc(D.url)}" target="_blank" rel="noopener">${esc(D.fonte)}</a>${D.url2 ? ` · <a href="${esc(D.url2)}" target="_blank" rel="noopener">${esc(D.fonte2)}</a>` : ''}</p></div>`;
    root.appendChild(el);
    const close = () => { el.hidden = true; $('#mapfab').focus(); };
    el.onclick = (e) => { if (e.target === el) close(); };
    el.onkeydown = (e) => { if (e.key === 'Escape') close(); };
    $('#mfclose').onclick = close;
    $('#mfq').oninput = (e) => { ui.q = e.target.value; ui.n = 0; drawFilters(); };
    $('#mftabs').onclick = (e) => { const b = e.target.closest('button'); if (b) { ui.sec = b.dataset.s; drawFilters(); } };
    $('#mfall').onclick = () => setCats(D.groups.flatMap((g) => g.c).filter((c) => D.cats[c]), true);
    $('#mfnone').onclick = () => { extra.clear(); setCats([...active], false); };
    $('#mfhide').onclick = () => { hideFound = !hideFound; saveFilt(); refresh(); drawFilters(true); };
    $('#mfbody').onclick = (e) => {
      const mais = e.target.closest('[data-mais]'), loc = e.target.closest('[data-id]');
      if (mais) { ui.n = +mais.dataset.mais; return drawFilters(true); }
      if (loc) { el.hidden = true; return irPara(loc.dataset.id, loc.dataset.r); }
      const gt = e.target.closest('[data-g]'), gs = e.target.closest('[data-gs]'), r = e.target.closest('[data-c]');
      if (gt) { ui.open[gt.dataset.g] = !ui.open[gt.dataset.g]; drawFilters(true); }
      else if (gs) { const g = D.groups.find((x) => x.id == gs.dataset.gs), ids = usadas(g); setCats(ids, !ids.every((c) => active.has(c))); }
      else if (r) { const c = r.dataset.c; setCats([c], !active.has(c)); }
    };
  }
  function openFilters() {
    const el = $('#mapfilt'); el.hidden = false;
    drawFilters();
    $('#mfclose').focus();
  }

  // ---- regiao sem mapa: lista para marcar ----
  function drawLista() {
    const el = $('#maplista'); if (!el) return;
    el.innerHTML = `<p>${esc(D.lista)}</p>` + D.locs.map((l) => { const fd = !!found[l[0]]; return `<button class="mlrow${fd ? ' on' : ''}" data-id="${l[0]}" role="checkbox" aria-checked="${fd}">${iconHtml(l[1])}<span><b>${esc(l[4])}</b><em>${inline(l[5])}</em></span><i class="mlchk" aria-hidden="true">${fd ? '✓' : ''}</i></button>`; }).join('') + `<p><a href="${esc(D.url)}" target="_blank" rel="noopener">${esc(D.fonte)}</a></p>`;
    el.querySelectorAll('.mlrow').forEach((b) => (b.onclick = async () => {
      const id = b.dataset.id, topo = el.scrollTop;
      await setFound(id, !found[id]);
      if (!el.isConnected) return;
      drawLista(); el.scrollTop = topo;
      const n = el.querySelector(`[data-id="${id}"]`); if (n) n.focus({ preventScroll: true });
    }));
  }

  // ---- montagem ----
  async function start(view, k, voltar, regioes) {
    stop();
    const chave = 'mapreg-' + k;
    if (regioes) {
      let v = null;
      try { v = localStorage.getItem(chave); } catch { /* sem storage */ }
      k = regioes.some((x) => x[1] === v) ? v : regioes[0][1];
    }
    const aqui = route, ok = () => route === aqui;
    await loadData(k); await loadState();
    if (!ok()) return;
    const seletor = regioes ? `<select id="mapreg" aria-label="Região do mapa">${regioes.map(([t, c]) => `<option value="${c}"${c === k ? ' selected' : ''}>${esc(t)}</option>`).join('')}</select>` : '';
    const ligar = () => {
      $('#mapback').onclick = voltar;
      if (regioes) $('#mapreg').onchange = (e) => { const c = e.target.value; try { localStorage.setItem(chave, c); } catch { /* sem storage */ } render(); };
    };
    const busca = () => {
      outras = outras.filter((o) => regioes && o.k !== key && regioes.some((x) => x[1] === o.k)); searchIdx = vocab = null; // nunca mistura jogos
      $('#mapq').oninput = drawResults;
      $('#mapq').onfocus = drawResults;
      const l = $('#maplista'); if (l) l.addEventListener('click', () => { $('#mapres').hidden = true; });
      if (alvo && alvo.k === key) { const id = alvo.id; alvo = null; irPara(id); }
      if (regioes) carregaOutras(regioes);
    };
    if (D.lista) {
      view.innerHTML = `<div class="mapwrap comreg" id="mapwrap"><div class="maptop"><button id="mapback" aria-label="Voltar">${BACK_SVG}</button><input id="mapq" type="search" placeholder="Buscar local…" aria-label="Buscar local" autocomplete="off">${seletor}<div id="mapres" hidden></div></div><div id="maplista"></div></div>`;
      ligar(); drawLista(); busca();
      return;
    }
    view.innerHTML = `<div class="mapwrap" id="mapwrap"><div id="lmap" aria-label="Mapa de ${esc(D.nome)}" style="background:${D.fundo}"></div>
      <div class="maptop"><button id="mapback" aria-label="Voltar">${BACK_SVG}</button><input id="mapq" type="search" placeholder="Buscar local…" aria-label="Buscar local no mapa" autocomplete="off">${seletor}<div id="mapres" hidden></div></div>
      <button id="mapfab" class="primary" aria-haspopup="dialog">${'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16M7 12h10M10 18h4"/></svg>'}Filtros <b id="mapfabn">${ativas()}</b></button><span id="mapprog"></span>
      <p id="maphint" hidden>Muitos pontos: aproxime o zoom para ver todos</p>
      <div id="maptileerr" hidden>Sem conexão: mostrando só as áreas já vistas</div>
      <div id="mapcard" hidden></div></div>`;
    root = $('#mapwrap'); root.classList.toggle('comreg', !!regioes);
    let ini = D.inicio;
    try { const v = JSON.parse(localStorage.getItem('mapview-' + key) || 'null'); if (v && v.length === 3 && v.every(Number.isFinite)) ini = v; } catch { /* sem storage */ }
    map = L.map('lmap', { crs: D.crs === 'geo' ? L.CRS.EPSG3857 : L.CRS.Simple, center: [ini[0], ini[1]], zoom: ini[2], minZoom: D.minZoom, maxZoom: D.maxZoom, zoomControl: false, attributionControl: false, zoomSnap: 0.5, zoomAnimation: !rm(), fadeAnimation: !rm(), markerZoomAnimation: !rm(), preferCanvas: false, maxBounds: D.limites, maxBoundsViscosity: 0.8 });
    L.control.zoom({ position: 'topright', zoomInTitle: 'Aproximar', zoomOutTitle: 'Afastar' }).addTo(map);
    L.control.attribution({ position: 'bottomright', prefix: false }).addTo(map).addAttribution(`<a href="${esc(D.url)}" target="_blank" rel="noopener">${esc(D.fonte)}</a>`);
    const lim = D.limites, geo = D.crs === 'geo';
    const tl = D.imagem ? L.imageOverlay(D.imagem, lim) : L.tileLayer(D.tiles, { minNativeZoom: D.minNativo || 0, bounds: D.limTiles || lim, tms: geo, minZoom: D.minZoom, maxZoom: D.maxZoom, maxNativeZoom: D.nativeZoom, tileSize: 256, noWrap: true, crossOrigin: D.crs ? false : true, keepBuffer: 3, updateWhenIdle: true });
    // imagens numeradas de baixo para cima (TMS): no plano simples o Leaflet nao inverte sozinho
    if (D.crs === 'tms') tl.getTileUrl = (c) => L.Util.template(D.tiles, { z: tl._getZoomForUrl(), x: c.x, y: -c.y - 1 });
    // no mar aberto nao ha imagem (404): so avisa quando esta mesmo sem internet
    tl.on('tileerror error', () => { const e = $('#maptileerr'); if (e) e.hidden = navigator.onLine; });
    tl.addTo(map);
    map.on('moveend zoomend', refreshSoon);
    map.on('moveend', () => { const c = map.getCenter(); try { localStorage.setItem('mapview-' + key, JSON.stringify([c.lat, c.lng, map.getZoom()])); } catch { /* sem storage */ } });
    map.on('click', () => { const r = $('#mapres'); if (r) r.hidden = true; if (selId) closeCard(); });
    buildFilters();
    ligar();
    $('#mapfab').onclick = openFilters;
    L.DomEvent.disableClickPropagation($('#mapcard'));
    L.DomEvent.disableClickPropagation($('#mapfab'));
    refresh(); updProg(); busca();
    setTimeout(() => map && map.invalidateSize(), 150);
  }
  function stop() {
    cancelAnimationFrame(rt); clearTimeout(saveTimer);
    if (D && map) put('meta', 'mapfilt-' + (D.filtro || key), { a: [...active], hide: hideFound }).catch(() => {});
    if (map) { map.remove(); map = null; }
    markers = new Map(); selId = null; root = null; extra = new Set();
  }
  window.mapaStart = start; window.mapaStop = stop; window.mapaDebug = () => ({ map, markers });
})();
