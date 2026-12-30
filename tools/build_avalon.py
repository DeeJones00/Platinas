"""Gera guides/tainted-grail-trofeus.txt. Nomes e descricoes oficiais em pt-BR; dicas com palavras proprias.
Uso: python3 tools/build_avalon.py ach_brazilian.json ach_english.json (IPlayerService/GetGameAchievements, app 1466060)"""
import json, sys
load = lambda f: {a['internal_name']: a for a in json.load(open(f))['response']['achievements']}
PT, EN = load(sys.argv[1]), load(sys.argv[2])
G = {'p': ('🏆', 'Platina'), 'o': ('🥇', 'Ouro'), 's': ('🥈', 'Prata'), 'b': ('🥉', 'Bronze')}
used, out = set(), []

def sec(t, *notes):
    out.append('# ' + t); out.extend('> ' + n for n in notes)
def tr(i, tags, *how, g='b'):
    used.add(i); ico, gt = G[g]
    out.extend(['- ' + PT[i]['localized_name'], f'> @ico {ico}', f'> @tag {gt}'])
    out.extend('> @tag ' + t for t in tags)
    if PT[i]['localized_name'] != EN[i]['localized_name']: out.append('> Original: ' + EN[i]['localized_name'])
    out.append(f"> {gt} · {PT[i]['localized_desc']}"); out.extend('> ' + h for h in how)
def it(t, *how): out.append('- ' + t); out.extend('> ' + h for h in how)

out += ['> ' + x for x in [
 '66 troféus no PS5: 61 do jogo base (1 platina, 1 ouro, 4 pratas, 55 bronzes) e 5 da expansão Sarras, que não contam para a platina. 0 online.',
 'Dá para fazer tudo em uma jogada só, mas há troféus que se perdem: eles têm a etiqueta **perdível**. Guarde um save por região.',
 'Roteiro: 1) Sanatório Insular com calma; 2) Guampas inteira antes de puxar a Excalibur; 3) Cuanacht com as guildas; 4) Espadas Abandonadas e a assembleia; 5) áreas secretas e final verdadeiro.',
 'Ponto sem volta: a entrada do Conclave Calcinado (Charred Conclave), no fim do ato 3. Depois do final dá para voltar ao mundo e terminar a limpeza.',
 'As fontes de missões e lugares estão em inglês, por isso eles aparecem assim aqui; confira o nome no seu jogo.',
 'Nomes oficiais em português: Tainted Grail: The Fall of Avalon (Questline). Graus do PS5: Platinum Pursuit. Dicas conferidas em BrokenBuilds, TheGamer, GrindnStrat, Patch Crazy e guias da comunidade; texto próprio.']]

sec('Não perca (por ordem)', 'Lista rápida para riscar enquanto joga. Os detalhes estão em cada troféu.')
it('Pegue a carta antiga perto da sua cela', 'Sanatório, bem no começo. À esquerda da cela, sala com um guarda morto, dentro de uma caixa.')
it('Pegue a plaqueta de Ninian no laboratório trancado', 'Sanatório. A chave está com um Sacerdote Vermelho, ou entre pelo túnel com a picareta do corredor.')
it('Mate Caradoc e leve a armadura completa dele', 'Sanatório, na praia, antes de entrar no barco. Guarde as peças, não venda.')
it('Não abra o portão da fortaleza antes de falar com o intendente', 'Guampas. Não fale com o bêbado do portão: a conversa abre a passagem.')
it('Aceite a poção de Jann Heber na primeira conversa', 'Guampas, enfermaria da fortaleza. Ele só oferece uma vez.')
it('Trate Alisa bem desde a primeira conversa', 'Guampas, taverna da vila.')
it('Não mate o guarda cansado da baía dos contrabandistas', "Guampas, Smuggler's Bay.")
it('Não venda o anel que reduz dano de queda', 'Se vender, não aparece outro.')
it('Use a vara de pesca no Flagelo dos Mares', 'Guampas. O chefe não volta: salve antes da luta.')
it('Salve antes de puxar a Excalibur', 'Guampas.')
it('Salve antes de chegar perto de uma bocarra dormindo', 'Cuanacht. Faça carinho antes de matar.')
it('Aceite infectar a rainha Sagremor', 'Cuanacht, antes da luta com ela.')
it('Salve antes de cada escolha das quatro tribos', 'Espadas Abandonadas.')
it('Complete as áreas secretas e as tumbas antes do Conclave Calcinado', 'Fim do ato 3.')

