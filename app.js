// ---------- Armazenamento (IndexedDB) ----------
// guides: conteudo do guia. progress: itens feitos e grupos abertos, por guia. meta: lista de jogos.
const OLD_KEY = 'platinas.v1';
const $ = (s) => document.querySelector(s);
const view = $('#view'), title = $('#title'), actions = $('#actions'), back = $('#back');

const idb = new Promise((ok, fail) => {
  const r = indexedDB.open('platinas', 1);
  r.onupgradeneeded = () => ['guides', 'progress', 'meta'].forEach((s) => r.result.createObjectStore(s));
  r.onsuccess = () => ok(r.result);
  r.onerror = () => fail(r.error);
});
const tx = async (store, mode, fn) => {
  const db = await idb;
  return new Promise((ok, fail) => {
    const t = db.transaction(store, mode), s = t.objectStore(store);
    const req = fn(s);
    t.oncomplete = () => ok(req && req.result);
    t.onerror = t.onabort = () => fail(t.error); // memoria cheia so dispara 'abort'
  });
};
const get = (s, k) => tx(s, 'readonly', (o) => o.get(k));
const put = (s, k, v) => {
  const marca = s === 'progress' || k === 'arrumacao' || String(k).startsWith('mapfound-');
  return tx(s, 'readwrite', (o) => o.put(v, k)).then((r) => { if (marca) agendaSync(); return r; }, (e) => {
    if (marca) toast('Não salvou! Libere espaço no iPhone.', null, 15000);
    throw e;
  });
};
const del = (s, k) => tx(s, 'readwrite', (o) => o.delete(k));
const all = async (s) => {
  const db = await idb;
  return new Promise((ok) => {
    const out = {}, c = db.transaction(s).objectStore(s).openCursor();
    c.onsuccess = () => { const x = c.result; if (x) { out[x.key] = x.value; x.continue(); } else ok(out); };
  });
};

let guides = {};   // id -> {id, game, name, tree, total}
let progress = {}; // id -> {done:{ordinal:1}, open:{groupId:1}}
let psn = null;    // data/psn.json: jogos e troféus reais da conta PSN (null se não carregou)
const PSN_ALIAS = { 'The Witcher 3: Wild Hunt': 'The Witcher 3', 'Grand Theft Auto VI': 'GTA VI', 'Patapon 1 + 2 Replay': 'Patapon 2' }; // nome PSN -> jogo com guia
let games = [];    // nomes das pastas
let route = { name: 'home' };

const uid = () => Math.random().toString(36).slice(2, 10);
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

// ---------- Formato de texto ----------
// "# t" / "## t" / "### t" = grupo. "- t" ou linha solta = item. "> t" = detalhe do item (ou do grupo, antes do 1o item).
// "[x] t" = item ja feito. Ids: grupos "g<n>" por ordem, itens numerados por ordem (n).
function parse(text) {
  const root = { g: 1, x: '', c: [], d: [], id: 'g0' };
  const stack = [{ depth: 0, node: root }];
  let gid = 1, n = 0, last = null;
  const done = {};
  for (let line of text.split(/\r?\n/)) {
    line = line.trim();
    if (!line) continue;
    let m;
    if ((m = line.match(/^(#{1,6})\s*(.+)/))) {
      const depth = m[1].length;
      while (stack[stack.length - 1].depth >= depth) stack.pop();
      const g = { g: 1, x: m[2], c: [], d: [], id: 'g' + gid++ };
      stack[stack.length - 1].node.c.push(g);
      stack.push({ depth, node: g });
      last = g;
    } else if ((m = line.match(/^>\s*(.*)/))) {
      let k;
      if (last && !last.g && (k = m[1].match(/^@img\s+(\S+)/))) last.i = k[1];
      else if (last && !last.g && (k = m[1].match(/^@link\s+(\S+)/))) last.l = k[1];
      else if (last && !last.g && (k = m[1].match(/^@lt\s+(.+)/))) last.lt = k[1].trim();
      else if (last && !last.g && (k = m[1].match(/^@grp\s+(\S+)/))) last.grp = k[1];
      else if (last && !last.g && (k = m[1].match(/^@ico\s+(\S+)/))) last.ico = k[1];
      else if (last && !last.g && (k = m[1].match(/^@pow\s+(\d+)/))) last.p = k[1];
      else if (last && !last.g && (k = m[1].match(/^@tag\s+(.+)/))) (last.t ||= []).push(k[1].trim());
      else if (last && !last.g && (k = m[1].match(/^@copy\s+(\d+\/\d+)/))) last.c2 = k[1];
      else (last || root).d.push(m[1]);
    } else {
      const it = { x: line.replace(/^([-*+]|\d+[.)])\s+/, '').replace(/^\[[ xX]?\]\s*/, ''), n: n++, d: [] };
      if (/^(?:[-*+]\s+)?\[[xX]\]/.test(line)) done[it.n] = 1;
      stack[stack.length - 1].node.c.push(it);
      last = it;
    }
  }
  return { tree: root.c, notes: root.d, total: n, done };
}
const toText = (tree, notes = [], done = {}) => {
  const out = notes.map((d) => '> ' + d);
  const walk = (nodes, depth) => nodes.forEach((x) => {
    if (x.g) {
      out.push('#'.repeat(depth) + ' ' + x.x);
      x.d.forEach((d) => out.push('> ' + d));
      walk(x.c, depth + 1);
    } else {
      out.push((done[x.n] ? '[x] ' : '- ') + x.x);
      if (x.i) out.push('> @img ' + x.i);
      if (x.l) out.push('> @link ' + x.l);
      if (x.lt) out.push('> @lt ' + x.lt);
      if (x.grp) out.push('> @grp ' + x.grp);
      if (x.ico) out.push('> @ico ' + x.ico);
      if (x.p) out.push('> @pow ' + x.p);
      (x.t || []).forEach((t) => out.push('> @tag ' + t));
      if (x.c2) out.push('> @copy ' + x.c2);
      x.d.forEach((d) => out.push('> ' + d));
    }
  });
  walk(tree, 1);
  return out.join('\n');
};

// contagem [feitos, total] de um grupo
// Chave estavel de cada item (titulo + n-esima ocorrencia): permite recuperar marcacoes quando um guia muda de estrutura.
const itemKeys = (tree) => {
  const seen = {}, out = [];
  const walk = (nodes) => nodes.forEach((x) => {
    if (x.g) return walk(x.c);
    seen[x.x] = (seen[x.x] || 0) + 1;
    out[x.n] = x.x + '#' + seen[x.x];
  });
  walk(tree);
  return out;
};
const doneKeys = (tree, done) => { const ks = itemKeys(tree); return Object.keys(done).map((n) => ks[n]).filter(Boolean); };
const count = (node, done) => {
  let d = 0, t = 0;
  for (const c of node.c) {
    if (c.g) { const r = count(c, done); d += r[0]; t += r[1]; } else { t++; if (done[c.n]) d++; }
  }
  return [d, t];
};
const guideStats = (g) => {
  const done = progress[g.id]?.done || {};
  const [d, t] = count({ c: g.tree }, done);
  return { d, t, pct: t ? Math.round((d / t) * 100) : 0 };
};

// Itens ligados entre guias ("@link guia:n"): marcar um marca o outro, nos dois sentidos.
let linkAdj = {};
// "@link guia:n" aponta para o item n do outro guia; "@lt titulo" confere o titulo. Se o outro guia foi editado
// (itens mudaram de posicao), o vinculo segue o titulo quando ele e unico.
function buildLinks() {
  linkAdj = {};
  const ord = {}, titles = {};
  const index = (gid, nodes) => nodes.forEach((x) => {
    if (x.g) return index(gid, x.c);
    (ord[gid] ||= {})[x.n] = x;
    ((titles[gid] ||= {})[x.x] ||= []).push(x.n);
  });
  Object.values(guides).forEach((g) => index(g.id, g.tree));
  const walk = (gid, nodes) => nodes.forEach((x) => {
    if (x.g) return walk(gid, x.c);
    if (!x.l) return;
    const i = x.l.lastIndexOf(':');
    const tg = x.l.slice(0, i);
    let tn = x.l.slice(i + 1);
    if (x.lt && ord[tg]?.[tn]?.x !== x.lt) {
      const c = titles[tg]?.[x.lt];
      if (c && c.length === 1) tn = c[0];
    }
    x.rl = tg + ':' + tn;
    const a = gid + ':' + x.n;
    (linkAdj[a] ||= []).push(x.rl);
    (linkAdj[x.rl] ||= []).push(a);
  });
  Object.values(guides).forEach((g) => walk(g.id, g.tree));
}
async function propagate(gid, n, val) {
  for (const t of linkAdj[gid + ':' + n] || []) {
    const [tg, tn] = [t.slice(0, t.lastIndexOf(':')), t.slice(t.lastIndexOf(':') + 1)];
    if (!guides[tg]) continue;
    const pr = (progress[tg] ||= { done: {}, open: {} });
    if (val) pr.done[tn] = 1; else delete pr.done[tn];
    await saveProgress(tg);
  }
}
// Ao importar um guia ligado, herda o que ja estava marcado no outro lado.
// Ao abrir o app: se um lado de um vinculo esta marcado e o outro nao (edicao, offline), marca os dois.
async function reconcileLinks() {
  const touched = new Set();
  for (const [a, targets] of Object.entries(linkAdj)) {
    const [ag, an] = [a.slice(0, a.lastIndexOf(':')), a.slice(a.lastIndexOf(':') + 1)];
    if (!progress[ag]?.done[an]) continue;
    for (const t of targets) {
      const [tg, tn] = [t.slice(0, t.lastIndexOf(':')), t.slice(t.lastIndexOf(':') + 1)];
      if (!guides[tg]) continue;
      const pr = (progress[tg] ||= { done: {}, open: {} });
      if (!pr.done[tn]) { pr.done[tn] = 1; touched.add(tg); }
    }
  }
  for (const id of touched) await saveProgress(id);
}
async function pullLinks(gid) {
  const g = guides[gid], pr = (progress[gid] ||= { done: {}, open: {} });
  const walk = (nodes) => nodes.forEach((x) => {
    if (x.g) return walk(x.c);
    if (!x.rl) return;
    const i = x.rl.lastIndexOf(':');
    if (progress[x.rl.slice(0, i)]?.done[x.rl.slice(i + 1)]) pr.done[x.n] = 1;
  });
  walk(g.tree);
  await saveProgress(gid);
}

async function saveGuide(g) { await put('guides', g.id, g); }
const saveProgress = (id) => {
  if (guides[id] && progress[id]) progress[id].keys = doneKeys(guides[id].tree, progress[id].done);
  return put('progress', id, progress[id]);
};
const saveGames = () => put('meta', 'games', games);

// Copia automatica do progresso (no maximo 1 a cada 6 h, guarda as 6 ultimas) antes de qualquer atualizacao de guia.
async function snapshotProgress() {
  const snaps = (await get('meta', 'snaps')) || [];
  if (snaps.length && Date.now() - snaps[0].t < 6 * 3600 * 1000) return;
  if (!Object.values(progress).some((p) => Object.keys(p.done || {}).length)) return;
  snaps.unshift({ t: Date.now(), progress: JSON.parse(JSON.stringify(progress)) });
  await put('meta', 'snaps', snaps.slice(0, 6));
}

async function init() {
  try { navigator.storage?.persist?.(); } catch { /* sem suporte */ }
  guides = await all('guides');
  progress = await all('progress');
  games = (await get('meta', 'games')) || [];
  arr = (await get('meta', 'arrumacao')) || arr;
  try { const r = await fetch('data/psn.json'); if (r.ok) psn = await r.json(); } catch { psn = null; }
  if (psn) setTimeout(loadWikiCovers, 300);
  const primeira = !Object.keys(guides).length; // app recem-instalado
  await snapshotProgress();
  await migrateOld();
  await syncLibrary();
  buildLinks();
  await reconcileLinks();
  // marcacoes que ja vem nos guias: ao restaurar um codigo, um guia ainda intocado fica identico ao original
  if (primeira) await put('meta', 'inicial', Object.fromEntries(Object.entries(progress).map(([id, p]) => [id, Object.keys(p.done)])));
  Object.values(guides).forEach((g) => g.game && !games.includes(g.game) && games.push(g.game));
  await leMarcas();
  render();
  sincronizar();
  // a lista de trofeus chega depois da tela; so redesenha se ha marcacao que muda algum numero
  leTrofeus().then(() => { if (route.name === 'home' && (psn || []).some((p) => { const c = contaTrof(p); return c.done !== p.earned || c.plat !== p.plat; })) render(); });
}

// ---------- Progresso no servidor (servidor/worker.js): salva e atualiza sozinho ----------
// Fusao de 3 vias: 'base' e o que este aparelho viu na ultima sincronizacao; so as mudancas feitas aqui desde entao vao para o
// servidor, e so as que vieram de la entram aqui. Sem base (app novo): guia intocado fica igual ao do servidor; os demais somam.
const SYNC_URL = 'https://platinas-progresso.gabriel-0c5.workers.dev/';
let syncT = 0, syncFalhas = 0, syncOn = false, syncDeNovo = false, syncMsg = '';
const statusSync = (t) => { syncMsg = t; const e = $('#guardar'); if (e) e.textContent = t; };
function agendaSync(ms = 1200) { if (!SYNC_URL) return; if (syncOn) { syncDeNovo = true; return; } clearTimeout(syncT); syncT = setTimeout(sincronizar, ms); }
async function estadoAtual() {
  const pr = await all('progress'), meta = await all('meta'), o = { p: {}, m: {}, g: {} };
  Object.values(guides).forEach((g) => {
    o.p[g.id] = doneKeys(g.tree, pr[g.id]?.done || {}).sort();
    if (g.edited || !g.id.startsWith('lib-')) o.g[g.id] = g; // guias proprios ou editados vao inteiros
  });
  Object.keys(meta).filter((k) => k.startsWith('mapfound-')).forEach((k) => { o.m[k] = Object.keys(meta[k]).sort(); });
  return { o, meta };
}
const mesmo = (a, b) => JSON.stringify(a) === JSON.stringify(b);
async function sincronizar() {
  if (!SYNC_URL) return;
  if (syncOn) { syncDeNovo = true; return; }
  syncOn = true; syncDeNovo = false; clearTimeout(syncT);
  let falhou = false;
  try {
    let r = await fetch(SYNC_URL, { cache: 'no-store' });
    if (!r.ok) throw 0;
    let rem = await r.json();
    for (let vez = 0; vez < 4; vez++) {
      const pronto = await umaVolta(rem);
      if (pronto === true || pronto === 'vazio') syncFalhas = 0;
      if (pronto === true) { statusSync('Progresso salvo no servidor'); return; }
      if (pronto === 'vazio') { statusSync('Nada salvo no servidor ainda'); return; }
      rem = pronto; // outro aparelho gravou no meio: refaz com o estado novo
    }
    syncDeNovo = true;
  } catch { falhou = true; statusSync(navigator.onLine === false ? 'Sem conexão: salva quando a internet voltar' : 'Servidor não respondeu: vou tentar de novo'); }
  finally {
    syncOn = false;
    // servidor fora do ar: tenta de novo em 30 s, 1 min, 2 min... ate 5 min. Sem internet ou em segundo plano, quem chama e o evento.
    if (falhou && navigator.onLine !== false && !document.hidden) agendaSync(Math.min(30000 * 2 ** syncFalhas++, 300000));
    else if (syncDeNovo) agendaSync();
  }
}
async function umaVolta(rem) {
  const { o, meta } = await estadoAtual(), base = meta.syncBase || null, D = rem.d, ini = meta.inicial || {};
  const intocado = (id) => !base && ini[id] && mesmo(Object.keys(progress[id]?.done || {}).sort(), [...ini[id]].sort());
  if (!D && Object.keys(o.p).every(intocado) && !Object.keys(o.m).length && !meta.arrumacao) return 'vazio'; // app novo sem nada feito nao ocupa o lugar do antigo
  const novo = { p: { ...(D?.p || {}) }, m: { ...(D?.m || {}) }, g: { ...(D?.g || {}) } };
  for (const s of ['p', 'm']) for (const id of Object.keys(o[s])) {
    const aqui = new Set(o[s][id]), la = D?.[s]?.[id], b = base?.[s]?.[id];
    if (!la) { novo[s][id] = [...aqui].sort(); continue; }
    if (s === 'p' && intocado(id)) { novo[s][id] = [...la].sort(); continue; }
    const res = new Set(la), eraBase = new Set(b || []);
    aqui.forEach((k) => { if (!eraBase.has(k)) res.add(k); });
    eraBase.forEach((k) => { if (!aqui.has(k)) res.delete(k); });
    novo[s][id] = [...res].sort();
  }
  for (const [id, g] of Object.entries(o.g)) if (!D?.g?.[id] || !base || !mesmo(base.g?.[id], g)) novo.g[id] = g;
  // arrumacao dos jogos: vai inteira, como um texto so dentro de 'm'; vale a mais recente
  let arrLa = null; try { arrLa = JSON.parse(D.m.arrumacao[0]); } catch { /* servidor ainda sem arrumacao */ }
  if (meta.arrumacao && meta.arrumacao.t > (arrLa?.t || 0)) novo.m.arrumacao = [JSON.stringify(meta.arrumacao)];
  if (!mesmo(novo, D)) {
    const r = await fetch(SYNC_URL, { method: 'PUT', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ v: rem.v, d: novo }) });
    if (r.status === 409) return r.json();
    if (!r.ok) throw 0;
  }
  // aplica aqui o que veio de la, sem desfazer o que foi marcado enquanto a rede respondia
  const agora = (await estadoAtual()).o; let mudou = false;
  for (const [id, g] of Object.entries(novo.g)) if (!mesmo(guides[id], g) && mesmo(agora.g[id], o.g[id])) { guides[id] = g; if (g.game && !games.includes(g.game)) games.push(g.game); await saveGuide(g); mudou = true; }
  if (mudou) { await saveGames(); buildLinks(); }
  for (const id of Object.keys(novo.p)) {
    const g = guides[id]; if (!g) continue;
    const antes = new Set(o.p[id] || []), quer = new Set(novo.p[id]), pr = (progress[id] ||= { done: {}, open: {} }); let m = false;
    itemKeys(g.tree).forEach((k, n) => { if (quer.has(k) === antes.has(k)) return; if (quer.has(k)) { if (!pr.done[n]) { pr.done[n] = 1; m = true; } } else if (pr.done[n]) { delete pr.done[n]; m = true; } });
    if (m) { await saveProgress(id); mudou = true; }
  }
  for (const k of Object.keys(novo.m)) {
    if (!k.startsWith('mapfound-')) continue;
    const antes = new Set(o.m[k] || []), quer = new Set(novo.m[k]), cur = (await get('meta', k)) || {}; let m = false;
    new Set([...antes, ...quer]).forEach((id) => { if (quer.has(id) === antes.has(id)) return; if (quer.has(id)) cur[id] = 1; else delete cur[id]; m = true; });
    if (m) { await put('meta', k, cur); mudou = true; }
  }
  if (arrLa && arrLa.t > ((await get('meta', 'arrumacao'))?.t || 0)) { arr = arrLa; await put('meta', 'arrumacao', arr); mudou = true; }
  // base so com o que existe neste aparelho: guia que chegar depois nao conta como "desmarcado aqui"
  await put('meta', 'syncBase', { p: Object.fromEntries(Object.entries(novo.p).filter(([id]) => guides[id])), m: novo.m, g: novo.g });
  if (mudou) await leMarcas();
  if (mudou && ['home', 'game', 'trof'].includes(route.name) && !$('.sheet-bg')) render();
  return true;
}
document.addEventListener('visibilitychange', () => sincronizar());
addEventListener('online', () => sincronizar());

