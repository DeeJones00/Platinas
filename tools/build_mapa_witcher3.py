#!/usr/bin/env python3
"""Gera data/mapa-witcher3-<regiao>.json a partir do witcher3map (untamed0 e colaboradores), CC BY-NC-SA 4.0.

Entrada: JSON com os mapdata-*.js ja avaliados ({regiao: {sw, ne, c, z, d: {categoria: [{coords, label, popup, popupTitle}]}}}).
Mudancas: textos traduzidos para PT-BR, categorias reagrupadas; nomes de lugares, missoes e monstros como na versao
em portugues do jogo quando confirmados (NOMES); o nome em ingles vai no 8o campo do local, para a busca.
O id de cada local e categoria:lat,lng da fonte: as marcacoes do usuario sao guardadas por ele, nunca altere.
Uso: python3 tools/build_mapa_witcher3.py entrada.json
"""
import html, json, re, sys

REG = {'white_orchard': 'Pomar Branco', 'velen': 'Velen e Novigrad', 'skellige': 'Skellige', 'kaer_morhen': 'Kaer Morhen', 'toussaint': 'Toussaint'}
INICIO = {'white_orchard': [-65, -90, 3], 'velen': [120, 110, 3], 'skellige': [-35, -10, 3], 'kaer_morhen': [80, 64, 2], 'toussaint': [72, 72, 3]}
SEC = [('exp', 'Exploração'), ('atv', 'Atividades'), ('srv', 'Serviços')]
# categoria da fonte: (secao, nome, icone, ligada por padrao)
CAT = {
    'pop': ('exp', 'Local de Poder', 'pop', 1), 'equip': ('exp', 'Equipamento de bruxo', 'poi', 1), 'guarded': ('exp', 'Tesouro guardado', 'guarded', 1),
    'hidden': ('exp', 'Tesouro escondido', 'hidden', 1), 'smugglers': ('exp', 'Carga de contrabandistas', 'smugglers', 0), 'spoils': ('exp', 'Espólios de guerra', 'spoils', 0),
    'poi': ('exp', 'Ponto de interesse', 'poi', 1), 'signpost': ('exp', 'Placa (viagem rápida)', 'fasttravel', 1), 'entrance': ('exp', 'Entrada de caverna ou ruína', 'entrance', 0),
    'harbor': ('exp', 'Porto', 'harbor', 0),
    'gwent': ('atv', 'Jogador de Gwent', 'gwent', 1), 'gwentsk': ('atv', 'Gwent: carta de Skellige', 'gwent', 1), 'monsternest': ('atv', 'Ninho de monstro', 'monsternest', 1), 'monsterden': ('atv', 'Covil de monstros', 'monsterden', 1),
    'banditcamp': ('atv', 'Acampamento de bandidos', 'banditcamp', 1), 'abandoned': ('atv', 'Local abandonado', 'abandoned', 1), 'pid': ('atv', 'Pessoa em apuros', 'pid', 1),
    'kid': ('atv', 'Cavaleiro em apuros', 'kid', 1), 'hansebase': ('atv', 'Base de hansa', 'hansebase', 1), 'signalfire': ('atv', 'Fogueira de sinalização', 'signalfire', 0),
    'vineyardinfestation': ('atv', 'Vinhedo infestado', 'vineyardinfestation', 1), 'sidequests': ('atv', 'Missão secundária', 'sidequests', 1),
    'contracts': ('atv', 'Contrato de bruxo', 'tempcontract', 1), 'notice': ('atv', 'Quadro de avisos', 'notice', 1),
    'blacksmith': ('srv', 'Ferreiro', 'blacksmith', 0), 'armourer': ('srv', 'Armeiro', 'armourer', 0), 'grindstone': ('srv', 'Pedra de amolar', 'grindstone', 0),
    'armourerstable': ('srv', 'Mesa de armeiro', 'armourerstable', 0), 'herbalist': ('srv', 'Herbalista', 'herbalist', 0), 'alchemy': ('srv', 'Suprimentos de alquimia', 'alchemy', 0),
    'shopkeeper': ('srv', 'Comerciante', 'merchant', 0), 'innkeep': ('srv', 'Taverna', 'tavern', 0), 'barber': ('srv', 'Barbeiro', 'barber', 0), 'brothel': ('srv', 'Bordel', 'brothel', 0),
}
MON = {
    'Noonwraith/Nightwraith': 'aparição diurna ou noturna', 'Armored Arachas': 'aracna encouraçada', 'Rabid Rock Troll': 'troll de pedra raivoso', 'Nekker Warrior': 'nekker guerreiro',
    'Earth Elemental': 'elemental da terra', 'Ice Elemental': 'elemental de gelo', 'Water Hag': 'bruxa aquática', 'Bilge Hag': 'bruxa do pântano', 'Grave Hag': 'bruxa sepulcral',
    'Noonwraith': 'aparição diurna', 'Nightwraith': 'aparição noturna', 'Wraiths': 'aparições', 'Wraith': 'aparição', 'Ghost': 'fantasma', 'Drowners': 'afogadores', 'Ghouls': 'carniçais',
    'Alghouls': 'carniçais-atrozes', 'Alghoul': 'carniçal-atroz', 'Bandits': 'bandidos', 'Endregas': 'endriúgas', 'Endrega': 'endriúga', 'Wolves': 'lobos', 'Harpies': 'harpias', 'Leshen': 'espírito do bosque',
    'Wyvern': 'wyvern', 'Forktail': 'tordo', 'Basilisk': 'basilisco', 'Gargoyles': 'gárgulas', 'Gargoyle': 'gárgula', 'Cyclops': 'ciclope', 'Sirens': 'sereias', 'Echidna': 'equidna',
    'Bear': 'urso', 'Nekkers': 'nekkers', 'Mucknixers': 'mucknixers', 'Foglet': 'nevoloso', 'Fiend': 'demônio', 'Rotfiends': 'necrosos', 'Golem': 'golem',
}
# frases, das mais longas para as mais curtas (ordenadas abaixo)
FR = {
    'A place abandoned due to monster or bandit attacks. Once the danger is eliminated, it will fill with life once more': 'Lugar abandonado por causa de monstros ou bandidos. Elimine o perigo para os moradores voltarem.',
    'Here you can craft armor, repair damaged equipment, dismantle equipment for parts or remove upgrades from sockets.': 'Fabrica armaduras, conserta, desmonta e remove melhorias.',
    'Here you can craft weapons, repair damaged equipment, dismantle equipment for parts or remove upgrades from sockets.': 'Fabrica armas, conserta, desmonta e remove melhorias.',
    'Available after finishing "Master Armorers" (lvl 26) quest.': 'Disponível depois da missão "Mestres armeiros" (nível 26).',
    "Available after the 'Master Armorers' (lvl 26) quest.": 'Disponível depois da missão "Mestres armeiros" (nível 26).',
    'Available after finishing "Master Master Master Master!" (lvl 40) quest.': 'Disponível depois da missão "O mestre dos mestres" (nível 40).',
    'Available after finishing "Of Swords and Dumplings" (lvl 24) quest.': 'Disponível depois da missão "Sobre espadas e bolinhos" (nível 24).',
    "Armorer's tables grant your gear increased armor for a limited duration.": 'Aumenta a proteção da armadura por um tempo.',
    'A group of dangerous bandits have made camp here.': 'Um grupo de bandidos acampou aqui.', 'Entrance to cave or ruins': 'Entrada de caverna ou ruína.', 'Underwater entrance to cave': 'Entrada submersa de caverna.',
    'A blade sharpened here will deal more damage': 'Afiar a lâmina aqui aumenta o dano por um tempo.', 'Here you can buy alchemy ingredients, also pays well trophies': 'Vende ingredientes de alquimia e paga bem por troféus.',
    'Here you can buy alchemy ingredients': 'Vende ingredientes de alquimia.', 'Warning, this player may disappear later in the game.': 'Atenção: este jogador pode sumir mais adiante na história.',
    'Warning, this trader may disappear later in the game.': 'Atenção: este comerciante pode sumir mais adiante na história.', 'Gamble your hard earned coin playing Gwent here.': 'Dá para jogar Gwent aqui.',
    'Find the scribe and sign up for the high-stakes Gwent tournament': 'Fale com o escriba para se inscrever no torneio de Gwent de apostas altas.',
    'This Gwent player disappears sometime after the "Family matters" quest.': 'Este jogador some depois da missão "Assuntos de família".',
    'Gwent Player from that you can win a Skellige Card (I Have a Gwent Problem Achievement).': 'Vencendo, você ganha uma carta de Skellige (troféu "I Have a Gwent Problem").',
    'This merchant appears after liberating the area.': 'Aparece depois que você liberta a área.', 'This merchant appears here after being rescued.': 'Aparece aqui depois de ser resgatado.',
    'This merchant disappears sometime after the "Family Matters" quest.': 'Some depois da missão "Assuntos de família".', 'Disappears after progressing through story quests.': 'Some com o avanço da história.',
    'Will become accessible when the area is cleared.': 'Fica acessível depois de limpar a área.', 'Here you can buy or sell various items.': 'Compra e vende itens variados.',
    'Destroy monster nests with Grapeshot or Dancing Star bombs': 'Destrua o ninho com bomba Colmeia, Samum ou Estrela dançante.',
    'Here you can find monster contracts and announcements about matters of local concern': 'Contratos de monstros e avisos da região.',
    'Draw from a Place of Power to gain a temporary bonus. The first time you draw from any Place of Power, you also receive 1 Ability Point': 'Dá um bônus temporário. Na primeira vez, também dá 1 ponto de habilidade.',
    '"Wandering in the Dark" quest.': 'Missão "Vagando na escuridão".', '"Bald mountain" quest.': 'Missão "Montanha Careca".', "'King's Gambit Quest'.": 'Missão "A aposta do Rei".', "'The Sunstone' quest.": 'Missão "A Pedra Solar".',
    'This battlefield can be looted for easy early game coin': 'Campo de batalha saqueável: dinheiro fácil no começo do jogo.', 'Viper School Diagram (1/2)': 'Diagrama da Escola da Víbora (1/2).',
    'Viper School Diagram (2/2), below the chapel': 'Diagrama da Escola da Víbora (2/2), embaixo da capela.',
    "From the Intro Video, unlocks a dialog with Yennifer at her 'The Last Wish' Quest. Can only be picked up if you haven't left White Orchard yet": 'O crânio do vídeo de abertura: libera um diálogo com Yennefer na missão "O Último Desejo". Só dá para pegar antes de sair do Pomar Branco.',
    'Behind breakable stalagmites, on a stone shelf located on the right side of the cave': 'Atrás de estalagmites quebráveis, numa prateleira de pedra do lado direito da caverna.', 'Inside Drahim Castle, down the ladder': 'Dentro do Castelo Drahim, descendo a escada.',
    'Upstairs of a building - accessible by the ladder from the side of Oxenfurt Gate': 'No andar de cima de um prédio, pela escada do lado do Portão de Oxenfurt.', 'Inside the Est Tayiar Ruine, behind a Wall that you can break': 'Dentro das ruínas de Est Tayiar, atrás de uma parede quebrável.',
    "on top of the Aeramas' Abandoned Manor": "No alto da Mansão abandonada de Aeramas.", 'Inside the cave, behind a small stone wall on the left side': 'Dentro da caverna, atrás de um murinho de pedra à esquerda.',
    'At the end of the cave, in a chest on a wooden platform': 'No fim da caverna, num baú sobre uma plataforma de madeira.', 'Near the Monster Nest': 'Perto do ninho de monstros.', 'Near the Troll at White Eagle Fort': 'Perto do troll do Forte da Águia Branca.',
    'Inside a Shaft from the Codgers Quarry': "Dentro de um poço da Mina dos anciões.", 'Inside the Dragonslayers Grotto': "Dentro da Gruta do Matador de Dragões.", 'Guarded by lvl 25 Earth Elemental': 'Guardado por: nível 25 elemental da terra.',
    'End of an unmarked cave, behind a stone pillar': 'No fim de uma caverna não marcada, atrás de um pilar de pedra.', 'Going down into the cave': 'Descendo na caverna.', 'Dive into the water': 'Mergulhe na água.',
    'You will find near the hidden treasure': 'Perto do tesouro escondido.', 'The chest is inside the well': 'O baú está dentro do poço.', 'You will find in the hold of the sunken ship': 'No porão do navio afundado.',
    'In a chest in the basement of this ruin': 'Num baú no porão desta ruína.', 'In an unmarked cave in the mountainside': 'Numa caverna não marcada na encosta da montanha.', 'Armor, boots, gauntlets, trousers': 'Armadura, botas, manoplas e calças.',
    'Armor, gauntlets, trousers and boots': 'Armadura, manoplas, calças e botas.', 'Located in the cave system below': 'Nas cavernas logo abaixo.',
    "You get the Card 'Vampire: Katakan' from him (Gwent Quest: Skellige) (all cards here": 'Ele dá a carta "Vampire: Katakan" (missão de Gwent de Skellige).',
    'When entering the monster den and fighting off foes, go left, as your climbing up the stairs there is a small alcove on the left. The diagram is in the chest.': 'Entre no covil, vença os inimigos e vá pela esquerda. Subindo a escada há um nicho à esquerda: o diagrama está no baú.',
    'Enter the monster den to the south at the shoreline. After a little splashing, go to the left when you enter. All of the armor diagrams will be in the chest there (Mastercrafted Feline Armor, Gautlets, Trousers and Boots).': 'Entre no covil ao sul, pela margem, e siga pela esquerda. O baú tem todos os diagramas da armadura (peito, manoplas, calças e botas).',
    'Enter the monster den, go to the right and the wall crumbles. The diagram is in a chest right there.': 'Entre no covil e vá pela direita: a parede desmorona. O diagrama está num baú ali.', 'You must climb the wall of the old watchtower.': 'Suba pela parede da antiga torre de vigia.',
    'Going down to the catacomb and enter a room filled with poison gas': 'Desça à catacumba e entre na sala cheia de gás venenoso.', 'You need to get to the second floor of the fortress': 'Chegue ao segundo andar da fortaleza.', 'inside the temple': 'Dentro do templo.', 'at the end Cave': 'No fim da caverna.',
    'Located behind a Illustion. In the next Room find the Crystal and use it on the Door, use Aard to activate the Portal. After the Portal there are the three Diagrams.': 'Atrás de uma ilusão. Na sala seguinte, ache o cristal e use na porta; ative o portal com Aard. Depois do portal estão os três diagramas.',
    'inside the Cave': 'Dentro da caverna.', 'the Diagram is inside the House, behind a Picurefarm on the Wall': 'Dentro da casa, atrás de um quadro na parede.', 'located in a chest, ontop of the broken bridge': 'Num baú em cima da ponte quebrada.',
    'The Key for the Portal is jsut outside the Cave. The are all Wolven Digramms inside, three on two locations inside the cave': 'A chave do portal fica logo fora da caverna. Lá dentro estão todos os diagramas do Lobo, em dois lugares, três em cada.', 'bottom of the lake': 'No fundo do lago.',
    'Buys and sells books': 'Compra e vende livros.', 'You can exchange your unusable currency or borrow gold here': 'Troca moedas estrangeiras e empresta ouro.', 'Sells nothing note worthy': 'Não vende nada de especial.',
    'Smuggled goods have been hidden here.': 'Mercadoria de contrabando escondida.', 'Search here for loot left behind after a battle or skirmish': 'Saque deixado depois de uma batalha.', "'Practicum in Advanced Alchemy' (lvl 24) Quest": 'Missão "Estágio em Alquimia Avançada" (nível 24).',
    'Visit barbers for a shave or a new haircut.': 'Corta cabelo e barba.', 'Cuts Hair for free!': 'Corta de graça!', 'You can call on the services of a prostitute here.': '', 'A place where you can find a boat, boats will respawn here': 'Aqui sempre reaparece um barco.',
    'Monster-infested location. A constant worry for those living nearby': 'Lugar infestado de monstros.', "There's a person or a group of people here in need of assistance": 'Alguém aqui precisa de ajuda.', 'Expect to run into armed-to-the-teeth bandits here.': 'Bandidos muito bem armados.',
    'Here you can help a knight errant fight bandits.': 'Ajude um cavaleiro andante contra os bandidos.', 'If a signal fire is lit by a torch runner, reinforcements will arrive to help the bandits in their fight.': 'Se um corredor acender a fogueira, chegam reforços para os bandidos.',
    'You get this Quest at the Notice Board near the Cockatrice Inn': 'Pegue no quadro de avisos perto da Estalagem da Cocatriz.', 'you should automaticly pick up this Quest, while your the Main Quest `La Cage au Fou`': 'Começa sozinha durante a missão principal "A gaiola do louco".',
    'You get this Quest at the Notice Board in Castel Ravello Vineyard': 'Pegue no quadro de avisos do Vinhedo Castel Ravello.', 'This Quests starts if you Pick up the Spoon, located inside the House on Barrel': 'Começa ao pegar a colher sobre o barril, dentro da casa.',
    'You start this Quest by looting the Hidden Treasure': 'Começa ao saquear o tesouro escondido.', 'You get this Quest from Charles Lanzano, located in first Floor of The Clever Clogs Tavern': 'Fale com Charles Lanzano no primeiro andar da The Clever Clogs Tavern.', 'Find all Diagrams': 'Encontre todos os diagramas.',
    'Mini Sidequest from a Hidden Treasure': 'Pequena missão a partir de um tesouro escondido.', "You get this Quest at the Notice Board at the Gran'Place": "Pegue no quadro de avisos do Mercado Principal.",
    'The Order in where you need to light the candles can be figgred out by using the Witcher Senses. After that dring the Wine (Questitem) `Vis la Crac`': 'Descubra a ordem das velas com os Sentidos de Bruxo. Depois beba o vinho "Vis la Crac" (item de missão).',
    'Here you can help a vinter clear a cave of monsters': 'Ajude um vinicultor a limpar uma caverna de monstros.', "The Propeht Lebioda's Footsteps: Here you can solve a problem related to the construction of Lebioda's statue": "Missão da estátua do profeta Lebioda: resolva um problema da obra.",
    'Witcher Contract. Started on the Notice Board near Dulcinea Windmill': 'Pegue no quadro de avisos perto do Moinho de vento Dulcinea.', 'You get this Quest at the Notice Board in Flovive': 'Pegue no quadro de avisos de Flovive.', 'Vineyard infested by monsters.': 'Vinhedo infestado de monstros.',
    "Traveling from Lucian's Windmill to the Portside Gate.": "Viaja entre o Moinho de vento de Lucian e o Portão do Porto.", 'Is also a barber': 'Também é barbeiro.',
}
VENDE = {
    'Gwent cards': 'cartas de Gwent', 'crafting supplies': 'materiais de fabricação', 'Temerian: blinders, saddle, saddlebags, armour': 'conjunto temeriano de cavalo (antolhos, sela, alforjes) e armadura', 'runestones': 'pedras rúnicas',
    'alchemy supplies': 'suprimentos de alquimia', 'food': 'comida', 'Food': 'comida', 'drink': 'bebida', 'clothes': 'roupas', 'masks': 'máscaras', 'weapons': 'armas', '"Zerrikanian Saddlebags" (+100)': 'alforjes "Zerrikanian Saddlebags" (+100)',
    "quest items (for Aeramas' Manor)": "itens de missão (Mansão de Aeramas)", '"Potion of Clearance" (1000 gold)': '"Potion of Clearance" (1000 coroas)', 'fish': 'peixe', 'empty bottles': 'garrafas vazias', 'gem dust (crafting supplies)': 'pó de gemas',
    'armour': 'armaduras', 'paint (quest item)': 'tinta (item de missão)', 'hides': 'peles', 'jewellery (crafting supplies)': 'joias', 'recipes': 'receitas', '"Racing Horse Blinders" (+40)': 'antolhos "Racing Horse Blinders" (+40)',
    '"Rugged Saddlebags" (+70)': 'alforjes "Rugged Saddlebags" (+70)', 'maps': 'mapas', "'Mastercrafted Cavalry Saddle' (+75)": 'sela "Mastercrafted Cavalry Saddle" (+75)',
}
ROT = {
    'Amateur Armorer': 'Armeiro aprendiz', 'Journeyman Armorer': 'Armeiro oficial', 'Master Armorer (Yoana)': 'Mestre armeira (Yoana)', 'Grandmaster Smith (Lafargue)': 'Grão-mestre ferreiro (Lafargue)', 'Master Armorer': 'Mestre armeiro',
    'Amateur Blacksmith': 'Ferreiro aprendiz', 'Journeyman Blacksmith': 'Ferreiro oficial', 'Master Blacksmith (Hattori)': 'Mestre ferreiro (Hattori)', 'Underwater Cave': 'Caverna submersa',
    'Lootable Battlefield': 'Campo de batalha saqueável', 'Serpentine steel sword': 'Espada de aço da Víbora', 'Serpentine silver sword': 'Espada de prata da Víbora', 'Crystal Skull': 'Crânio de cristal',
    "Triss's Residence": 'Casa da Triss', "Dandelion & Zoltan's Residence": 'Casa do Dandelion e do Zoltan', 'Vilmerius Hospital': 'Hospital Vilmerius', "Keira Metz's Residence": 'Casa da Keira Metz',
    'Book Merchant': 'Livreiro', 'Banker': 'Banqueiro', 'Clothing Merchant': 'Vendedor de roupas', 'Fishmonger': 'Peixeiro', 'Loan Shark': 'Agiota', 'Wandering Merchant': 'Mercador ambulante', 'Quartermaster': 'Intendente',
    'Shopkeeper Anselm': 'Comerciante Anselm', 'Tailor': 'Alfaiate', 'Crippled Kate Brothel': 'Kate Aleijada', 'Passiflora Brothel': 'Passiflora', "Vintner's Contract": 'Contrato de vinicultor',
    'Gwent Tournament (Quest)': 'Torneio de Gwent (missão)', 'Shopkeeper': 'Comerciante', 'Herbalist': 'Herbalista', 'Innkeeper': 'Taverneiro', 'Merchant': 'Mercador', 'Blacksmith': 'Ferreiro', 'Alchemist': 'Alquimista', 'Armorer': 'Armeiro',
    'Bloody Baron': 'Barão Sanguinário', "Yoana (Armorer's assistant)": 'Yoana (assistente do armeiro)', 'Crippled Kate': 'Kate Aleijada',
}
ESC = {'Feline': 'do Gato', 'Griffin': 'do Grifo', 'Ursine': 'do Urso', 'Wolven': 'do Lobo', 'Manticore': 'da Mantícora'}
NIV = {'Enhanced': 'nível melhorado', 'Enhance': 'nível melhorado', 'Superior': 'nível superior', 'Mastercrafted': 'nível obra-prima'}
PECA = {'steel sword': 'espada de aço', 'silver sword': 'espada de prata', 'crossbow': 'besta', 'armor set': 'conjunto de armadura', 'armour set': 'conjunto de armadura', 'armor': 'armadura', 'gauntlets': 'manoplas', 'boots': 'botas', 'trousers': 'calças'}
RX_EQ = re.compile(r'^(?:Witchergear:\s*)?(?:(Enhanced?|Superior|Mastercrafted) )?(Feline|Griffin|Ursine|Wolven|Manticore)\s*(.+?)(?: Diagrams?)?$')
# nomes como no jogo em portugues: PT-BR Witcher Wiki e guias em portugues; os puramente descritivos foram traduzidos
NOMES = {
    # Pomar Branco
    'Abandoned Village': 'Vila abandonada', 'Broken Bridge': 'Ponte quebrada', 'Cackler Bridge': 'Ponte do Risonho', 'Crossroads': 'Encruzilhada', 'Ford': 'Vau', 'Mill': 'Moinho',
    'Nilfgaardian Garrison': 'Guarnição nilfgaardiana', 'Ransacked Village': 'Vila saqueada', 'Sawmill': 'Serraria', 'Woesong Bridge': 'Ponte da Canção do Desalento',
    # Velen e Novigrad
    'Abandoned Tower': 'Torre abandonada', "Aeramas' Abandoned Manor": 'Mansão abandonada de Aeramas', 'Ancient Oak': 'Carvalho antigo', "Bandits' Camp": 'Acampamento de bandidos', 'Benek': 'Benkelham',
    'Blackbough': 'Ramo Negro', "Boatmakers' Hut": 'Cabana dos construtores de barcos', 'Border Post': 'Posto da Fronteira', 'Burned Ruins': 'Ruínas queimadas', 'Byways': 'Entrepontos', 'Cavern': 'Caverna',
    'Claywich': 'Arginas', 'Coast of Wrecks': 'Costa dos Naufrágios', "Codgers' Quarry": 'Mina dos anciões', "Crow's Perch": 'Poleiro do Corvo', 'Cunny of the Goose': 'O Puteiro da Gansa',
    'Dancing Windmill': 'Moinho de vento dançante', 'Destroyed Bastion': 'Bastião destruído', "Devil's Pit": 'Abismo do Diabo', 'Downwarren': 'Guarida de Baixo', "Dragonslayer's Grotto": 'Gruta do Matador de Dragões',
    'Drahim Castle': 'Castelo Drahim', "Electors' Square": 'Praça dos Eleitores', 'Eternal Fire Chapel': 'Capela do Fogo Eterno', 'Ferry Station': 'Estação da balsa', 'Forest Hut': 'Cabana na floresta',
    'Fyke Isle': 'Ilha Tarrafa', 'Gate of the Hierarch': 'Portão do Hierarca', 'Glory Gate': 'Portão da Glória', 'Grotto': 'Gruta', "Hanged Man's Tree": 'Árvore do Enforcado', "Hangman's Alley": 'Beco do Enforcado',
    'Harpy Feeding Ground': 'Área de caça das harpias', "Herbalist's Hut": 'Cabana de herbalista', 'Hierarch Square': 'Praça do Hierarca', 'Honeyfill Meadworks': 'Destilaria Travessa do Mel', 'House of Respite': 'Casa do Repouso',
    'Inn at the Crossroads': 'Estalagem na Encruzilhada', 'Isolated Hut': 'Cabana isolada', 'Isolated Shack': 'Barraco isolado', 'Lighthouse': 'Farol', 'Loggers Hut': 'Cabana de lenhadores', "Lucian's Windmill": 'Moinho de vento de Lucian',
    "Marauders' Bridge": 'Ponte dos Saqueadores', "Martin Feuille's Farmstead": 'Fazenda de Martin Feuille', 'Midcopse': 'Centrobosque', 'Moldavie Residence': 'Residência Moldavie',
    "Nilfgaardian Army Group 'Center' Camp": 'Acampamento nilfgaardiano (Grupo de Exércitos "Centro")', 'Novigrad Docks': 'Docas de Novigrad', 'Novigrad Gate': 'Portão de Novigrad', "Olena's Grove": 'Gruta de Olena',
    'Oxenfurt Gate': 'Portão de Oxenfurt', 'Oxenfurt Harbor': 'Porto de Oxenfurt', 'Portside Gate': 'Portão do Porto', 'Reardon Manor': 'Mansão Reardon', "Refugees' Camp": 'Acampamento de refugiados',
    'Road to Bald Mountain': 'Estrada para a Montanha Careca', 'Ruined Tower': 'Torre em ruínas', 'Seven Cats Inn': 'Estalagem Sete Gatos', 'Southern Gate': 'Portão Sul', "St. Gregory's Bridge": 'Ponte de São Gregório',
    "Stonecutters' Settlement": 'Assentamento dos pedreiros', 'Temerian Partisan Hideout': 'Esconderijo dos guerrilheiros temerianos', 'The Orphans of Crookback Bog': 'Órfãos do Pântano Retorcido', 'Tretogor Gate': 'Portão de Tretogor',
    'Troll Bridge': 'Ponte do Troll', 'Vegelbud Residence': 'Residência Vegelbud', 'Wastrel Manor': 'Mansão Wastrel', 'Western Gate': 'Portão Oeste', 'Wheat Fields': 'Campos de trigo', 'White Eagle Fort': 'Forte da Águia Branca',
    "Widows' Grotto": 'Gruta das Viúvas', 'The Golden Sturgeon': 'Esturjão de Ouro', 'The Kingfisher': 'Rei-Pescador',
    # Skellige
    'Abandoned Sawmill': 'Serraria abandonada', 'Ancient Crypt': 'Cripta antiga', 'Bay Of Winds': 'Baía dos Ventos', 'Bridge to Kaer Trolde': 'Ponte para Kaer Trolde', 'Clan Tordarroch Forge': 'Forja do clã Tordarroch',
    'Distillery': 'Destilaria', 'Dorve Ruins': 'Ruínas de Dorve', "Druids' Camp": 'Acampamento dos druidas', 'Eldberg Lighthouse': 'Farol de Eldberg', 'Elverum Lighthouse': 'Farol de Elverum', "Freya's Garden": 'Jardim de Freya',
    "Giants' Toes": 'Dedos dos Gigantes', "Holmstein's Port": 'Porto de Holmstein', 'Hov': 'Hovel', 'Kaer Trolde Harbor': 'Porto de Kaer Trolde', 'Lofoten Cemetery': 'Cemitério de Lofoten', 'Marlin Coast': 'Costa do Marlim',
    "Miners' Camp": 'Acampamento dos mineradores', 'Old Watchtower': 'Torre de Vigia Antiga', 'Palisade': 'Paliçada', 'Redgill': 'Guelrúbida', 'Ruined Inn': 'Estalagem em ruínas', "Trail to Yngvar's Fang": 'Trilha para a Presa de Yngvar',
    'Urialla Harbor': 'Porto Urialla', 'Whale Graveyard': 'Cemitério de Baleias', 'Wild Shore': 'Praia selvagem', "Yngvar's Fang": 'Presa de Yngvar', "Yustianna's Grotto": 'Gruta de Yustianna',
    # Kaer Morhen
    'Bastion': 'Bastião', 'Iron Mine': 'Mina de ferro', 'Lakeside Hut': 'Cabana à beira do lago', 'Ruined Watchtower': 'Torre de vigia em ruínas',
    # Toussaint
    'Ardaiso Quarry': 'Pedreira de Ardaíso', 'Arthach Palace Ruins': 'Ruínas do Palácio de Arthach', 'Basane Farm': 'Fazenda Basane', 'Beauclair Palace': 'Palácio de Beauclair', 'Beauclair Port': 'Porto de Beauclair',
    'Belgaard Vineyard': 'Vinhedo Belgaard', 'Castel Ravello Vineyard': 'Vinhedo Castel Ravello', 'Casteldaccia Abandoned Estate': 'Propriedade abandonada Casteldaccia', 'Chuchote Cave': 'Caverna Chuchote', 'Coopers Gate': 'Portão dos Tanoeiros',
    'Coronata Vineyard': 'Vinhedo Coronata', 'Corvo Bianco Vineyard': 'Vinhedo Corvo Bianco', "Count de la Croix's Mill": 'Moinho do Conde de la Croix', 'Dulcinea Windmill': 'Moinho de vento Dulcinea', 'Dun Tynne Castle': 'Castelo de Dun Tynne',
    'Dun Tynne Crossroads': 'Encruzilhada de Dun Tynne', 'Dun Tynne Hillside': 'Colinas de Dun Tynne', 'Fort Astre Ruins': 'Ruínas do Forte Astre', 'Fort Ussar Ruins': 'Ruínas do Forte Ussar', 'Fox Hollow': 'Caverna da Raposa',
    'Gelenser Farm': 'Fazenda Gélenser', "Gran'Place": 'Mercado Principal', 'Habor Gate': 'Portão do Porto', 'Hortense Vineyard': 'Vinhedo Hortência', "Lebioda's Gate": 'Portão de Lebioda', 'Metinna Gate': 'Portão de Metinna',
    'Mont Crane Castle': 'Castelo do Monte da Garça', 'Mère-Lachaiselongue Cemetry': 'Cemitério Mère-Lachaiselongue', 'Nilfgaardian Embassy': 'Embaixada de Nilfgaard', 'Palace Gardens': 'Jardins do Palácio', "Plegmund's Bridge": 'Ponte Plegmundo',
    'Prophet Lebioda Statue': 'Estátua do profeta Lebioda', 'Rioux-Cannes Outpost': 'Posto de Rioux-Cannes', 'Sansretour Valley': 'Vale Sansretour', 'Seidhe Llyghad Amphitheater': 'Anfiteatro Seidhe Llyghad',
    'Termes Palace Runins': 'Ruínas do Palácio de Termes', 'Tesham Mutna Ruins': 'Ruínas de Tesham Mutna', 'The Cockatrice Inn': 'Estalagem da Cocatriz', 'The Silver Salamander Inn': 'Estalagem da Salamandra de Prata',
    'The Pheasantry': 'O Faisão', 'Tourney Grounds': 'Arena do torneio', 'Toussaint Prison': 'Cadeia de Toussaint', 'Trading Post': 'Posto de comércio', 'Trastamara Hunting Cottage': 'Cabana de caça Trastamara',
    # missoes e contratos de Toussaint
    "A Knight's Tale": 'Um coração de cavaleiro', 'A Portait of the Witcher as an Old Man': 'Retrato do bruxo quando idoso', 'Equine Phantoms': 'Fantasmas equinos', 'Extreme Cosplay': 'Cosplay como nos velhos tempos',
    'Goodness, Gracious, Great Balls of Granite!': 'Bondade, beleza e bagos de granito', 'Gwent: To Everything - Turn, Turn, Tournament!': 'Gwent: O jogo mortal', 'King for Hire': 'Cavaleiro de aluguel',
    'Master Master Master Master!': 'O mestre dos mestres', "Mutual Of Becaular's Wild Kingdom": 'No reino selvagem de Beauclair', "Mutual of Beauclair's Wild Kingdom": 'No reino selvagem de Beauclair', 'No Place Like Home': 'Não há lugar como o lar',
    'Paperchase': 'Protocolos perpétuos', 'The Warble of a Smitten Knight': 'O gorjeio de um cavaleiro ferido', 'There Can Be Only One': 'Só pode haver um', 'Till Death Do You Part': 'Descanse em pedaços',
    'Turn and Face the Strange': 'Vire-se e encare o estranho', 'Wine Wars: Belgaard': 'Guerra dos Vinhos: Belgaard', 'Big Game Hunter': 'O grande caçador', 'Bovine Blues': 'Blues Bovino', 'Feet as Cold as Ice': 'Pés frios como gelo',
    'The Tufo Monster': 'O Monstro de Tufo',
}
# regioes que o witcher3map nao tem. Imagens: CD PROJEKT RED, via Witcher Wiki. Locais em pixels da imagem: (categoria, id, x, y, nome, texto, ingles)
_BAUS = [(926, 293), (597, 302), (961, 330), (928, 351), (1024, 353), (1005, 387), (1136, 429), (1045, 450), (1073, 490), (1149, 500), (1128, 506), (1202, 532), (563, 545), (610, 545), (465, 556), (685, 557),
         (1167, 567), (640, 573), (929, 591), (671, 594), (465, 608), (640, 635), (361, 648), (901, 704), (1221, 708), (912, 725), (863, 762), (594, 872), (608, 906), (696, 917)]
