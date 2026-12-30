#!/usr/bin/env python3
"""Icones do mapa do GTA VI no padrao do mapa do jogo, em icons/mapa/gta6/.

Padrao: quadrado arredondado (lojas rosa, comida e servicos azul-claro, atividades lilas-azulado, casas turquesa), octogono verde
(dinheiro) ou amarelo (gangues), circulo roxo, ou so o desenho com contorno preto (colecionaveis e pontos soltos).
Desenhos: recortados dos pinos do Open GTA 6 Map (CC BY 4.0, modificados) ou feitos aqui em SVG.
Uso: python3 tools/icones_gta6.py <pasta com os pinos originais .webp>   (precisa de cairosvg e opencv)
"""
import io, json, os, sys
import cairosvg, cv2, numpy as np
from PIL import Image
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); DEST = R + '/icons/mapa/gta6'
ROSA, AZUL, LILAS, TURQ, VERDE, AMAR, ROXO, BRANCO, PRETO = '#fcdcd8', '#dbe6fb', '#9fb5f6', '#2ee6cf', '#76db74', '#ffd15c', '#c49bf5', '#ffffff', '#0b0b10'
q, o, c, s = 'quadrado', 'octogono', 'circulo', None
# ---- desenhos proprios, grade 24 x 24; preto = desenho, branco = recorte ----
SVG = {
 'flamingo': '<path d="M10 3.2c2.6-1.6 5.4.2 5.1 3-.2 2-2.6 3-3.4 4.6 3.2-1.6 8-.8 9.3 2.7-2.2 3-6.600 3.900-9.400 3.200-3-.7-4.600-3-3.900-5.500.6-2.300 3.700-3.300 4-5 .1-1-1-1.500-1.800-.8L8.600 6.800 6 7.700 6.900 5z"/><path d="M12.200 16v6M15 16v3l-1.600 1.200" fill="none" stroke="#000" stroke-width="1.500"/>',
 'meditacao': '<circle cx="12" cy="5" r="2.800"/><path d="M9 9h6l2.200 5.200 3 1.200-.7 1.700-4.200-1.300L14.500 13v3.200l6 2c1.300.5 1 2.800-.6 2.800H4.100c-1.600 0-1.900-2.300-.6-2.800l6-2V13l-.8 2.800-4.200 1.300-.7-1.700 3-1.200z"/>',
 'submarino': '<path fill-rule="evenodd" d="M10 6.500a6 6 0 1 0 3.200 11l3.900 3.900 2.300-2.300-3.900-3.900A6 6 0 0 0 10 6.500zm0 2.800a3.200 3.200 0 1 1 0 6.400 3.200 3.200 0 0 1 0-6.400z"/><circle cx="17.500" cy="8" r="2"/><circle cx="14.300" cy="3.800" r="1.500"/><circle cx="20" cy="3.500" r="1.200"/>',
 'alvo': '<path fill-rule="evenodd" d="M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm0 3a7 7 0 1 1 0 14 7 7 0 0 1 0-14z"/><path fill-rule="evenodd" d="M12 7.200a4.800 4.800 0 1 0 0 9.600 4.800 4.800 0 0 0 0-9.600zm0 2.900a1.900 1.900 0 1 1 0 3.800 1.900 1.900 0 0 1 0-3.800z"/>',
 'dobrao': '<path fill-rule="evenodd" d="M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zM7 7.500h5.200a4.500 4.500 0 0 1 0 9H7zm3 2.700v3.600h2a1.800 1.800 0 0 0 0-3.600z"/>',
 'pata': '<ellipse cx="5" cy="11" rx="2.200" ry="2.900"/><ellipse cx="9.300" cy="6" rx="2.300" ry="3.100"/><ellipse cx="14.700" cy="6" rx="2.300" ry="3.100"/><ellipse cx="19" cy="11" rx="2.200" ry="2.900"/><path d="M12 11c3.400 0 6.200 4 6.200 6.800 0 3.600-3.600 3.200-6.200 2.500-2.600.7-6.200 1.100-6.200-2.500C5.800 15 8.600 11 12 11z"/>',
 'navio': '<path d="M2.500 14h19l-2.300 6.500H5.500z"/><path d="M11 2.500h2V13h-2z"/><path d="M14 3.500 20 12.500h-6zM10 6v6.500H5z"/>',
 'colete': '<path d="M6 2.500h3.200c.3 3 5.300 3 5.600 0H18l.8 6 2.200 2.300V20a1.500 1.500 0 0 1-1.500 1.500h-15A1.500 1.500 0 0 1 3 20v-9.200l2.200-2.300z"/><path d="M7 11h10v2.200H7zM7 15.300h10v2.200H7z" fill="#fff"/>',
 'portal': '<path d="M2.500 4H9l3 9 3-9h6.500L14.500 21h-5z"/>',
 'oficina': '<path fill-rule="evenodd" d="m10 1.500 4 0 .6 2.700 2 .9 2.400-1.500 2.800 2.800-1.500 2.400.9 2 2.700.6v4l-2.700.6-.9 2 1.500 2.400-2.800 2.800-2.400-1.500-2 .9-.6 2.700h-4l-.6-2.700-2-.9L5 23.200l-2.800-2.800L3.700 18l-.9-2L.1 15.400v-4l2.700-.6.900-2L2.200 6.400 5 3.600l2.400 1.500 2-.9zM8 7.500 6.300 11.500 5 12.700v5h2.800V16h8.400v1.700H19v-5l-1.300-1.200L16 7.500zm1.400 1.800h5.200l.9 2.400h-7zM8 13a1 1 0 1 1 0 2 1 1 0 0 1 0-2zm8 0a1 1 0 1 1 0 2 1 1 0 0 1 0-2z"/>',
 'celular': '<path fill-rule="evenodd" d="M7.500 1.500h9A1.500 1.500 0 0 1 18 3v18a1.500 1.500 0 0 1-1.500 1.500h-9A1.500 1.500 0 0 1 6 21V3a1.500 1.500 0 0 1 1.500-1.500zM8.200 4.500v12.500h7.600V4.500zm3.800 14a1.300 1.300 0 1 0 0 2.600 1.300 1.300 0 0 0 0-2.600z"/>',
 'talheres': '<path d="M3.500 2.500h2V8h1.300V2.500h2V8h1.300V2.500h2v7a4 4 0 0 1-2.500 3.300V21.500H6V12.800A4 4 0 0 1 3.500 9.500zM15 2.500c4 .5 5.500 5 5.500 11.500H18v7.500h-3z"/>',
 'cafe': '<path fill-rule="evenodd" d="M3 9h14v1.500h1.500a3.700 3.700 0 0 1 0 7.500h-2.200A6 6 0 0 1 11 21.500H9A6 6 0 0 1 3 15.500zm14 3.800v2.900h1.200a1.450 1.450 0 0 0 0-2.900z"/><path d="M6 2.500h2V7H6zM9.200 2.500h2V7h-2zM12.400 2.500h2V7h-2z"/>',
 'estacionar': '<path fill-rule="evenodd" d="M5.500 2.500h8.300a6.300 6.300 0 0 1 0 12.600h-3.900v6.400H5.500zm4.400 4v4.700h3.600a2.350 2.350 0 0 0 0-4.700z"/>',
 'cidade': '<path fill-rule="evenodd" d="M2 21.500V10h6V2.500h8.500V8H22v13.500zM10.200 5v2h1.700V5zm2.900 0v2h1.700V5zm-2.900 4v2h1.700V9zm2.900 0v2h1.700V9zm-2.900 4v2h1.700v-2zm2.900 0v2h1.700v-2zM4.200 12.500v2H6v-2zm0 4v2H6v-2zm14-6v2H20v-2zm0 4v2H20v-2z"/>',
 'pilula': '<g transform="rotate(-45 12 12)"><path fill-rule="evenodd" d="M6.500 6.500h11a5.500 5.500 0 0 1 0 11h-11a5.500 5.500 0 0 1 0-11zm6.200 2.200v6.600h4.600a3.300 3.300 0 0 0 0-6.600z"/></g>',
 'balsa': '<path d="M2 15h20l-2.500 5.500H5z"/><path fill-rule="evenodd" d="M5 9.500h3V6h2V2.500h3V6h3v3.500h3V14H5zm2.300 1.500v1.700H9V11zm3.700 0v1.700h1.700V11zm3.700 0v1.700h1.700V11z"/>',
 'missao': '<path fill-rule="evenodd" d="M12 1.500a8 8 0 0 0-8 8c0 5.200 5.600 8.500 8 13 2.400-4.500 8-7.800 8-13a8 8 0 0 0-8-8zm-1.500 3.500h3v6.200h-3zm0 7.600h3v2.700h-3z"/>',
 'evento': '<path fill-rule="evenodd" d="M12 1.500a10.500 10.500 0 1 0 0 21 10.500 10.500 0 0 0 0-21zM10.300 5.500h3.400l-.5 8.500h-2.400zM12 15.300a1.900 1.900 0 1 1 0 3.800 1.900 1.900 0 0 1 0-3.800z"/>',
 'cofre': '<path fill-rule="evenodd" d="M2 2h20v20H2zm3 3v14h14V5zm2 2h10v10H7z"/><path d="M8.500 8.500 15.500 15.500M15.500 8.500 8.500 15.500" stroke="#fff" stroke-width="1.600"/><circle cx="12" cy="12" r="1.900" fill="#fff"/>',
 'sinuca': '<path fill-rule="evenodd" d="M12 1.500a10.500 10.500 0 1 0 0 21 10.500 10.500 0 0 0 0-21zm0 4.800a5.700 5.700 0 1 1 0 11.400 5.700 5.700 0 0 1 0-11.400z"/><path fill-rule="evenodd" d="M12 7.600a2.300 2.300 0 0 1 1.500 4 2.600 2.600 0 1 1-3 0 2.300 2.300 0 0 1 1.500-4zm0 1.300a1 1 0 1 0 0 2 1 1 0 0 0 0-2zm0 3.400a1.250 1.250 0 1 0 0 2.500 1.250 1.250 0 0 0 0-2.500z"/>',
 'tesouro': '<path fill-rule="evenodd" d="M8 2 21 5l1.500 10L14 22.500 3 19.500 1.500 9zm1 2.800L4.200 9.700l4.300 1.300 5-4.300zm6.500 2.700-4.600 4.200 1.700 7.500 7-6.200zM4 12l1 5.500 5 1.500-1.500-5.600z"/>',
}
# chave do pino: (desenho, forma, cor). Desenho = nome em SVG ou (pino original, tom do desenho nele)
B, P, A, V, L = 'branco', 'preto', 'amarelo', 'verde', 'lilas'
def lote(forma, cor, tom, nomes): return {n: ((n, tom), forma, cor) for n in nomes.split()}
I = {
 **lote(q, ROSA, P, 'ammu-nation clothing footwear haircut tattoo electronics pay-n-spray'), 'mod-shop': ('oficina', q, ROSA), 'phone': ('celular', q, ROSA),
 **lote(q, AZUL, P, 'bar convenience-store liquor-store gas-station car-wash'), **lote(q, AZUL, B, 'ev-charger street-food'),
 'food': ('talheres', q, AZUL), 'cafe': ('cafe', q, AZUL), 'parking': ('estacionar', q, AZUL), 'car-dealership': (('vehicle-spawn', B), q, AZUL),
 'vehicle-rental': (('vehicle-rental', B), q, AZUL), 'public-transport': (('public-transport', P), q, AZUL),
 **lote(q, LILAS, P, 'gym golf mini-golf race drone-race nightclub'), 'car-meet': (('car-meet', B), q, LILAS), 'cinema': (('cinema', A), q, LILAS), 'shooting-range': ('alvo', q, LILAS),
 **lote(q, TURQ, P, 'safehouse garage'),
 **lote(o, VERDE, P, 'bank payday-loan smash-n-grab'), 'fence': (('fence', P), o, VERDE), 'gang-operation': (('gang-operation', P), o, AMAR),
 'kitty-litter-lab': ('pilula', c, ROXO), 'meditation': ('meditacao', c, ROXO), 'side-mission': ('missao', s, ROXO),
 'fishing': (('fishing', L), s, ROXO), 'hunting': (('hunting', B), s, ROXO), 'shipwreck': ('navio', s, ROXO), 'meteorite': (('meteorite', B), s, ROXO), 'bret': ('alvo', s, ROXO), 'animal': ('pata', s, ROXO),
 **lote(s, BRANCO, B, 'arcade base-jump basketball book-swap bus-stop helipad knife-flight message-bottle mural playlist stunt-jump under-the-bridge vehicle-spawn atm'),
 'magazine': (('book-swap', B), s, BRANCO), 'comics': (('book-swap', B), s, AMAR), 'marina': ('balsa', s, BRANCO), 'landmark': (('mural', B), s, AZUL), 'city': ('cidade', s, BRANCO), 'portal': ('portal', s, LILAS), 'underwater': ('submarino', s, BRANCO),
 **{'waink-' + n: (('waink-sculpture', B), s, BRANCO) for n in ('sculpture', 'landmark', 'curiosity')}, 'waink-noflusher': (('waink-noflusher', P), s, VERDE),
 'towable-atm': (('towable-atm', V), s, VERDE), 'ahol-street-art': (('ahol-street-art', P), s, VERDE),
 'collectible-card': (('collectible-card', A), s, AMAR), 'vehicle-request': (('vehicle-request', A), s, AMAR), 'standout-vehicle': (('vehicle-request', A), s, AMAR), 'wyman-car': (('wyman-car', B), s, ROXO),
 'hidden-package': (('hidden-package', A), s, AMAR), 'weapon-spawn': (('weapon-spawn', A), s, BRANCO), 'unique-weapon': (('weapon-spawn', A), s, AMAR), 'armor': ('colete', s, LILAS),
 'yellow-loot-box': (('yellow-loot-box', P), s, AMAR), 'luxury-watch': (('luxury-watch', P), s, AMAR), 'doubloon': ('dobrao', s, AMAR), 'scoop-container': (('scoop-container', P), s, '#ff9a3c'),
 'flamingo': ('flamingo', s, '#ff7fb6'), 'clothing-pickup': (('clothing', P), s, BRANCO), 'easter-egg': (('easter-egg', P), s, ROXO),
 'police-station': (('police-station', B), q, '#5a9bff'), 'fire-station': (('fire-station', B), q, '#ff6b62'), 'hospital': (('hospital', 'vermelho'), q, BRANCO), 'random-event': ('evento', s, '#ff6fa5'), 'safe': ('cofre', s, BRANCO), 'pool': ('sinuca', s, BRANCO), 'treasure': ('tesouro', s, AMAR),
}
# categorias que ainda nao tinham pino
CATS = {'flamingo-cocaine-flamingo': 'flamingo', 'magazine-lucia-s-magazine-style': 'magazine', 'magazine-jason-s-magazine-style': 'magazine', 'magazine-comics': 'comics', 'meditation-meditation-spot': 'meditation', 'underwater-underwater-discovery': 'underwater', 'bret-target-deck': 'bret', 'doubloon-doubloon': 'doubloon', 'clothing-clothing-pickups': 'clothing-pickup', 'other-side-mission': 'side-mission', 'other-vice-city-portal': 'portal', 'other-animal-spawn': 'animal', 'other-car-dealership': 'car-dealership', 'other-shipwreck': 'shipwreck', 'other-armor-spawn': 'armor', 'other-clothing-souvenir': 'clothing', 'other-clothing-sportswear': 'clothing', 'basejump-parachuting': 'base-jump', 'weapon-unique-weapon': 'unique-weapon', 'shop-mod-shop': 'mod-shop', 'shop-phone-store': 'phone', 'food-caf-and-takeout': 'cafe', 'food-food-and-drink': 'food', 'food-cafe-takeout': 'cafe', 'transport-parking-garage': 'parking', 'building-city-town': 'city', 'vehicle-standout-vehicle': 'standout-vehicle'}
K = 384  # tamanho de trabalho; sai em 96
def rgb(h): return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], 'float32')
def svg(corpo, n=K): return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">{corpo}</svg>'.encode(), output_width=n, output_height=n))).convert('RGBA')
def mascara(d):
    if isinstance(d, str):
        a = np.asarray(svg(SVG[d])).astype('float32'); m = a[..., 3] / 255 * (1 - a[..., 0] / 255)
    else:
        a = np.asarray(Image.open(f'{sys.argv[1]}/{d[0]}.webp').convert('RGBA')).astype('float32'); h, w = a.shape[:2]
        x = a[..., :3]; r, g, b = x[..., 0], x[..., 1], x[..., 2]; mx, mn = x.max(2), x.min(2)
        m = {B: mn / 255, P: 1 - mx / 255, A: np.minimum(r, g) / 255 * (r > b + 40), V: g / 255 * (g > r + 25), L: b / 255 * (b > 120), 'vermelho': r / 255 * (r > g + 70)}[d[1]] * (a[..., 3] / 255)
        lo = {B: .55, P: .55}.get(d[1], .3); m = np.clip((m - lo) / (.95 - lo if d[1] in (B, P) else .3), 0, 1)
        yy, xx = np.mgrid[0:h, 0:w]; cx, cy = 28, 27.5
        dentro = (abs(xx - cx) < 20.5) & (abs(yy - cy) < 20.5) & (abs(xx - cx) + abs(yy - cy) < 33); m = m * dentro
        if d[0] == 'fence': m[(yy < 21) & (xx > 37)] = 0  # selo de cifrao
        # tira restos da borda do pino
        n, lb, st, _ = cv2.connectedComponentsWithStats((m > .4).astype('uint8'))
        for i in range(1, n):
            if st[i][4] < 5: m[lb == i] = 0
        m = cv2.GaussianBlur(cv2.resize(m.astype('float32'), None, fx=8, fy=8, interpolation=cv2.INTER_CUBIC), (0, 0), 2.2); m = np.clip((m - .5) * 5 + .5, 0, 1)
    ys, xs = np.where(m > .3); return m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
