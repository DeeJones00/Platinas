// Progresso do Platinas num unico registro (uso pessoal, sem login). Cloudflare Worker + D1 (binding DB).
// GET  -> {v, d}: versao e dados (v 0 e d null se ainda nao ha nada).
// PUT {v, d} -> grava se v ainda for a versao atual; senao 409 com o estado atual. As ultimas 200 versoes ficam guardadas.
const ORIGEM = 'https://deejones00.github.io', MAX = 900000;
const lista = (o) => o && typeof o === 'object' && !Array.isArray(o) && Object.values(o).every((a) => Array.isArray(a) && a.every((x) => typeof x === 'string'));
export default {
  async fetch(req, env) {
    const h = { 'access-control-allow-origin': ORIGEM, 'access-control-allow-methods': 'GET,PUT', 'access-control-allow-headers': 'content-type', 'access-control-max-age': '86400', 'cache-control': 'no-store', 'content-type': 'application/json' };
    const json = (o, status = 200) => new Response(JSON.stringify(o), { status, headers: h });
    if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers: h });
    const atual = async () => { const r = await env.DB.prepare('SELECT v, d FROM versoes ORDER BY v DESC LIMIT 1').first(); return r ? { v: r.v, d: JSON.parse(r.d) } : { v: 0, d: null }; };
    if (req.method === 'GET') return json(await atual());
    if (req.method !== 'PUT' || req.headers.get('origin') !== ORIGEM) return json({ erro: 'nao permitido' }, 403);
    const txt = await req.text();
    if (txt.length > MAX) return json({ erro: 'grande demais' }, 413);
    let b;
    try { b = JSON.parse(txt); } catch { return json({ erro: 'json' }, 400); }
    if (!Number.isInteger(b?.v) || !lista(b.d?.p) || !lista(b.d?.m) || typeof b.d.g !== 'object') return json({ erro: 'formato' }, 400);
    // a chave primaria (v) impede que dois aparelhos gravem a mesma versao
    const r = await env.DB.prepare('INSERT INTO versoes (v, t, d) SELECT ?1, ?2, ?3 WHERE COALESCE((SELECT MAX(v) FROM versoes), 0) = ?4 ON CONFLICT DO NOTHING').bind(b.v + 1, Date.now(), JSON.stringify(b.d), b.v).run();
    if (!r.meta.changes) return json(await atual(), 409);
    await env.DB.prepare('DELETE FROM versoes WHERE v <= ?1').bind(b.v + 1 - 200).run();
    return json({ v: b.v + 1 });
  },
};