// Guias da pasta guides/ entram sozinhos na primeira abertura. Guia excluido pelo usuario nao volta.
async function syncLibrary() {
  const libNew = [];
  let list;
  try { list = await (await fetch('guides/index.json')).json(); } catch { return; }
  const skip = (await get('meta', 'libSkip')) || [];
  for (const e of list) {
    const id = 'lib-' + e.file;
    if (skip.includes(id)) continue;
    if (guides[id]) {
      // Guia ja importado: so soma marcacoes novas (rev maior), nunca desmarca nada.
      if ((guides[id].rev || 0) >= (e.rev || 0)) continue;
      try {
        const p = parse(await (await fetch('guides/' + e.file)).text());
        if (p.total === guides[id].total) {
          Object.assign((progress[id] ||= { done: {}, open: {} }).done, p.done);
          if (!guides[id].edited) { guides[id].tree = p.tree; guides[id].notes = p.notes; }
          guides[id].rev = e.rev || 0;
          await saveGuide(guides[id]); await saveProgress(id);
          libNew.push(id);
        } else if (!guides[id].edited) {
          // Guia reestruturado: as marcacoes antigas seguem pelo titulo; os itens ligados voltam do outro guia (pullLinks).
          const oldDone = new Set();
          const oldPr = progress[id]?.done || {};
          const collect = (nodes) => nodes.forEach((x) => { if (x.g) collect(x.c); else if (oldPr[x.n]) oldDone.add(x.x.replace('cópia extra', 'cópia')); });
          collect(guides[id].tree);
          const done = { ...p.done };
          // Itens removidos do guia: alinha pela ordem dos titulos (o novo e o antigo menos alguns itens).
          const flat = (nodes, out = []) => { nodes.forEach((x) => (x.g ? flat(x.c, out) : (out[x.n] = x))); return out; };
          const oldItems = flat(guides[id].tree), newItems = flat(p.tree);
          const map = {};
          for (let i = 0, j = 0; i < oldItems.length && j < newItems.length; i++) if (oldItems[i].x === newItems[j].x) map[i] = j++;
          if (Object.keys(map).length === newItems.length) Object.keys(oldPr).forEach((i) => { if (map[i] != null) done[map[i]] = 1; });
          // alem do alinhamento: chaves (titulo + ocorrencia) guardadas junto com o progresso
          const oldKeys = new Set([...(progress[id]?.keys || []), ...doneKeys(guides[id].tree, oldPr)]);
          itemKeys(p.tree).forEach((k, n) => { if (oldKeys.has(k)) done[n] = 1; });
          Object.assign(guides[id], { tree: p.tree, notes: p.notes, total: p.total, rev: e.rev || 0 });
          progress[id] = { done, open: {} };
          await saveGuide(guides[id]); await saveProgress(id);
          libNew.push(id);
        }
      } catch { /* sem rede */ }
      continue;
    }
    try {
      const p = parse(await (await fetch('guides/' + e.file)).text());
      const g = { id, game: e.game, name: e.name, tree: p.tree, notes: p.notes, total: p.total, rev: e.rev || 0 };
      guides[id] = g;
      progress[id] = { done: p.done, open: {} };
      if (!games.includes(e.game)) { games.push(e.game); await saveGames(); }
      await saveGuide(g); await saveProgress(id);
      libNew.push(id);
    } catch { /* sem rede: tenta na proxima abertura */ }
  }
  buildLinks();
  for (const id of libNew) await pullLinks(id);
}

// Guias do formato antigo (localStorage) viram guias novos uma unica vez.
async function migrateOld() {
  let old;
  try { old = JSON.parse(localStorage.getItem(OLD_KEY)); } catch { return; }
  if (!old?.guides?.length) return;
  for (const o of old.guides) {
    const g = { id: o.id, game: o.game || 'Sem jogo', name: o.name, tree: [], notes: [] };
    let grp = null, n = 0;
    const done = {};
    for (const b of o.blocks) {
      if (b.t === 'h') { grp = { g: 1, x: b.x, c: [], d: [], id: 'g' + (g.tree.length + 1) }; g.tree.push(grp); }
      else if (b.t === 'i') { const it = { x: b.x, n: n++, d: [] }; if (b.d) done[it.n] = 1; (grp ? grp.c : g.tree).push(it); }
    }
    g.total = n;
    guides[g.id] = g;
    progress[g.id] = { done, open: {} };
    await saveGuide(g); await saveProgress(g.id);
  }
  localStorage.removeItem(OLD_KEY);
}

// ---------- Aviso com "Desfazer" e menu de acoes ----------
let toastTimer;
function toast(msg, undo, ms = 5000) {
  let t = $('#toast');
  if (!t) { t = document.createElement('div'); t.id = 'toast'; t.setAttribute('role', 'status'); t.setAttribute('aria-live', 'polite'); document.body.appendChild(t); }
  t.innerHTML = `<span>${esc(msg)}</span>${undo ? '<button>Desfazer</button>' : ''}`;
  t.classList.toggle('top', route.name === 'read'); // no leitor fica sob o cabecalho; nas demais telas, acima da barra de abas
  t.classList.add('show');
  if (undo) t.querySelector('button').onclick = () => { t.classList.remove('show'); undo(); };
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.remove('show'), ms);
}
// Menu de acoes em tela cheia de baixo: opcoes = [[rotulo, funcao, 'danger'?]]
function sheet(titulo, opcoes) {
  const bg = document.createElement('div');
  bg.className = 'sheet-bg';
  bg.innerHTML = `<div class="sheet" role="dialog" aria-label="${esc(titulo)}"><h3>${esc(titulo)}</h3>${opcoes.map((o, i) => `<button data-i="${i}" class="${o[2] || ''}">${esc(o[0])}</button>`).join('')}<button data-i="-1" class="cancel">Cancelar</button></div>`;
  const close = () => bg.remove();
  bg.onclick = (e) => {
    if (e.target === bg) return close();
    const b = e.target.closest('button');
    if (!b) return;
    close();
    const i = +b.dataset.i;
    if (i >= 0) opcoes[i][1]();
  };
  document.body.appendChild(bg);
}
const curTab = () => { try { const t = sessionStorage.getItem('tab'); return t === 'vitrine' ? t : 'guias'; } catch { return 'guias'; } };
const lastRead = () => { try { return JSON.parse(localStorage.getItem('lastRead') || 'null'); } catch { return null; } };

// ---------- Navegacao ----------
function go(r, pop) {
  if (r.name === 'home' && !r.tab) r = { ...r, tab: curTab() };
  if (r.name === 'home') try { sessionStorage.setItem('tab', r.tab); } catch { /* sem storage */ }
  route = r; if (r.name === 'home' && !r.tab) r.tab = curTab(); render(); window.scrollTo(0, 0);
  // historico do navegador: o gesto/botao Voltar do celular volta uma tela em vez de fechar o app
  if (!pop) try { history.pushState(r, ''); } catch { /* sem history */ }
}
window.addEventListener('popstate', (e) => {
  const r = e.state && e.state.name && (e.state.name === 'home' || guides[e.state.id] || e.state.game) ? e.state : { name: 'home' };
  go(r, true);
});
try { history.replaceState({ name: 'home', tab: 'guias' }, ''); } catch { /* sem history */ }
back.onclick = () => {
  if (route.name === 'read' || (route.name === 'edit' && route.id)) go({ name: 'game', game: guides[route.id]?.game, from: route.from });
  else if (route.name === 'edit') go({ name: 'game', game: route.game });
  else go({ name: 'home', tab: route.from });
};

