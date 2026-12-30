"""Mapa de Tainted Grail: The Fall of Avalon. Uso: python3 tools/build_mapa_avalon.py <pasta>
<pasta> tem as imagens e os JSON de marcadores do Tainted Grail Wiki (Fandom, CC BY-SA). Demais locais: texto proprio.
Regioes sem mapa livre (Cuanacht, Espadas Abandonadas, Sarras) saem como lista para marcar. Nunca mude os ids."""
import json, os, re, sys, unicodedata
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
Image.MAX_IMAGE_PIXELS = None
P = sys.argv[1]
src = open(os.path.join(os.path.dirname(__file__), 'build_avalon.py')).read()
def bloco(nome):  # reaproveita as listas do guia
    return eval(re.search(nome + r" = (\[.*?\)\])\n", src, re.S)[1])
TAGS, SHR = bloco('TAGS'), bloco('SHR')

CATS = {  # id: (titulo, en, cor, icone)
 'perdivel': ('Troféu perdível', 'Missable trophy', '#b3261e', 'warning'), 'trofeu': ('Troféu', 'Trophy', '#c9962f', 'trophy'),
 'plaqueta': ('Plaqueta de Sentinela', 'Keeper dogtag', '#7c8a99', 'tag'), 'santuario': ('Santuário do Pai do Gamo', 'Stagfather shrine', '#4f7d4a', 'stag'),
 'livro': ('Livro da Liliana', 'Liliana book', '#8d4a7a', 'book'), 'cavaleiro': ('Cavaleiro do Vazio', 'Knight of the Void', '#4a3a78', 'knight'),
 'galinha': ('Muriel, a galinha', 'Muriel', '#d9d2bd', 'chicken'), 'secreto': ('Área secreta', 'Weaver area', '#7a1f2b', 'web'),
 'tumba': ('Tumba de cavaleiro', 'Knight tomb', '#5b5348', 'tomb'), 'tribo': ('Tribo da assembleia', 'Moot tribe', '#a4562a', 'tribe'),
 'pedra': ('Viagem rápida', 'Waystone', '#3f6f8f', 'waystone'), 'povoado': ('Povoado', 'Settlement', '#8a6a3a', 'village'),
 'local': ('Ponto de interesse', 'Point of interest', '#6b6258', 'poi'), 'masmorra': ('Caverna ou cripta', 'Cave or crypt', '#3d3a44', 'cave'),
 'mae': ('Altar da Mãe de Todos', "All-Mother's shrine", '#b58a2c', 'shrine'), 'pessoa': ('Personagem', 'Character', '#5f7f86', 'person'),
 'loja': ('Loja', 'Merchant', '#6f8a3f', 'shop'), 'oficina': ('Fogueira e bancadas', 'Crafting', '#a8622a', 'craft'), 'porta': ('Porta', 'Door', '#4f4a43', 'door')}
GROUPS = [('trof', 'Troféus perdíveis', ['perdivel'], 1), ('trof', 'Outros troféus', ['trofeu', 'cavaleiro', 'galinha', 'tribo'], 1), ('trof', 'Coletáveis', ['plaqueta', 'santuario', 'livro'], 1),
 ('trof', 'Final verdadeiro', ['secreto', 'tumba'], 1), ('mundo', 'Viagem e povoados', ['pedra', 'povoado'], 1), ('mundo', 'Lugares', ['local', 'masmorra', 'mae'], 1), ('mundo', 'Serviços e gente', ['pessoa', 'loja', 'oficina'], 1), ('mundo', 'Portas', ['porta'], 0)]
BASE = {'fonte': 'Tainted Grail Wiki (CC BY-SA) · Questline', 'url': 'https://taintedgrail-thefallofavalon.fandom.com/wiki/Map:Horns_of_the_South',
 'fonte2': 'Ícones: game-icons.net (CC BY 3.0)', 'url2': 'https://game-icons.net', 'filtro': 'avalon', 'pins': 'icons/mapa/avalon/', 'centro': 1, 'fotos': '', 'fundo': '#47443f'}
slug = lambda s: re.sub(r'[^a-z0-9]+', '-', unicodedata.normalize('NFD', s.lower()).encode('ascii', 'ignore').decode()).strip('-')

def salva(arq, nome, locs, **extra):
    ids = [l[0] for l in locs]; assert len(ids) == len(set(ids)), arq
    d = {'nome': nome, **BASE, **extra, 'sections': [{'id': 'trof', 't': 'Troféus'}, {'id': 'mundo', 't': 'Mundo'}],
         'groups': [{'id': slug(t), 's': s, 't': t, 'c': c, **({'d': 1} if on else {})} for s, t, c, on in GROUPS],
         'cats': {k: {'t': v[0], 'en': v[1], 'c': v[2], 'e': '', 'p': v[3]} for k, v in CATS.items()}, 'locs': locs}
    json.dump(d, open(f'data/mapa-{arq}.json', 'w'), ensure_ascii=False, separators=(',', ':')); print(arq, len(locs))