EXTRAS = {
    'ilha_neblina': {
        'nome': 'Ilha da Neblina', 'fonte': 'Witcher Wiki (CC BY-SA) · CD PROJEKT RED', 'url': 'https://witcher.fandom.com/wiki/Isle_of_Mists', 'tam': (1536, 1536), 'inicio': [-740, 860, -0.5],
        # a imagem dos baus e um recorte da imagem do mapa, deslocado (102, 192)
        'locs': [('hidden', '%d,%d' % (x + 102, y + 192), x + 102, y + 192, '', 'Baú com itens aleatórios.', '') for x, y in _BAUS] + [
            ('sidequests', 'cabana', 1052, 790, 'Cabana dos anões', 'Bata na porta: os anões só abrem depois que você encontrar Ferenc, Ivo e Gaspard. **Explore a ilha antes**: com os três resolvidos, não dá mais para voltar.', 'Strange Cottage'),
            ('sidequests', 'gaspard', 681, 493, 'Gaspard (farol)', 'Dorme no alto do farol. Escolte até a cabana e acorde quando ele cair no sono. É o único que se salva: deixe por último.', 'Lighthouse'),
            ('sidequests', 'ivo', 1000, 610, 'Ivo', 'Posição aproximada: num arco de pedra ao norte da cabana, com bruxas aquáticas embaixo e harpias no caminho. Não dá para salvar.', ''),
            ('sidequests', 'ferenc', 575, 1130, 'Ferenc', 'Posição aproximada: na costa da península sudoeste, já morto e vigiado por um demônio. Use óleo de relicto.', ''),
        ],
    },
    'mil_contos': {
        'nome': 'Terra dos mil contos', 'fonte': 'Witcher Wiki (CC BY-SA) · CD PROJEKT RED', 'url': 'https://witcher.fandom.com/wiki/Land_of_a_Thousand_Fables', 'tam': (974, 809), 'inicio': [-420, 480, 0],
        'locs': [
            ('signpost', 'inicio', 905, 763, 'Ponto de partida', 'Siga o caminho de pedras amarelas para o oeste. Tudo é ilusão: use sempre a espada de prata. Ao sair, só armas e armaduras ficam com você.', 'Start Point'),
            ('poi', 'grigg', 899, 651, 'Vila Grigg', '', 'Grigg Village'),
            ('sidequests', 'bruxa', 652, 639, 'Cabana da Bruxa Malvada', 'Chefe: óleo de relicto, Quen ativo e Aard para derrubar. Quebre a vassoura quando ela cair. Uma arquespora aparece na ponte antes.', "Wicked Witch's hut"),
            ('sidequests', 'joss', 524, 482, 'Joss', 'Salve dos lobos e pergunte sobre cada feijão. Ele fala tudo ao contrário.', 'Joss'),
            ('sidequests', 'feijao-vermelho', 236, 645, 'Feijão vermelho (casa da vovó)', 'Pule no poço, pegue a capa no corpo de Chapeuzinho, saia pelo túnel e encene o conto. Lobo Mau: óleo de fera e Igni.', "Little Red Riding Hood Grandma's house"),
            ('sidequests', 'feijao-amarelo', 248, 370, 'Feijão amarelo (torre de Rapunzel)', 'Suba por fora. Rapunzel se cura invocando cadáveres: mate-os primeiro. Óleo espectral e Yrden. O feijão está no travesseiro.', "Longlocks' tower"),
            ('sidequests', 'feijao-azul', 87, 241, 'Feijão azul (três porquinhos)', 'Derrube a casa com Aard. Lute com óleo de fera, Igni e Yrden, um de cada vez. O feijão está na mesa.', "Three Little Pigs' home"),
            ('sidequests', 'fita', 407, 178, 'Pequena garota da pederneira', 'Compre a fita (500 coroas) ou ganhe no Gwent e entregue a Syanna: pesa no destino dela no fim da expansão. Salve antes de conversar.', 'Little Flint Girl'),
            ('sidequests', 'ganso', 43, 505, 'Hora de afogar o ganso (cabana de Balbina)', 'Nível 47. Pegue no cartaz ao lado da garota da pederneira e siga as penas até o acampamento de Barba Ruiva. **Perde-se** ao sair pelo poço.', "Duck, Duck, Goosed! Balbina's hut"),
            ('banditcamp', 'barba-ruiva', 104, 690, 'Acampamento de Barba Ruiva', 'Pegue a chave da jaula com Barba Ruiva e solte a gansa. Coma o ovo de ouro antes de sair: ele some.', "Redbeard's camp"),
            ('hidden', 'cavaleiro', 292, 482, 'Cavaleiro morto', 'Armadura de relíquia de Toussaint completa e a espada de aço Vitis. Um fogo-fátuo guia até aqui.', 'Dead knight'),
            ('poi', 'fogo-fatuo', 397, 418, 'Fogo-fátuo', 'Siga até o cavaleiro morto.', "Will o' the wisp"),
            ('hidden', 'pote', 242, 30, 'Pote de ouro', '', 'Pot of Gold'),
            ('poi', 'ursos', 361, 623, 'Toca dos três ursos', 'O feijão não está aqui. Se pegar a comida da mesa, eles acordam e atacam.', "Three Bears' den"),
            ('poi', 'vila', 400, 196, 'Vila nevada', 'O campo ao lado da vila é onde se plantam os três feijões. **Termine tudo antes**: depois do gigante não há volta.', 'Snowy village'),
            ('poi', 'polegarzinha', 188, 211, 'Cidade da Polegarzinha', '', "Thumbelina's town"),
            ('poi', 'dragao', 137, 470, 'Dragão de Vizíma', '', 'Vizima Dragon'),
            ('poi', 'musicos', 258, 542, 'Músicos de Blaviken', '', 'The Musicians of Blaviken'),
        ],
    },
    'vizima': {
        'nome': 'Palácio de Vizíma', 'fonte': 'Witcher Wiki (CC BY-SA)', 'url': 'https://witcher.fandom.com/wiki/Royal_Palace_in_Vizima',
        'lista': 'Sem planta livre do palácio: esta região é uma lista para marcar.',
        'locs': [
            ('sidequests', 'viz-passado', 0, 0, 'Decisões do passado', 'Na conversa com Voorhis (Audiência imperial). Para encontrar Letho em "Fantasmas do passado", diga que ele está vivo. Não dá para mudar depois.', 'Imperial Audience'),
            ('gwent', 'viz-gwent', 0, 0, 'Gwent: nobre nilfgaardiano', 'Num banco do jardim. Dá a carta **Foltest: Mestre do Cerco**, necessária para completar a coleção.', 'Nilfgaardian Nobleman'),
            ('hidden', 'viz-carta', 0, 0, 'Sala secreta do jardim', 'Use os Sentidos de Bruxo para achar o tijolo solto. Dentro há uma carta antiga.', 'Old letter'),
            ('hidden', 'viz-yennefer', 0, 0, 'Baú no quarto de Yennefer', 'Diagramas dos conjuntos Dol Blathanna e Tigre Branco do Oeste (edição Complete). Dá para voltar depois.', 'White Tiger of the West'),
            ('hidden', 'viz-emhyr', 0, 0, 'Dois baús no escritório de Emhyr', 'Têm diagramas. Só abre durante "Irmãos de guerra: Nilfgaard".', 'Brothers in Arms: Nilfgaard'),
        ],
    },
}

