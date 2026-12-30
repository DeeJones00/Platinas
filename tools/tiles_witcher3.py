#!/usr/bin/env python3
"""Converte as imagens do pacote oficial witcher3map-maps (release 1.1, maps.zip) para WebP em mapas/witcher3/.

Fonte: https://github.com/witcher3map/witcher3map-maps (mapas de The Witcher 3: CD PROJEKT RED).
Uso, na pasta do maps.zip: python3 tiles_witcher3.py conv <destino> 5   (ou "est" para estimar o tamanho)
"""
import zipfile,io,sys,random,re
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
R=('white_orchard','velen','skellige','kaer_morhen','toussaint')
rx=re.compile(r'(?:^|/)(%s)/(\d+)/(\d+)/(\d+)\.png$'%'|'.join(R))
def f(n):
    global Z
    try: Z
    except NameError: Z=zipfile.ZipFile('maps.zip')
    im=Image.open(io.BytesIO(Z.read(n))).convert('RGBA'); 
    if im.getchannel('A').getextrema()[1]==0: return n,b''
    if im.getchannel('A').getextrema()[0]==255: im=im.convert('RGB')
    b=io.BytesIO(); im.save(b,'WEBP',quality=60,method=4); return n,b.getvalue()
if __name__=='__main__':
    N=[(n,rx.search(n).groups()) for n in zipfile.ZipFile('maps.zip').namelist() if rx.search(n)]
    import collections
    cnt=collections.Counter((g[0],int(g[1])) for n,g in N)
    if sys.argv[1]=='est':
        random.seed(1)
        with ProcessPoolExecutor(4) as ex:
            tot=0
            for k,c in sorted(cnt.items()):
                s=random.sample([n for n,g in N if (g[0],int(g[1]))==k],min(30,c)); m=sum(len(b) for _,b in ex.map(f,s))/len(s)*c/1e6; print(k,c,round(m,1),'MB')
    else:
        import os
        out=sys.argv[2]
        with ProcessPoolExecutor(4) as ex:
            L=[(n,g) for n,g in N if int(g[1])<=int(sys.argv[3])]; t=0
            for (n,g),(_,b) in zip(L,ex.map(f,[n for n,_ in L],chunksize=20)):
                if not b: continue
                p='%s/%s/%s/%s'%(out,g[0],g[1],g[2]); os.makedirs(p,exist_ok=True); open('%s/%s.webp'%(p,g[3]),'wb').write(b); t+=len(b)
            print(len(L),t/1e6,'MB')
