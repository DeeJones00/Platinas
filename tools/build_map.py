#!/usr/bin/env python3
"""Gera data/leonida.json (mapa de Leonida) a partir da pagina publica do MapGenie.

Uso pessoal. Le a pagina e a API publica de dados do mapa, traduz os nomes de
categorias para PT-BR e grava um JSON compacto. Rode: python3 tools/build_map.py
"""
import json, re, sys, urllib.request

BASE = 'https://mapgenie.io/grand-theft-auto-6/maps/leonida'
UA = {'User-Agent': 'Mozilla/5.0 (personal PWA data build)'}


def get(url, extra=None):
    h = dict(UA); h.update(extra or {})
    return urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=60).read().decode()


def var(html, name):
    i = html.index(name + ' = ') + len(name) + 3
    return json.JSONDecoder().raw_decode(html[i:])[0]


SECTION = {'Locations': 'Locais', 'Collections': 'Colecionáveis', 'Activities': 'Atividades'}
GROUP = {
    'Points of Interest': 'Pontos de interesse', 'Robberies': 'Assaltos', 'Vehicles': 'Veículos', 'Style': 'Estilo',
    'Food & Drink': 'Comida e bebida', 'Standout Vehicles': 'Veículos de destaque', 'Exploration': 'Exploração',
    "Kenton's Treasures": 'Tesouros de Kenton', 'Collectible Cards': 'Cartas colecionáveis', 'WAiNK Locations': 'Locais WAiNK',
    'AHOL Street Art - Geographies of Trash': 'Arte de rua AHOL - Geografias do Lixo', 'Sports': 'Esportes',
    'Activities': 'Atividades', 'Stunts': 'Acrobacias', 'Racing': 'Corridas', 'Illegal Operations': 'Operações ilegais',
}
CAT = {
    'ATM': 'Caixa eletrônico', 'Gym': 'Academia', 'Club': 'Clube', 'Ammu-Nation': 'Ammu-Nation', 'Bank': 'Banco', 'Big Bank': 'Banco grande',
    'Payday Loans': 'Empréstimo consignado', 'Low-End Jewelry Store': 'Joalheria simples', 'High-End Jewelry Store': 'Joalheria de luxo',
    'Pawn Shop': 'Casa de penhores', 'ATM (Towable)': 'Caixa eletrônico (rebocável)', 'Convenience Store': 'Loja de conveniência',
    'Fast Food': 'Fast food', 'Liquor Store': 'Loja de bebidas', 'Contact': 'Contato', 'Safe': 'Cofre', 'Kitty Litter Lab': 'Laboratório Kitty Litter',
    "Pay 'N' Spray": "Pay 'N' Spray", 'Mod Shop': 'Oficina de customização', 'Gas Station': 'Posto de gasolina', 'Car Wash': 'Lava-rápido',
    'Electric Charger': 'Carregador elétrico', 'Bus Stop': 'Ponto de ônibus', 'Train Station': 'Estação de trem', 'Ferry Terminal': 'Terminal de balsa',
    'Rental Vehicle': 'Veículo para aluguel', 'Purchasable Garage': 'Garagem à venda', 'Garage': 'Garagem', 'Rare Vehicle': 'Veículo raro',
    'Randy Vehicle': 'Veículo do Randy', 'Moses Vehicle': 'Veículo do Moses', "Wyman's Untowables": 'Intocáveis do Wyman',
    'Casual & Street': 'Casual e streetwear', 'Sportswear': 'Roupa esportiva', 'Formal': 'Formal', 'Souvenir & Swimwear': 'Souvenir e moda praia',
    'Thrift': 'Brechó', 'Footwear': 'Calçados', 'Hair & Beauty': 'Cabelo e beleza', 'Tattoos': 'Tatuagens', 'Electronics': 'Eletrônicos',
    'Unique Clothing': 'Roupa única', "Jason's Magazine Style": 'Estilo de revista do Jason', "Lucia's Magazine Style": 'Estilo de revista da Lucia',
    'Magazine Tattoo': 'Tatuagem de revista', 'Watch': 'Relógio', 'Cafes & Takeout': 'Cafés e lanchonetes', 'Bar': 'Bar', 'Street Food': 'Comida de rua',
    'Ultra-Luxe': 'Ultraluxo', 'Street Racer': 'Racha de rua', 'Stock Car': 'Stock car', 'Race Bikes': 'Motos de corrida',
    'Demolition Derby': 'Derby de demolição', 'Mudder': 'Atolador', 'Donks': 'Donks', 'Lowriders': 'Lowriders', 'Hot Rods': 'Hot rods',
    'Ripped & Shredded': 'Detonados', 'Retro': 'Retrô', 'All-Terrain': 'Todo-terreno', 'Driveshaft Famous': 'Famosos da Driveshaft',
    'Chopper': 'Chopper', 'Topper': 'Topper', 'Blinged Up': 'Cheios de brilho', 'Girly Pop': 'Girly pop', 'Patriot': 'Patriota',
    'Swamp Style': 'Estilo pântano', 'Leonida Man': 'Homem da Leonida', 'Fine Art': 'Arte fina', 'Law & Order': 'Lei e ordem',
    'Clout Chaser': 'Caçador de fama', 'Pedal Power': 'Força nos pedais', 'Throwback': 'Nostalgia',
    'Underwater Discoveries': 'Descobertas submarinas', 'Meteorite': 'Meteorito', 'Book Swap': 'Troca de livros', 'Unique Weapon Variant': 'Variante de arma única',
    'Cocaine Flamingo': 'Flamingo de cocaína', 'Magazine, Book, or Comic': 'Revista, livro ou HQ', 'Unique Playlist': 'Playlist única', '1010 Mural': 'Mural 1010',
    'Gold Doubloon': 'Dobrão de ouro', 'Shipwreck': 'Naufrágio', "Kenton's Treasure": 'Tesouro de Kenton',
    'Landmark': 'Ponto turístico', 'Curiosity': 'Curiosidade', 'Sculpture': 'Escultura', 'Peewee Billboard': 'Outdoor Peewee', 'NoFlusher Tag': 'Tag NoFlusher',
    'Armchair': 'Poltrona', 'Bucket': 'Balde', 'Chair': 'Cadeira', 'Cone': 'Cone', 'Container': 'Contêiner', 'Fridge': 'Geladeira', 'Mattress': 'Colchão',
    'Pallet': 'Palete', 'Tire': 'Pneu', 'TV': 'TV', 'Wheel': 'Roda',
    'Basketball Hoop': 'Cesta de basquete', 'Golf Course': 'Campo de golfe', 'Mini-Golf Course': 'Minigolfe', 'Pool Table': 'Mesa de sinuca',
    'Meditation Spot': 'Local de meditação', 'Shooting Range': 'Estande de tiro', 'Arcade Machine': 'Fliperama', 'Fishing Hotspot': 'Ponto de pesca',
    'Stunt Jump': 'Salto acrobático', 'Base Jump': 'Base jump', 'Knife Flight': 'Voo da faca', 'Under the Bridge': 'Sob a ponte',
    'Racing Introduction': 'Introdução às corridas', 'Racing Challenge': 'Desafio de corrida', 'Thrillbilly Mud Club': 'Thrillbilly Mud Club',
    'Animal Crackers': 'Animal Crackers', "Hit 'n' Run VC": "Hit 'n' Run VC", 'Hamlet Boone Speedway': 'Hamlet Boone Speedway',
    'Ambrosia Raceway': 'Ambrosia Raceway', 'Gellhorn Raceway': 'Gellhorn Raceway', 'Top Fun Drones': 'Top Fun Drones',
    'Kingfishers': 'Kingfishers', 'Kolt & Associates': 'Kolt & Associates', 'M7': 'M7', 'La Polilla Negra': 'La Polilla Negra',
    'Final Chapter': 'Final Chapter', 'San4San': 'San4San', 'PTT Youngin$': 'PTT Youngin$', 'The Guardia Brothers': 'Irmãos Guardia', 'Criminals': 'Criminosos',
}


