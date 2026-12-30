#!/usr/bin/env python3
"""Gera data/mapa-gta6.json a partir do Open GTA 6 Map e baixa os pinos originais.

Fonte: https://gta6.fbritoferreira.com (https://github.com/fbritoferreira/gta6), licenca CC BY 4.0.
Mudancas: so os campos usados, textos em PT-BR do proprio projeto, categorias = tipo + subtipo.
Os ids dos locais sao os da fonte: as marcacoes do usuario sao guardadas por id, nunca os altere.
Rode na raiz do repositorio: python3 tools/build_mapa_gta6.py && python3 tools/icones_gta6.py /tmp/pinos_gta6
"""
import collections, json, os, re, urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = 'https://gta6.fbritoferreira.com'
PADRAO = {'flamingo', 'card', 'waink', 'underwater', 'streetart', 'stunt', 'magazine', 'meditation'}


def get(path):
    req = urllib.request.Request(BASE + '/' + path, headers={'User-Agent': 'PlatinasPersonal/1.0'})
    return urllib.request.urlopen(req, timeout=60).read()


def js(path):
    return json.loads(get(path))


def texto(d):
    """'Texto; Rotulo: valor; ...' vira paragrafo + lista."""
    partes = re.split(r';\s+(?=[A-ZÀ-Ú][^;:.]{1,39}:\s)', d.strip())
    return '\n'.join([partes[0]] + ['- ' + re.sub(r'^([^:]+):', r'**\1:**', p) for p in partes[1:]])


def main():
    cat, locs, pt, pins = js('data/categories.json'), js('data/locations.json'), js('data/l10n-pt-BR.json'), set(js('icons/pins/index.json'))
    kinds = {k['key']: k for k in cat['kinds']}
    por = collections.defaultdict(list)
    for l in locs:
        por[(l['kind'], l['type'])].append(l)
    cats, groups, saida, usados = {}, [], [], set()
    for k in cat['kinds']:
        subs = sorted((t for (kk, t) in por if kk == k['key']), key=lambda t: -len(por[(k['key'], t)]))
        if not subs:
            continue
        ids = []
        for t in subs:
            cid = k['key'] + '-' + re.sub(r'[^a-z0-9]+', '-', t.lower()).strip('-')  # estavel: os filtros salvos usam este id
            assert cid not in cats
            lst = por[(k['key'], t)]
            pre = collections.Counter(re.sub(r'-\d+$', '', l['id']) for l in lst).most_common(1)[0][0]
            pin = pre if pre in pins else 'collectible-card' if k['key'] == 'card' else None
            if pin:
                usados.add(pin)
            nome = pt['types'].get(t, t) if len(subs) > 1 else pt['kinds'].get(k['key'], k['name'])
            cats[cid] = {'t': nome, 'en': t, 'c': k['colour'], 'e': k['icon'], **({'p': pin} if pin else {})}
            ids.append(cid)
            for l in lst:
                d = pt['items'].get(l['id'], {}).get('d') or l.get('description') or ''
                if l.get('edition') == 'ultimate':
                    d += '\n- **Só na Ultimate Edition**'
                shot = l.get('screenshot') or ''
                saida.append([l['id'], cid, round(-l['y'], 3), round(l['x'], 3), pt['names'].get(l['name'], l['name']), texto(d) if d else '',
                              shot.replace('screenshots/', '') if re.fullmatch(r'screenshots/[\w.-]+', shot) else ''])
        groups.append({'id': k['key'], 's': k['group'], 't': pt['kinds'].get(k['key'], k['name']), 'c': ids, **({'d': 1} if k['key'] in PADRAO else {})})
    out = {
        'nome': 'Leonida', 'fonte': 'Mapa: Rockstar Games, via gta6map.city', 'url': 'https://gta6map.city/map/full/',
        'fonte2': 'Locais: Open GTA 6 Map (CC BY 4.0)', 'url2': 'https://github.com/fbritoferreira/gta6',
        'tiles': 'mapas/gta6/{z}/{y},{x}.webp', 'limTiles': [[-788.125, 183.875], [-187.875, 610.625]], 'fotos': BASE + '/screenshots/', 'pins': 'icons/mapa/gta6/',
        'minZoom': 0, 'maxZoom': 7, 'nativeZoom': 4, 'foco': 5, 'fundo': '#2f90b0', 'limites': [[-820, 120], [-170, 690]], 'inicio': [-455, 505, 2],
        'sections': [{'id': g, 't': pt['groups'].get(g, g)} for g in cat['groups']], 'groups': groups, 'cats': cats, 'locs': saida,
    }
    assert len(saida) == len({l[0] for l in saida}) == len(locs)
    json.dump(out, open('data/mapa-gta6.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    os.makedirs('/tmp/pinos_gta6', exist_ok=True)  # originais: entrada de tools/icones_gta6.py, que deve rodar em seguida

    def baixa(p):
        open('/tmp/pinos_gta6/%s.webp' % p, 'wb').write(get('icons/pins/%s.webp' % p))
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(baixa, usados))
    print(len(saida), 'locais;', len(cats), 'categorias;', len(groups), 'grupos;', len(usados), 'pinos; sem pino:',
          [c['en'] for c in cats.values() if 'p' not in c][:60])


if __name__ == '__main__':
    main()