// Tema visual por jogo: a tela inicial usa o estilo PlayStation; dentro de um jogo vale o visual dele.
const themeOf = (game) => (/gta/i.test(game || '') ? 'gta6' : /witcher/i.test(game || '') ? 'witcher' : /tainted grail/i.test(game || '') ? 'avalon' : /patapon 2/i.test(game || '') ? 'patapon' : 'psn');
const THEME_COLOR = { gta6: '#12061f', witcher: '#0d1013', avalon: '#14110f', patapon: '#1c0f1f', psn: '#040b1c' };
function applyTheme() {
  const game = route.name === 'home' ? null : route.game || guides[route.id]?.game;
  const t = route.name === 'home' ? 'psn' : themeOf(game);
  document.body.dataset.theme = t;
  const m = document.querySelector('meta[name=theme-color]');
  if (m) m.content = THEME_COLOR[t];
}
function render() {
  if (pegado) { renderDepois = true; return; } // nao troca a tela com um jogo no dedo
  clearTimeout(toastTimer);
  const tt = $('#toast'); if (tt) tt.classList.remove('show');
  back.hidden = ['home', 'game', 'map', 'trof'].includes(route.name);
  document.querySelector('body > header').style.display = ['home', 'game', 'map', 'trof'].includes(route.name) ? 'none' : '';
  if (route.name === 'home' && !route.tab) route.tab = curTab();
  tabbar();
  actions.innerHTML = '';
  $('#hbar').innerHTML = '';
  applyTheme();
  if (window.mapaStop) window.mapaStop();
  document.body.classList.toggle('maptab', route.name === 'map');
  ({ home, game: gameView, trof: trofView, map: mapView, edit, read }[route.name])();
}

// Icones dos botoes (SVG de traco, herdam a cor do texto)
const ICONS = {
  search: '<circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/>',
  eye: '<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
  eyeoff: '<path d="M3 3l18 18"/><path d="M10.6 5.1A9.8 9.8 0 0 1 12 5c6 0 10 7 10 7a17 17 0 0 1-3.2 3.9M6.2 6.2C3.6 8 2 12 2 12s4 7 10 7c1.6 0 3-.4 4.3-1"/>',
  edit: '<path d="M4 20h4L19 9a2.8 2.8 0 0 0-4-4L4 16z"/>',
  sort: '<path d="M7 4v16M3 16l4 4 4-4M17 20V4M13 8l4-4 4 4"/>',
  trash: '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v6M14 11v6"/>',
  collapse: '<path d="M6 11l6-6 6 6M6 19l6-6 6 6"/>',
  open: '<path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/>',
  xcircle: '<circle cx="12" cy="12" r="9"/><path d="M15 9l-6 6M9 9l6 6"/>',
};
const svg = (n) => `<svg class="ic" viewBox="0 0 24 24" aria-hidden="true">${ICONS[n]}</svg>`;
const bar = (p) => `<div class="bar${p >= 100 ? ' full' : ''}"><i style="width:${p}%"></i></div>`;

