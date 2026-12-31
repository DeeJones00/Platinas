#!/usr/bin/env python3
"""Gera data/trofeus.json: a lista de trofeus dos jogos da Vitrine (nome em ingles, descricao curta, grau e icone).

Uso: build_psn_trofeus.py PASTA_CACHE   (a pasta guarda o que ja foi baixado: steam.json, pp.json, vgt.json e w/*.txt)
Fontes: guias do PowerPyx (lista da PSN, com grau), API publica da Steam (nome, descricao, icone, grupo de DLC)
wikis da Fandom (grau) e VGTimes (lista de PS4/PS5, com grau e icone: vgt.json). Nada aqui diz o que o usuario conquistou: isso ele marca no app.
Cada trofeu leva um id fixo: as marcacoes salvas dependem dele, entao NUNCA mudar um id ja publicado.
"""
import json, os, re, sys, unicodedata

W = sys.argv[1]
AQUI = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
PSN = json.load(open(os.path.join(AQUI, 'data/psn.json')))
STEAM = json.load(open(W + '/steam.json'))
PP = json.load(open(W + '/pp.json'))  # {jogo: [[[nome, desc, grau, icone]...] por guia]}
VGT = json.load(open(W + '/vgt.json'))  # {jogo: [[grupo, [[nome, desc, grau, icone]...]]...]}, o 1o grupo e o jogo base
SAIDA = os.path.join(AQUI, 'data/trofeus.json')


def nz(s):
    s = unicodedata.normalize('NFD', s.lower().replace('&', 'and'))
    return re.sub(r'[^a-z0-9]', '', ''.join(c for c in s if not unicodedata.combining(c)))


def wiki(*nomes):
    return '\n'.join(open(f'{W}/w/{n}.txt').read() for n in nomes)


def limpa(s):
    s = re.sub(r'<ref.*?(</ref>|/>)|<!--.*?-->|<[^>]+>', ' ', s, flags=re.S)
    s = re.sub(r'\[\[(?:[^\]|]*\|)?([^\]]*)\]\]', r'\1', s)
    s = re.sub(r'\{\{linkable\|([^}|]*)[^}]*\}\}', r'\1', s, flags=re.I)
    s = re.sub(r"\{\{[^}]*\}\}|'{2,}", '', s)
    return re.sub(r'\s+', ' ', s).strip()


GRAU = {'platinum': 'p', 'gold': 'g', 'silver': 's', 'bronze': 'b'}


def graus(txt, nomes, antes=False):
    """Grau de cada nome no texto: a primeira palavra de grau entre o nome e o nome seguinte (ou logo antes dele)."""
    plano, pos = '', []
    for i, c in enumerate(txt):
        n = nz(c)
        plano += n
        pos += [i] * len(n)
    marcos = []
    for n in nomes:
        k = nz(n)
        rx = re.compile(r'(?:^|[|!\n=\[\']|name=)\s*(?:\'\'+|"|\[\[)?\s*' + r'[^A-Za-z0-9\n|]*'.join(map(re.escape, re.findall(r'[A-Za-z0-9]+', n))) + r'[^A-Za-z0-9\n]{0,6}\s*(?:\(|\||\n|=|\'|\]|!|&|$)', re.I) if len(k) > 1 else None
        m = rx.search(txt) if rx and re.findall(r'[A-Za-z0-9]+', n) else None
        if m:
            marcos.append((m.start(), n))
    marcos.sort()
    r = {}
    for j, (i, n) in enumerate(marcos):
        fim = marcos[j + 1][0] if j + 1 < len(marcos) else i + 700
        trecho = txt[max(0, i - 160):i] if antes else txt[i + len(n):min(fim + 3, i + 1500)]
        g = re.findall(r'\b(platinum|gold|silver|bronze)\b', re.sub(r'\[\[File:' + re.escape(n), '', trecho), re.I)
        if g:
            r[n] = GRAU[g[-1 if antes else 0].lower()]
    return r


def steam(n, a=1, b=999, grupo=None):
    s = STEAM[n]
    return [[x['localized_name'].strip(), x['localized_desc'].strip(), '', f"s:{s['app']}/{x['icon'][:-4]}"]
            for i, x in enumerate(s['l'], 1) if a <= i <= b and (grupo is None or x['groupid'] == grupo)]


