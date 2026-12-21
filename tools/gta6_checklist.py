"""Checklist de 100% de GTA VI (35 requisitos), em PT-BR, adaptado do PowerPyx:
https://www.powerpyx.com/gta-6-100-completion-checklist-guide/
Cada item: (chave, título, [detalhes], [tags]). Grupos: (título, nota, [itens])."""

NOTES = [
    "Guia adaptado do PowerPyx (uso pessoal), em português. Dá o troféu 'A Long Road' (ouro), necessário para a platina.",
    "O checklist abre depois da história (Progresso > Estatísticas > 100% de conclusão), mas tudo o que você fez antes já conta. Nada é perdível: tudo dá para fazer depois da história. Os requisitos são generosos: perto de 60% de conclusão real.",
    "Só exigem 100%: Roubos (bancos, Payday Loans, Smash 'N' Grabs parcial), Descobertas Submarinas, Estandes de tiro, Corridas de drone e a questline de caça de Bret. O resto pede só uma parte.",
    "As listas de locais de cada item estão no guia 'Colecionáveis e atividades'. Marque aqui quando o requisito inteiro estiver cumprido.",
    "Ganhe tempo: faça as Missões Opcionais assim que aparecem, escaneie veículos com o Waink (↑ + R1) e estude animais com o binóculo (L1 > ↑ > R1) desde o começo.",
]