// Icones so estetica: por tipo de item e por regiao do grupo.
const ITEM_ICONS = [
  [/^Main Quest|^Ciri/, '⚔️'], [/^Achievement|^Secret/, '🏆'], [/^Secondary Quest|^Treasure|^Scavenger|^Kaer Morhen Ally/, '📜'],
  [/^Witcher Contract/, '🐺'], [/^(HoS|Hos|B&W|DLC)/, '🗡️'], [/^Nightmare/, '👻'],
  [/^(Unique|Gwent Card)/, '🃏'], [/^(Random|Gwent Player|Skellige Card)/, '🎴'],
];
const itemIcon = (t) => (ITEM_ICONS.find(([r]) => r.test(t)) || [0, '◆'])[1];
const GROUP_ICONS = [
  [/Cartas/, '🃏'], [/Velen/, '🌲'], [/Novigrad|Oxenfurt/, '🏙️'], [/Skellige|Faroe|Hindarsfjall|Undvik|Spikeroog|Kaer Trolde/, '⚓'],
  [/Platina$/, '🏆'], [/^História \(|História e tarefas/, '🎬'], [/100% e coleções/, '✅'], [/Questlines/, '🗣️'], [/Atividades e proezas|^Atividades$/, '🎯'],
  [/Roubos/, '💰'], [/Façanhas/, '🪂'], [/Cestas/, '🏀'], [/Meditação/, '🧘'], [/WAiNK/, '📷'], [/Missões e coleções/, '🗂️'], [/Exploração e atividades/, '🧭'], [/^Descoberta/, '🔭'],
  [/^Combate/, '⚔️'], [/^Crime/, '🕶️'], [/^Exploração/, '🧭'], [/^Fitness/, '💪'], [/^Compras/, '🛍️'], [/^Esportes/, '🏀'], [/^Sobrevivência/, '🐊'], [/^Veículos/, '🏎️'],
  [/Contam para o troféu|Outras missões/, '🕶️'],
  [/Toussaint|Beauclair/, '🍷'], [/Kaer Morhen/, '🏰'], [/White Orchard/, '🌾'], [/Vizima/, '👑'], [/Eastern|Painted/, '🌫️'],
];
const groupIcon = (t, depth) => (GROUP_ICONS.find(([r]) => r.test(t)) || [0, depth === 1 ? '📖' : '◈'])[1];
// Cor por tipo de etiqueta: perdivel (alerta), personagem, horario.
const tagCls = (t) => (/perd/i.test(t) ? ' warn' : /jason/i.test(t) ? ' jason' : /lucia/i.test(t) ? ' lucia' : /noite|dia\b/i.test(t) ? ' night' : '');
const pctOf = (d, t) => (t ? Math.round((d / t) * 100) : 0);

// ---------- Trofeus (vitrine) ----------
const GRAUS = ['platina', 'ouro', 'prata', 'bronze'];
const semAcento = (s) => String(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim();
// Funcao pura: conta os trofeus de um jogo a partir do guia cujo nome contem "Troféus".
// Retorna null se o jogo nao tem guia de troféus. {done,total,plat,grau:{platina,ouro,prata,bronze:{d,t}},semGrau,guideId}
function trophyStats(game, gs = guides, pr = progress) {
  const name = game;
  const g = Object.values(gs).filter((x) => x.game === name && /trofeus/.test(semAcento(x.name)))
    .sort((a, b) => a.name.localeCompare(b.name, 'pt'))[0];
  if (!g) return null;
  const done = pr[g.id]?.done || {};
  const items = [];
  const walk = (nodes) => nodes.forEach((x) => (x.g ? walk(x.c) : items.push(x)));
  walk(g.tree);
  // Guia com listas de apoio (coletaveis, passo a passo): so os itens com grau contam como trofeu.
  const comGrau = items.filter((it) => (it.t || []).some((t) => GRAUS.includes(semAcento(t))));
  if (comGrau.length) items.splice(0, items.length, ...comGrau);
  const grau = Object.fromEntries(GRAUS.map((k) => [k, { d: 0, t: 0 }]));
  let semGrau = 0, d = 0, platItem = null;
  items.forEach((it) => {
    const isDone = !!done[it.n];
    if (isDone) d++;
    const tag = (it.t || []).map(semAcento).find((t) => GRAUS.includes(t));
    if (tag) { grau[tag].t++; if (isDone) grau[tag].d++; } else semGrau++;
    if (tag === 'platina') platItem = it;
  });
  if (!platItem) for (let i = items.length - 1; i >= 0; i--) if (/platina/i.test(items[i].x)) { platItem = items[i]; break; }
  return { done: d, total: items.length, plat: !!(platItem && done[platItem.n]), grau, semGrau, guideId: g.id };
}
const CUP = '<svg class="cup" viewBox="0 0 24 24" aria-hidden="true"><use href="#cup"/></svg>';
const CUPK = { plat: 'p', gold: 'g', silver: 's', bronze: 'b' };
const cupSvg = (cls, color) => {
  const k = CUPK[(String(color || '').match(/--(plat|gold|silver|bronze)/) || [])[1]];
  return k ? `<img class="${cls} tier-${k}" src="icons/trofeus/${k}.webp" alt="" width="22" height="22">` : `<svg class="${cls}" ${color ? `style="color:${color}" ` : ''}viewBox="0 0 24 24" aria-hidden="true"><use href="#cup"/></svg>`;
};
const BACK_SVG = '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg>';
const hue = (n) => [...n].reduce((a, c) => (a * 31 + c.charCodeAt(0)) % 360, 7);
// Capas oficiais (uso pessoal), carregadas da Wikipedia e guardadas no aparelho; sem rede, entra o logo local.
const COVER = {
  gta6: 'https://upload.wikimedia.org/wikipedia/en/4/46/Grand_Theft_Auto_VI.png',
  witcher: 'https://upload.wikimedia.org/wikipedia/commons/0/0b/The_Witcher_3_-_Standard_Edition_Unboxing_%28Official_Trailer%29_cover.jpg',
  avalon: 'https://cdn.cloudflare.steamstatic.com/steam/apps/1466060/library_600x900.jpg',
  patapon: 'https://cdn.cloudflare.steamstatic.com/steam/apps/2383200/library_600x900.jpg',
};
const LOGO = { gta6: 'icons/logo-gta6.svg', witcher: 'icons/logo-witcher.svg', avalon: 'icons/logo-avalon.svg', patapon: 'icons/logo-patapon.svg' };
const coverImg = (game) => {
  const t = themeOf(game);
  return COVER[t] ? `<img alt="" src="${COVER[t]}" loading="lazy" onerror="this.onerror=null;this.src='${LOGO[t]}';this.parentNode.classList.add('has-logo');this.parentNode.dataset.t='${t}'">` : '';
};
const initials = (n) => esc((n.match(/\b\w/g) || ['?']).slice(0, 2).join('').toUpperCase());

const psnOf = (game) => (psn || []).find((p) => (PSN_ALIAS[p.name] || p.name) === game) || null;
const fmt = (n) => n.toLocaleString('pt-BR');
const psnCover = (p) => `https://img.psnprofiles.com/game/l/${p.img}.png`;

// Secoes da vitrine que recolhem (estado guardado no aparelho).
// Primeira vez (nada salvo): "Platinados" comeca recolhido.
const secClosed = () => { try { const v = localStorage.getItem('secClosed'); return v == null ? ['Platinados'] : JSON.parse(v); } catch { return ['Platinados']; } };
const secHtml = (t, n, cards) => {
  const closed = secClosed().includes(t);
  return `<button class="sec secbtn" data-sec="${esc(t)}" aria-expanded="${!closed}"><span class="chev" aria-hidden="true">▾</span><span class="st">${esc(t)}</span><em>${n}</em></button><div class="shelf" data-sec="${esc(t)}"${closed ? ' hidden' : ''}>${cards}</div>`;
};
function countUp() {
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  view.querySelectorAll('[data-n]').forEach((el) => {
    const n = +el.dataset.n, t0 = performance.now(), dur = 1100;
    const step = (t) => { const p = Math.min(1, (t - t0) / dur); el.textContent = fmt(Math.round(n * (1 - (1 - p) ** 3))); if (p < 1) requestAnimationFrame(step); };
    el.textContent = '0';
    requestAnimationFrame(step);
  });
}
function bindSecs() {
  const all = [...view.querySelectorAll('.secbtn')];
  const save = () => { try { localStorage.setItem('secClosed', JSON.stringify(all.filter((b) => b.getAttribute('aria-expanded') === 'false').map((b) => b.dataset.sec))); } catch { /* sem storage */ } };
  const set = (b, open) => { b.setAttribute('aria-expanded', open); b.nextElementSibling.hidden = !open; };
  all.forEach((b) => (b.onclick = () => { set(b, b.getAttribute('aria-expanded') !== 'true'); save(); }));
  const m = $('#secall');
  if (m) m.onclick = () => { const open = all.some((b) => b.getAttribute('aria-expanded') === 'false'); all.forEach((b) => set(b, open)); m.textContent = open ? 'Recolher tudo' : 'Expandir tudo'; save(); };
}
const WIKI = {
  'A Plague Tale: Innocence': 'A Plague Tale: Innocence', 'Animal Well': 'Animal Well', "Another Crab's Treasure": "Another Crab's Treasure",
  'Astro Bot': 'Astro Bot', "Astro's Playroom": "Astro's Playroom", Balatro: 'Balatro', BioShock: 'BioShock', 'Black Myth: Wukong': 'Black Myth: Wukong',
  Blasphemous: 'Blasphemous (video game)', 'Blue Prince': 'Blue Prince', 'Clair Obscur: Expedition 33': 'Clair Obscur: Expedition 33',
  Control: 'Control (video game)', 'Cult of the Lamb': 'Cult of the Lamb', Darksiders: 'Darksiders', 'Darksiders II': 'Darksiders II',
  'Days Gone': 'Days Gone', "Death's Door": "Death's Door (video game)", "Demon's Souls": "Demon's Souls (2020 video game)",
  'Digimon Story: Time Stranger': 'Digimon Story: Time Stranger', Dredge: 'Dredge (video game)', 'Dying Light': 'Dying Light',
  'Far Cry 3: Classic Edition': 'Far Cry 3', 'Far Cry 4': 'Far Cry 4', 'Far Cry 5': 'Far Cry 5', 'Far Cry 6': 'Far Cry 6', 'Far Cry Primal': 'Far Cry Primal',
  Firewatch: 'Firewatch', Forspoken: 'Forspoken', 'Ghost of Tsushima': 'Ghost of Tsushima', 'God of War': 'God of War (2018 video game)',
  'God of War III Remastered': 'God of War III', 'God of War Ragnarök': 'God of War Ragnarök', 'Graveyard Keeper': 'Graveyard Keeper',
  Hades: 'Hades (video game)', 'Hell is Us': 'Hell Is Us', "Hellblade: Senua's Sacrifice": "Hellblade: Senua's Sacrifice", 'High on Life': 'High on Life',
  'Horizon Forbidden West': 'Horizon Forbidden West', 'Horizon Zero Dawn': 'Horizon Zero Dawn', 'Hotline Miami': 'Hotline Miami',
  'Immortals Fenyx Rising': 'Immortals Fenyx Rising', Journey: 'Journey (2012 video game)', 'LittleBigPlanet 3': 'LittleBigPlanet 3',
  Maneater: 'Maneater (video game)', "Marvel's Spider-Man 2": "Marvel's Spider-Man 2", "Marvel's Spider-Man Remastered": "Marvel's Spider-Man (2018 video game)",
  "Marvel's Spider-Man: Miles Morales": "Marvel's Spider-Man: Miles Morales", 'Moving Out': 'Moving Out (video game)', Nexomon: 'Nexomon',
  'Outer Wilds': 'Outer Wilds', Patapon: 'Patapon', 'Patapon 1 + 2 Replay': 'Patapon', 'PowerWash Simulator 2': 'PowerWash Simulator 2',
  'Ratchet & Clank: Rift Apart': 'Ratchet & Clank: Rift Apart', Returnal: 'Returnal', 'RoboCop: Rogue City': 'RoboCop: Rogue City',
  'Slime Rancher 2': 'Slime Rancher 2', 'Split Fiction': 'Split Fiction', Stray: 'Stray (video game)', 'The Elder Scrolls IV: Oblivion': 'The Elder Scrolls IV: Oblivion',
  'The Elder Scrolls V: Skyrim': 'The Elder Scrolls V: Skyrim', 'The Gardens Between': 'The Gardens Between', 'The Last of Us Part I': 'The Last of Us Part I',
  'The Last of Us Part II Remastered': 'The Last of Us Part II', 'The Plucky Squire': 'The Plucky Squire', 'The Witcher 3: Wild Hunt': 'The Witcher 3: Wild Hunt',
  'The Witness': 'The Witness (2016 video game)', Tunic: 'Tunic (video game)', 'Uncharted 2: Among Thieves Remastered': 'Uncharted 2: Among Thieves',
  "Uncharted 3: Drake's Deception Remastered": "Uncharted 3: Drake's Deception", "Uncharted: Drake's Fortune Remastered": "Uncharted: Drake's Fortune",
  'Uncharted: Legacy of Thieves Collection': 'Uncharted: Legacy of Thieves Collection', Unpacking: 'Unpacking (video game)', 'Unravel Two': 'Unravel Two',
  'Grand Theft Auto VI': 'Grand Theft Auto VI',
};
// Capas (box art) da Wikipedia: uma consulta em lote, guardada no aparelho; sem rede cai na capa da PSN.
const wikiCache = () => { try { return JSON.parse(localStorage.getItem('wikicov2') || '{}'); } catch { return {}; } };
async function loadWikiCovers() {
  const c = wikiCache();
  if (c.t && Date.now() - c.t < 14 * 864e5 && c.m && Object.keys(c.m).length > 20) return;
  const names = Object.keys(WIKI), m = {};
  try {
    for (let i = 0; i < names.length; i += 40) {
      const part = names.slice(i, i + 40);
      const u = 'https://en.wikipedia.org/w/api.php?action=query&format=json&origin=*&redirects=1&prop=pageimages&piprop=thumbnail&pithumbsize=400&titles=' + encodeURIComponent(part.map((n) => WIKI[n]).join('|'));
      const r = await (await fetch(u)).json();
      const q = r.query || {}, to = {};
      (q.normalized || []).forEach((x) => (to[x.from] = x.to));
      (q.redirects || []).forEach((x) => (to[x.from] = x.to));
      const by = {};
      Object.values(q.pages || {}).forEach((p) => { if (p.thumbnail) by[p.title] = p.thumbnail.source; });
      part.forEach((n) => { let t = WIKI[n]; t = to[t] || t; t = to[t] || t; if (by[t]) m[n] = by[t]; });
    }
    localStorage.setItem('wikicov2', JSON.stringify({ t: Date.now(), m }));
    if (route.name === 'home' && route.tab === 'vitrine') render();
  } catch { /* offline: fica a capa da PSN */ }
}
// Jogos que o usuario diz ter terminado mesmo sem todos os trofeus (nomes iguais aos de data/psn.json).
const FINALIZADOS = [];
// Jogos que o usuario diz ter largado. Platina ou 100% tem prioridade sobre esta lista.
const ABANDONADOS = ['Balatro', 'Blue Prince', 'Journey', 'LittleBigPlanet 3', 'Moving Out', 'Unravel Two'];
// Arrumacao feita pelo usuario no app (segurar um jogo e arrastar): t = quando, ord = { secao: [nomes] }, cat = { nome: secao }.
// 'cat' vale mais que as duas listas acima; platina e 100% continuam nas secoes deles.
let arr = { t: 0, ord: {}, cat: {} }, pegado = null, renderDepois = false;
const CATS = ['Em andamento', 'Finalizados', 'Abandonados'];
const salvaArr = () => { arr.t = Math.max(Date.now(), arr.t + 1); return put('meta', 'arrumacao', arr).catch(() => {}); };
// ordem escolhida primeiro; jogo novo, que ainda nao esta nela, vai para o fim em ordem alfabetica
const naOrdem = (sec, lista, nome) => {
  const o = arr.ord[sec] || [], pos = (x) => { const i = o.indexOf(nome(x)); return i < 0 ? 1e6 : i; };
  return lista.sort((a, b) => pos(a) - pos(b) || nome(a).localeCompare(nome(b), 'pt'));
};
// Segurar um cartao (0,4 s) levanta; arrastar muda a ordem ou a secao; soltar sem arrastar abre as opcoes.
function arrastaveis(cartoes) {
  const nome = (c) => c.dataset.k, secDe = (c) => c.parentElement.dataset.sec;
  const lista = (p) => [...p.children].map(nome);
  const guardaOrdem = (p) => { arr.ord[p.dataset.sec] = lista(p); };
  const solta = async (mudou) => { if (mudou) await salvaArr(); const y = scrollY; if (mudou || renderDepois) { renderDepois = false; render(); scrollTo(0, y); } };
  const mudaCat = (c, sec) => { arr.cat[nome(c)] = sec; if (arr.ord[sec]) arr.ord[sec] = [...arr.ord[sec].filter((n) => n !== nome(c)), nome(c)]; };
  const opcoes = (c) => {
    const sec = secDe(c), p = c.parentElement;
    sheet(c.dataset.nome, [
      ...(c.dataset.livre ? CATS.filter((s) => s !== sec).map((s) => ['Mover para ' + s, () => { mudaCat(c, s); solta(true); }]) : []),
      ['Colocar em primeiro', () => { arr.ord[sec] = [nome(c), ...lista(p).filter((n) => n !== nome(c))]; solta(true); }],
      ...(arr.ord[sec] ? [['Voltar à ordem alfabética', () => { delete arr.ord[sec]; solta(true); }]] : []),
    ]);
  };
  cartoes.forEach((c) => {
    let espera = 0, x0, y0, x, y, dx, dy, andou, de, antes, quadro = 0;
    const poe = () => { c.style.transform = 'none'; const r = c.getBoundingClientRect(); c.style.transform = `translate(${x - dx - r.left}px,${y - dy - r.top}px) scale(1.06)`; };
    const passo = () => {
      const alvo = document.elementFromPoint(x, y)?.closest('[data-k]'), p = alvo?.parentElement;
      if (alvo && alvo !== c && (p === c.parentElement || (c.dataset.livre && CATS.includes(p.dataset.sec)))) {
        const todos = [...new Set([...c.parentElement.children, ...p.children])].filter((e) => e !== c), era = todos.map((e) => e.getBoundingClientRect());
        const vem = p === c.parentElement && [...p.children].indexOf(c) < [...p.children].indexOf(alvo);
        p.insertBefore(c, vem ? alvo.nextSibling : alvo);
        todos.forEach((e, i) => { const r = e.getBoundingClientRect(), a = era[i].left - r.left, b = era[i].top - r.top; if (a || b) e.animate([{ transform: `translate(${a}px,${b}px)`, pointerEvents: 'none' }, { transform: 'none', pointerEvents: 'none' }], 160); });
      }
      poe();
    };
    const rola = () => { // perto da borda, a tela anda sozinha
      const v = y < 90 ? y - 90 : y > innerHeight - 130 ? y - innerHeight + 130 : 0;
      if (v && andou) { scrollBy(0, Math.max(-14, Math.min(14, v / 4))); passo(); }
      quadro = requestAnimationFrame(rola);
    };
    const levanta = () => {
      const r = c.getBoundingClientRect(); dx = x - r.left; dy = y - r.top;
      pegado = c; andou = false; de = c.parentElement; antes = lista(de).join('\n');
      document.body.classList.add('arrumando'); c.classList.add('pegado'); poe(); quadro = requestAnimationFrame(rola);
    };
    const comeca = (px, py) => { x = x0 = px; y = y0 = py; clearTimeout(espera); espera = setTimeout(levanta, 400); };
    const move = (px, py) => {
      x = px; y = py;
      const longe = Math.hypot(x - x0, y - y0) > 10;
      if (pegado !== c) { if (longe) clearTimeout(espera); return false; }
      if (longe) andou = true;
      if (andou) passo();
      return true;
    };
    const fim = (cancelou) => {
      clearTimeout(espera);
      if (pegado !== c) return false;
      cancelAnimationFrame(quadro); pegado = null;
      document.body.classList.remove('arrumando'); c.classList.remove('pegado'); c.style.transform = '';
      const p = c.parentElement, mudou = p !== de || lista(p).join('\n') !== antes;
      if (mudou) { if (p !== de) { arr.cat[nome(c)] = p.dataset.sec; if (arr.ord[de.dataset.sec]) guardaOrdem(de); } guardaOrdem(p); }
      solta(mudou);
      if (!andou && !cancelou && c.isConnected) opcoes(c);
      return true;
    };
    c.addEventListener('touchstart', (e) => { if (e.touches.length > 1) { fim(true); return; } comeca(e.touches[0].clientX, e.touches[0].clientY); }, { passive: true });
    c.addEventListener('touchmove', (e) => { if (move(e.touches[0].clientX, e.touches[0].clientY)) e.preventDefault(); }, { passive: false });
    c.addEventListener('touchend', (e) => { if (fim()) e.preventDefault(); });
    c.addEventListener('touchcancel', () => fim(true));
    c.addEventListener('contextmenu', (e) => e.preventDefault());
    c.addEventListener('dragstart', (e) => e.preventDefault());
    // mouse (computador)
    c.addEventListener('mousedown', (e) => {
      if (e.button) return;
      comeca(e.clientX, e.clientY);
      const mv = (v) => move(v.clientX, v.clientY);
      const up = () => {
        removeEventListener('mousemove', mv); removeEventListener('mouseup', up);
        if (fim()) { const nao = (v) => { v.preventDefault(); v.stopPropagation(); }; addEventListener('click', nao, true); setTimeout(() => removeEventListener('click', nao, true)); }
      };
      addEventListener('mousemove', mv); addEventListener('mouseup', up);
    });
  });
}
function vitrine() {
  title.textContent = 'Platinas';
  const tot = { platina: 0, ouro: 0, prata: 0, bronze: 0 };
  let items, nTrof, nJogos;
  if (psn) {
    items = psn.map((p) => {
      const game = PSN_ALIAS[p.name] && games.includes(PSN_ALIAS[p.name]) ? PSN_ALIAS[p.name] : null;
      return { name: game || p.name, game, ...contaTrof(p), src: p };
    });
    items.forEach(({ plat, src: p }) => { tot.platina += plat ? 1 : 0; tot.ouro += p.g; tot.prata += p.s; tot.bronze += p.b; });
    nJogos = psn.length;
  } else {
    items = games.map((n) => {
      const st = trophyStats(n);
      if (st) GRAUS.forEach((k) => (tot[k] += st.grau[k].d));
      return { name: n, game: n, done: st ? st.done : null, total: st ? st.total : null, plat: !!(st && st.plat) };
    });
    nJogos = games.length;
  }
  nTrof = GRAUS.reduce((a, k) => a + tot[k], 0);
  const nPlat = tot.platina;
  const chave = (it) => (it.src ? it.src.name : it.name);
  const card = (it, i) => {
    const gameCap = it.game ? coverImg(it.game) : '';
    const ini = `<div class="ini" style="--h:${hue(it.name)}"><b>${initials(it.name)}</b></div>`;
    const wk = it.src && wikiCache().m && wikiCache().m[it.src.name];
    const psnImg = it.src ? `<img class="bgb" alt="" aria-hidden="true" src="${psnCover(it.src)}" loading="lazy" decoding="async" onerror="this.remove()"><img alt="" src="${psnCover(it.src)}" loading="lazy" decoding="async" onerror="this.remove()">` : '';
    const cover = gameCap || (wk ? `${ini}<img class="box" alt="" src="${wk}" loading="lazy" decoding="async" onerror="this.outerHTML=this.dataset.f" data-f="${esc(psnImg)}">` : it.src ? `${ini}${psnImg}` : ini);
    const has = it.done != null;
    const full = has && it.done === it.total;
    const badge = has ? `<div class="badge"><span class="count">${it.done}<small>/${it.total}</small></span>${cupSvg('plat' + (it.plat ? ' on' : ''), 'var(--plat)')}</div>` : '';
    const lbl = `${esc(it.name)}${has ? `, ${it.done} de ${it.total} troféus${it.plat ? ', platinado' : ''}` : ''}`;
    const cls = `shelf-card${it.plat ? ' done' : ''}${full ? ' full' : ''}${it.game || it.src ? ' link' : ''}`;
    const inner = `<div class="cover${gameCap || it.src ? '' : ' no-art'}">${cover}${badge}</div><div class="name">${esc(it.name)}</div>`;
    const livre = it.src && !it.plat && !(it.total > 0 && full); // platina e 100% nao mudam de secao
    const sty = `style="--i:${Math.min(i, 12)}" data-k="${esc(chave(it))}" data-nome="${esc(it.name)}"${livre ? ' data-livre="1"' : ''}`;
    return it.game
      ? `<a class="${cls}" href="#" role="button" tabindex="0" data-game="${esc(it.game)}" ${sty} aria-label="${lbl}">${inner}</a>`
      : `<a class="${cls}" href="#" role="button" tabindex="0" ${sty} aria-label="${lbl}">${inner}</a>`;
  };
  let shelves;
  if (psn) {
    const fim = (x) => !x.plat && ((x.total > 0 && x.done === x.total) || (arr.cat[x.src.name] ? arr.cat[x.src.name] === 'Finalizados' : FINALIZADOS.includes(x.src.name)));
    const larg = (x) => !x.plat && !fim(x) && (arr.cat[x.src.name] ? arr.cat[x.src.name] === 'Abandonados' : ABANDONADOS.includes(x.src.name));
    const zero = (x) => !x.done && arr.cat[x.src.name] !== 'Em andamento';
    const grp = [
      ['Em andamento', items.filter((x) => !x.plat && !fim(x) && !larg(x) && !zero(x))],
      ['Finalizados', items.filter(fim)],
      ['Platinados', items.filter((x) => x.plat)],
      ['Sem troféus ainda', items.filter((x) => !x.plat && !fim(x) && !larg(x) && zero(x))],
      ['Abandonados', items.filter(larg)],
    ];
    let i = 0;
    shelves = grp.filter(([, l]) => l.length).map(([t, l]) => secHtml(t, l.length, naOrdem(t, l, chave).map((x) => card(x, i++)).join(''))).join('');
  } else {
    shelves = secHtml('Meus jogos', items.length, naOrdem('Meus jogos', items, chave).map(card).join(''));
  }
  const totais = GRAUS.map((k, i) => `<div class="t${i ? '' : ' p'}">${cupSvg('', `var(--${k === 'platina' ? 'plat' : k === 'ouro' ? 'gold' : k === 'prata' ? 'silver' : 'bronze'})`)}<b data-n="${tot[k]}">${fmt(tot[k])}</b><i>${k.toUpperCase()}</i></div>`).join('');
  view.innerHTML = `
    <header class="top"><span class="brand">Platinas</span>${nJogos ? `<button class="secall" id="secall">${secClosed().length ? 'Expandir tudo' : 'Recolher tudo'}</button>` : ''}</header>
    <section class="profile"><div class="plat-big" role="img" aria-label="${nPlat} platinas">${cupSvg('', 'var(--plat)')}</div>
      <div><h1>Minha coleção</h1><small>${nJogos} ${nJogos === 1 ? 'jogo' : 'jogos'} · ${fmt(nTrof)} troféus</small></div></section>
    <section class="totals" aria-label="Troféus por grau">${totais}</section>
    ${nJogos ? shelves : '<p class="empty">Sua vitrine começa aqui.</p>'}`;
  const act = (el, fn) => { el.onclick = (e) => { e.preventDefault(); fn(); }; el.onkeydown = (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); fn(); } }; };
  bindSecs();
  countUp();
  arrastaveis(view.querySelectorAll('.shelf-card'));
  // jogo com guia abre a tela dele; os demais abrem direto a lista de trofeus
  view.querySelectorAll('.shelf-card').forEach((c) => act(c, () => (c.dataset.game ? go({ name: 'game', game: c.dataset.game, from: 'vitrine' }) : go({ name: 'trof', game: c.dataset.k, from: 'vitrine' }))));
}