sec('Platina', 'Ganha sozinha quando os outros 60 do jogo base caem.')
out += ['- The Fall of Avalon', '> @ico 🏆', '> @tag Platina', '> @tag automático', '> Platina · Desbloqueie todos os troféus.', '> A expansão Sarras não é necessária.']

sec('História (8)', 'Automáticos. As decisões mudam a história, não o troféu.')
tr('theOnceAndFutureKing', ['história'], 'Fim do prólogo, no Sanatório Insular.', g='s')
tr('theHollowBlade', ['história'], 'Missão A World to Win, na fortaleza. Puxar a espada drena sua vida: leve comida e poções. Veja antes o troféu Com minhas próprias mãos.', g='s')
tr('theFateOfTheHorns', ['história'], 'Fim de Shadow of the Horns: Galahad ou One-Eye. Cai dos dois jeitos, mas **matar Galahad e ficar do lado do capitão Breandan** é o caminho que mantém todos os outros troféus abertos.')
tr('theShieldOfAvalon', ['história'], 'História de Cuanacht.', g='s')
tr('chainsOrFreedom', ['história'], 'Fim da história de Cuanacht. Qualquer escolha serve.')
tr('crownOfAshes', ['história'], 'História das Espadas Abandonadas.', g='s')
tr('shadowOfTheGiants', ['história'], 'Fim da história das Espadas Abandonadas. Qualquer escolha serve.')
tr('kingOfAvalon', ['história'], 'Qualquer final serve. Se já fez as áreas secretas, escolha o Fuso da Vida e ganhe junto o Além do véu.', g='o')

sec('Sanatório Insular (2)', 'Prólogo. Depois que você entra no barco não volta mais.')
tr('noChainsNoDestiny', ['perdível'], 'Avance até a praia do barco e ataque Caradoc antes de embarcar. Ele é forte: salve antes. **Pegue as cinco peças da armadura do corpo**, usadas em Identidade dupla.')
tr('forgedInLoss', ['perdível'], 'Pegue a carta à esquerda da sua cela, na sala do guarda morto. Em Cuanacht, resolva a missão do coração de Beor, fale com o ferreiro Erfyr e entregue a carta pela conversa (missão Unforgettable).')