sobrou, ingles = set(), set()


def limpa(t):
    t = re.sub(r'<[^>]+>', '', html.unescape(t or ''))
    return re.sub(r'\s+', ' ', html.unescape(t)).strip()


def monstros(t):
    for m in sorted(MON, key=len, reverse=True):
        t = re.sub(r'\b%s\b' % re.escape(m), MON[m], t)
    return t.replace('lvl xx ', '').replace('lvl', 'nível').replace(' and ', ' e ')


def desc(t):
    t = limpa(t)
    if t == 'todo':
        return ''
    extra = []
    m = re.match(r'^A particularly powerful monster (?:\((.*)\) )?guards a valuable cache here$', re.sub(r'^Available after the .*? quest\. ', '', t))
    if m:
        pre = 'Disponível depois da missão "Mestres armeiros" (nível 26). ' if t.startswith('Available') else ''
        return pre + 'Um monstro poderoso guarda este tesouro' + (': ' + monstros(m[1]) + '.' if m[1] else '.')
    m = re.match(r'^A hidden cache of valuable goods(?: \(Guarded by \(?(.*?)\)+)?$', t)
    if m:
        return 'Esconderijo com itens valiosos.' + (' Guardado por: ' + monstros(m[1]) + '.' if m[1] else '')
    m = re.search(r'\s*\((lvl [^()]*)\)$', t)
    if m and not t.endswith('Quest'):
        extra.append('Inimigos: ' + monstros(m[1]) + '.')
        t = t[:m.start()]
    m = re.search(r'Needs to be saved from:\s*(.+)$', t)
    if m:
        extra.append('Antes, precisa ser resgatado' + ('.' if m[1] == 'here' else ' em %s.' % m[1]))
        t = t[:m.start()].strip()
    m = re.match(r'^Level (\d+)(?: - ?| )?(.*)$', t)
    if m:
        extra.append('Nível %s.' % m[1])
        t = m[2].strip()
    for f in sorted(FR, key=len, reverse=True):
        if f in t:
            t = t.replace(f, '\x01' + FR[f] + '\x02', 1)
    def vende(m):
        itens = [i for i in re.split(r',\s*and\s+|,\s*|\s+and\s+', m[1].strip(' .')) if i]
        out = []
        for i in itens:
            if i not in VENDE:
                sobrou.add('vende ' + i)
            out.append(VENDE.get(i, i))
        return '\x01Vende ' + (', '.join(out[:-1]) + ' e ' + out[-1] if len(out) > 1 else out[0]) + '.\x02'
    t = t.replace('Temerian: blinders, saddle, saddlebags, armour', 'TEMERIA')
    VENDE['TEMERIA'] = VENDE['Temerian: blinders, saddle, saddlebags, armour']
    t = re.sub(r'Sells ([^\x01.]+)\.?', vende, t)
    resto = re.sub(r'\x01.*?\x02', '', t).strip(' .')
    if resto:
        sobrou.add(resto)
    return ' '.join([re.sub(r'\s+', ' ', re.sub(r'[\x01\x02]', ' ', t)).strip()] + extra).replace(' .', '').strip()


