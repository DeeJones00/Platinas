#!/usr/bin/env python3
"""Corta o mapa do jogo (GTA VI, arte da Rockstar Games) em quadros WebP em mapas/gta6/.

Imagem: https://gta6map.city/img/full/gta6-map-full.jpg (6428 x 9204; o site pede credito).
Encaixe nas coordenadas dos marcadores medido por comparacao com o Open GTA 6 Map: 16 px por unidade,
canto superior esquerdo em (3142, 3206) px. Uso: python3 -I tools/tiles_gta6.py <imagem.jpg> <sem_nomes_2x.png>
Niveis 0 a 3: imagem original, com nomes. Nivel 4: versao de limpa_nomes_gta6.py, para o zoom de perto.
"""
import os, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
OX, OY, T, Z, FUNDO, M = 3142, 3206, 512, 3, (47, 144, 176), 200
Image.MAX_IMAGE_PIXELS = None
raiz = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'mapas', 'gta6')

def niveis(arq, e, zs, qual):  # e: escala da imagem (1 = original, 16 px por unidade); zs: niveis, do maior para o menor
    im = Image.open(arq).convert('RGB'); w, h = im.size; m, ox, oy, n, tot = M * e, OX * e, OY * e, 0, 0
    assert (w, h) == (6428 * e, 9204 * e)
    # margem de mar em volta, sumindo na cor de fundo, para a imagem nao terminar numa linha reta
    a = np.pad(np.asarray(im), ((m, m), (m, m), (0, 0)), 'edge')
    x0, y0, S = ox - m, oy - m, T * 2 ** zs[0]  # S multiplo de todos os niveis: os quadros ficam alinhados
    cx0, cy0 = x0 // S * S, y0 // S * S
    tela = Image.new('RGB', (-(-(x0 + a.shape[1] - cx0) // S) * S, -(-(y0 + a.shape[0] - cy0) // S) * S), FUNDO)
    tela.paste(Image.fromarray(a), (x0 - cx0, y0 - cy0)); fundo = Image.new('RGB', (T, T), FUNDO); jobs = []
    def grava(j):
        q, p = j; q.save(p, 'WEBP', quality=qual, method=5); return os.path.getsize(p)
    for z in zs:
        f = 2 ** (zs[0] - z); t = tela if f == 1 else tela.resize((tela.width // f, tela.height // f), Image.LANCZOS)
        os.makedirs(f'{raiz}/{z}', exist_ok=True); r = 2 ** (Z + e - 1 - z)  # pixels desta imagem por pixel do nivel
        for j in range(t.height // T):
            for i in range(t.width // T):
                X, Y = cx0 // f + i * T, cy0 // f + j * T
                xx, yy = (np.arange(X, X + T) + .5) * r, (np.arange(Y, Y + T) + .5) * r
                d = np.maximum(np.maximum(oy - yy, yy - (oy + h))[:, None], np.maximum(ox - xx, xx - (ox + w))[None, :])
                if d.min() >= m: continue
                q = t.crop((i * T, j * T, i * T + T, j * T + T))
                if d.max() > 0: q = Image.composite(fundo, q, Image.fromarray((np.clip(d / m, 0, 1) * 255).astype('uint8')))
                jobs.append((q, f'{raiz}/{z}/{Y // T},{X // T}.webp'))
    with ThreadPoolExecutor(4) as ex: tam = list(ex.map(grava, jobs))
    print('niveis', list(zs), len(tam), 'quadros', round(sum(tam) / 1e6, 1), 'MB')

niveis(sys.argv[1], 1, range(Z, -1, -1), 84)
niveis(sys.argv[2], 2, (Z + 1,), 74)