sec('Guampas (15)', 'Primeira região aberta (Horns of the South). É onde mais se perde troféu.')
tr('gatesAreUnnecessary', ['perdível'], 'Entre na fortaleza sem passar pelo portão: há uma abertura do lado da praia, nadando ou pelo caminho da vila. Fale com o intendente Fearghas e só depois abra o portão.')
tr('theOraclesCluck', ['perdível'], '1) Beba a poção de Jann Heber na primeira conversa, escolhendo logo as falas da poção.', '2) Muriel é uma galinha branca. Guampas: horta no alto da torre oeste da fortaleza.', '3) Cuanacht: parte baixa da cidade, perto do chiqueiro.', '4) Espadas Abandonadas: do lado de fora de Theud, na ponte quebrada. Pergunte o que ela vai fazer agora e insista para ela voar.', 'Fale na ordem das regiões.')
tr('doubleIdentity', ['perdível'], 'Vista a armadura completa de Caradoc e fale com ele do lado de fora da Lair of the Beast, a caverna perto da praia.')
tr('bloomingFriendship', ['perdível'], "Guarda cansado na entrada de Smuggler's Bay. Fale que tem negócios com Arnulf e quer comprar um saco de bloom, pegue a chave, fale de novo, fume e coma com ele e escolha “melhor amigo”.")
tr('yoursForever', ['perdível'], 'Alisa, na taverna da vila: seja gentil em todas as falas e faça as missões dela (The One Percent, Farewell Lady Alisa, My Fair Lady, Fit for a Lady). No fim, pergunte se o presente é de namoro.', 'Se perdeu, dá para namorar Beor em Cuanacht: refaça o coração dele e entregue a ele (custa uns 30 de vida máxima).')
tr('byMyOwnHand', ['perdível'], 'Puxe a Excalibur **antes** do ritual com o Senhor dos Mares. A espada drena vida muito rápido: vá com vida alta (nível 20 a 25 é tranquilo), poções ou ensopados no atalho e o poder do Artur cheio para desacelerar o tempo. Salve antes.')
tr('theDeadliestCatch', ['perdível'], "Só o golpe final precisa ser com a vara de pesca. O chefe fica no fim da caverna Castaways' Cove, abaixo do templo da Mãe de Todos, na missão The Last Voyage. Não volta: salve antes.")
tr('waaaoooaagghh', ['perdível'], 'O anel está num corpo perto do Ruined Broch: do ponto de viagem, siga para o sul entre as árvores até o penhasco. Salve, equipe e pule. Se vender o anel, perde o troféu.')
tr('theKeeperOfTheSouth', ['perdível'], 'Fique do lado do capitão Breandan, mate Galahad, ouça o segredo do capitão e ajude a convencer Fearghas. Conserte o gongo, faça o ritual dos Sentinelas e volte ao capitão.')
tr('justiceDelivered', [], "Depois de virar Sentinela, limpe os bandidos nas missões Restoring Order: Gallows, Little Grove, King's Road e Merchant Ruins.")
tr('honorOverLife', ['perdível', 'coletáveis'], 'São 13 plaquetas e a primeira só existe no Sanatório. Veja a lista abaixo e **entregue todas de uma vez** a Fearghas; aos poucos já deu bug.')
tr('penMightierThanSword', [], 'Compre o caderno com Órlaith, na fortaleza. Basta o golpe final: enfraqueça um inimigo fraco e termine com o caderno.')
tr('newFriend', [], 'Pegue o ovo da Fera no fim da Lair of the Beast. Ande 5.000 passos com ele (a descrição do ovo conta) e descanse numa fogueira.')
tr('ironic', [], 'Rumpolt Finnini aparece depois da missão The Silk Road, de Órlaith. Faça 120 Days of Herring and Cheese para aprender o feitiço e use nele. Precisa de bastante mana.')
tr('theFisherKingsSuccessor', ['coletáveis'], 'Pesque em toda água que encontrar, de dia e de noite; o diário de pesca mostra o que falta. O jogo pedia 6 espécies e, depois de uma atualização, 35.', 'Atalho: um vendedor de peixes na costa perto da vila das Guampas vende as espécies, por cerca de 500 de ouro cada. Ele costuma aparecer só perto do ato 3.', 'O Really Special Herring vem da missão de Rumpolt. A carpa de barbatana vermelha (Redfin Carp) sai no rio entre Ancient Cromlech e Roscree.')

sec('Cuanacht (11)', 'Segunda região. Tem o maior número de missões; faça as guildas com calma.')
tr('theCostOfCuriosity', ['perdível'], 'Salve antes, chegue numa bocarra (Croakmaw) dormindo e faça carinho. Você perde o braço e fica sem armas de duas mãos: carregue o save depois. Se matar a que dorme, ela volta acordada.')
tr('theSporebornKing', ['perdível'], 'Aceite o pedido do homem-cogumelo de infectar Sagremor e faça isso antes da luta com a rainha.')
tr('theAudience', [], 'Vença a rainha Sagremor. Faça antes O rei fúngico.')
tr('shacklesOfFaith', [], 'Missão da Voz. Qualquer escolha serve.')
tr('aileisHealthcareSystem', [], 'Missões de Ailei no hospital: The Broken Hourglass, The Price of Healing, Measured Mercy e Oh Merry Men. Faça todas.')
tr('forAcademicPurposes', ['coletáveis'], 'São 7 livros, todos na livraria de Vrell, na praça principal: 5 à venda e 2 para furtar. Precisam estar **juntos no inventário**, não no baú; abra cada um. Veja a lista abaixo.')
tr('shouldntHaveDoneThat', [], 'Ponto de viagem da fazenda de Cuanacht, no campo de trigo. Acerte o monstro de palha com magia ou flecha de fogo. Tocha também serve.')
tr('homeSweetHome', [], 'Casa nas Guampas por cerca de 20 mil de ouro ou em Cuanacht por cerca de 50 mil. Casa ganha de graça não conta.')
tr('fateOfTheCrows', [], "Comece em Spread Your Wings, nas Guampas, com Vidar. O caminho certo é entregar Vidar, entrar para os Corvos e fazer todas as missões deles: No Place for Strays, The Killers of Reason, Cuckoo's Egg, Hold Her Head High, Wayward Son e Sweet Dreams.")
tr('theSparkOfCreation', [], "Entre para a Guilda dos Alquimistas na Mistbearer's Den, nas Guampas, e termine a série de missões pelas três regiões, até The Baneful Choir. Leve o diário de Caelum no inventário, sem ele a série pode travar.")
tr('lastOneOfTheSeason', [], 'Trevárvore (Gloomfrond) parece uma árvore até você chegar perto. Aparece com as missões da Guilda dos Alquimistas; termine Over My Dead Bodies.')