def main():
    html = get(BASE)
    md = var(html, 'window.mapData')
    im = var(html, 'window.iconManifest')
    data = json.loads(get('https://mapgenie.io/api/v1/maps/%d/data' % md['map']['id'],
                          {'Accept': 'application/json', 'X-Requested-With': 'XMLHttpRequest', 'Referer': BASE}))
    ts = next(t for t in md['mapConfig']['tile_sets'] if t['id'] == md['mapConfig']['default_tile_set_id'])
    tag = {str(t['id']): t['title'] for t in data['tags']}
    cats, groups = {}, []
    missing = set()
    for g in md['groups']:
        ids = []
        for c in g['categories']:
            if not c.get('visible', True):
                continue
            mk = im['categories'].get(str(c['id']), {}).get('marker') or im['fallback']['marker']
            t = CAT.get(c['title'])
            if t is None:
                missing.add(c['title']); t = c['title']
            cats[c['id']] = {'t': t, 'en': c['title'], 'm': mk}
            ids.append(c['id'])
        groups.append({'id': g['id'], 's': g['section_id'], 't': GROUP.get(g['title'], g['title']), 'c': ids})
    mk = {k: [v['x'], v['y'], v['w'], v['h'], v.get('ratio', 2)] for k, v in im['markers'].items()}
    locs = []
    for l in data['locations']:
        if l['category_id'] not in cats:
            continue
        locs.append([l['id'], l['category_id'], round(float(l['latitude']), 6), round(float(l['longitude']), 6),
                     l['title'], (l['description'] or '').strip(), [tag.get(str(t if not isinstance(t, dict) else t.get('id')), '') for t in l['tags']]])
    out = {
        'src': 'MapGenie', 'url': BASE,
        'tiles': 'https://tiles.mapgenie.io/games/' + ts['pattern'],
        'minZoom': ts['min_zoom'], 'maxZoom': ts['max_zoom'], 'nativeZoom': ts['tiles_max_zoom'],
        'start': [md['mapConfig']['start_lat'], md['mapConfig']['start_lng'], md['mapConfig']['initial_zoom']],
        'atlas': {'url': im['atlas']['url'], 'w': im['atlas']['width'], 'h': im['atlas']['height']},
        'markers': mk, 'sections': [{'id': s['id'], 't': SECTION.get(s['title'], s['title'])} for s in md['sections']],
        'groups': groups, 'cats': cats, 'locs': locs,
    }
    json.dump(out, open('data/leonida.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    print(len(locs), 'locais', len(cats), 'categorias; sem traducao:', sorted(missing))


if __name__ == '__main__':
    sys.exit(main())
