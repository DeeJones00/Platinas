#!/usr/bin/env python3
"""Gera os guias de GTA VI (guides/gta6-*.txt) a partir do PowerPyx, para uso pessoal.

Uso: python3 tools/build_gta6.py [pasta_de_cache]

Baixa as páginas do PowerPyx (cache em disco), converte para o formato de texto do app e grava:
  gta6-trofeus.txt, gta6-100.txt, gta6-desafios.txt, gta6-strangers.txt, gta6-colecionaveis.txt

Troféus, checklist e metas dos desafios são em PT-BR (tools/gta6_*.py). Nomes e descrições de locais
ficam no original (inglês). Nenhum item vem marcado como feito.
"""
import html
import os
import re
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gta6_challenges as CH  # noqa: E402
import gta6_checklist as CK  # noqa: E402
import gta6_trophies as TR  # noqa: E402

OUT = os.path.join(HERE, '..', 'guides')
CACHE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', 'private', 'gta6-cache')
os.makedirs(CACHE, exist_ok=True)
BASE = 'https://www.powerpyx.com/'
SRC = 'Fonte: PowerPyx (uso pessoal): https://www.powerpyx.com/'


# ---------- download e conversão ----------
def fetch(slug):
    path = os.path.join(CACHE, slug + '.html')
    if not os.path.exists(path):
        last = None
        for i in range(4):
            try:
                req = urllib.request.Request(BASE + slug + '/', headers={'User-Agent': 'Mozilla/5.0'})
                with urllib.request.urlopen(req, timeout=60) as r:
                    open(path, 'wb').write(r.read())
                break
            except Exception as e:  # certificado expirado esporádico, rede etc.
                last = e
                time.sleep(2)
        else:
            raise SystemExit(f'falha ao baixar {slug}: {last}')
    return open(path, encoding='utf8').read()


def to_text(s):
    m = re.search(r'<div class="entry-content[^"]*"[^>]*>(.*)', s, re.S)
    b = m.group(1) if m else s
    b = re.split(r'<footer class="entry-footer', b)[0]
    b = re.sub(r'<(script|style)[^>]*>.*?</\1>', '', b, flags=re.S)
    b = re.sub(r'<img[^>]*?(?:data-src|src)="([^"]+)"[^>]*>', lambda x: ' [IMG ' + x.group(1).split('/')[-1] + '] ', b)
    b = re.sub(r'</(p|h\d|li|div|tr)>', '\n', b)
    b = re.sub(r'<br ?/?>', '\n', b)
    b = re.sub(r'<[^>]+>', '', b)
    b = html.unescape(b).replace('\xa0', ' ')
    b = re.sub(r'[ \t]+', ' ', b)
    return b


def lines_of(slug):
    out = []
    for l in to_text(fetch(slug)).split('\n'):
        l = l.strip()
        if not l or re.fullmatch(r'(\[IMG [^\]]*\]\s*)+', l):
            continue
        l = re.sub(r'\s*\[IMG [^\]]*\]\s*', ' ', l).strip()
        out.append(l)
    return out


# ---------- escritor de guias ----------
class Guide:
    def __init__(self, file, name):
        self.file, self.name, self.rows, self.keys = file, name, [], {}
        self.notes = []
        self.n = 0

    def group(self, level, title, details=()):
        self.rows.append(('g', level, title, list(details)))

    def item(self, key, title, details=(), tags=(), ico=None, link=None):
        if key:
            self.keys[key] = self.n
        self.rows.append(('i', self.n, title, list(details), list(tags), ico, link, key))
        self.n += 1

    def render(self, guides):
        out = [f'> {t}' for t in self.notes]
        for r in self.rows:
            if r[0] == 'g':
                out.append('#' * r[1] + ' ' + clean(r[2]))
                out += [f'> {clean(d)}' for d in r[3]]
            else:
                _, n, title, det, tags, ico, link, key = r
                out.append('- ' + clean(title))
                if ico:
                    out.append(f'> @ico {ico}')
                for t in tags:
                    out.append(f'> @tag {clean(t)}')
                if link:
                    g, k = link
                    tg = guides[g]
                    out.append(f'> @link lib-{tg.file}:{tg.keys[k]}')
                    out.append(f'> @lt {clean(tg.titles[k])}')
                out += [f'> {clean(d)}' for d in det]
        return '\n'.join(out) + '\n'


def clean(s):
    return re.sub(r'\s+', ' ', str(s)).strip()


GUIDES = {}


def new_guide(key, file, name):
    g = Guide(file, name)
    g.titles = {}
    GUIDES[key] = g
    return g


def add(g, key, title, *a, **k):
    if key:
        g.titles[key] = title
    g.item(key, title, *a, **k)


# ---------- 1) troféus ----------
def build_trophies():
    g = new_guide('tr', 'gta6-trofeus.txt', '1 · Troféus até a Platina')
    g.notes = TR.NOTES
    ico = {t: TR.TIER[t][0] for t in TR.TIER}
    for title, note, items in TR.GROUPS:
        g.group(1, title, [note] if note else [])
        for name, tier, desc, steps, tags in items:
            det = [f'{TR.TIER[tier][1]} · {desc}'] + steps
            # links: troféus de questline <-> missão final em Strangers & Freaks
            link = None
            if name in QUEST_TROPHY:
                link = ('sf', QUEST_TROPHY[name])
            if name == 'You Gotta Know When to Get Off':
                link = ('ck', 'story')
            add(g, 'T:' + name, name, det, [TR.TIER[tier][1]] + list(tags), ico[tier], link)
    return g