def pp(n, i=0):
    return [list(t) for t in PP[n][i]]


def resto(n, *grupos):
    """O que a Steam tem e os outros grupos nao."""
    ja = {nz(t[0]) for g in grupos for t in g}
    return [t for t in steam(n) if nz(t[0]) not in ja]


def so(l, *nomes):
    k = {nz(n) for n in nomes}
    return [t for t in l if nz(t[0]) in k]


def sem(l, *nomes):
    k = {nz(n) for n in nomes}
    return [t for t in l if nz(t[0]) not in k]


PLAT = lambda nome='Platina', d='Obtain all other base game trophies.': [[nome, d, 'p', '']]
BASE, J = 'Jogo base', {}

# ---- guia do PowerPyx cobre o jogo inteiro
for n in ['A Plague Tale: Innocence', 'Black Myth: Wukong', 'Clair Obscur: Expedition 33', "Demon's Souls", 'Far Cry 3: Classic Edition', 'God of War', 'Hades', 'Hell is Us',
          "Hellblade: Senua's Sacrifice", "Marvel's Spider-Man: Miles Morales", 'RoboCop: Rogue City', 'Split Fiction', 'Stray', 'The Elder Scrolls IV: Oblivion',
          'The Plucky Squire', 'Ratchet & Clank: Rift Apart', 'The Last of Us Part I']:
    J[n] = [(BASE, pp(n))]
# ---- PowerPyx para a base; o resto vem da Steam
n = 'Control'; r = resto(n, pp(n)); J[n] = [(BASE, pp(n)), ('Expansões e atualizações', r)]
n = 'Days Gone'; J[n] = [(BASE, pp(n)), ('Sobrevivência, desafios e NG+', steam(n, 47, 61))]
n = 'Far Cry 5'; b = pp(n); J[n] = [(BASE, sem(b, 'Infamous')), ('Novo Jogo+', so(b, 'Infamous')), ('Hours of Darkness', pp(n, 1)), ('Lost on Mars', pp(n, 2)), ('Dead Living Zombies', pp(n, 3))]
n = 'Far Cry 6'; g = [pp(n, i) for i in (0, 1, 2, 4)]; J[n] = [(BASE, g[0]), ('Vaas: Insanity', g[1]), ('Pagan: Control', g[2]), ('Joseph: Collapse e outros', resto(n, *g)), ('Lost Between Worlds', g[3])]
n = 'Forspoken'; J[n] = [(BASE, pp(n))]
n = 'Ghost of Tsushima'; J[n] = [(BASE, pp(n)), ('Iki Island', pp(n, 1)), ('Legends', resto(n, pp(n), pp(n, 1)))]
NG = ['New Game+ Completed', 'Ultra Hard Completed']
n = 'Horizon Zero Dawn'; r = sem(resto(n, pp(n)), 'All Achievements Obtained'); J[n] = [(BASE, pp(n)), ('Novo Jogo+', so(r, *NG)), ('The Frozen Wilds', sem(r, *NG))]
n = 'Immortals Fenyx Rising'; J[n] = [(BASE, pp(n)), ('Expansões', resto(n, pp(n)))]
n = "Marvel's Spider-Man Remastered"; r = resto(n, pp(n)); NG = ['One More Time', 'Power and Responsibility']; J[n] = [(BASE, pp(n)), ('Novo Jogo+', so(r, *NG)), ('The City That Never Sleeps', sem(r, *NG))]
n = 'The Last of Us Part II Remastered'; X = ['Dig Two Graves', 'You Can’t Stop This']; J[n] = [(BASE, sem(pp(n), *X)), ('Atualizações', so(pp(n), *X) + resto(n, pp(n), pp(n, 1))), ('No Return', pp(n, 1))]
n = 'God of War Ragnarök'; J[n] = [(BASE, pp(n)), ('Valhalla', pp(n, 1))]
n = 'Horizon Forbidden West'; J[n] = [(BASE, pp(n)), ('Novo Jogo+', pp(n, 1)), ('Burning Shores', pp(n, 2))]
n = "Marvel's Spider-Man 2"; J[n] = [(BASE, pp(n)), ('Novo Jogo+', resto(n, pp(n)))]
n = 'Returnal'; J[n] = [(BASE, pp(n)), ('Ascension', resto(n, pp(n)))]
n = 'Uncharted: Legacy of Thieves Collection'; r = resto(n, pp(n)); J[n] = [("A Thief's End", pp(n)), ('The Lost Legacy', r)]
# ---- so Steam: a platina entra a parte quando a Steam nao tem uma conquista equivalente
n = "Another Crab's Treasure"; J[n] = [(BASE, PLAT() + steam(n, 1, 33)), ('Atualização', steam(n, 34, 38))]
for n in ['Balatro', 'Blasphemous', 'Blue Prince', "Death's Door", 'Nexomon', 'Slime Rancher 2', 'Tunic', 'Unpacking', 'Unravel Two', 'Animal Well', 'The Gardens Between']:
    J[n] = [(BASE, PLAT() + steam(n))]