def poe(m, lado):
    f = lado / max(m.shape); m = cv2.resize(m, (max(1, round(m.shape[1] * f)), max(1, round(m.shape[0] * f))), interpolation=cv2.INTER_AREA if f < 1 else cv2.INTER_CUBIC).clip(0, 1)
    t = np.zeros((K, K), 'float32'); y, x = (K - m.shape[0]) // 2, (K - m.shape[1]) // 2; t[y:y + m.shape[0], x:x + m.shape[1]] = m; return t
FORMAS = {q: '<rect x="{0}" y="{0}" width="{1}" height="{1}" rx="{2}"/>', c: '<circle cx="12" cy="12" r="{3}"/>', o: '<path d="M{4} {0}H{5}L{6} {4}V{5}L{5} {6}H{4}L{0} {5}V{4}z" stroke="#000" stroke-width="1" stroke-linejoin="round"/>'}
def forma(f, rec):
    e = .6 + rec + (.5 if f == o else 0); return np.asarray(svg(FORMAS[f].format(e, 24 - 2 * e, 5.6 - rec, 11.4 - rec, 7.300, 16.700, 24 - e)))[..., 3].astype('float32') / 255
def junta(cam):
    cor = np.zeros((K, K, 3), 'float32'); al = np.zeros((K, K), 'float32')
    for m, h in cam:
        n = m + al * (1 - m); cor = np.where(n[..., None] > 0, (rgb(h) * m[..., None] + cor * (al * (1 - m))[..., None]) / np.maximum(n, 1e-6)[..., None], cor); al = n
    return Image.fromarray(np.dstack([cor, al * 255]).round().clip(0, 255).astype('uint8'), 'RGBA')