QUEST_TROPHY = {  # troféu -> chave do item em Strangers & Freaks
    'This Was No Boat Accident': 'Q:Maritime Dispute (Stop by Kenton’s Shop)',
    'Road to Rehabilitation': 'Q:Puff Puff Pass (Meet at the Warehouse)',
    'The Lone Rider': 'Q:Hometown Heroes (Join Billy on a Job)',
    'Supply & Demand': 'Q:Delivery Day (Meet Randy)',
    'Spin On This!': 'Q:Spin On This (Shut Down the Labs)',
}


# ---------- 2) checklist 100% ----------
def build_checklist():
    g = new_guide('ck', 'gta6-100.txt', '2 · 100% Completo (checklist)')
    g.notes = CK.NOTES
    for title, note, items in CK.GROUPS:
        g.group(1, title, [note] if note else [])
        for key, t, det, tags in items:
            add(g, key, t, det, tags, None, None)
    # vínculo: terminar a história = troféu da missão final
    for i, r in enumerate(g.rows):
        if r[0] == 'i' and r[7] == 'story':
            g.rows[i] = r[:6] + (('tr', 'T:You Gotta Know When to Get Off'),) + r[7:]
    return g


# ---------- 3) desafios ----------
def build_challenges():
    g = new_guide('ch', 'gta6-desafios.txt', '3 · Desafios (70 de 80)')
    g.notes = [
        SRC + 'gta-6-all-challenges-guide/',
        '80 desafios em 8 categorias de 10. Para o 100% bastam 70; o troféu One Last Thing pede 50. Todos ficam disponíveis desde o começo. Progresso > Desafios no jogo.',
        'As metas estão em português. As dicas de cada desafio ficam no original (inglês), dentro de ⓘ.',
        'Muitos caem sozinhos enquanto você faz o resto. Deixe este guia para o final e escolha os mais fáceis para completar os 70.',
    ]
    text = [l.replace('\xa0', ' ') for l in to_text(fetch('gta-6-all-challenges-guide')).split('\n')]
    cat_en = {c[0]: c for c in CH.CATS}
    cur = None
    entries = {}
    last = None
    head = re.compile(r'^(?:(Combat|Criminal|Exploration|Fitness|Shopping|Sports|Survival|Vehicle) )?#(\d+) – (.+)$')
    for l in text:
        l = re.sub(r'\s*\[IMG [^\]]*\]\s*', ' ', l).strip()
        if not l:
            continue
        m = re.match(r'^(Combat|Criminal|Exploration|Fitness|Shopping|Sports|Survival|Vehicle) \(10 Challenges\)$', l)
        if m:
            cur = m.group(1)
            continue
        m = head.match(l)
        if m and cur:
            c = m.group(1) or cur
            cur = c
            entries[(c, int(m.group(2)))] = {'head': m.group(3), 'tip': []}
            last = entries[(c, int(m.group(2)))]
            continue
        if last is not None and not re.match(r'^(All |« Prev|Share|Tweet|Shares|For all other)', l):
            last['tip'].append(l)
    assert len(entries) == 80, len(entries)
    for en, pt, ico in CH.CATS:
        g.group(1, f'{pt} (10)', [])
        for i in range(1, 11):
            e = entries[(en, i)]
            name = e['head'].split(' – ')[0]
            goal = CH.PT[(en, i)]
            tip = [t for t in e['tip'] if not t.startswith('Where to') and len(t) > 3]
            det = [f'Meta: {goal}', f'Original: {e["head"]}']
            if tip:
                det.append('Dicas (original em inglês):')
                det += tip
            add(g, None, f'{name} – {goal}', det, [f'{pt} #{i}'], ico)
    return g