n = 'Cult of the Lamb'; J[n] = [(BASE, steam(n, 1, 37)), ('Atualizações gratuitas', steam(n, 38, 48)), ('Woolhaven', steam(n, 49, 57))]
for n in ['Darksiders', 'Digimon Story: Time Stranger', 'Hotline Miami', 'Firewatch', 'Journey']:
    J[n] = [(BASE, steam(n))]
n = 'Darksiders II'; J[n] = [(BASE, steam(n))]
n = 'Dying Light'; J[n] = [(BASE, PLAT("We'll talk about it next time I see you", 'Get all game trophies.') + steam(n, 1, 50)), ('Parkour Fever', steam(n, 51, 53)), ('The Bozak Horde', steam(n, 54, 58)), ('The Following', steam(n, 59, 68))]
n = 'Far Cry Primal'; J[n] = [(BASE, steam(n, 1, 51))]
n = 'Graveyard Keeper'; J[n] = [(BASE, PLAT() + steam(n, 1, 62)), ('Stranger Sins', steam(n, 63, 83)), ('Game of Crone', steam(n, 84, 109)), ('Better Save Soul', steam(n, 110, 125))]
n = 'High on Life'; J[n] = [(BASE, PLAT() + steam(n, 1, 32)), ('High on Knife', steam(n, 33, 44))]
n = 'Maneater'; J[n] = [(BASE, PLAT() + steam(n, 1, 32)), ('Truth Quest', steam(n, 33, 44))]
n = 'Moving Out'; J[n] = [(BASE, PLAT() + steam(n, 1, 26)), ('Movers in Paradise', steam(n, 27, 38))]
n = 'Outer Wilds'; J[n] = [(BASE, PLAT() + steam(n, grupo=0)), ('Echoes of the Eye', steam(n, grupo=1))]
n = 'PowerWash Simulator 2'; J[n] = [(BASE, PLAT() + steam(n, grupo=0)), ('Expansão Adventure Time', steam(n, grupo=1)), ('Expansão Star Wars', steam(n, grupo=2)), ('Expansão 3', steam(n, grupo=3))]
n = 'The Elder Scrolls V: Skyrim'; J[n] = [(BASE, PLAT() + steam(n, 1, 50)), ('Dawnguard', steam(n, 51, 60)), ('Hearthfire', steam(n, 61, 65)), ('Dragonborn', steam(n, 66, 75))]
n = 'BioShock'; J[n] = [(BASE, PLAT() + steam(n, 1, 51)), ('Extras da remasterização', steam(n, 52, 52) + steam(n, 65, 68)), ('Challenge Rooms', steam(n, 53, 64))]
n = 'Dredge'; J[n] = [(BASE, steam(n, grupo=0)), ('The Pale Reach', steam(n, grupo=1)), ('The Iron Rig', steam(n, grupo=2))]
n = 'Far Cry 4'; J[n] = [(BASE, PLAT() + steam(n, 1, 50)), ('Valley of the Yetis', steam(n, 51, 57))]
n = 'The Witcher 3: Wild Hunt'; J[n] = [(BASE, PLAT('The Limits of the Possible', 'Collect all trophies.') + steam(n, 1, 53)), ('Hearts of Stone', steam(n, 54, 65)), ('Blood and Wine', steam(n, 66, 78))]