// ---------- Home: abas Guias / Vitrine ----------
const TAB_ICONS = {
  guias: '<path d="M5 4h11a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3z"/><path d="M5 17a3 3 0 0 1 3-3h11M9 8h6"/>',
  mapa: '<path d="M9 4 3.5 6v14L9 18l6 2 5.5-2V4L15 6zM9 4v14M15 6v14"/>',
  vitrine: '<path d="M7 3h10v4a5 5 0 0 1-10 0zM7 5H4v2a3 3 0 0 0 3 3M17 5h3v2a3 3 0 0 1-3 3M12 12v5M8 21h8M10 17h4"/>',
};
function tabbar() {
  let el = $('#tabbar');
  if (route.name !== 'home') { if (el) el.hidden = true; document.body.classList.remove('hastabs'); return; }
  if (!el) { el = document.createElement('nav'); el.id = 'tabbar'; el.setAttribute('aria-label', 'Seções'); document.body.appendChild(el); }
  el.hidden = false;
  document.body.classList.add('hastabs');
  el.innerHTML = [['guias', 'Guias'], ['vitrine', 'Vitrine']].map(([k, t]) =>
    `<button data-tab="${k}"${route.tab === k ? ' class="on" aria-current="page"' : ''}><svg viewBox="0 0 24 24" aria-hidden="true">${TAB_ICONS[k]}</svg><span>${t}</span></button>`).join('');
  el.querySelectorAll('button').forEach((b) => (b.onclick = () => { if (route.tab !== b.dataset.tab) go({ name: 'home', tab: b.dataset.tab }); }));
}
function contCard() {
  const lr = lastRead(), g = lr && guides[lr.id];
  if (!g) return '';
  const s = guideStats(g);
  return `<a class="cont" href="#" data-id="${g.id}"><span class="k">Continuar</span><b>${esc(g.name.replace(/^\d+\s*·\s*/, ''))}</b><span class="sub">${esc(g.game)}${s.t ? ` · ${s.d}/${s.t}` : ''}</span>${s.t ? `<div class="thin"><i style="width:${s.pct}%"></i></div>` : ''}</a>`;
}
function home() {
  if (route.tab === 'vitrine') return vitrine();
  title.textContent = 'Platinas';
  const names = naOrdem('Guias', [...new Set(Object.values(guides).map((g) => g.game).filter(Boolean))], (n) => n);
  const cards = names.map((game) => {
    const gs = Object.values(guides).filter((g) => g.game === game);
    let d = 0, t = 0;
    gs.forEach((g) => { const s = guideStats(g); d += s.d; t += s.t; });
    const pp = psnOf(game), st = pp ? null : trophyStats(game), hd = pp ? contaTrof(pp) : st;
    const cap = coverImg(game);
    const art = cap || `<div class="ini" style="--h:${hue(game)}"><b>${initials(game)}</b></div>`;
    const tr = hd ? `<span class="tr">${cupSvg('', 'var(--plat)')}${hd.done}/${hd.total} troféus${hd.plat ? ' · platina' : ''}</span>` : '';
    return `<a class="gcard" href="#" data-game="${esc(game)}" data-k="${esc(game)}" data-nome="${esc(game)}"><div class="gart${cap ? '' : ' no-art'}">${art}</div><div class="gmeta"><b>${esc(game)}</b><span>${gs.length} ${gs.length === 1 ? 'guia' : 'guias'} · ${d}/${t} itens</span>${t ? `<div class="thin"><i style="width:${Math.round((d / t) * 100)}%"></i></div>` : ''}${tr}</div><span class="ch" aria-hidden="true">›</span></a>`;
  }).join('');
  view.innerHTML = `<header class="top"><span class="brand">Platinas</span></header>${contCard()}${cards ? `<div class="gcards" data-sec="Guias">${cards}</div>` : '<p class="empty">Nenhum guia ainda.</p>'}<button class="guardar-link" id="guardar">${syncMsg || 'Guardar progresso'}</button>`;
  $('#guardar').onclick = guardar;
  const c = view.querySelector('.cont');
  if (c) c.onclick = (e) => { e.preventDefault(); go({ name: 'read', id: c.dataset.id, from: 'guias' }); };
  arrastaveis(view.querySelectorAll('.gcard'));
  view.querySelectorAll('.gcard').forEach((a) => (a.onclick = (e) => { e.preventDefault(); go({ name: 'game', game: a.dataset.game, from: 'guias' }); }));
}

function gameView() {
  const game = route.game;
  title.textContent = game;
  const gs = Object.values(guides).filter((g) => g.game === game).sort((a, b) => a.name.localeCompare(b.name, 'pt'));
  const st = trophyStats(game);
  if (st) { const i = gs.findIndex((g) => g.id === st.guideId); gs.unshift(...gs.splice(i, 1)); }
  const t = themeOf(game), cap = coverImg(game);
  const bgUrl = COVER[t] ? `style="background-image:url('${COVER[t]}')"` : '';
  const art = cap || `<div class="ini" style="--h:${hue(game)}"><b>${initials(game)}</b></div>`;
  const pp = psnOf(game), hd = pp ? contaTrof(pp) : st;
  const sub = hd ? `${cupSvg('cup' + (hd.plat ? ' on' : ''), 'var(--plat)')}<span>${hd.done} / ${hd.total} troféus</span>` : `<span>${gs.length} ${gs.length === 1 ? 'guia' : 'guias'}</span>`;
  const lista = gs.map((g) => {
    const s = guideStats(g), trof = st && g.id === st.guideId;
    return `<a class="guide${trof ? ' trof' : ''}" href="#" data-id="${g.id}">${trof ? cupSvg('cup', 'var(--plat)') : ''}<span class="n">${esc(g.name.replace(/^\d+\s*·\s*/, ''))}</span>${s.t ? `<span class="c">${s.d}/${s.t}</span>` : ''}<span class="ch" aria-hidden="true">›</span></a>`;
  }).join('');
  view.innerHTML = `
    <div class="hero"><div class="bg" ${bgUrl}></div>
      <button class="back" id="vback" aria-label="Voltar">${BACK_SVG}</button>
      <div class="art${cap ? '' : ' no-art'}">${art}</div>
      <div class="meta"><h1>${esc(game)}</h1><div class="row">${sub}</div></div></div>
    ${MAPAS[game] ? `<nav class="guides"><a class="guide mapa" href="#" id="vmapa"><svg viewBox="0 0 24 24" aria-hidden="true">${TAB_ICONS.mapa}</svg><span class="n">Mapa interativo</span><span class="ch" aria-hidden="true">›</span></a></nav>` : ''}
    ${pp && !SEM_LISTA.includes(pp.name) ? `<nav class="guides"><a class="guide mapa" href="#" id="vtrof">${cupSvg('cup', 'var(--plat)')}<span class="n">Meus troféus</span><span class="c">${hd.done}/${hd.total}</span><span class="ch" aria-hidden="true">›</span></a></nav>` : ''}
    <h2>Guias</h2>
    ${gs.length ? `<nav class="guides">${lista}</nav>` : '<p class="empty">Pasta vazia.</p>'}`;
  $('#vback').onclick = () => go({ name: 'home', tab: route.from });
  if ($('#vmapa')) $('#vmapa').onclick = (e) => { e.preventDefault(); go({ name: 'map', game, from: route.from }); };
  if ($('#vtrof')) $('#vtrof').onclick = (e) => { e.preventDefault(); go({ name: 'trof', game: pp.name, volta: game, from: route.from }); };
  view.querySelectorAll('.guide[data-id]').forEach((c) => (c.onclick = (e) => { e.preventDefault(); go({ name: 'read', id: c.dataset.id, from: route.from }); }));
}