marks = lambda f: json.loads(next(iter(json.load(open(os.path.join(P, f)))['query']['pages'].values()))['revisions'][0]['slots']['main']['*'])['markers']
L = lambda pref, itens: [[f'{pref}:{slug(t)}', c, 0, 0, t, h.replace('**', ''), '', en] for c, t, h, en in itens]

# ---------- Guampas (Horns of the South): recorte da ilha, 10 pixels = 1 unidade ----------
X0, W, H = 2200, 3700, 3730
im = Image.open(os.path.join(P, 'Horns_of_the_South_-_Map.png')).convert('RGB')
os.makedirs('mapas/avalon', exist_ok=True)
im.crop((X0, im.height - H, X0 + W, im.height)).save('mapas/avalon/guampas.webp', quality=72, method=6)
xy = lambda x, y: [round(y / 10, 1), round((x - X0) / 10, 1)]
NOMES = {'1': ('local', 'Lago de sangue', ''), '2': ('local', 'Menir', ''), '3': ('povoado', 'Fortaleza das Guampas', 'Intendente Fearghas, Órlaith, Jann Heber e a Excalibur. A planta por dentro está na região Fortaleza.'),
 '4': ('povoado', 'A vila', 'Taverna do Ron. É onde está Alisa.'), '7': ('local', 'Cemitério esquecido', ''), '9': ('povoado', 'Vila submersa', ''), '10': ('masmorra', 'Cripta de Sewal Firstfoot', ''),
 '11': ('local', "King's Road", ''), '12': ('local', 'Forca', 'Acampamento de bandidos. Missão Restoring Order: Gallows.'), '14': ('local', 'Cromeleque antigo', ''), '15': ('local', 'Santuário esquecido', ''),
 '17': ('local', 'Mansão da praia', 'Casa que Alisa quer limpar (missão The One Percent).'), '20': ('local', 'Fortaleza abandonada', ''), '22': ('pessoa', 'Acampamento do caçador', 'Margh, da caça aos cervos.'), '24': ('pessoa', 'Drest', 'Velho druida.'),
 '25': ('local', 'Templo da Mãe de Todos', ''), '26': ('mae', 'Altar da Mãe de Todos (norte)', 'Pede 1 raiz de bardana, 1 osso e 1 sangue de monstro.'), '27': ('mae', 'Altar da Mãe de Todos (sudeste)', 'Pede 1 pena, 1 rosa e 1 sálvia.'),
 '28': ('masmorra', 'Mina antiga', 'Guardada por um ogro.'), '30': ('local', 'Acampamento dos Redcaps', ''), '31': ('local', 'Prisão', 'Guardada por um ogro.'), '32': ('local', 'Portão Leste', ''), '34': ('pessoa', 'Morris', ''),
 '36': ('masmorra', 'Caverna de sangue', 'Tem anéis de transmutação.'), '37': ('masmorra', "Mistbearer's Den", 'Entrada da Guilda dos Alquimistas (troféu A centelha da criação).'), '39': ('local', 'Baía dos contrabandistas', ''), '40': ('local', 'Naufrágio do Andraste', ''), '41': ('masmorra', 'Caverna dos contrabandistas', '')}
PED = {'5': 'Vila', '6': 'Fortaleza', '8': 'Vila submersa', '13': 'Cromeleque antigo', '16': 'Santuário esquecido', '18': 'Praia', '19': 'Noroeste', '21': 'Fortaleza abandonada', '23': 'Templo', '29': 'Ruínas do sul', '33': 'Portão Leste', '35': "King's Road", '38': "Mistbearer's Den"}
locs = []
for m in marks('Map_Horns_of_the_South.json'):
    i = m['id']; c, t, h = NOMES[i] if i in NOMES else ('pedra', 'Pedra: ' + PED[i], '')
    locs.append([f'guampas:w{i}', c, *xy(*m['position']), t, h, '', m['popup']['title'].strip()])