# ---- so wiki
def linhas(txt):
    for r in re.split(r'\n\|-[^\n]*', txt):
        r = re.sub(r'\n\|\}.*', '', r, flags=re.S)
        c = [x.strip() for x in re.split(r'\n[|!]', '\n' + r.strip('\n'))[1:]]
        if c:
            yield c


def gw(c):
    m = re.search(r'\b(platinum|gold|silver|bronze)\b', c, re.I)
    return GRAU[m[1].lower()] if m else ''


for n in ("Astro's Playroom", 'Astro Bot'):
    b = pp(n)
    D = [t for t in b if 'Rescue' in t[0] and 'Monkey' not in t[0] or t[0] in ('Fast and Found', 'Astro-ho-ho!', 'You’re a star!', 'Unwrapped!')] if n == 'Astro Bot' else []
    J[n] = [(BASE, [t for t in b if t not in D])] + ([('Atualizações', D)] if D else [])
x = wiki('littlebigplanet_Trophies_LittleBigPlanet_3_').split('The Journey Home]] ==')
J['LittleBigPlanet 3'] = [(t, [[limpa(c[1]), limpa(c[2]), gw(c[3]), ''] for c in linhas(p) if len(c) >= 4 and 'File:' in c[0] and gw(c[3])]) for t, p in zip((BASE, 'The Journey Home'), x)]
x = wiki('godofwar_Trophies_God_of_War_III')
J['God of War III Remastered'] = [(BASE, [[limpa(a), limpa(c), GRAU[b.lower()], ''] for a, b, c in re.findall(r"\n! ?'''(.*?)'''\s*\n! ?(?:style=\"[^\"]*\" \| )?\[\[File:[^\]]*?(platinum|gold|silver|bronze)[^\]]*\]\]\s*\n\|-\s*\n\|[^|\n]*\| ?(.*)", x, re.I)])]
for n, a in (("Uncharted 3: Drake's Deception Remastered", 'uncharted_Drake_s_Deception_trophies'), ('Uncharted 2: Among Thieves Remastered', 'uncharted_Among_Thieves_medals_and_trophies'), ("Uncharted: Drake's Fortune Remastered", 'uncharted_Drake_s_Fortune_medals_and_trophies')):
    t = re.split(r'==Multiplayer ', wiki(a))[0]; b, e = t.split('===Extended Collection===')
    L = lambda s: [[limpa(c[0]), limpa(c[1]), gw(c[-1]) if 'trophy from' in c[-1].lower() else '', ''] for c in linhas(s) if len(c) >= 3 and 'File:' in c[-1]]
    b, e = L(b), L(e)
    if not any(nz(q[0]).startswith('platinum') for q in b): b = PLAT('Platinum', 'Collect all other trophies.') + b
    J[n] = [(BASE, b), ('Extended Collection', e)]
x = wiki('forspoken_Forspoken_achievements_and_trophies').split('In Tanta We Trust===')[1]
J['Forspoken'].append(('In Tanta We Trust', [[limpa(c[0]), limpa(c[2]), gw(c[4]), ''] for c in linhas(x) if len(c) >= 5 and 'File:' in c[1]]))

# a versao Remastered tirou um trofeu, renomeou tres e mudou um de bronze para prata
g3 = J['God of War III Remastered'][0][1]
NOVO = {'Rip One!': 'Torn Up', 'Hooker': 'Depths Below', 'Are You Horny to Win?': 'Horn of Plenty'}
g3[:] = [[NOVO.get(t[0], t[0]), t[1], 's' if t[0] == 'Hitting Your Stride' else t[2], t[3]] for t in g3 if 'But I wish I did' not in t[0]]
# listas publicadas na imprensa (ActuGaming; vgtimes)
J['The Witness'] = [(BASE, PLAT() + [[a, b, 's' if a in ('Symmetry', 'Keep') else 'g', ''] for a, b in [(x, f'Activate the {x} laser.') for x in (
    'Shady Trees', 'Symmetry', 'Desert Ruin', 'Treehouses', 'Keep', 'Quarry', 'Marsh', 'Jungle', 'Monastery', 'Bunker', 'Town')] + [('Endgame', 'Reach the end.'), ('Challenge', 'Complete a certain challenge.')]])]