// ---------- Lista de trofeus de um jogo da Vitrine ----------
// data/trofeus.json (tools/build_psn_trofeus.py): { nome na PSN: [[grupo, [[id, nome, descricao, grau p/g/s/b ou '', icone]]]] }; o 1o grupo e o jogo base.
// O que o usuario conquistou ele marca aqui. Fica em meta 'mapfound-trofeus-<jogo>' = { id: 1 }, o mesmo formato dos mapas, e por isso
// sincroniza junto. Com platina o jogo base ja vem conquistado (com 100% na PSN, tudo); se ele desmarcar um desses, guarda '-id'.
let trofeus = null, marcas = {};
const SEM_LISTA = ['Grand Theft Auto VI', 'Patapon 1 + 2 Replay']; // o guia de trofeus deles ja e a lista para marcar
const chaveTrof = (nome) => 'mapfound-trofeus-' + semAcento(nome).replace(/[^a-z0-9]/g, '');
const leMarcas = async () => { const m = await all('meta'); marcas = Object.fromEntries(Object.entries(m).filter(([k]) => k.startsWith('mapfound-trofeus-'))); };
const leTrofeus = async () => { if (!trofeus) try { const r = await fetch('data/trofeus.json'); if (r.ok) trofeus = await r.json(); } catch { /* sem rede e sem copia */ } return trofeus; };
const jaVem = (p, i) => p.earned === p.total || (p.plat && i === 0);
const temTrof = (p, i, id) => { const m = marcas[chaveTrof(p.name)] || {}; return !!m[id] || (jaVem(p, i) && !m['-' + id]); };
// numeros do jogo: os da PSN, ou os marcados aqui quando ja passaram deles
function contaTrof(p) {
  let n = 0, plat = p.plat;
  (trofeus?.[p.name] || []).forEach(([, l], i) => l.forEach((t) => { if (temTrof(p, i, t[0])) { n++; if (t[3] === 'p') plat = true; } }));
  return { marcados: n, done: Math.min(p.total, Math.max(p.earned, n)), total: p.total, plat };
}
let filaMarca = Promise.resolve();
const marcaTrof = (p, pares) => (filaMarca = filaMarca.then(async () => { // pares: [[grupo, id, conquistado]]
  const k = chaveTrof(p.name), cur = (await get('meta', k)) || {};
  pares.forEach(([i, id, sim]) => {
    delete cur[id]; delete cur['-' + id];
    if (sim !== jaVem(p, i)) cur[(sim ? '' : '-') + id] = 1;
  });
  await put('meta', k, cur); marcas[k] = cur;
}).catch(() => {})); // put ja avisa quando nao salva
async function trofView() {
  const aqui = route, p = (psn || []).find((x) => x.name === route.game);
  if (!p) return go({ name: 'home', tab: 'vitrine' }, true);
  const nome = p.name, jogo = route.volta || nome;
  title.textContent = jogo;
  const wk = wikiCache().m?.[nome], cap = coverImg(jogo);
  const capa = cap || (wk ? `<img alt="" src="${wk}">` : `<img class="psnimg" alt="" src="${psnCover(p)}">`);
  view.innerHTML = `
    <div class="hero"><div class="bg" style="background-image:url('${esc(COVER[themeOf(jogo)] || wk || psnCover(p))}')"></div>
      <button class="back" id="vback" aria-label="Voltar">${BACK_SVG}</button>
      <div class="art">${capa}</div>
      <div class="meta"><h1>${esc(jogo)}</h1><div class="row" id="trofn"></div></div></div>
    <div id="trofs"><p class="empty">Carregando troféus…</p></div>`;
  $('#vback').onclick = () => go(route.volta ? { name: 'game', game: route.volta, from: route.from } : { name: 'home', tab: 'vitrine' });
  const topo = () => { const c = contaTrof(p); $('#trofn').innerHTML = `${cupSvg('cup' + (c.plat ? ' on' : ''), 'var(--plat)')}<span>${c.done} / ${c.total} troféus</span>`; return c; };
  topo();
  await leTrofeus();
  if (route !== aqui || !$('#trofs')) return;
  const l = trofeus && trofeus[nome];
  if (!l) { $('#trofs').innerHTML = `<p class="empty">${trofeus ? 'Lista deste jogo ainda não cadastrada.' : 'Sem conexão. Abra de novo quando a internet voltar.'}</p>`; return; }
  const G = { p: 'Platina', g: 'Ouro', s: 'Prata', b: 'Bronze' }, COR = { p: 'plat', g: 'gold', s: 'silver', b: 'bronze' };
  const url = (ic) => (ic.startsWith('s:') ? `https://cdn.cloudflare.steamstatic.com/steamcommunity/public/images/apps/${ic.slice(2)}.jpg` : ic);
  const soma = l.reduce((a, [, ts]) => a + ts.length, 0);
  const aviso = soma < p.total ? `Faltam ${p.total - soma} troféus de atualizações nesta lista.` : soma > p.total ? 'As expansões seguem a lista do PC e podem ter itens a mais.' : '';
  $('#trofs').innerHTML = `<p class="trofdica" id="trofdica"></p>${l.map(([g, ts], i) => `
    <h2 class="tgr"><span>${esc(g)}</span><button class="todos" data-g="${i}">Marcar todos</button><em></em></h2>
    <ul class="trofs" data-g="${i}">${ts.map(([id, n, d, k, ic]) => `<li><button class="tr1" role="checkbox" data-id="${esc(id)}">${ic ? `<span class="tic"><img alt="" src="${esc(url(ic))}" loading="lazy" decoding="async" onerror="this.remove()"></span>` : k === 'p' ? `<span class="tic taca">${cupSvg('', 'var(--plat)')}</span>` : ''}<span class="tx"><b>${esc(n)}</b><span>${esc(d)}</span></span>${k && (ic || k !== 'p') ? `<span class="tg" role="img" aria-label="${G[k]}">${cupSvg('', `var(--${COR[k]})`)}</span>` : ''}<span class="tok" aria-hidden="true"></span></button></li>`).join('')}</ul>`).join('')}${aviso ? `<p class="trofdica">${aviso}</p>` : ''}`;
  const pinta = () => {
    if (route !== aqui || !$('#trofdica')) return;
    view.querySelectorAll('ul.trofs').forEach((u) => {
      const i = +u.dataset.g; let n = 0;
      u.querySelectorAll('.tr1').forEach((b) => { const s = temTrof(p, i, b.dataset.id); n += s; b.classList.toggle('falta', !s); b.setAttribute('aria-checked', s); });
      const h = u.previousElementSibling, t = l[i][1].length;
      h.querySelector('em').textContent = `${n}/${t}`; h.querySelector('.todos').hidden = n === t;
    });
    const c = topo();
    $('#trofdica').textContent = c.marcados < Math.min(p.earned, soma) ? `Toque nos que você já conquistou. Na PSN são ${p.earned}; aqui estão marcados ${c.marcados}.` : c.marcados ? '' : 'Toque nos que você já conquistou.';
  };
  pinta();
  const muda = async (pares, msg) => {
    const antes = pares.map(([i, id]) => [i, id, temTrof(p, i, id)]);
    await marcaTrof(p, pares); pinta();
    toast(msg, async () => { await marcaTrof(p, antes); pinta(); });
  };
  view.querySelectorAll('.tr1').forEach((b) => (b.onclick = () => {
    const i = +b.closest('ul').dataset.g, sim = !temTrof(p, i, b.dataset.id);
    muda([[i, b.dataset.id, sim]], (sim ? 'Conquistado: ' : 'Desmarcado: ') + b.querySelector('b').textContent.slice(0, 40));
  }));
  view.querySelectorAll('.todos').forEach((b) => (b.onclick = () => {
    const i = +b.dataset.g, f = l[i][1].filter((t) => !temTrof(p, i, t[0]));
    muda(f.map((t) => [i, t[0], true]), `Marcados ${f.length} troféus`);
  }));
}

// ---------- Editor ----------
function edit() {
  const g = guides[route.id];
  title.textContent = g ? 'Editar guia' : 'Novo guia';
  const raw = g ? toText(g.tree, g.notes, progress[g.id]?.done) : '';
  view.innerHTML = `
    <input id="name" placeholder="Nome do guia" value="${esc(g?.name || '')}">
    <textarea id="text" placeholder="# Seção&#10;## Subseção&#10;- item riscável&#10;> detalhe do item">${esc(raw)}</textarea>
    <p class="hint"># ## ### = grupos (recolhidos). "- " = item. "> " = detalhe do item acima. Dá para editar sem perder o progresso se a ordem dos itens não mudar.</p>
    <div class="row"><button class="primary" id="save">Salvar</button>${g ? '<button class="danger" id="del">Excluir</button>' : ''}</div>`;
  $('#save').onclick = async () => {
    const p = parse($('#text').value);
    if (!p.total) return alert('Guia vazio.');
    const rec = g || { id: uid(), game: route.game || 'Sem jogo' };
    Object.assign(rec, { name: $('#name').value.trim() || 'Sem nome', tree: p.tree, notes: p.notes, total: p.total });
    if (rec.id.startsWith('lib-')) rec.edited = true; // edicao do usuario nao e sobrescrita por novas versoes do guia
    guides[rec.id] = rec;
    // o texto traz [x] nos itens feitos: ele manda, assim inserir/apagar itens nao desloca as marcacoes
    progress[rec.id] = { done: p.done, open: progress[rec.id]?.open || {} };
    await saveGuide(rec); await saveProgress(rec.id);
    buildLinks();
    go({ name: 'read', id: rec.id });
  };
  if (g) $('#del').onclick = async () => {
    if (!confirm('Excluir este guia?')) return;
    await del('guides', g.id); await del('progress', g.id);
    if (g.id.startsWith('lib-')) await put('meta', 'libSkip', [...((await get('meta', 'libSkip')) || []), g.id]);
    delete guides[g.id]; delete progress[g.id];
    go({ name: 'game', game: g.game });
  };
}

