#!/usr/bin/env python3
"""Mapa do jogo em 2x sem as placas de nomes, para o zoom de perto (entrada do nivel 4 de tiles_gta6.py).

Atras de cada placa, o tracado vem do Open GTA 6 Map (CC BY 4.0, nivel 3 montado num PNG) e as cores, do proprio mapa do jogo em volta.
Uso: python3 limpa_nomes_gta6.py <mapa.jpg> <aberto_nivel3.png> <saida.png>   (precisa de opencv)
"""
import sys
import cv2, numpy as np
from concurrent.futures import ThreadPoolExecutor
g = cv2.imread(sys.argv[1]); D = cv2.imread(sys.argv[2])
H, W = g.shape[:2]
OX, OY = 3142 * 2 - 3 * 1024, 3206 * 2 - 5 * 1024  # canto do mapa do jogo dentro do PNG aberto (32 px por unidade)
b, gg, r = [g[..., i].astype(int) for i in range(3)]
nav = ((r < 70) & (gg < 70) & (b > r + 14) & (b > gg + 10) & (b < 110)).astype('uint8')
nav = cv2.morphologyEx(nav, cv2.MORPH_CLOSE, np.ones((5, 5), 'uint8'))
n, lb, st, _ = cv2.connectedComponentsWithStats(nav)
m = np.zeros((H, W), 'uint8'); caixas = []
for i in range(1, n):
    x, y, w, h, a = st[i]
    if a < 250 or w < 20 or h < 10: continue
    if x > W - 700 and y > H - 400: continue  # selo de credito do site: fica
    c, _ = cv2.findContours((lb[y:y + h, x:x + w] == i).astype('uint8'), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(m[y:y + h, x:x + w], c, -1, 1, -1); caixas.append((x, y, w, h))
m = cv2.dilate(m, np.ones((9, 9), 'uint8'))
print('placas', len(caixas), 'area %.2f%%' % (m.mean() * 100))
out = cv2.resize(g, (W * 2, H * 2), interpolation=cv2.INTER_LANCZOS4)
def grade(d): return (d[..., 0] // 12).astype(int) * 484 + (d[..., 1] // 12) * 22 + d[..., 2] // 12
def faz(c):
    x, y, w, h = c; M = 110
    x0, y0, x1, y1 = max(0, x - M), max(0, y - M), min(W, x + w + M), min(H, y + h + M)
    G = g[y0:y1, x0:x1].astype('float32'); mk = m[y0:y1, x0:x1]; ok = (cv2.dilate(mk, np.ones((3, 3), 'uint8')) == 0).astype('float32')
    d2 = D[OY + 2 * y0:OY + 2 * y1, OX + 2 * x0:OX + 2 * x1]; d1 = cv2.resize(d2, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    am = d2[::3, ::3].reshape(-1, 3).astype('float32'); cv2.setRNGSeed(1)
    _, _, C = cv2.kmeans(am, 12, None, (3, 25, .5), 2, cv2.KMEANS_PP_CENTERS)
    def pes(d):
        q = ((d[:, :, None].astype('float32') - C) ** 2).sum(3); q = np.exp(-(q - q.min(2, keepdims=True)) / 60); return q / q.sum(2, keepdims=True)
    p1, p2 = pes(d1), pes(d2); num = np.zeros(d2.shape, 'float32'); den = np.zeros(d2.shape[:2], 'float32')
    for k in range(12):
        wk = p1[..., k] ** 4 * ok; tot = wk.sum()
        if tot < 5: continue
        geral = (G * wk[..., None]).sum((0, 1)) / tot; cor = np.zeros_like(G); acc = np.zeros(wk.shape, 'float32')
        for s, f in ((6, 1), (18, .05), (50, .002)):
            v = cv2.GaussianBlur(wk, (0, 0), s); cor += f * cv2.GaussianBlur(G * wk[..., None], (0, 0), s); acc += f * v
        e = 1e-5; cor = (cor + e * geral) / (acc + e)[..., None]
        num += cv2.resize(cor, (d2.shape[1], d2.shape[0])) * p2[..., k:k + 1]; den += p2[..., k]
    R = num / np.maximum(den, 1e-4)[..., None]
    al = cv2.GaussianBlur(cv2.resize(mk.astype('float32'), (d2.shape[1], d2.shape[0])), (0, 0), 2.5); al = np.clip(al * 2, 0, 1)[..., None]
    return x0, y0, x1, y1, (x, y, w, h), R, al
with ThreadPoolExecutor(4) as ex:
    for x0, y0, x1, y1, (x, y, w, h), R, al in ex.map(faz, caixas):
        # escreve so em volta da propria placa; as vizinhas tem a sua vez
        a0, b0, a1, b1 = max(x0, x - 12), max(y0, y - 12), min(x1, x + w + 12), min(y1, y + h + 12)
        s = np.s_[2 * (b0 - y0):2 * (b1 - y0), 2 * (a0 - x0):2 * (a1 - x0)]; t = np.s_[2 * b0:2 * b1, 2 * a0:2 * a1]
        out[t] = (out[t] * (1 - al[s]) + R[s] * al[s]).clip(0, 255).astype('uint8')
bl = cv2.GaussianBlur(out, (0, 0), 1.6); out = cv2.addWeighted(out, 1.6, bl, -.6, 0)
cv2.imwrite(sys.argv[3], out, [cv2.IMWRITE_PNG_COMPRESSION, 1])