def dilata(m, r): return cv2.GaussianBlur(cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))), (0, 0), 1.5)
def faz(d, f, cor):
    if f: return junta([(forma(f, 0), PRETO), (forma(f, 1.35), cor), (poe(mascara(d), 238 if f == q else 222), '#e5383b' if isinstance(d, tuple) and d[1] == 'vermelho' else PRETO)])
    m = poe(mascara(d), 322); return junta([(dilata(m, 26), PRETO), (m, cor)])
if __name__ == '__main__':
    os.makedirs(DEST, exist_ok=True); prontos = {}
    for n, v in I.items(): prontos[n] = faz(*v)
    j = R + '/data/mapa-gta6.json'; D = json.load(open(j)); locs = json.dumps(D['locs'])
    for k, p in CATS.items(): D['cats'][k]['p'] = p
    usados = {v.get('p') for v in D['cats'].values()} - {None}; print('faltam', usados - set(prontos), 'sobram', set(prontos) - usados, 'sem pino', [k for k, v in D['cats'].items() if not v.get('p')])
    assert usados <= set(prontos) and json.dumps(D['locs']) == locs
    D['centro'] = True; D['fonte2'] = 'Locais e ícones: Open GTA 6 Map (CC BY 4.0, ícones adaptados)'
    json.dump(D, open(j, 'w'), ensure_ascii=False, separators=(',', ':'))
    for f in os.listdir(DEST):
        if f[:-5] not in usados: os.remove(f'{DEST}/{f}')
    for n in usados: prontos[n].resize((96, 96), Image.LANCZOS).save(f'{DEST}/{n}.webp', 'WEBP', quality=90, method=6)