// ---------- Leitor ----------
function read() {
  const g = guides[route.id];
  if (!g) return go({ name: 'home' });
  const pr = (progress[g.id] ||= { done: {}, open: {} });
  title.textContent = g.name;
  try { localStorage.setItem('lastRead', JSON.stringify({ id: g.id })); } catch { /* sem storage */ }
  actions.innerHTML = `<button class="ib" id="srch" title="Buscar" aria-label="Buscar">${svg('search')}</button><button class="ib" id="hide" title="Ocultar feitos" aria-label="Ocultar feitos">${svg('eye')}</button><button class="ib" id="clr" title="Limpar seleção" aria-label="Limpar seleção">${svg('trash')}</button><button class="ib" id="ed" title="Editar" aria-label="Editar">${svg('edit')}</button>`;
  $('#ed').onclick = () => go({ name: 'edit', id: g.id });
  // Limpar selecao: desmarca todos os itens deste guia (e os ligados em outros guias). Grupos abertos continuam.
  $('#clr').onclick = async () => {
    const ns = Object.keys(pr.done);
    if (!ns.length) return alert('Nada marcado neste guia.');
    if (!confirm(`Limpar a seleção de "${g.name}"? Isso desmarca ${ns.length} item(ns)` + (Object.keys(linkAdj).some((k) => k.startsWith(g.id + ':')) ? ' e os itens ligados em outros guias.' : '.'))) return;
    pr.done = {};
    await saveProgress(g.id);
    for (const n of ns) await propagate(g.id, n, false);
    render();
  };
  // Feitos continuam visiveis (so riscados). "Ocultar feitos" e opcional e comeca desligado a cada abertura.
  view.classList.remove('hidedone');
  // Ordem das cartas por poder (so exibicao: a ordem do arquivo e as marcacoes nao mudam). desc -> asc -> guia.
  const hasPower = (nodes) => nodes.some((x) => (x.g ? hasPower(x.c) : x.p));
  const SORTS = ['desc', 'asc', 'orig'];
  const SORT_LABEL = { desc: 'Poder: maior primeiro', asc: 'Poder: menor primeiro', orig: 'Ordem original do guia' };
  let sortMode = 'desc';
  try { const v = localStorage.getItem('sort:' + g.id); if (SORTS.includes(v)) sortMode = v; } catch { /* sem storage */ }
  if (hasPower(g.tree)) {
    $('#srch').insertAdjacentHTML('afterend', `<button class="ib${sortMode === 'orig' ? '' : ' on'}" id="sortb" title="${SORT_LABEL[sortMode]}" aria-label="Ordenar por poder">${svg('sort')}</button>`);
    $('#sortb').onclick = () => {
      sortMode = SORTS[(SORTS.indexOf(sortMode) + 1) % SORTS.length];
      try { localStorage.setItem('sort:' + g.id, sortMode); } catch { /* sem storage */ }
      render();
    };
  }
  $('#hide').onclick = () => {
    const on = view.classList.toggle('hidedone');
    $('#hide').innerHTML = svg(on ? 'eyeoff' : 'eye');
    $('#hide').title = $('#hide').ariaLabel = on ? 'Mostrar feitos' : 'Ocultar feitos';
    $('#hide').classList.toggle('on', on);
    view.querySelectorAll('.item.just').forEach((x) => x.classList.remove('just'));
  };

  view.innerHTML = '<div id="sbar" hidden><input id="q" type="search" placeholder="Buscar neste guia (nome, texto, carta, facção…)" autocomplete="off"><div id="qinfo" class="hint"></div></div><div id="results" hidden></div><div id="links"><details id="about" class="about" hidden><summary>Sobre este guia</summary><div id="aboutbody"></div></details></div><div id="tree"></div>';
  // Atalhos para guias ligados (ex.: guia principal <-> Cartas de Gwent): abrir e limpar so os itens ligados.
  const linked = {};
  Object.keys(linkAdj).filter((k) => k.startsWith(g.id + ':')).forEach((k) =>
    linkAdj[k].forEach((t) => { const tg = t.slice(0, t.lastIndexOf(':')); if (guides[tg]) (linked[tg] ||= []).push(k.slice(g.id.length + 1)); }));
  const chipsHtml = Object.keys(linked).map((tg) => `<div class="linkbar"><button class="chip" data-open="${esc(tg)}" title="Abrir ${esc(guides[tg].name)}">${svg('open')} ${esc(guides[tg].name)}</button><button class="ib danger" data-clear="${esc(tg)}" title="Limpar só os itens ligados a este guia" aria-label="Limpar só os itens ligados">${svg('xcircle')}</button></div>`).join('');
  $('#links').insertAdjacentHTML('beforeend', `<button class="ib" id="collapse" title="Recolher tudo" aria-label="Recolher tudo">${svg('collapse')}</button>`);
  $('#collapse').onclick = async () => {
    pr.open = {};
    await saveProgress(g.id);
    render();
    window.scrollTo(0, 0);
  };
  const clearLinked = (b) => async () => {
    const ns = linked[b.dataset.clear].filter((n) => pr.done[n]);
    if (!ns.length) return alert('Nenhum desses itens está marcado.');
    if (!confirm(`Desmarcar ${ns.length} item(ns) ligados a "${guides[b.dataset.clear].name}" (aqui e lá)? O resto deste guia não muda.`)) return;
    for (const n of ns) delete pr.done[n];
    await saveProgress(g.id);
    for (const n of ns) await propagate(g.id, n, false);
    render();
  };
  const tree = $('#tree');
  const noteHtml = (d) => d.map((x) => `<p>${esc(x)}</p>`).join('');
  // Introducao e atalhos de guias ligados ficam recolhidos em "Sobre este guia".
  if (g.notes?.length || chipsHtml) {
    $('#aboutbody').innerHTML = (g.notes?.length ? `<div class="note">${noteHtml(g.notes)}</div>` : '') + (chipsHtml ? `<div class="chips">${chipsHtml}</div>` : '');
    $('#about').hidden = false;
  }
  $('#links').querySelectorAll('[data-open]').forEach((b) => (b.onclick = () => go({ name: 'read', id: b.dataset.open })));
  $('#links').querySelectorAll('[data-clear]').forEach((b) => (b.onclick = clearLinked(b)));

  const summary = () => {
    const s = guideStats(g);
    $('#hbar').innerHTML = `<div class="sumrow"><span>${esc(g.game)}</span><span><b>${s.pct}%</b> · ${s.d}/${s.t}</span></div>${bar(s.pct)}`;
  };
  const refreshCounts = () => {
    tree.querySelectorAll('[data-gid]').forEach((el) => {
      const [d, t] = count(el._node, pr.done);
      const gh = el.querySelector(':scope > .gh');
      gh.querySelector('.cnt').textContent = `${d}/${t}`;
      const p = pctOf(d, t);
      gh.querySelector('.gbar i').style.width = p + '%';
      el.classList.toggle('complete', t > 0 && d === t);
    });
    summary();
  };

  const itemEl = (it) => {
    const el = document.createElement('div');
    el.className = 'item' + (pr.done[it.n] ? ' done' : '') + ((it.t || []).some((t) => /perd/i.test(t)) ? ' missable' : '');
    el.dataset.n = it.n;
    const hasD = it.d && it.d.length;
    const img = it.i ? `<img class="thumb" loading="lazy" crossorigin="anonymous" alt="" src="${esc(it.i)}">` : '';
    const thumb = it.i ? `<div class="tw">${img}${it.p ? `<b class="pow" title="Poder">${esc(it.p)}</b>` : ''}</div>` : `<span class="ico">${it.ico || itemIcon(it.x)}</span>`;
    const meta = (it.t || it.c2) ? `<div class="meta">${(it.t || []).map((t) => `<span class="tag${tagCls(t)}">${esc(t)}</span>`).join('')}${it.c2 ? `<span class="tag copy">cópia ${esc(it.c2)}</span>` : ''}</div>` : '';
    el.innerHTML = `<span class="box" role="checkbox" tabindex="0" aria-checked="${!!pr.done[it.n]}" aria-label="${esc(it.x.slice(0, 80))}"></span>${thumb}<div class="txt"><div class="ttl">${esc(it.x)}</div>${meta}${hasD ? '<div class="detail" hidden>' + noteHtml(it.d) + '</div>' : ''}</div>${hasD ? '<span class="more">ⓘ</span>' : ''}`;
    el.querySelector('.box').onclick = () => {
      if (pr.done[it.n]) delete pr.done[it.n]; else pr.done[it.n] = 1;
      el.classList.toggle('done', !!pr.done[it.n]);
      el.querySelector('.box').setAttribute('aria-checked', !!pr.done[it.n]);
      el.classList.add('just'); // nao some na hora, mesmo com "Ocultar feitos" ligado
      saveProgress(g.id); refreshCounts();
      propagate(g.id, it.n, !!pr.done[it.n]);
      toast((pr.done[it.n] ? 'Marcado: ' : 'Desmarcado: ') + it.x.slice(0, 40), () => el.querySelector('.box').onclick());
    };
    el.querySelector('.box').onkeydown = (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); e.currentTarget.onclick(); } };
    const im = el.querySelector('.thumb');
    if (im) im.onclick = () => {
      const big = el.classList.toggle('bigimg');
      im.src = big ? it.i.replace('/scale-to-width-down/200', '/scale-to-width-down/480') : it.i;
    };
    if (hasD) el.querySelectorAll('.txt, .more').forEach((x) => (x.onclick = () => { const dt = el.querySelector('.detail'); dt.hidden = !dt.hidden; }));
    return el;
  };

  // Itens seguidos com o mesmo "@grp" sao copias da mesma carta: uma linha, um quadradinho por copia.
  const cardEl = (members) => {
    const first = members[0];
    const el = document.createElement('div');
    el.className = 'item cardrow';
    el.dataset.n = first.n;
    const baseTitle = first.x.replace(/\s*\((\d+|cópia \d+)\)$/, '');
    const hasInfo = members.some((m) => m.d && m.d.length);
    const detail = members.map((m, i) => (m.d || []).length
      ? `<div class="dcopy">${members.length > 1 ? `<b>Cópia ${i + 1}:</b> ` : ''}${(m.d).map((x) => esc(x)).join('<br>')}</div>` : '').join('');
    el.innerHTML = `<div class="tw"><img class="thumb" loading="lazy" crossorigin="anonymous" alt="" src="${esc(first.i || '')}">${first.p ? `<b class="pow" title="Poder">${esc(first.p)}</b>` : ''}</div>
      <div class="txt"><div class="ttl">${esc(baseTitle)}</div>
      <div class="meta">${(first.t || []).map((t) => `<span class="tag">${esc(t)}</span>`).join('')}</div>
      <div class="sqrow"><span class="sqs"></span><span class="owned"></span></div>
      ${hasInfo ? `<div class="detail" hidden>${detail}</div>` : ''}</div>${hasInfo ? '<span class="more">ⓘ</span>' : ''}`;
    if (!first.i) el.querySelector('.tw').innerHTML = `<span class="ico">${itemIcon(first.x)}</span>`;
    const sqs = el.querySelector('.sqs'), owned = el.querySelector('.owned');
    const paint = () => {
      const d = members.filter((m) => pr.done[m.n]).length;
      owned.textContent = `${d}/${members.length}${members.length > 1 ? ' cópias' : ''}`;
      el.classList.toggle('done', d === members.length);
      el.classList.toggle('partial', d > 0 && d < members.length);
    };
    members.forEach((m, i) => {
      const b = document.createElement('button');
      b.className = 'sq' + (pr.done[m.n] ? ' on' : '');
      b.textContent = i + 1;
      b.title = `Cópia ${i + 1}`;
      b.onclick = (ev) => {
        ev.stopPropagation();
        if (pr.done[m.n]) delete pr.done[m.n]; else pr.done[m.n] = 1;
        b.classList.toggle('on', !!pr.done[m.n]);
        saveProgress(g.id); paint(); refreshCounts();
        propagate(g.id, m.n, !!pr.done[m.n]);
      };
      sqs.appendChild(b);
    });
    paint();
    const im = el.querySelector('.thumb');
    if (im) im.onclick = () => {
      const big = el.classList.toggle('bigimg');
      im.src = big ? first.i.replace('/scale-to-width-down/200', '/scale-to-width-down/480') : first.i;
    };
    if (hasInfo) el.querySelectorAll('.txt .ttl, .more').forEach((x) => (x.onclick = () => { const dt = el.querySelector('.detail'); dt.hidden = !dt.hidden; }));
    return el;
  };
  const appendNodes = (parent, nodes, depth) => {
    // 1) monta as entradas: grupos, cartas (copias juntas) e itens soltos
    const entries = [];
    for (let i = 0; i < nodes.length; i++) {
      const c = nodes[i];
      if (c.g) { entries.push({ g: c }); continue; }
      if (c.grp) {
        const run = [c];
        while (nodes[i + 1] && !nodes[i + 1].g && nodes[i + 1].grp === c.grp) run.push(nodes[++i]);
        entries.push({ card: run });
      } else entries.push({ it: c });
    }
    // 2) ordena as cartas por poder (sem poder: no fim; empate: pelo nome), mantendo grupos e itens onde estao
    if (sortMode !== 'orig') {
      const slots = entries.map((e, i) => (e.card ? i : -1)).filter((i) => i >= 0);
      const cards = slots.map((i) => entries[i]);
      const pw = (e) => (e.card[0].p ? parseInt(e.card[0].p, 10) : null);
      cards.sort((a, b) => {
        const pa = pw(a), pb = pw(b);
        if (pa === null || pb === null) return pa === pb ? 0 : pa === null ? 1 : -1;
        return pa !== pb ? (sortMode === 'desc' ? pb - pa : pa - pb) : 0;
      });
      slots.forEach((i, k) => { entries[i] = cards[k]; });
    }
    entries.forEach((e) => parent.appendChild(e.g ? groupEl(e.g, depth) : e.card ? cardEl(e.card) : itemEl(e.it)));
  };

  const groupEl = (node, depth) => {
    const el = document.createElement('section');
    el.className = 'group d' + Math.min(depth, 3);
    el.dataset.gid = node.id;
    el._node = node;
    const [d, t] = count(node, pr.done);
    el.innerHTML = `<div class="gh" role="button" tabindex="0" aria-expanded="false"><div class="gtop"><span class="chev">▸</span><span class="ico">${groupIcon(node.x, depth)}</span><span class="gt">${esc(node.x)}</span><span class="tick">✔</span><span class="cnt">${d}/${t}</span><button class="gall" title="Marcar ou desmarcar o grupo todo" aria-label="Marcar ou desmarcar o grupo todo">✓</button></div><div class="gbar"><i style="width:${pctOf(d, t)}%"></i></div></div><div class="gb" hidden></div>`;
    const body = el.querySelector('.gb');
    const open = (state) => {
      body.hidden = !state;
      el.classList.toggle('open', state);
      el.querySelector('.gh').setAttribute('aria-expanded', state);
      if (state) fill();
      if (state) pr.open[node.id] = 1; else delete pr.open[node.id];
    };
    let filled = false;
    const fill = () => {
      if (filled) return;
      filled = true;
      if (node.d?.length) body.insertAdjacentHTML('beforeend', `<div class="note">${noteHtml(node.d)}</div>`);
      appendNodes(body, node.c, depth + 1);
    };
    el.querySelector('.gh').onclick = () => { open(body.hidden); saveProgress(g.id); };
    el.querySelector('.gh').onkeydown = (e) => { if (e.target === e.currentTarget && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); e.currentTarget.onclick(); } };
    el.querySelector('.gall').onclick = async (ev) => {
      ev.stopPropagation();
      const ns = [];
      const walk = (xs) => xs.forEach((x) => (x.g ? walk(x.c) : ns.push(x.n)));
      walk(node.c);
      if (!ns.length) return;
      const all = ns.every((n) => pr.done[n]);
      if (ns.length > 40 && !confirm(`${all ? 'Desmarcar' : 'Marcar'} ${ns.length} itens de "${node.x}"?`)) return;
      const antes = ns.filter((n) => pr.done[n]);
      for (const n of ns) { if (all) delete pr.done[n]; else pr.done[n] = 1; }
      await saveProgress(g.id);
      for (const n of ns) await propagate(g.id, n, !all);
      const y = window.scrollY; read(); window.scrollTo(0, y);
      toast(`${all ? 'Desmarcados' : 'Marcados'} ${ns.length} itens`, async () => {
        for (const n of ns) { if (antes.includes(n)) pr.done[n] = 1; else delete pr.done[n]; }
        await saveProgress(g.id);
        for (const n of ns) await propagate(g.id, n, !!pr.done[n]);
        const y2 = window.scrollY; read(); window.scrollTo(0, y2);
      });
    };
    if (pr.open[node.id]) open(true);
    return el;
  };

  // ---- Busca: procura em titulo, detalhe, etiquetas e nome dos grupos, mesmo com os grupos recolhidos ----
  const fold = (t) => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  let flat = null;
  const buildFlat = () => {
    flat = [];
    const walk = (nodes, path) => nodes.forEach((x) => {
      if (x.g) return walk(x.c, [...path, x]);
      flat.push({ it: x, path, hay: fold([x.x, ...(x.d || []), ...(x.t || []), x.c2 || '', ...path.map((p) => p.x)].join(' \n ')) });
    });
    walk(g.tree, []);
  };
  const sbar = $('#sbar'), q = $('#q'), resEl = $('#results');
  const closeSearch = () => {
    sbar.hidden = resEl.hidden = true;
    tree.hidden = false; $('#links').hidden = false;
    q.value = '';
  };
  const runSearch = () => {
    const terms = fold(q.value).split(/\s+/).filter(Boolean);
    if (!terms.length) { resEl.hidden = true; tree.hidden = false; $('#links').hidden = false; $('#qinfo').textContent = ''; return; }
    flat ||= (buildFlat(), flat);
    const hits = flat.filter((f) => terms.every((t) => f.hay.includes(t)));
    tree.hidden = true; $('#links').hidden = true; resEl.hidden = false;
    $('#qinfo').textContent = `${hits.length} resultado(s)` + (hits.length > 100 ? ' (mostrando 100)' : '');
    resEl.innerHTML = '';
    hits.slice(0, 100).forEach((f) => {
      const wrap = document.createElement('div');
      wrap.className = 'hit';
      const el = itemEl(f.it);
      const where = f.path.map((p) => p.x).join(' › ');
      const inTitle = terms.every((t) => fold(f.it.x).includes(t));
      const snip = !inTitle && (f.it.d || []).find((l) => terms.some((t) => fold(l).includes(t)));
      wrap.innerHTML = `<div class="where">${esc(where)}</div>`;
      wrap.appendChild(el);
      if (snip) el.querySelector('.txt').insertAdjacentHTML('beforeend', `<div class="snip">${esc(snip.length > 140 ? snip.slice(0, 140) + '…' : snip)}</div>`);
      const go2 = document.createElement('button');
      go2.className = 'chip'; go2.textContent = 'Ir ao item ↘';
      go2.onclick = async () => {
        f.path.forEach((p) => (pr.open[p.id] = 1));
        await saveProgress(g.id);
        go({ name: 'read', id: g.id, jump: f.it.n });
      };
      wrap.appendChild(go2);
      resEl.appendChild(wrap);
    });
  };
  $('#srch').onclick = () => {
    if (sbar.hidden) { sbar.hidden = false; q.focus(); } else closeSearch();
  };
  let timer;
  q.oninput = () => { clearTimeout(timer); timer = setTimeout(runSearch, 150); };
  q.onkeydown = (e) => { if (e.key === 'Escape') closeSearch(); };

  appendNodes(tree, g.tree, 1);
  if (route.jump != null) {
    const target = tree.querySelector(`.item[data-n="${route.jump}"]`) || [...tree.querySelectorAll('.cardrow')].find((r) => r.querySelector('.sq'));
    if (target) { target.scrollIntoView({ block: 'center' }); target.classList.add('flash'); }
    delete route.jump;
  }
  refreshCounts();
}