# ---------- 4) Strangers & Freaks ----------
def build_strangers():
    g = new_guide('sf', 'gta6-strangers.txt', '4 · Strangers & Freaks')
    g.notes = [
        SRC + 'gta-6-all-strangers-freaks-side-missions/',
        "Missões secundárias do mundo aberto. O troféu 'Strangers & Freaks' pede 8 linhas de missão (strands) de estranhos; só algumas contam. A única forma de conferir é o contador do troféu na lista de troféus, antes e depois da última missão de cada linha.",
        "Cada linha que conta é um grupo: quando todas as missões dele ficam marcadas, o grupo fica verde. Há 9 linhas que contam e 8 bastam.",
        "Depois de terminar uma missão, a próxima leva um tempo para aparecer: faça outras coisas até a pessoa ligar. Pode levar semanas no jogo ou virar de capítulo. As linhas ficam marcadas no mapa para sempre.",
        "Todas as questlines de troféu continuam disponíveis depois da história. Os nomes das missões ficam no original (inglês).",
        "PERDÍVEIS (não afetam troféus nem o 100%): as missões de Shirley no Capítulo 1 (Get Shirley's Rum e Steal the Scooter), Race Against Yago (sensível ao tempo), 'This is a Free Call From…' de Shayna (só Lucia, sensível ao tempo) e o easter egg 'No Paws Clause' (Furries).",
        "Todas contam para as 100 Optional Tasks do checklist de 100%.",
    ]
    lines = lines_of('gta-6-all-strangers-freaks-side-missions')
    start = lines.index('Any Chapter')
    end = next(i for i, l in enumerate(lines) if l.startswith('For all other Main Missions'))
    chap, people = None, []
    hdr = re.compile(r'^(.+?) – (counts for|doesn’t count for) Strangers & Freaks:$')
    cur = None
    for l in lines[start:end]:
        if re.match(r'^(Any Chapter|Chapter \d|Secret Missions.*)$', l):
            chap = l
            cur = None
            continue
        m = hdr.match(l)
        if m:
            cur = {'who': m.group(1), 'counts': m.group(2) == 'counts for', 'chap': chap, 'q': []}
            people.append(cur)
            continue
        if l == 'Bret Vogel:':
            cur = {'who': 'Bret Vogel', 'counts': False, 'chap': chap, 'q': []}
            people.append(cur)
            continue
        if cur is None:
            continue
        cur['q'].append((l, chap))
    cap = {'Any Chapter': 'qualquer capítulo', 'Chapter 1': 'Cap. 1', 'Chapter 2': 'Cap. 2', 'Chapter 3': 'Cap. 3', 'Chapter 4': 'Cap. 4'}

    def quest(line):
        trophy = None
        m = re.match(r'^(.*?) – (?:Trophy|)\s*(?:This Was No Boat Accident|Road to Rehabilitation|The Lone Rider|Supply & Demand|Spin On This!)$', line)
        for t in QUEST_TROPHY:
            if line.endswith(' – ' + t):
                trophy = t
                line = line[: -len(' – ' + t)].strip()
        tags = []

        def pull(rx, tag):
            nonlocal line
            if re.search(rx, line):
                tags.append(tag)
                line = re.sub(rx, '', line)
        pull(r'\s*\(\*JASON ONLY\*\)', 'só Jason')
        pull(r'\s*\(\*LUCIA ONLY\*\)', 'só Lucia')
        pull(r'\s*\(\*NIGHT ONLY\*\)', 'só à noite')
        pull(r'\s*\(Time-Sensitive, Missable\)', 'perdível (sensível ao tempo)')
        pull(r'\s*– Missable, Chapter 1 Exclusive', 'perdível (só no Cap. 1)')
        pull(r'\s*\(Missable\)', 'perdível')
        pull(r'\s*\(Time-Sensitive, Missable\)', 'perdível (sensível ao tempo)')
        pull(r'\s*\(Skippable\)', 'pode pular')
        pull(r'\s*– Ultimate Edition Exclusive', 'só Ultimate Edition')
        pull(r'\s*\(Chapter 3\)', 'Cap. 3')
        line = re.sub(r'\s*–\s*$', '', line).strip()
        return line, tags, trophy

    def person_group(p, lvl):
        who = re.sub(r'\s*\(', ' (', p['who'])
        g.group(lvl, who, [])
        for q, ch in p['q']:
            title, tags, trophy = quest(q)
            tags = ([] if ch == 'Any Chapter' or 'Cap. 3' in tags else [cap.get(ch, ch)]) + tags
            det = []
            link = None
            if trophy:
                tags.append('troféu: ' + trophy)
                det.append(f'Completar esta missão dá o troféu "{trophy}". Marcar aqui marca o troféu e vice-versa.')
                link = ('tr', 'T:' + trophy)
            add(g, 'Q:' + title, title, det, tags, None, link)

    counts = [p for p in people if p['counts']]
    trophy_people = [p for p in people if not p['counts'] and any(t in q for q, _ in p['q'] for t in QUEST_TROPHY)] + [p for p in people if p['who'] == 'Bret Vogel']
    others = [p for p in people if p not in counts and p not in trophy_people]
    g.group(1, f'Contam para o troféu Strangers & Freaks ({len(counts)} linhas; precisa de 8)', [])
    for p in counts:
        person_group(p, 2)
    g.group(1, 'Questlines com troféu próprio', ['Marcar a missão final aqui também marca o troféu no guia de troféus.'])
    for p in trophy_people:
        person_group(p, 2)
    g.group(1, 'Outras missões (não contam para troféu)', [])
    for p in others:
        person_group(p, 2)
    return g


# ---------- 5) colecionáveis e atividades ----------
REGION = re.compile(r'^(?:(Mariana|Vice-Dale|Leonard|Kelly|Lummox)(?: County)?(?: \([^)]*\))?:?|(Vice City|Vice Beach):?|Large Banks \(8 Vaults\))$')
STOP = re.compile(r'^(For all other|«|Share$|Tweet$|Shares \d|All Collectibles Overview|Collectibles Overview|GTA ?6 Collectible Guide|GTA 6 Collectible Guide)')
ITEM = re.compile(r'^#(\d+)\s*[–-]\s*(.+)$')

REGION_PT = {'Mariana': 'Condado de Mariana', 'Vice-Dale': 'Condado de Vice-Dale', 'Leonard': 'Condado de Leonard', 'Kelly': 'Condado de Kelly', 'Lummox': 'Condado de Lummox'}