def rotulo(k, e):
    t = limpa(e.get('popupTitle') or e.get('label'))
    base = CAT[k][1]
    if k == 'poi':
        m = RX_EQ.match(t)
        if m:
            p = m[3]
            for a in sorted(PECA, key=len, reverse=True):
                p = re.sub(re.escape(a), PECA[a], p, flags=re.I)
            p = p.replace(' and ', ' e ').replace(' & ', ' e ')
            return 'equip', p[0].upper() + p[1:] + ' ' + ESC[m[2]] + (' (%s)' % NIV[m[1]] if m[1] else '')
    if k == 'pop':
        return k, base + ' · ' + t.split(' - ')[-1]
    if k == 'gwent':
        q = re.sub(r'\s*(Gwent )?Player$', '', t)
        return k, 'Gwent: ' + (ROT[q] if q[:5] in ('Yoana', 'Blood', 'Cripp') else ROT.get(q, q).lower()) if q and q in ROT and 'Gwent' not in ROT[q] else ROT.get(t, base)
    if k == 'contracts':
        return k, t.replace('Contract: ', '')
    if k in ('signpost', 'sidequests', 'innkeep', 'shopkeeper', 'blacksmith', 'armourer', 'poi', 'brothel'):
        return k, base if t in ('', 'Innkeep') else ROT.get(t, t)
    return k, ROT.get(t, base) if t != 'Herbalist' else base