J['Patapon'] = [(BASE, json.load(open(W + '/patapon1.json')))]
# graus que a wiki escreve com outra grafia
MANUAL = {'Firewatch': {'Firewatch': 'g'}, 'Journey': {'Companion': 's'}, 'BioShock': {'Completed Welcome': 'b', 'Fully Researched Thug Splicer': 'b', 'Fully Researched Gun Splicer': 'b'},
          'Far Cry 4': {'Brother In Arms': 'b', 'Community Surprise': 's'}, 'Darksiders II': {'Stains of Heresy': 'b'}, 'The Elder Scrolls V: Skyrim': {'Kindred Judgement': 's'}, "Uncharted 2: Among Thieves Remastered": {'Platinum': 'p'}, "Uncharted 3: Drake's Deception Remastered": {'Platinum': 'p'}}

# ---- grau que falta, pelas wikis e guias antigos do PowerPyx
GW = {'Darksiders': ['darksiders_Darksiders_achievements'], 'Darksiders II': ['darksiders_Darksiders_II_achievements'], 'Firewatch': ['firewatch_Achievements_and_Trophies'], 'Journey': ['journey_Trophies'],
      'Maneater': ['maneater_Achievements_and_Trophies'], 'BioShock': ['bioshock_BioShock_Achievements_and_Trophies'], 'Far Cry 4': ['farcry_Far_Cry_4_achievements_and_trophies'],
      'Far Cry Primal': ['farcry_Far_Cry_Primal_achievements_and_trophies'], 'Horizon Zero Dawn': ['horizonzerodawn_Trophies'], 'The Witcher 3: Wild Hunt': ['witcher_The_Witcher_3_achievements'],
      'The Elder Scrolls V: Skyrim': ['elderscrolls_Achievements_Skyrim_', 'elderscrolls_Achievements_Dawnguard_', 'elderscrolls_Achievements_Hearthfire_', 'elderscrolls_Achievements_Dragonborn_']}
PLATINAS = ['Godhood', 'Achievement Whore', 'Agent of Perfection', 'From the Depths', 'Apex Predator']
# o mesmo trofeu com outro nome na PSN: {nome na Steam: nome na PSN}
OUTRO = {"Another Crab's Treasure": {f'Path of the {x}': f'Way of the {x}' for x in ('True Crab', 'Predator', 'Hermit')}, 'Blasphemous': {'The Fountain of Life': 'Fountain of Life'},
         'Cult of the Lamb': {'The Prodigal Child': 'Secret The Prodigal Child', 'Rot No More': 'Secret Sheep in Wolf’s Clothing'}, "Death's Door": {'Baul Plart, Hall Cop': 'No Threat Detected', 'A True End': 'A True Ending'},
         'Dying Light': {"You realize it's only points, don't you?": "You realize it's only points, do you?"}, 'LittleBigPlanet 3': {'Moons on a Stick': 'Moon On A Stick'},
         "Marvel's Spider-Man Remastered": {'Disorganised Crime': 'Disorganized Crime'}, 'Unravel Two': {'Fireproof': 'Out of the frying pan, out of the fire', 'Rescuer': 'Extracurricular'}}
# Nexomon: 1 ouro e 3 pratas; o resto e bronze (58)
NEXO = {'DESTROY OMNICRON (FOR REAL)': 'g', 'BECOME THE NEXOLORD!': 's', 'COLLECT ALL 310 NEXOMON!': 's', 'WIN 500 BATTLES!': 's'}
MANUAL['Nexomon'] = {t[0]: NEXO.get(t[0], 'b') for t in J['Nexomon'][0][1][1:]}
MANUAL['Uncharted 2: Among Thieves Remastered'].update({'Bare-knuckle Brawler': 'b', 'Bare-knuckle Slugger': 'b', 'Bullet Train From Hell': 'b'})
MANUAL["Uncharted 3: Drake's Deception Remastered"]['Bare-knuckle Slugger'] = 'b'


def vgt(n, nome, primeiro, plat):
    """A linha da VGTimes do mesmo trofeu: no jogo base procura primeiro no grupo base, nas DLCs primeiro nas DLCs."""
    gs = VGT.get(n, [])
    alvo = nz(OUTRO.get(n, {}).get(nome, nome))
    for _, l in (gs if primeiro else gs[1:] + gs[:1]):
        for t in l:
            if t[2] == 'p' if plat else nz(t[0]) == alvo:
                return t