def region_name(l):
    m = REGION.match(l)
    if not m:
        return None
    if m.group(1):
        base = REGION_PT[m.group(1)]
        extra = re.search(r'\(([^)]*)\)', l)
        cnt = extra and re.match(r'^\d', extra.group(1))
        return base + (f' – {extra.group(1)}' if extra and not cnt else '')
    if m.group(2):
        return m.group(2)
    return 'Grandes bancos (8 cofres)'


def parse_items(lines, item=ITEM, split=True, region_re=None, num_group=1, name_group=2):
    """-> lista de (região, num, título, [detalhes]). Região repetida (índice 'Quick Select') zera a anterior."""
    regions, order, cur = {}, [], None
    last = None
    for l in lines:
        r = region_name(l) if region_re is None else (re.match(region_re, l) and re.match(region_re, l).group(1))
        if r and not item.match(l):
            cur = r
            if r not in regions:
                order.append(r)
            regions[r] = []  # zera (a primeira ocorrência é só o índice)
            last = None
            continue
        if STOP.match(l):
            last = None
            continue
        m = item.match(l)
        if m:
            name = m.group(name_group).rstrip(':').strip()
            det = []
            if split and ' – ' in name:
                a, b = name.split(' – ', 1)
                name, det = a.strip(), [b.strip()]
            it = [cur, int(m.group(num_group)), name, det]
            regions.setdefault(cur, []).append(it)
            if cur not in order:
                order.append(cur)
            last = it
        elif last is not None and cur is not None:
            last[3].append(l)
    return [(r, regions[r]) for r in order if regions.get(r)]


def emit_regions(g, level, sections, key_prefix, tag_fmt='#{n}', ico=None, flat=False, extra_tag=None):
    total = 0
    for region, items in sections:
        if not flat:
            g.group(level, f'{region} ({len(items)})', [])
        for _, n, name, det in items:
            tags = [tag_fmt.format(n=n)] + ([extra_tag] if extra_tag else [])
            add(g, None, name, det, tags, ico)
            total += 1
    return total