def em_pt(k, t):
    """(nome em portugues, nome em ingles ou ''); sem traducao confirmada nem descritiva, fica o original."""
    if k not in ('signpost', 'sidequests', 'contracts', 'innkeep') or t in ROT.values() or t in [v[1] for v in CAT.values()]:
        return t, ''
    pt = NOMES.get(t)
    if pt is None:
        ingles.add(t)
        return t, ''
    return pt, '' if pt == t else t


def main():
    src = json.load(open(sys.argv[1]))
    cats = {k: {'t': v[1], 'en': k, 'p': v[2], 'c': '#444', 'e': ''} for k, v in CAT.items()}
    groups = [{'id': k, 's': v[0], 't': v[1], 'c': [k], **({'d': 1} if v[3] else {})} for k, v in CAT.items()]
    for r, nome in REG.items():
        m, locs, ids = src[r], [], set()
        for k, es in m['d'].items():
            for e in es or []:
                kk, t = rotulo(k, e)
                t, en = em_pt(k, t)
                if k == 'gwent' and 'Skellige Card' in e.get('popup', ''):
                    kk = 'gwentsk'
                d = '' if k == 'signpost' else desc(e.get('popup'))
                for la, lo in e['coords']:
                    i = '%s:%s,%s' % (k, la, lo)
                    if i in ids:
                        continue
                    ids.add(i)
                    locs.append([i, kk, la, lo, t, d, ''] + ([en] if en else []))
        out = {
            'nome': nome, 'fonte': 'witcher3map (CC BY-NC-SA) · CD PROJEKT RED', 'url': 'https://github.com/witcher3map/witcher3map', 'filtro': 'witcher3',
            'tiles': 'mapas/witcher3/%s/{z}/{x}/{y}.webp' % r, 'crs': 'geo' if r in ('white_orchard', 'skellige') else 'tms', 'fotos': '', 'pins': 'icons/mapa/witcher3/', 'ext': 'png', 'centro': 1,
            'minZoom': 1, 'minNativo': 2, 'nativeZoom': 5, 'maxZoom': 7, 'foco': 5, 'fundo': '#1b1712', 'limites': [m['sw'], m['ne']], 'inicio': INICIO[r],
            'sections': [{'id': a, 't': b} for a, b in SEC], 'groups': groups, 'cats': cats, 'locs': locs,
        }
        json.dump(out, open('data/mapa-witcher3-%s.json' % r, 'w'), ensure_ascii=False, separators=(',', ':'))
        print(nome, len(locs))
    for chave, x in EXTRAS.items():
        locs = []
        for cat, ident, px, py, t, d, en in x['locs']:
            locs.append(['%s:%s' % (cat, ident), cat, -py, px, t, d, ''] + ([en] if en else []))
        assert len({l[0] for l in locs}) == len(locs)
        out = {'nome': x['nome'], 'fonte': x['fonte'], 'url': x['url'], 'filtro': 'witcher3', 'pins': 'icons/mapa/witcher3/', 'ext': 'png', 'centro': 1, 'fotos': '', 'fundo': '#1b1712'}
        if x.get('lista'):
            out['lista'] = x['lista']
        else:
            w, h = x['tam']
            out.update({'imagem': 'mapas/witcher3/%s.webp' % chave, 'crs': 'img', 'minZoom': -2, 'maxZoom': 2, 'foco': 1, 'limites': [[-h, 0], [0, w]], 'inicio': x['inicio']})
        out.update({'sections': [{'id': a, 't': b} for a, b in SEC], 'groups': groups, 'cats': cats, 'locs': locs})
        json.dump(out, open('data/mapa-witcher3-%s.json' % chave, 'w'), ensure_ascii=False, separators=(',', ':'))
        print(x['nome'], len(locs))
    print('sem traducao:', sorted(sobrou))
    print('ficou em ingles:', sorted(ingles))


if __name__ == '__main__':
    main()