# listas que a PSN tem diferentes do que as outras fontes dao
dl = {nz(t[0]) for _, l in VGT['Graveyard Keeper'][1:] for t in l}
J['Graveyard Keeper'] = J['Graveyard Keeper'][:1] + [(t, [x for x in l if nz(x[0]) in dl]) for t, l in J['Graveyard Keeper'][1:]]
for n in ("Astro's Playroom", 'Astro Bot'):
    ja = {nz(t[0]): t for _, l in J[n] for t in l}
    extra = [t for _, l in VGT[n][1:] for t in l]
    extra += [t for t in VGT[n][0][1] if nz(t[0]) not in ja and nz(t[0]) not in {nz(e[0]) for e in extra}]
    ex = {nz(t[0]) for t in extra}
    J[n] = [(BASE, [t for _, l in J[n] for t in l if nz(t[0]) not in ex]), ('Atualizações', [ja.get(nz(t[0]), t) for t in extra])]
F, tot = {}, 0
for p in PSN:
    n = p['name']
    if n not in J:
        print('SEM LISTA', n); continue
    nomes = [t[0] for _, l in J[n] for t in l]
    gr = graus(wiki(*GW[n]), nomes) if n in GW else {}
    icone = {nz(t[0]): t[3] for t in steam(n)} if STEAM.get(n) else {}
    vis, saida, graus_ = set(), [], {}
    for ig, (titulo, l) in enumerate(J[n]):
        o = []
        for nome, d, k, ic in l:
            k = k or MANUAL.get(n, {}).get(nome) or gr.get(nome, '') or ('p' if nome in PLATINAS else '')
            if nome in PLATINAS and n in ('Cult of the Lamb', 'Hotline Miami', 'Digimon Story: Time Stranger', 'Dredge', 'Far Cry Primal'): k = 'p'
            assert nome, (n, d)
            if nz(nome) in ('platinum', 'platinumtrophy'): nome, k = 'Platinum', 'p'
            i = nz(nome) or 'x' + str(len(o))
            while i in vis: i += '-2'
            vis.add(i)
            v = vgt(n, nome, ig == 0, k == 'p' or i == 'platina')
            ic_v = v[3] if v else ''
            if n.endswith('Skyrim') and k == 'p': nome, ic_v = 'Platinum', 'https://static.wikia.nocookie.net/elderscrolls/images/8/87/Platinum_Trophy.png'
            if v:
                if k and v[2] and k != v[2] and n != 'Darksiders II': print('  GRAU DIFERENTE', n, nome, k, v[2])
                k = v[2] if n == 'Darksiders II' else k or v[2]  # a wiki erra 7 graus do Darksiders II
                if nome == 'Platina': nome, d = ('Platinum' if nz(v[0]).startswith('platinumtrophy') else v[0]), v[1]
                if nome in OUTRO.get(n, {}): nome = v[0].replace('Secret ', '')
            o.append([i, nome, d, k, (icone.get(nz(nome)) or ic.replace('//www', 'https://www', 1) if ic.startswith('//') else icone.get(nz(nome)) or ic) or ic_v])
            graus_[k] = graus_.get(k, 0) + 1
        saida.append([titulo, o])
    F[n] = saida
    q = [len(o) for _, o in saida]; tot += sum(q)
    b = {}
    for t in saida[0][1]: b[t[3]] = b.get(t[3], 0) + 1
    aviso = ('' if sum(q) == p['total'] else ' <<< TOTAL') + (' <<< BASE>GANHOS' if p['plat'] and q[0] > p['earned'] else '') + ('' if b.get('p', 0) == 1 or n in ('Firewatch', 'Journey') else f" <<< PLATINA {b.get('p', 0)}")
    print(f"{n}: {q} PSN {p['earned']}/{p['total']} base {b} ganhos g{p['g']} s{p['s']} b{p['b']} sem grau {sum(not t[3] for _, o in saida for t in o)} sem desc {sum(not t[2] for _, o in saida for t in o)} sem icone {sum(not t[4] for _, o in saida for t in o)}{aviso}")
json.dump(F, open(SAIDA, 'w'), ensure_ascii=False, separators=(',', ':'))
print(tot, 'trofeus', os.path.getsize(SAIDA) // 1024, 'KB')