def build_collect():
    g = new_guide('co', 'gta6-colecionaveis.txt', '5 · Colecionáveis e atividades')
    g.notes = [
        SRC,
        'Todas as listas de locais do 100% e dos troféus, com um item para cada local. Os grupos mostram quantos você já fez; a meta do jogo está no título de cada grupo.',
        'Nomes e descrições dos locais ficam no original (inglês), como no PowerPyx. As telas e imagens estão no site de origem.',
        'Não estão aqui as listas de veículos (277), armas (66) e animais (255): o jogo mostra o progresso em Progresso > Veículos / Armas / Animais.',
    ]
    checks = []

    def chk(label, got, want):
        checks.append((label, got, want))

    # --- façanhas ---
    g.group(1, 'Façanhas – 300 de 397 (troféu: 250)', ['Quaisquer 300 das 397, de qualquer categoria. Tarefa mais rápida: Under the Bridges (avião pequeno: Lapwing Mallard). Bastam fazer a façanha uma vez.'])
    sec = parse_items(lines_of('gta-6-all-stunt-jump-locations'), split=False)
    g.group(2, 'Stunt Jumps (130)', ['Salte as rampas.'])
    chk('stunt jumps', emit_regions(g, 3, sec, 'sj'), 130)
    # pontes não têm numeração: refaz a lista
    lines = lines_of('gta-6-all-under-the-bridges-locations')
    regs, cur, n = {}, None, 0
    for l in lines:
        m = re.match(r'^(Mariana|Vice-Dale|Leonard|Kelly|Lummox) County \((\d+) Bridges\)$', l)
        if m:
            cur = REGION_PT[m.group(1)]
            regs[cur] = []
            continue
        if cur and (STOP.match(l) or l.startswith('For all other')):
            cur = None
            continue
        if cur:
            regs[cur].append(l)
    g.group(2, 'Under the Bridges (202)', ['Voe por baixo das pontes. O melhor avião é o Lapwing Mallard (o menor, passa em todas as pontes); nasce em 2 hangares (reinicie salvando e recarregando se não aparecer). Alinhe-se entre os pilares e não encoste.'])
    total = 0
    for region, names in regs.items():
        g.group(3, f'{region} ({len(names)})', [])
        for i, nm in enumerate(names, 1):
            add(g, None, nm, [], [f'#{i}'], None)
            total += 1
    chk('bridges', total, 202)
    knife = lines_of('gta-6-all-knife-flight-locations')
    sec = parse_items(knife, item=re.compile(r'^Knife Flight #(\d+) – (.+?):?$'), split=False)
    g.group(2, 'Knife Flights (40)', ['Voe entre prédios.'])
    chk('knife', emit_regions(g, 3, sec, 'kf'), 40)
    sec = parse_items(lines_of('gta-6-all-base-jump-locations'), split=False)
    g.group(2, 'Base Jumps (25)', ['Salto de paraquedas de prédios.'])
    chk('base', emit_regions(g, 3, sec, 'bj'), 25)

    # --- cestas ---
    g.group(1, 'Cestas de basquete – 90 de 100', ['Em cada cesta há uma bola: jogue na cesta. 90 cestas DIFERENTES (acertar 90 na mesma não conta). Mapa > Exploração (lupa) > Points of Interest > Basketball Hoops.'])
    hl = lines_of('gta-6-all-basketball-hoop-locations')
    regs, order, cur, pend = {}, [], None, None
    for l in hl:
        r = region_name(l)
        if r and not l.startswith('Basketball'):
            cur, pend = r, None
            if r not in regs:
                order.append(r)
            regs[r] = []
            continue
        m = re.match(r'^Basketball Hoop #(\d+(?:, #\d+)*)$', l)
        if m and cur:
            pend = [[int(x) for x in re.findall(r'\d+', m.group(1))], []]
            for n in pend[0]:
                regs[cur].append([n, pend[1], len(pend[0])])
            continue
        if pend is not None and not STOP.match(l):
            pend[1].append(l)
        elif STOP.match(l):
            pend = None
    tot = 0
    for region in order:
        items = regs[region]
        if not items:
            continue
        g.group(2, f'{region} ({len(items)})', [])
        for n, det, k in items:
            title = f'Cesta #{n}' + (f' (1 de {k} no mesmo local)' if k > 1 else '')
            add(g, None, title, list(det), [f'#{n}'], '🏀')
            tot += 1
    chk('hoops', tot, 100)

    # --- meditação ---
    g.group(1, 'Meditação – 15 de 18 (troféu: todos os pontos)', ['10 pontos; com Jason e Lucia juntos cada ponto conta +2. O ponto 1 (casa do Jason, Cap. 1) é perdível mas NÃO é necessário.'])
    med = lines_of('gta-6-all-meditation-spot-locations')
    cur, cnt = None, 0
    for l in med:
        m = re.match(r'^Meditation Spot #(\d+) \(Meditation ([\d-]+)\) – (.+)$', l)
        if m:
            miss = 'MISSABLE' in m.group(3)
            nm = re.sub(r'\s*\[.*\]$', '', m.group(3))
            cur = [m.group(1), nm, m.group(2), miss, []]
            add_pending = cur
            tags = [f'#{m.group(1)}', f'meditações {m.group(2)}'] + (['perdível (só no Cap. 1; não conta p/ troféu)'] if miss else [])
            idx = g.n
            add(g, None, nm, [], tags, '🧘')
            row_i = len(g.rows) - 1
            cnt += 1
            continue
        if cur and (l.startswith('Location:') or cur[3]):
            if l.startswith('For all other') or l.startswith('«'):
                cur = None
                continue
            r = g.rows[row_i]
            r[3].append(l)
    chk('meditation', cnt, 10)

    # --- WAiNK ---
    g.group(1, 'Scans WAiNK – 100 de 108', ['Segure ↑ + R1 a pé perto do local. Qualquer combinação de 100.'])
    for slug, ptitle, key in [('gta-6-all-landmark-scan-locations', 'Landmarks (31)', 31), ('gta-6-all-curiosities-scan-locations', 'Curiosities (35)', 35), ('gta-6-all-sculptures-scan-locations', 'Sculptures (23)', 23)]:
        ls = lines_of(slug)
        pairs = [re.match(r'^(.+?)\s*–\s*(.+ > .+)$', l) for l in ls if not l.startswith(('«', 'For all', 'Landmarks is', 'Curiosities', 'Sculptures'))]
        names = [m for m in pairs if m]
        g.group(2, ptitle, [])
        for i, m in enumerate(names, 1):
            add(g, None, m.group(1).strip(), [m.group(2).strip()], [f'#{i}'], '📷')
        chk(ptitle, len(names), key)
    ls = lines_of('gta-6-all-peewees-billboard-locations')
    g.group(2, 'Peewees Billboards (4)', ['Depois dos 4: fale com o gerente do Peewees em Belville e ganhe o boné e a camiseta Mr Enigma x Peewees (para os dois personagens).'])
    bb, cnt = None, 0
    for l in ls:
        m = re.match(r'^Billboard #(\d+) – (.+)$', l)
        if m:
            add(g, None, m.group(2), [], [f'#{m.group(1)}'], '📷')
            cnt += 1
            bb = len(g.rows) - 1
        elif bb is not None and ' > ' in l and g.rows[bb][3] == []:
            g.rows[bb][3].append(l)
    chk('billboards', cnt, 4)
    g.group(2, 'No Flusher Tags (15)', ['Escaneie as marcações de utilidade com o nome No Flusher. O site de origem não lista os locais.'])
    for i in range(1, 16):
        add(g, None, f'No Flusher Tag #{i}', [], [f'#{i}'], '📷')

    # --- roubos ---
    g.group(1, 'Roubos', [])
    sec = parse_items(lines_of('gta-6-all-bank-jobs-locations-bank-vaults'), split=False)
    g.group(2, 'Bancos – 22 de 22', ['Pequenos: Cash Drawer + Safe. Grandes: também o cofre (Vault), depois de That\'s Where The Money Is… (Cap. 4). Os 8 cofres também são requisito do 100%. Troféu Maximum Withdrawal: 5 cofres.'])
    chk('banks', emit_regions(g, 3, sec, 'bk', ico='🏦'), 22)
    sec = parse_items(lines_of('gta-6-all-payday-loans-jobs-locations'), split=False)
    g.group(2, 'Payday Loans – 7 de 7', ['Depois de Credit Check (Cap. 3). Caixa + cofre dos fundos.'])
    chk('payday', emit_regions(g, 3, sec, 'pl', ico='💵'), 7)
    sec = parse_items(lines_of('gta-6-all-smash-n-grabs-locations'), split=False)
    g.group(2, "Smash 'N' Grabs – 34 de 35", ['Joalherias (depois do Cap. 3) e casas de penhor (depois do Cap. 2). Roube a vitrine e o cofre dos fundos.'])
    chk('smash', emit_regions(g, 3, sec, 'sg', ico='💎'), 35)
    gang = lines_of('gta-6-all-illegal-gang-operations-locations')
    sec = parse_items(gang, region_re=r'^(?!#)(.+?) \(\d+ Operations?.*\)$', split=False)
    g.group(2, 'Operações de Gangue – 39 de 39', ['Pegue TODOS os itens valiosos (passe o cursor no ícone). Reaparecem depois de um tempo. Troféu Pest Control: 1 de cada gangue.'])
    chk('gang ops', emit_regions(g, 3, sec, 'go', ico='🔫'), 39)

    # --- atividades ---
    g.group(1, 'Atividades', [])
    # estandes
    sh = lines_of('gta-6-all-shooting-range-gold-medal-challenges')
    g.group(2, 'Estandes de tiro – 42 ouros', ['Fale com o atendente e compre o Waiver Pass ($5) em cada estande. Arma: use a sua se tiver o tipo exigido, ou alugue por $10.'])
    rng, course, cnt, last = None, None, 0, None
    tips = {}
    started = False
    gs = None
    for l in sh:
        if l == 'Griffin Shooting Range' or l.startswith('Rodgers Ranch & Shooting Range'):
            if l.startswith('Griffin') and started:
                continue
            started = True
            rng = 'Griffin' if l.startswith('Griffin') else 'Rodgers Ranch'
            g.group(3, f'{rng} ({"18" if rng == "Griffin" else "24"} ouros)', [])
            course, last = None, None
            continue
        if not started:
            continue
        if re.match(r'^[\w\- &\'’]+ Range$', l) and 'Shooting' not in l and len(l) < 32:
            course, last = l, None
            continue
        m = re.match(r'^(Beginner|Intermediate|Advanced|Master)(?: – (.+))?$', l)
        if m and course:
            wp = m.group(2)
            add(g, None, f'{course} – {m.group(1)}', [wp] if wp else [], [rng], '🎯')
            cnt += 1
            last = len(g.rows) - 1
            continue
        if l.startswith('For all other') or l.startswith('«'):
            break
        if course and last is None and not l.startswith(('Griffin', 'Rodgers')) and course not in tips:
            tips[course] = l  # dica do curso: anexada ao 1º item do curso
    chk('shooting', cnt, 42)
    # anexa as dicas ao primeiro item de cada curso
    seen = set()
    for r in g.rows:
        if r[0] == 'i' and r[5] == '🎯':
            c = r[2].split(' – ')[0]
            if c in tips and c not in seen:
                r[3].append('Dica (original): ' + tips[c])
                seen.add(c)
    # drones
    dr = lines_of('gta-6-all-top-fun-drone-race-time-trial-locations')
    g.group(2, 'Drones Top Fun – 42 de 42 (troféu: vencer uma em cada um dos 14 locais)', ['3 corridas por local. Nas 2 primeiras bata o tempo de referência (par); a 3ª libera depois e basta terminar. Segure o analógico esquerdo para a frente o tempo todo.'])
    cnt = 0
    for l in dr:
        m = re.match(r'^Top Fun Drones #(\d+) – (.+)$', l)
        if m:
            g.group(3, f'Local {m.group(1)} – {m.group(2)} (3)', [])
            continue
        m = re.match(r'^(.+) – Par Time: ([\d:]+)$', l)
        if m:
            add(g, None, m.group(1), [f'Tempo de referência (par): {m.group(2)}'], [f'par {m.group(2)}'], '🛸')
            cnt += 1
    chk('drones', cnt, 42)
    # corridas únicas
    rc = lines_of('gta-6-all-unique-race-locations-racing-activities')
    g.group(2, 'Corridas únicas – 30 de 40 (troféu: 20)', ['Ficam com ícone azul quando você chega a 100 m. Mapa > Atividades (halter) > Racing.'])
    cnt = 0
    blocks = []  # (nome, total, [(rótulo, k)])
    for l in rc:
        m = re.match(r'^Races ([\d-]+) – (.+) \((\d+) Unique Races\)$', l)
        if m:
            blocks.append([m.group(2), int(m.group(3)), []])
            continue
        m = re.match(r'^(.+) \((\d+) Races\)$', l)
        if m and blocks:
            blocks[-1][2].append((m.group(1), int(m.group(2))))
    for name, total, subs in blocks:
        g.group(3, f'{name} ({total})', [])
        if not subs:
            subs = [(name, total)]
        for label, k in subs:
            for j in range(1, k + 1):
                add(g, None, f'{label} – corrida {j}/{k}' if k > 1 else label, [], [f'corrida única {cnt + 1}'], '🏁')
                cnt += 1
    chk('unique races', cnt, 40)
    # race challenges
    rch = lines_of('gta-6-all-race-challenge-locations-gold-medals')
    g.group(2, 'Race Challenges – 10 de 13 ouros', ['Cada um tem bronze/prata/ouro. Escolha os mais fáceis. Dica geral: para as provas de terra, tunar totalmente a moto Maibatsu Sanchez (com nitro) na Dirt Merchants mod shop.'])
    sec = parse_items(rch, split=False)
    cnt = 0
    for region, items in sec:
        for _, n, name, det in items:
            add(g, None, name, ['Dica (original): ' + d for d in det], [f'#{n}'], '🏁')
            cnt += 1
    chk('race challenges', cnt, 13)
    # sinuca
    sec = parse_items(lines_of('gta-6-all-pool-opponent-locations'), split=False)
    g.group(2, 'Oponentes de sinuca – 5 de 7', ['Locais fixos em bares, tavernas e cafés.'])
    cnt = 0
    for region, items in sec:
        for _, n, name, det in items:
            add(g, None, name, det, [f'#{n}'], '🎱')
            cnt += 1
    chk('pool', cnt, 7)
    # minigolfe
    gl = lines_of('gta-6-all-golf-course-locations')
    g.group(2, 'Minigolfe – 2 de 3', ['Os 2 campos de golfe grandes não contam.'])
    cnt = 0
    for l in gl:
        m = ITEM.match(l)
        if m and cnt < 3:
            name, loc = m.group(2).split(' – ', 1)
            add(g, None, name, [loc], [f'#{m.group(1)}'], '⛳')
            cnt += 1
    chk('golf', cnt, 3)
    # videogames
    vg = lines_of('gta-6-all-video-game-locations')
    g.group(2, 'Videogames – 4 de 4 (troféu: completar 1)', ['Os 3 primeiros jogam-se na TV de casa; o 4º só nas máquinas de fliperama. Para o 100% basta jogar; para o troféu Stick Fiddler, termine todas as fases de um.'])
    cnt, last = 0, None
    for l in vg:
        m = ITEM.match(l)
        if m:
            add(g, None, m.group(2), [], [f'#{m.group(1)}'], '🕹️')
            last = len(g.rows) - 1
            cnt += 1
        elif last is not None and not STOP.match(l):
            g.rows[last][3].append(l)
    chk('videogames', cnt, 4)

    # --- missões e coleções ---
    g.group(1, 'Missões e coleções', [])
    # Kenton
    ke = lines_of('gta-6-all-kenton-sets-locations-search-the-dive-sites')
    g.group(2, 'Kenton Sets – 5 de 7', ['Naufrágios e tesouros da questline de Kenton (Capítulos 1-3). Os 7 também contam como Underwater Discoveries.'])
    cnt, last = 0, None
    for l in ke:
        m = ITEM.match(l)
        if m:
            add(g, None, m.group(2), [], [f'#{m.group(1)}'], '🤿')
            last = len(g.rows) - 1
            cnt += 1
        elif last is not None and (l.startswith('Treasure #')):
            g.rows[last][3].append(l)
        elif l.startswith('For all other'):
            last = None
    chk('kenton', cnt, 7)
    # Underwater
    uw = lines_of('gta-6-all-underwater-discoveries-locations')
    sec = parse_items(uw, item=re.compile(r'^Underwater Discovery #(\d+): (.+)$'), split=False)
    g.group(2, 'Descobertas submarinas – 33 de 33', ['São naufrágios no fundo do mar. Vá de barco, equipe o equipamento de mergulho (está na traseira de alguns barcos) e mergulhe. Progresso > Coleções > Exploração > Points of Interest > Underwater Discoveries.'])
    chk('underwater', emit_regions(g, 3, sec, 'uw', ico='🤿'), 33)
    # Cartas
    cs = lines_of('gta-6-all-collectible-card-sets-locations')
    g.group(2, 'Cartas colecionáveis – 15 de 18 conjuntos (troféu: 3)', ['480 cartas únicas; várias se repetem em locais diferentes. Progresso > Coleções > Cartas Colecionáveis.'])
    cnt = 0
    for l in cs:
        m = re.match(r'^(.+) \((\d+) Cards\)$', l)
        if m:
            add(g, None, m.group(1), [f'{m.group(2)} cartas'], [f'{m.group(2)} cartas'], '🃏')
            cnt += 1
    chk('card sets', cnt, 18)
    # Revistas
    mg = lines_of('gta-6-all-magazines-books-comics-locations')
    sec = parse_items(mg)
    g.group(2, 'Revistas, livros e quadrinhos – 30 de 34', ['27 itens únicos + 7 Book Swaps. A maioria tem cópias em vários locais; só conta a primeira de cada.'])
    g.group(3, 'Revistas, livros e quadrinhos (27)', [])
    c1 = emit_regions(g, 3, sec, 'mg', ico='📖', flat=True)
    chk('magazines', c1, 27)
    bs = lines_of('gta-6-all-book-swap-locations')
    sec = parse_items(bs, item=re.compile(r'^Book Swap #(\d+) – (.+)$'), split=False)
    g.group(3, 'Book Swaps (7)', [])
    c2 = 0
    for region, items in sec:
        for _, n, name, det in items:
            a, b = (name.split(' – ', 1) + [''])[:2]
            add(g, None, a, [b] if b else [], [f'#{n}'], '📚')
            c2 += 1
    chk('book swaps', c2, 7)
    # Flamingos
    fl = lines_of('gta-6-all-cocaine-flamingo-locations')
    sec = parse_items(fl)
    g.group(2, 'Cocaine Flamingos – 100 de 125', ['Flamingos rosa de bico preto e branco (não os de bico amarelo). Atire no corpo para soltar o pacote.'])
    chk('flamingos', emit_regions(g, 3, sec, 'fl', ico='🦩'), 125)
    # Playlists
    g.group(2, 'Playlists únicas – 2 de 2', [])
    pl = lines_of('gta-6-all-unique-playlist-collectible-locations')
    i = 0
    cur = None
    for l in pl:
        if l in ('The Sniper of La Perle', 'The Vault Radio'):
            add(g, None, l, [], ['playlist'], '🎵')
            cur = len(g.rows) - 1
        elif cur is not None and (l.startswith('Obtaining') or l.startswith('Vice City >')):
            g.rows[cur][3].append(l)
        elif l.startswith('For all other'):
            break
    chk('playlists', sum(1 for r in g.rows if r[0] == 'i' and r[5] == '🎵'), 2)
    # Estilos
    g.group(2, 'Estilos descobertos – 70 de 79', ['13 estilos de revista do Jason, 15 da Lucia, 17 tatuagens de revista e 34 relógios de luxo. As revistas são escaneadas com o Waink; os relógios são itens dourados, em geral em Operações de Gangue.'])
    for slug, title, want in [('gta-6-all-jasons-magazine-styles-locations', 'Estilos de revista do Jason (13)', 13), ('gta-6-all-lucias-magazine-styles-locations', 'Estilos de revista da Lucia (15)', 15), ('gta-6-all-magazine-tattoos-locations', 'Tatuagens de revista (17)', 17), ('gta-6-all-luxury-watches-locations', 'Relógios de luxo (34)', 34)]:
        sec = parse_items(lines_of(slug), split=False)
        g.group(3, title, [])
        c = 0
        for region, items in sec:
            for _, n, name, det in items:
                add(g, None, name, [f'{region}'] + det if region else det, [f'#{n}'], '👕')
                c += 1
        chk(title, c, want)
    # Bret
    br = lines_of('gta-6-all-brets-target-decks-locations-brets-hunts')
    g.group(2, 'Target Decks do Bret – 15 de 15', ['Só Jason. Depois de Veteran Hunted (Meet Bret). Animal em estado bom ou perfeito. Os 3 últimos têm os animais únicos (qualquer um dá o troféu Fair Game).'])
    k = br.index('Target Decks:')
    decks = []
    for l in br[k + 1:]:
        if l.startswith('Starting Location'):
            break
        decks.append(l)
    for i, d in enumerate(decks, 1):
        add(g, None, d, [], [f'Deck {i}'], '🦌')
    chk('bret decks', len(decks), 15)
    # Animais únicos
    sn = lines_of('gta-6-all-unique-snapmatic-animal-locations-legendary-animals')
    g.group(2, 'Animais únicos Snapmatic – 9 (troféu Fair Game: 1)', ['Bret manda dicas. Tire foto da carcaça e ligue para ele: o troféu Fair Game cai na hora.'])
    cnt, last = 0, None
    for l in sn:
        m = re.match(r'^Unique Animal #(\d+): (.+)$', l)
        if m:
            add(g, None, m.group(2), [], [f'#{m.group(1)}'], '🐆')
            last = len(g.rows) - 1
            cnt += 1
        elif last is not None and re.match(r'^(Clue|Reward):', l):
            g.rows[last][3].append(l)
        elif last is not None and not STOP.match(l) and len(g.rows[last][3]) < 4 and not re.match(r'^(Mariana|Vice|Leonard|Kelly|Lummox)', l):
            g.rows[last][3].append(l)
    chk('snapmatic', cnt, 9)
    # Garagens
    ga = lines_of('gta-6-all-garage-locations')
    g.group(2, 'Garagens à venda – 8 (troféu Little Boxes)', ['Compradas no app Vice City Real Estate, depois de Daily Driver (Cap. 2). Total $160.000. As garagens de história e de recompensa não contam.'])
    cnt = 0
    for l in ga:
        m = re.match(r'^Garage #(\d+): (.+?) – (\$[\d,]+) \((.+)\)$', l)
        if m and cnt < 8:
            add(g, None, m.group(2), [f'{m.group(3)} · {m.group(4)}'], [f'#{m.group(1)}', m.group(3)], '🅿️')
            cnt += 1
    chk('garages', cnt, 8)

    for lab, got, want in checks:
        flag = 'OK ' if got == want else 'XX '
        print(f'  {flag}{lab}: {got} (esperado {want})')
    return g, checks


def main():
    build_challenges()
    sf = build_strangers()
    ck = build_checklist()
    tr = build_trophies()
    co, checks = build_collect()
    idx = {'tr': tr, 'ck': ck, 'ch': GUIDES['ch'], 'sf': sf, 'co': co}
    bad = [c for c in checks if c[1] != c[2]]
    for k, g in idx.items():
        text = g.render(GUIDES)
        open(os.path.join(OUT, g.file), 'w', encoding='utf8').write(text)
        print(f'{g.file}: {g.n} itens')
    if bad:
        print('ATENCAO: contagens diferentes do esperado:', bad)


if __name__ == '__main__':
    main()