// ---------- Guardar progresso: um codigo de texto com tudo que foi marcado (guias e mapas) ----------
// Serve para trocar de icone/aparelho sem perder nada. PLATINAS1 = gzip, PLATINAS0 = sem compressao; ambos em base64.
// Restaurar so soma marcacoes. Excecao: guia intocado de app recem-instalado fica identico ao do codigo.
const b64 = (u8) => { let s = ''; for (let i = 0; i < u8.length; i += 8192) s += String.fromCharCode(...u8.subarray(i, i + 8192)); return btoa(s); };
const viaStream = async (u8, st) => new Uint8Array(await new Response(new Blob([u8]).stream().pipeThrough(st)).arrayBuffer());
async function gerarCodigo() {
  const { o: atual, meta } = await estadoAtual(), o = { v: 1, t: Date.now(), ...atual, skip: meta.libSkip || [] };
  const u8 = new TextEncoder().encode(JSON.stringify(o));
  if (window.CompressionStream) { try { return { o, txt: 'PLATINAS1:' + b64(await viaStream(u8, new CompressionStream('gzip'))) + ':FIM' }; } catch { /* sem suporte */ } }
  return { o, txt: 'PLATINAS0:' + b64(u8) + ':FIM' };
}
// Tolera o que apps de notas fazem com o texto: espacos e caracteres invisiveis, virar link (%2B), perder o comeco ou o "FIM".
// Codigo realmente cortado ou alterado continua recusado (o gzip confere tamanho e soma).
async function lerCodigo(txt) {
  let t = String(txt);
  if (/%(2[BF]|3[AD])/i.test(t)) t = t.replace(/%(2[BF]|3[AD])/gi, (x) => decodeURIComponent(x));
  t = t.replace(/[\s\p{Cf}\p{Cc}]+/gu, '');
  const m = /PLATINAS([01]):?/i.exec(t), i = m ? m.index + m[0].length : t.search(/H4sI|eyJ2Ijox/);
  const detalhe = `Recebi ${fmt(t.length)} caracteres, ${/:FIM/i.test(t) ? 'com' : 'sem'} o FIM.`;
  if (i < 0) throw new Error(`Não achei um código do Platinas aqui. ${detalhe}`);
  const corpo = /^[A-Za-z0-9+/]*/.exec(t.slice(i))[0], gz = m ? m[1] === '1' : corpo.startsWith('H4sI');
  if (gz && !window.DecompressionStream) throw new Error('Este iPhone não abre o código compactado. Atualize o iOS ou me avise.');
  try {
    let u8 = Uint8Array.from(atob(corpo), (c) => c.charCodeAt(0));
    if (gz) u8 = await viaStream(u8, new DecompressionStream('gzip'));
    const o = JSON.parse(new TextDecoder().decode(u8));
    if (o.v !== 1 || !o.p || !o.m) throw 0;
    return o;
  } catch { throw new Error(`O código chegou incompleto ou alterado. ${detalhe} Copie a nota inteira de novo.`); }
}
const contaCodigo = (o) => ({ guias: Object.values(o.p).reduce((s, k) => s + k.length, 0), mapa: Object.values(o.m).reduce((s, k) => s + k.length, 0) });
async function restaurarCodigo(o) {
  // copia de seguranca do que havia antes, no proprio aparelho
  const meta = await all('meta');
  await put('meta', 'antesRestaurar', { t: Date.now(), progress: await all('progress'), mapas: Object.fromEntries(Object.entries(meta).filter(([k]) => k.startsWith('mapfound-'))) });
  const inicial = meta.inicial || {};
  for (const [id, g] of Object.entries(o.g || {})) if (!guides[id]?.edited) { guides[id] = g; await saveGuide(g); }
  const soOk = {};
  for (const [id, ks] of Object.entries(o.p)) {
    const g = guides[id]; if (!g) continue;
    const pr = (progress[id] ||= { done: {}, open: {} }), quer = new Set(ks);
    const intocado = inicial[id] && Object.keys(pr.done).sort().join() === [...inicial[id]].sort().join();
    if (intocado) pr.done = {};
    itemKeys(g.tree).forEach((k, n) => { if (quer.has(k)) pr.done[n] = 1; });
    await saveProgress(id); soOk[id] = 1;
  }
  for (const [k, ids] of Object.entries(o.m)) {
    if (!k.startsWith('mapfound-')) continue;
    const cur = (await get('meta', k)) || {};
    ids.forEach((id) => { cur[id] = 1; });
    await put('meta', k, cur);
  }
  Object.values(guides).forEach((g) => g.game && !games.includes(g.game) && games.push(g.game));
  await saveGames(); buildLinks(); await reconcileLinks();
  // confere relendo do banco
  const pr = await all('progress'), mt = await all('meta'); let ok = 0;
  Object.entries(o.p).forEach(([id, ks]) => { if (!soOk[id]) return; const tem = new Set(doneKeys(guides[id].tree, pr[id].done)); ok += ks.filter((k) => tem.has(k)).length; });
  Object.entries(o.m).forEach(([k, ids]) => { ok += ids.filter((id) => mt[k]?.[id]).length; });
  const c = contaCodigo(o);
  return { ok, total: c.guias + c.mapa };
}
async function guardar() {
  const bg = document.createElement('div');
  bg.className = 'sheet-bg';
  bg.innerHTML = `<div class="sheet guardar" role="dialog" aria-modal="true" aria-label="Guardar progresso"><h3>Guardar progresso</h3>
    <p id="gdres">Preparando…</p>
    <button id="gdshare" class="primary" disabled>Salvar no Notas</button><button id="gdcopy" disabled>Copiar código</button>
    <h3>Restaurar</h3><button id="gdcolar">Colar código</button>
    <p id="gdmsg" role="status"></p><button id="gdok" class="primary" hidden></button>
    <textarea id="gdtxt" placeholder="Ou cole aqui" aria-label="Código do progresso" autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false"></textarea><button class="cancel">Fechar</button></div>`;
  const q = (s) => bg.querySelector(s), close = () => bg.remove();
  bg.onclick = (e) => { if (e.target === bg) close(); };
  bg.onkeydown = (e) => { if (e.key === 'Escape') close(); };
  q('.cancel').onclick = close;
  document.body.appendChild(bg);
  const plural = (o) => { const c = contaCodigo(o); return `${fmt(c.guias)} itens dos guias e ${fmt(c.mapa)} do mapa`; };
  let lido = null, vez = 0;
  q('#gdtxt').oninput = async (e) => {
    const v = e.target.value.trim(), eu = ++vez, b = q('#gdok');
    b.hidden = true; lido = null; q('#gdmsg').textContent = '';
    if (!v) return;
    try {
      const o = await lerCodigo(v); if (eu !== vez) return;
      lido = o; q('#gdmsg').textContent = `Código de ${new Date(o.t).toLocaleString('pt-BR', { dateStyle: 'short', timeStyle: 'short' })}: ${plural(o)}.`;
      b.textContent = 'Restaurar'; b.hidden = false;
      q('#gdtxt').blur(); b.scrollIntoView({ block: 'center' }); // fecha o teclado, que cobriria o botao
    } catch (err) { if (eu === vez) q('#gdmsg').textContent = err.message; }
  };
  q('#gdcolar').onclick = async () => {
    try {
      const v = await navigator.clipboard.readText();
      if (!v.trim()) { q('#gdmsg').textContent = 'Nada copiado. Copie o código no Notas primeiro.'; return; }
      q('#gdtxt').value = v; q('#gdtxt').oninput({ target: q('#gdtxt') });
    } catch { q('#gdmsg').textContent = 'O iPhone não deixou colar por aqui. Segure o dedo no campo abaixo e toque em Colar.'; }
  };
  q('#gdok').onclick = async (e) => {
    if (!lido) return;
    e.target.disabled = true;
    try {
      const r = await restaurarCodigo(lido);
      q('#gdmsg').textContent = r.ok === r.total ? `✓ Tudo restaurado e conferido: ${fmt(r.ok)} de ${fmt(r.total)}.` : `Atenção: ${fmt(r.ok)} de ${fmt(r.total)} restaurados. Não apague o app antigo.`;
      e.target.hidden = true; if (route.name === 'home') render(); await preparar();
    } catch { q('#gdmsg').textContent = 'Não foi possível restaurar. Não apague o app antigo.'; }
    e.target.disabled = false;
  };
  const preparar = async () => { try {
    const { o, txt } = await gerarCodigo();
    q('#gdres').textContent = `${plural(o)}. Guarde o código em um lugar seguro, como o Notas.`;
    const copia = async () => { try { await navigator.clipboard.writeText(txt); toast('Código copiado.'); } catch { q('#gdtxt').value = txt; q('#gdtxt').select(); q('#gdmsg').textContent = 'Copie o texto selecionado acima.'; } };
    q('#gdcopy').onclick = copia; q('#gdcopy').disabled = false;
    if (navigator.share) { q('#gdshare').onclick = () => navigator.share({ text: txt }).catch((err) => { if (err.name !== 'AbortError') copia(); }); q('#gdshare').disabled = false; } else q('#gdshare').hidden = true;
  } catch { q('#gdres').textContent = 'Não foi possível gerar o código.'; q('#gdshare').disabled = q('#gdcopy').disabled = true; } };
  await preparar();
}

// ---------- Mapa do jogo: abre so pela tela do proprio jogo ----------
// Dados em data/mapa-<chave>.json; jogos com varias regioes tem um arquivo por regiao. Ver map.js.
const MAPAS = {
  'Tainted Grail: The Fall of Avalon': { dados: 'avalon', regioes: [['Guampas', 'avalon-guampas'], ['Fortaleza', 'avalon-fortaleza'], ['Guampas (lista)', 'avalon-guampas-lista'], ['Sanatório Insular', 'avalon-sanatorio'], ['Cuanacht', 'avalon-cuanacht'], ['Espadas Abandonadas', 'avalon-espadas'], ['Sarras', 'avalon-sarras']] },
  'GTA VI': { dados: 'gta6' },
  'The Witcher 3': { dados: 'witcher3', regioes: [['Pomar Branco', 'witcher3-white_orchard'], ['Velen e Novigrad', 'witcher3-velen'], ['Skellige', 'witcher3-skellige'], ['Kaer Morhen', 'witcher3-kaer_morhen'], ['Toussaint', 'witcher3-toussaint'], ['Terra dos mil contos', 'witcher3-mil_contos'], ['Ilha da Neblina', 'witcher3-ilha_neblina'], ['Palácio de Vizíma', 'witcher3-vizima']] },
};
const loadScript = (src) => new Promise((ok, fail) => {
  const s = document.createElement('script');
  s.src = src; s.onload = ok; s.onerror = () => { s.remove(); fail(new Error(src)); };
  document.head.appendChild(s);
});
async function mapView() {
  const game = route.game, m = MAPAS[game], aqui = route, voltar = () => go({ name: 'game', game, from: aqui.from });
  title.textContent = 'Mapa';
  if (!m) return voltar();
  view.innerHTML = '<p class="empty maploading">Carregando mapa…</p>';
  try {
    if (!document.querySelector('link[href^="vendor/leaflet"]')) { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = 'vendor/leaflet/leaflet.css'; document.head.prepend(l); }
    if (!window.L) await loadScript('vendor/leaflet/leaflet.js');
    if (!window.mapaStart) await loadScript('map.js');
    if (route === aqui) await window.mapaStart(view, m.dados, voltar, m.regioes);
  } catch {
    if (route !== aqui) return;
    view.innerHTML = '<div class="maperr"><b>Não foi possível abrir o mapa.</b><span>Verifique a conexão e tente de novo.</span><button class="primary" id="maprety">Tentar de novo</button><button id="mapsai">Voltar</button></div>';
    $('#maprety').onclick = render; $('#mapsai').onclick = voltar;
  }
}
init();
// Atualizacao: checa nova versao ao abrir e ao voltar para o app; recarrega uma vez quando a nova assume.
if ('serviceWorker' in navigator) {
  navigator.serviceWorker.register('sw.js').then((reg) => {
    const chk = () => reg.update().catch(() => {});
    document.addEventListener('visibilitychange', () => { if (!document.hidden) chk(); });
    setInterval(chk, 30 * 60 * 1000);
  });
  let had = !!navigator.serviceWorker.controller, reloaded = false;
  navigator.serviceWorker.addEventListener('controllerchange', () => {
    if (!had) { had = true; return; } // primeira instalacao: nada a recarregar
    if (reloaded) return;
    reloaded = true;
    location.reload();
  });
}