sec('Espadas Abandonadas (2)', 'Terceira região (Forlorn Swords).')
tr('andMyAxe', ['perdível'], 'As quatro tribos precisam mandar enviado. Salve antes de cada uma:', '**Sveinn** (The Breach): fale com Barlaam, aceite matar o Pai do Gamo e termine com ele.', '**Theud** (The Sleep That Never Comes, com Skuld): peça que Yngvi vá à assembleia e diga que ela cumpriu o dever com a tribo.', "**Ulfr** (Rise the Mountain, Face the Storm, com Keltr): escolha **Stron'ner** como chefe.", '**Volker**: termine as missões de Angsvar; as escolhas não importam.', 'Cai depois de pegar a Coroa, ao encontrar os chefes do lado de fora. Saia pelo elevador, viagem rápida não conta.')
tr('theStonewarden', [], "Cerca de 20 missões pelas três regiões. Começa nas Guampas com Ugh'we, no acampamento Dál Riata (Echoes in the Stone), e termina em Conquered Scars. Faça a parte de cada região antes de avançar a história.", 'Guarde Wyrdstone (4 ou mais), 3 minérios de meteorito e 30 teias etéreas (Ethereal Cobwebs): as missões pedem.')

sec('Nas três regiões (3)', 'Um pedaço em cada região.')
tr('pilgrimOfTheWilds', ['coletáveis'], '9 santuários, 3 por região. Interaja e mate os três cervos fantasmas (cerca de 20 segundos para cada); só visitar não conta. Limpe a área, beba uma poção Last Stand, encha o poder do Artur para desacelerar o tempo e salve. Se falhar, descanse 24 horas. Veja a lista abaixo.')
tr('trinity', [], 'Abigor nas Guampas, Beherit em Cuanacht e Cobalt nas Espadas Abandonadas. Não atacam primeiro: fale e peça o duelo. Continuam lá depois do final.', 'Abigor: ruínas perto da entrada da fortaleza.', 'Beherit: norte de Cuanacht, no alto dos campos do monstro de palha, onde a estrada passa pelo penhasco.', 'Cobalt: caverna no sudeste, ao sul do ponto de viagem das planícies.')
tr('strider', ['história'], 'Visite Guampas, Cuanacht e Espadas Abandonadas.')

sec('Segredos e final verdadeiro (2)', 'Deixe para o fim do ato 3, com save. Os passos estão na lista logo abaixo.')
tr('bleedingHeartOfThePlague', [], 'Está no fim da segunda área secreta, em Cuanacht. Ouça a conversa até o fim.')
tr('beyondTheVeil', ['perdível'], 'Complete as 3 áreas secretas e as 5 tumbas. No Conclave Calcinado aparece a opção de usar o Fuso da Vida; escolha e vença Caradoc.')

sec('Passo a passo do final verdadeiro')
it('Área secreta 1: Guampas', 'Depois de tirar a Excalibur. Use o aparelho dos antigos (Fore-Dweller) e ouça o Tecelão até acabarem as falas.')
it('Área secreta 2: Cuanacht', 'Depois da área 1 e do Escudo. Vença o cavaleiro dos antigos, toque na pedra brilhante, ouça o Tecelão e, no fim, o Coração sangrento.')
it("Área secreta 3: Weaver's Sanctum, nas Espadas Abandonadas", 'Atrás de uma cachoeira. Ouça o Tecelão, vença-o e pegue o Fuso da Vida.')
it('Tumba de Lancelot', 'Ilha inicial. Abre com a Excalibur. Fale até o fim, toque no sarcófago, mate o Eldritch Reaver e volte a Lancelot.')
it('Tumba de Gawain', 'Cuanacht, perto do rio a oeste da cidade. Abre com o Escudo.')
it('Tumba de Dagonet', 'Cuanacht, na mesma área do rio. Abre com o Escudo.')
it('Tumba de Galahad', 'Nordeste das Espadas Abandonadas. Abre com a Coroa.')
it('Última tumba dos cavaleiros', 'Nordeste das Espadas Abandonadas. Abre com a Coroa.')
it('Confira se Fionola apareceu na saída de cada tumba', 'Se ela não aparecer, a tumba não contou.')