GROUPS = [
    ("História e tarefas (12)", "", [
        ("story", "Story Completion – terminar a história", ["Termine a história principal (5 capítulos)."], ["história"]),
        ("opt", "100 Optional Tasks – 100 tarefas opcionais", [
            "Tarefas opcionais são os ícones de fundo preto com letras rosa (o contrário das missões principais, rosa com letras pretas) e os ícones roxos do mapa.",
            "Há de 200 a 300 no jogo; você passa de 100 sozinho fazendo o resto. Cada entrega de carro de Moses e Randy conta +1; cada laboratório de Tyrone; cada uma das 18 meditações; os desafios de pesca de Cal; e as missões de Strangers & Freaks.",
            "Algumas tarefas opcionais da história se perdem (por exemplo, roupas da Lucia antes de ela sair da prisão), mas não faz diferença."], ["acumulativo"]),
        ("gang", "39 de 39 Gang Operations limpas", [
            "Operações de Gangue (ou Ilegais) ficam com ícone amarelo quando você chega perto. São 39 e é preciso terminar todas: pegar todos os itens valiosos de cada local (passe o cursor no ícone para ver quantos tem). 19 ficam marcadas pela história.",
            "Reaparecem depois de um tempo se você esquecer um item: não é perdível, mas a espera é longa. Lista: guia 'Colecionáveis e atividades'."], ["roubo", "39 locais"]),
        ("bank", "22 de 22 Bank Jobs completos", [
            "Liberados depois da missão Credit Check (Meet Raul's Crew), Capítulo 3, que também dá o Dye Pack Jammer. Os bancos ficam com ícone verde ao revelar o mapa (Mapa > Roubos > Bank Jobs; verde claro = feito, verde escuro = incompleto).",
            "Bancos pequenos têm Cash Drawer e Safe: roube os dois para contar. Os Grandes Bancos também têm o Vault (cofre), liberado depois da missão opcional That's Where The Money Is… (Capítulo 4): siga o carro-forte até o banco, entre no cofre aberto e roube. Até $205.000 por banco. Dá 4 estrelas: fuja de moto rápida e troque de veículo.",
            "Total: 14 pequenos + 8 grandes = 22. Lista: guia 'Colecionáveis e atividades'."], ["roubo", "depois do Cap. 3"]),
        ("payday", "7 de 7 Payday Loans completos", [
            "Liberados depois de Credit Check (Capítulo 3). Aparecem com ícone verde de mão. Aponte a arma ao caixa, pegue o dinheiro do balcão, entre na sala dos fundos e abra o cofre, e depois escape da polícia."], ["roubo", "depois do Cap. 3"]),
        ("smash", "34 de 35 Smash 'N' Grabs completos", [
            "Casas de penhor (Pawn Shops) e joalherias. Para contar, roube cada uma ao menos uma vez, inclusive o cofre da sala dos fundos (só quebrar a vitrine pode não contar). Pawn Shops: depois de Coffee Break (Cap. 2). Joalherias: depois de Yasmani's Jewelry Jobs (Cap. 3)."], ["roubo"]),
        ("stick", "50 de 91 Stick Ups completos", [
            "Assaltos a lojas de conveniência, fast food e lojas de bebidas: entre, aponte a arma para o atendente, pegue o dinheiro e saia. Precisa de 50 lojas diferentes (o mapa mostra 91). Aparecem ao revelar o mapa (Mapa > Roubos > Stick Ups)."], ["roubo", "50 lojas"]),
        ("narc", "$100.000 em narcóticos vendidos (fenced)", [
            "Narcóticos são mercadoria roubada encontrada em Operações de Gangue e dentro dos Cocaine Flamingos. Venda a qualquer Fence. Cai sozinho roubando as Operações de Gangue."], ["acumulativo"]),
        ("jewel", "$100.000 em joias vendidas", [
            "Joias vêm de joalherias (Cash 'N' Grabs), liberadas depois de Yasmani's Jewelry Jobs (Cap. 3): quebre as vitrines, abra o cofre dos fundos e venda a qualquer Fence. Cai sozinho."], ["acumulativo"]),
        ("marked", "$250.000 em Marked Bills vendidas", [
            "Marked Bills vêm de Bancos e Payday Loans (depois do Dye Pack Jammer, Cap. 3). Vendidas a um Fence. Um único Grande Banco rende até $205.000. Cai sozinho."], ["acumulativo", "mesmo do troféu Dime on the Dollar"]),
        ("vault", "8 de 8 cofres (Vaults) roubados", [
            "Há 8 cofres nos 8 Grandes Bancos e todos são obrigatórios. Liberados perto do fim do jogo, depois de That's Where The Money Is… (Cap. 4). Pague $10.000 a Yasmani por dicas de carros-fortes (antes faça as missões dele: roubar 2 Payday Loans). Leve o parceiro e entregue uma bolsa quando não aguentar mais carregar (segure →)."], ["roubo", "depois do Cap. 4"]),
        ("vehfence", "$200.000 em veículos vendidos", [
            "Veículos podem ser vendidos depois da missão Moses (Take A Vehicle to Moses), Cap. 2: no começo, só carros sem rastreador, na garagem de Moses em Port Gellhorn. No Cap. 3 libera carros com rastreador padrão em qualquer Pay 'n' Spray (cerca de $2.500+ cada).",
            "Faça também a Wish List de Randy (necessária para o troféu Supply & Demand): carros esportivos pagam muito mais (cerca de $35.000+ em perfeito estado). Quase de graça se você fizer a questline de Randy."], ["acumulativo"]),
    ]),
    ("Exploração e atividades (20)", "", [
        ("kenton", "5 de 7 Kenton Sets completos", [
            "Questline 'Search the Dive Sites' de Kenton: mergulhos de tesouro (naufrágios). Ele fica marcado no Capítulo 1, some um tempo e volta entre os Caps. 2-3. Traga os tesouros e ele marca os próximos locais. Só 5 dos 7 conjuntos são necessários. Acompanhe em Progresso > Personagens > Kenton Rees e Progresso > Coleções > Kenton's Treasures."], ["Cap. 1 → 3"]),
        ("cards", "15 de 18 conjuntos de cartas colecionáveis", [
            "São 18 conjuntos com 480 cartas únicas (cada conjunto tem de 18 a 36). Você precisa de todas as cartas de 15 conjuntos. Algumas cartas se repetem em locais diferentes. Acompanhe em Progresso > Coleções > Cartas Colecionáveis."], ["acumulativo"]),
        ("waink", "100 locais escaneados com o WAiNK", [
            "Segure ↑ e R1 a pé perto do local. São 108 em 5 categorias: 31 Landmarks, 35 Curiosities, 23 Sculptures, 4 Peewees Billboards e 15 No Flusher Tags; só 100 são necessários. Progresso > Coleções > Waink Locations."], ["acumulativo"]),
        ("underwater", "33 de 33 Underwater Discoveries", [
            "Naufrágios do fundo do mar, parte da questline de Kenton (veja Kenton Sets). Progresso > Coleções > Exploração > Underwater Discoveries. Todas as 33 são necessárias."], ["33 de 33"]),
        ("mags", "30 de 34 revistas, livros e quadrinhos", [
            "Revistas que você pega e lê; só as únicas contam (a maioria tem cópias em vários lugares). São 27 + 7 Book Swaps (categoria separada, mas conta também) = 34; bastam 30. Progresso > Coleções > Exploração."], ["acumulativo"]),
        ("meditate", "15 de 18 meditações", [
            "18 meditações em 10 locais; com Jason e Lucia juntos cada ponto conta +2. Chame o parceiro e vá aos pontos juntos. Progresso > Coleções > Exploração > Meditações. Depois do Capítulo 2 dá para jogar com os dois."], ["acumulativo"]),
        ("flamingo", "100 de 125 Cocaine Flamingos destruídos", [
            "Flamingos rosa com bico preto e branco (não confunda com os decorativos de bico amarelo e preto). Atire no corpo e eles soltam um pacote de cocaína. Pegar a cocaína não é obrigatório, mas você pode vender no Fence para o requisito de narcóticos."], ["100 de 125"]),
        ("playlist", "2 de 2 playlists únicas", [
            "Duas playlists únicas, desbloqueadas escaneando pôsteres. Progresso > Coleções > Exploração > Unique Playlists (só aparece depois de achar uma)."], ["2 de 2"]),
        ("styles", "70 de 79 estilos descobertos", [
            "79 estilos em 4 categorias: 13 estilos de revista do Jason, 15 da Lucia, 17 tatuagens de revista e 34 relógios de luxo. Precisa de 70. As revistas são escaneadas com o Waink. Os relógios de luxo são coletáveis com ícone dourado, geralmente em Operações de Gangue. Progresso > Coleções > Discovered Styles."], ["acumulativo"]),
        ("races", "30 de 40 corridas únicas vencidas", [
            "Há 40 corridas únicas; basta vencer 30. Ficam com ícone azul quando você chega a 100 m. Mapa > Atividades (halter) > Racing; Progresso > Atividades > Racing."], ["30 de 40"]),
        ("raceCh", "10 de 13 medalhas de ouro em Race Challenges", [
            "13 Race Challenges, cada uma com bronze/prata/ouro; precisa de ouro em 10. Progresso > Atividades > Race Challenges."], ["10 de 13"]),
        ("shoot", "42 de 42 medalhas de ouro nos estandes de tiro", [
            "Dois estandes: Griffin (6 desafios, 3 ouros cada = 18) e Rodgers Ranch (6 desafios, 4 ouros cada = 24). Fale com o atendente da loja e compre um Waiver Pass por $5; os desafios ficam marcados no mapa. Progresso > Atividades > Shooting Ranges."], ["42 ouros"]),
        ("vgames", "4 de 4 videogames jogados", [
            "4 jogos, todos necessários. 3 jogam-se no controle da TV da sua casa (indisponível no Capítulo 2, volta no 3). 'Bang For Your Buck' só nas máquinas de fliperama do mundo. Não precisa terminar: dá para começar e sair com o Touchpad. Progresso > Atividades > Games."], ["4 de 4"]),
        ("pool", "5 de 7 oponentes de sinuca vencidos", [
            "7 oponentes em locais fixos (bares, tavernas, cafés); venza 5. Progresso > Atividades > Sports > Pool."], ["5 de 7"]),
        ("golf", "2 de 3 campos de minigolfe jogados", [
            "3 campos de minigolfe: King Gator Adventure Golf, Frontier Adventure Golf e Dino Golf Challenge. Jogue uma partida em 2. Os dois campos de golfe grandes não contam."], ["2 de 3"]),
        ("hoops", "90 de 100 cestas de basquete", [
            "100 cestas pelo mundo. Em cada uma há uma bola: jogue na cesta para contar. Precisa de 90 cestas diferentes (acertar 90 vezes na mesma não conta). Mapa > Exploração > Points of Interest > Basketball Hoops."], ["90 de 100"]),
        ("drones", "42 de 42 corridas de drone", [
            "42 corridas Top Fun Drone em 14 locais (3 por local), todas necessárias. É preciso bater o tempo de referência (par) nas 2 primeiras de cada local para liberar a 3ª; na 3ª basta terminar. Ou seja, bater o par em 28 das 42. Segure o analógico esquerdo para a frente o tempo todo e não bata em nada. Mapa > Atividades > Top Fun Drones."], ["42 de 42"]),
        ("stunts", "300 de 397 façanhas", [
            "Quaisquer 300 de 397: 130 Stunt Jumps, 202 Under the Bridges, 40 Knife Flights e 25 Base Jumps. As Under the Bridges são as mais rápidas. Progresso > Atividades > Stunts (R3 na categoria mostra por região). Lista de locais no guia 'Colecionáveis e atividades'."], ["300 de 397"]),
        ("challenges", "70 de 80 desafios", [
            "80 desafios em 8 categorias de 10; precisa de 70. Todos disponíveis desde o início. Progresso > Desafios. Deixe para quase o fim: muitos caem sozinhos. Guia 'Desafios (80)'."], ["70 de 80"]),
        ("bret", "15 de 15 Target Decks do Bret", [
            "Questline de Bret Vogel (só Jason): marcada depois de Coffee Break (Cap. 2). Faça 'Veteran Hunted (Meet Bret)' e ele marca locais de caça. Ganhe o rifle 'Killtelligence SM-69' (armário de armas das Ammu-Nations). Tiro limpo na cabeça ou coração deixa o animal em estado perfeito e rende mais. Progresso > Contatos > Bret Vogel."], ["só Jason", "15 de 15"]),
    ]),
    ("Descoberta (3)", "", [
        ("vehicles", "200 de 277 veículos base escaneados", [
            "Segure ↑ para tirar o app WAiNK e R1/RB para escanear veículos. Vá a ruas movimentadas em regiões diferentes: supercarros nos hotéis de Ocean Beach, vans e caminhões em Port Gellhorn, carros básicos em Key Lento. Os 280 veículos 'Standout' (únicos, em locais fixos) NÃO contam. Progresso > Veículos."], ["200 de 277"]),
        ("weapons", "50 de 66 armas padrão encontradas", [
            "53 armas de fogo, 9 brancas e 4 explosivos. Compre nas Ammu-Nations (as marcadas 'Expanded' têm tudo, inclusive lança-granadas e lança-foguetes) ou pegue das mãos de inimigos. Basta segurar cada arma uma vez. Progresso > Armas."], ["50 de 66"]),
        ("animals", "100 de 255 animais estudados", [
            "No menu de armas escolha o binóculo, dê zoom com ↑ e segure R1/RB para estudar. Não precisa caçar. Cada raça de cachorro e gato conta separada. Peixes (nade perto deles) e pássaros também. Progresso > Animais."], ["100 de 255"]),
    ]),
]