AP = 'Posição aproximada. '
def ap(i, c, x, y, t, h, en=''): locs.append([f'guampas:{i}', c, *xy(x, y), t, AP + h.replace('**', ''), '', en])
tag = dict(TAGS)
for i, k, x, y in [('tag-praia', 'Acampamento da praia inicial', 4260, 380), ('tag-mina', 'Entrada da mina alagada', 4090, 400), ('tag-mina2', 'Dentro da mina alagada', 4170, 520), ('tag-redcap', 'Cabana dos Redcaps', 3600, 420),
 ('tag-ravina', 'Ravina', 2960, 690), ('tag-farol', 'Farol', 2830, 520), ('tag-pate', 'Pate', 3200, 1090), ('tag-submersa1', 'Vila submersa: casa de pedra', 3130, 1420), ('tag-submersa2', 'Vila submersa: casa de madeira', 3150, 1560),
 ('tag-ponte', "Ponte da King's Road", 4060, 1440), ('tag-portao', 'Portão Leste', 4060, 660), ('tag-cripta', 'Cripta do cemitério', 3560, 1590)]: ap(i, 'plaqueta', x, y, 'Plaqueta: ' + k, tag[k], 'Honor Over Life')
ap('portoes', 'perdivel', 3080, 960, 'Portões são desnecessários', 'Entre na fortaleza sem abrir o portão e fale com o intendente Fearghas.', 'Gates Are Unnecessary')
ap('alisa', 'perdivel', 2430, 870, 'Para sempre com você', 'Alisa, na taverna. Seja gentil em todas as falas e faça as missões dela.', 'Yours Forever')
ap('bloom', 'perdivel', 5030, 1370, 'Amizade em flor', "Guarda cansado na entrada de Smuggler's Bay. Não mate: compre bloom, fume com ele e escolha “melhor amigo”.", 'Blooming Friendship')
ap('flagelo', 'perdivel', 5500, 2170, 'Pesca mortal', "Castaways' Cove, abaixo do templo (missão The Last Voyage). Golpe final com a vara de pesca. Salve antes.", 'The Deadliest Catch')
ap('abigor', 'cavaleiro', 3500, 850, 'Abigor', 'Ruínas perto da entrada da fortaleza. Fale e peça o duelo.', 'Trinity')
salva('avalon-guampas', 'Guampas', locs, imagem='mapas/avalon/guampas.webp', crs='img', minZoom=0, maxZoom=5, foco=3, limites=[[0, 0], [H / 10, W / 10]], inicio=[160, 170, 0.5])

# ---------- Fortaleza ----------
f = Image.open(os.path.join(P, 'Horns_of_the_South_-_Fortress_Map_v2.png')).convert('RGBA'); bg = Image.new('RGBA', f.size, '#47443f'); bg.alpha_composite(f)
bg.convert('RGB').resize((f.width * 4, f.height * 4), Image.LANCZOS).save('mapas/avalon/fortaleza.webp', quality=80, method=6)
TR = {'Player Stash': ('oficina', 'Baú do jogador', ''), 'Gatehouse': ('local', 'Casa do portão', 'Não abra antes de falar com o intendente.'), 'Cook Fire': ('oficina', 'Fogueira', ''), 'Grindstone': ('oficina', 'Pedra de amolar', ''),
 'Órlaith': ('loja', 'Órlaith', 'Loja geral. Vende o caderno do troféu Pluma mais poderosa que a espada.'), 'Cillian': ('pessoa', 'Cillian', 'Representante de Kamelot.'), 'Barracks': ('local', 'Alojamento', ''), 'Alchemy Station': ('oficina', 'Bancada de alquimia', ''),
 'Osbryht': ('loja', 'Osbryht', 'Ferreiro.'), 'To the Village': ('local', 'Caminho para a vila', 'Entrada que evita o portão principal.'), 'Museum of the Horns of the South': ('local', 'Museu', ''), 'Waystone': ('pedra', 'Pedra: Fortaleza', ''),
 'Rhydderic': ('pessoa', 'Rhydderic', 'Curador do museu.'), 'Ruairc': ('loja', 'Ruairc', 'Comida.'), 'Cooking Pot': ('oficina', 'Panela', ''),
 'Jann Heber': ('perdivel', 'Jann Heber: poção', 'Oráculo cacarejante: aceite a poção na primeira conversa. Também vende itens de alquimia.'), 'Excalibur': ('perdivel', 'Excalibur', 'Com minhas próprias mãos: puxe antes do ritual com o Senhor dos Mares. Salve antes, com poções e o poder do Artur cheio.')}
locs = []
for n, m in enumerate(marks('Map_Horns_of_the_South_-_Fortress.json'), 1):
    x, y = m['position']; t0 = m['popup']['title'].strip(); de = m['popup'].get('description', '')
    c, t, h = TR[t0] if t0 in TR else ('porta', 'Porta' + {'Barracks': ' do alojamento', 'Alchemist': ' do alquimista', 'Medic': ' da enfermaria', 'Keep': ' da torre principal'}.get(de, ''), '')
    locs.append([f'fortaleza:w{n}', c, round(y, 1), round(x, 1), t, h, '', t0])