sec('Combate (5)')
tr('unleashTheLegend', [], 'Junte cinco inimigos fracos (redcaps ou zumbis), ative o poder do Artur e mate todos antes de acabar.')
tr('masterOfOne', [], 'Use sempre o mesmo tipo de arma ou magia; chega ao máximo no fim do jogo.')
tr('bearHanded', [], 'Só o golpe final. Enfraqueça o urso, guarde a arma e termine no soco.')
tr('softUnderbelly', [], 'Flechas na cabeça são o jeito mais rápido.')
tr('myWolvesAreBetterThanYours', [], 'Aprenda o feitiço de invocar lobos e deixe que eles deem o golpe final. Dá para repetir a mesma alcateia carregando o save.')

sec('Naturais e contadores (12)', 'Caem jogando. Confira os números no fim.')
tr('theJourneyBegins', [], 'Primeira hora.')
tr('markedByAvalon', [], 'Durante as Guampas ou o começo de Cuanacht.')
tr('forgedInTheWyrdness', [], 'Durante Cuanacht.')
tr('aLegendInTheMaking', [], 'Perto do fim, fazendo as missões secundárias.')
tr('handsOfCreation', [], 'Qualquer bancada. Flechas valem.')
tr('masterChef', [], 'Cozinhe todo ingrediente que achar nas fogueiras.')
tr('brewItYourself', [], 'Poções baratas na bancada de alquimia.')
tr('theOnePercent', [], 'Tenha 10 mil de ouro ao mesmo tempo. Junte antes de comprar a casa.')
tr('keylessEntrySpecialist', [], 'Arrombe tudo desde o início e leve gazuas.')
tr('pagesOfExperience', [], 'Leia livros e fale com os personagens.')
tr('itsAlive', [], 'Plante uma semente de abóbora num canteiro e volte depois de uns 30 minutos.')
tr('preyOfTheWyrd', [], 'Durma ao ar livre durante a Noitestranya, fora de abrigo e sem teias de proteção.')

sec('Plaquetas dos Sentinelas (13)', 'Troféu Honra acima da vida. Uma no Sanatório, doze nas Guampas; a maioria está no mapa do jogo.')
TAGS = [('Ninian', 'Sanatório Insular, laboratório trancado. Aceite acabar com o sofrimento dele e reviste. **Perdível.**'),
 ('Acampamento da praia inicial', 'Da praia onde você acorda, suba as pedras a noroeste até um pequeno acampamento e procure na beirada.'),
 ('Entrada da mina alagada', 'Praia em ruínas a oeste da inicial, ao lado de uma fogueira acesa.'),
 ('Dentro da mina alagada', 'Nade em volta da grade baixada, mergulhe sob a ponte e siga a fenda. O corpo está preso entre as pedras.'),
 ('Cabana dos Redcaps', 'Ao sul da fortaleza, pela faixa de areia. Cabana de madeira na praia.'),
 ('Ravina', 'Entre o farol e a fortaleza. Desça escorregando ou venha nadando.'),
 ('Farol', 'Na porta do farol, vire à esquerda e contorne. Há um baú e um corpo.'),
 ('Pate', 'Muralha norte da fortaleza. Leia a carta e conte a verdade; dias depois o corpo dele está embaixo do penhasco. Uma atualização tirou esta da conta do troféu, mas pegue se der.'),
 ('Vila submersa: casa de pedra', 'Suba pelo andaime na margem.'), ('Vila submersa: casa de madeira', 'Último andar da casa perto da outra.'),
 ("Ponte da King's Road", 'A oeste da ponte, bem embaixo das ruínas, ao lado de uma pedra grande.'),
 ('Portão Leste', 'No alto do portão, onde você enfrenta Fingerless Colm. Suba pelo andaime a partir da forca.'),
 ('Cripta do cemitério', 'Forgotten Cemetery, missão Dead as Dreams. Passagem secreta em frente à base de Yorath, no nicho acima da câmara principal.')]