locs.append(['fortaleza:muriel', 'galinha', 236, 196, 'Muriel, 1º encontro', AP + 'Horta no alto da torre oeste. Só fala com você depois da poção de Jann Heber.', '', "The Oracle's Cluck"])
salva('avalon-fortaleza', 'Fortaleza das Guampas', locs, imagem='mapas/avalon/fortaleza.webp', crs='img', minZoom=0, maxZoom=4, foco=2, limites=[[0, 0], [f.height, f.width]], inicio=[190, 260, 0.5])

# ---------- Sanatorio Insular ----------
a = Image.open(os.path.join(P, 'Map_-_Island_Asylum.png')).convert('RGBA'); bg = Image.new('RGBA', a.size, '#555555'); bg.alpha_composite(a)
from PIL import ImageDraw
ImageDraw.Draw(bg).rectangle((1270, 90, 1530, 510), fill='#555555')  # tira a legenda em ingles
bg.convert('RGB').save('mapas/avalon/sanatorio.webp', quality=78, method=6)
q = lambda x, y: [round((a.height - y * 2) / 8, 1), round(x * 2 / 8, 1)]
locs = [['sanatorio:cela', 'local', *q(880, 168), 'Sua cela', 'Começo do jogo. Caradoc fala com você aqui.', '', 'Starting cell'],
 ['sanatorio:carta', 'perdivel', *q(879, 360), 'Forjado pela perda: carta antiga', AP + 'À esquerda da cela, numa sala com um guarda morto, dentro de uma caixa.', '', 'Forged in Loss'],
 ['sanatorio:ninian', 'perdivel', *q(1110, 360), 'Plaqueta de Ninian', AP + 'Laboratório trancado. Chave com um Sacerdote Vermelho ou túnel com a picareta do corredor.', '', 'Honor Over Life'],
 ['sanatorio:catacumba', 'pessoa', *q(765, 692), 'Caradoc nas catacumbas', 'No pé da escada longa, à esquerda, ao lado do buraco na parede.', '', 'Caradoc'],
 ['sanatorio:caradoc', 'perdivel', *q(520, 1055), 'Sem correntes, sem destino', 'Saída para a praia. Ataque Caradoc antes de entrar no barco e leve as cinco peças da armadura. Salve antes.', '', 'No Chains, No Destiny'],
 ['sanatorio:portal', 'local', *q(45, 581), 'Entrada do teleporte', '', '', 'Teleport'], ['sanatorio:portal2', 'local', *q(455, 649), 'Saída do teleporte', '', '', 'Teleport']]
salva('avalon-sanatorio', 'Sanatório Insular', locs, imagem='mapas/avalon/sanatorio.webp', crs='img', minZoom=0, maxZoom=4, foco=2, fundo="#555", limites=[[0, 0], [a.height / 8, a.width / 8]], inicio=[136, 170, 0.5])

# ---------- listas ----------
sh = lambda pre: [('santuario', t.split(': ')[0].replace(pre, 'Santuário') + ' · saia de ' + t.split(': ')[1], h, 'Pilgrim of the Wilds') for t, h in SHR if t.startswith(pre)]
SEM = 'Não existe mapa livre desta região: os locais dos troféus viram uma lista para marcar. Direções a partir dos pontos de viagem do jogo.'
salva('avalon-guampas-lista', 'Guampas: sem ponto no mapa', L('guampas-lista', sh('Guampas') + [
 ('perdivel', 'Lair of the Beast: Identidade dupla', 'Caverna perto da praia. Fale com Caradoc do lado de fora vestindo a armadura completa dele.', 'Double Identity'),
 ('trofeu', 'Lair of the Beast: ovo do Qrko', 'No fim da caverna. Ande 5.000 passos com o ovo e descanse numa fogueira.', 'New Friend'),
 ('perdivel', 'Anel falso: AAAAAAHHHHHHH!!!', 'Do Ruined Broch, siga para o sul entre as árvores até o penhasco: está num corpo. Não venda; equipe e pule.', 'WAAAOOOAAGGHH!!!'),
 ('trofeu', "Ugh'we: Parte dos Lapidários", 'Acampamento Dál Riata. Primeira missão: Echoes in the Stone.', 'The Stonewarden'),
 ('trofeu', 'Vendedor de peixes', 'Na costa perto da vila. Costuma aparecer só perto do ato 3.', "The Fisher-King's Successor"),
 ('trofeu', 'Vidar: Destino dos Corvos', 'Missão Spread Your Wings. Entregue Vidar e entre para os Corvos.', 'Fate of the Crows'),
 ('secreto', 'Área secreta 1', 'Depois de tirar a Excalibur. Ouça o Tecelão até acabarem as falas.', 'Beyond the Veil'),
 ('tumba', 'Tumba de Lancelot', 'Ilha inicial. Abre com a Excalibur.', 'Beyond the Veil')]), lista='Estes locais das Guampas não têm posição confiável no mapa. As direções partem dos pontos de viagem do jogo.')
salva('avalon-cuanacht', 'Cuanacht', L('cuanacht', sh('Cuanacht') + [
 ('perdivel', 'Bocarra dormindo', 'Salve, chegue devagar e faça carinho antes de matar.', 'The Cost of Curiosity'), ('perdivel', 'Homem-cogumelo', 'Aceite infectar a rainha Sagremor antes da luta com ela.', 'The Sporeborn King'),
 ('trofeu', 'Rainha Sagremor', 'Vença a rainha.', 'The Audience'), ('trofeu', 'Hospital da Ailei', 'Faça as quatro missões dela.', "Ailei's Healthcare System"),
 ('trofeu', 'Ferreiro Erfyr: entregar a carta', 'Resolva antes a missão do coração de Beor.', 'Forged in Loss'), ('trofeu', 'Monstro de palha', 'Campo de trigo da fazenda. Queime com fogo.', "Shouldn't Have Done That"),
 ('trofeu', 'Casa à venda', 'Cerca de 50 mil de ouro.', 'Home Sweet Home'), ('livro', 'Livraria de Vrell', 'Praça principal. 7 livros: 5 à venda e 2 para furtar, todos juntos no inventário.', 'For Academic Purposes'),
 ('galinha', 'Muriel, 2º encontro', 'Parte baixa da cidade, perto do chiqueiro.', "The Oracle's Cluck"), ('cavaleiro', 'Beherit', 'Norte da região, no alto dos campos do monstro de palha, onde a estrada passa pelo penhasco.', 'Trinity'),
 ('secreto', 'Área secreta 2 e Coração sangrento', 'Depois da área 1 e do Escudo de Avalon.', 'Bleeding Heart of the Plague'), ('tumba', 'Tumba de Gawain', 'Rio a oeste da cidade. Abre com o Escudo.', 'Beyond the Veil'), ('tumba', 'Tumba de Dagonet', 'Rio a oeste da cidade. Abre com o Escudo.', 'Beyond the Veil')]), lista=SEM)
salva('avalon-espadas', 'Espadas Abandonadas', L('espadas', sh('Espadas') + [
 ('tribo', 'Sveinn', 'The Breach: fale com Barlaam e mate o Pai do Gamo.', 'And My Axe!'), ('tribo', 'Theud', 'The Sleep That Never Comes: Yngvi vai à assembleia e cumpriu o dever.', 'And My Axe!'),
 ('tribo', 'Ulfr', "Rise the Mountain, Face the Storm: escolha Stron'ner.", 'And My Axe!'), ('tribo', 'Volker', 'Termine as missões de Angsvar.', 'And My Axe!'),
 ('galinha', 'Muriel, 3º encontro', 'Do lado de fora de Theud, na ponte quebrada. Insista para ela voar.', "The Oracle's Cluck"), ('cavaleiro', 'Cobalt', 'Caverna no sudeste, ao sul do ponto de viagem das planícies.', 'Trinity'),
 ('secreto', "Área secreta 3: Weaver's Sanctum", 'Atrás de uma cachoeira. Vença o Tecelão e pegue o Fuso da Vida.', 'Beyond the Veil'), ('tumba', 'Tumba de Galahad', 'Nordeste. Abre com a Coroa.', 'Beyond the Veil'), ('tumba', 'Última tumba', 'Nordeste. Abre com a Coroa.', 'Beyond the Veil')]), lista=SEM)
salva('avalon-sarras', 'Sarras (expansão)', L('sarras', [('local', 'Sarras Chapel', 'Sul de Cuanacht, perto da água. O barco leva à entrada.', 'The Sanctuary of Sarras'), ('trofeu', 'Carnix', 'História da expansão.', 'The Awakening of Sarras'),
 ('trofeu', 'Três organistas', 'Missões Fire of the Mind e Visceral Ends.', 'The Melody of Sarras'), ('perdivel', 'Náuplio dourado', 'Fale com Vosk (The Wandering Miracle) e siga para Ulcerate. Salve antes.', 'The Gilded Miracle')]), lista='Só com a expansão. Os troféus daqui não contam para a platina.')