for t, h in TAGS: it(t, h)

sec('Santuários do Pai do Gamo (9)', 'Troféu Peregrinação selvagem. Direções a partir dos pontos de viagem.')
SHR = [('Guampas 1: Deserted Settlement', 'Leste pela mata, ao norte da estrada, depois um pouco para o sul.'),
 ('Guampas 2: Ruined Broch', "Noroeste, passando as pedras. Se chegar à King's Road em ruínas, passou do ponto."),
 ('Guampas 3: Abandoned Village', 'Norte até a ponte, atravesse, vire à esquerda e siga para oeste entre duas pedras até o fim.'),
 ('Cuanacht 1: The Swamp', 'Poucos passos a leste, entre as árvores retorcidas.'),
 ('Cuanacht 2: Wyrd Tower', 'Sudoeste e, na bifurcação, leste. À esquerda, num campo de flores rosa.'),
 ('Cuanacht 3: The Plains', 'Estrada para leste, passe as pedras com galhadas e, quando abrir, vá para o sul.'),
 ('Espadas 1: Zone Gate 2', 'Sul, passando o Northern Gate. Contorne a pedra grande pelo sul e suba.'),
 ('Espadas 2: Frozen Lake', 'Norte pela pontezinha até o cruzamento. Fica a nordeste, do outro lado da estrada.'),
 ('Espadas 3: Ulfr Village', 'Leste, desça pelo elevador de madeira e siga para o norte junto ao paredão.')]
for t, h in SHR: it(t, h)

sec('Livros da Liliana (7)', 'Troféu Para fins acadêmicos. Livraria de Vrell, em Cuanacht. Furte antes de comprar e salve antes.')
for t, h in [('Beautiful Liliana in the Dal Riata Captivity', 'Comprar.'), ('Beautiful Liliana in the Chamber of Ecstasy', 'Comprar.'),
 ('Beautiful Liliana and the Lustful Marquise', 'Comprar.'), ('Beautiful Liliana and the Lustful Marquise, Vol. 2', 'Comprar.'),
 ('Beautiful Liliana and the Forbidden Pleasure', 'Comprar.'), ('Beautiful Liliana in the Dungeons of Perversion', 'Furtar.'),
 ('Beautiful Liliana Returns to the Chamber of Ecstasy', 'Furtar.')]: it(t, h)

sec('Expansão Sarras (5) · fora da platina', 'Só com a expansão Sanctuary of Sarras. Abre no ato 2: descanse numa fogueira em Cuanacht, fale com The Lost One (missão The Descent) e pegue o barco na Sarras Chapel, no sul de Cuanacht. Os inimigos seguem o seu nível.')
tr('theSanctuaryOfSarras', ['expansão', 'história'], 'Cai ao entrar no reino submarino.')
tr('theAwakeningOfSarras', ['expansão', 'história'], 'Automático na história da expansão.', g='s')
tr('theMelodyOfSarras', ['expansão', 'história'], 'Reúna os organistas nas missões principais, entre elas Fire of the Mind e Visceral Ends.', g='s')
tr('theGildedMiracle', ['expansão', 'perdível'], 'Fale com Vosk para abrir The Wandering Miracle, salve e siga para Ulcerate. Faça antes de terminar a expansão. As fontes que consegui ler não trazem os passos finais.', g='s')
tr('theFateOfSarras', ['expansão', 'história'], 'Final da expansão. Termine antes tudo o que quiser em Sarras: a região pode fechar depois.', g='o')

assert used == set(PT), set(PT) ^ used
import re
t = '\n'.join(out).replace('**', '') + '\n'  # o leitor nao mostra negrito
print({k: len(re.findall(f'@tag {k}\n', t)) for _, k in G.values()}, 'itens', len(re.findall('^- ', t, re.M)))
for m in re.finditer(r'^# (.*?) \((\d+)\)(.*)\n((?:(?!# ).*\n)*)', t, re.M):
    n = len(re.findall('^- ', m[4], re.M)); assert n == int(m[2]), (m[1], m[2], n)
open('guides/tainted-grail-trofeus.txt', 'w').write(t)
