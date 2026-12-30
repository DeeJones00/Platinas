// Icones do mapa de Avalon: glifos do game-icons.net (CC BY 3.0) sobre um selo de pedra. Uso: node tools/icones_avalon.js <icons.json do @iconify-json/game-icons>
const { chromium } = require('playwright'), fs = require('fs');
const src = JSON.parse(fs.readFileSync(process.argv[2])).icons;
const I = { warning: ['skull-crossed-bones', '#a3231c'], trophy: ['trophy', '#b07f1e'], tag: ['necklace-display', '#5f6d7b'], stag: ['stag-head', '#3f6b3b'], book: ['black-book', '#7c3d6a'], knight: ['black-knight-helm', '#43346f'], chicken: ['chicken', '#a08d5c'], web: ['spider-web', '#6d1a26'], tomb: ['tombstone', '#575047'], tribe: ['axe-in-stump', '#94491f'], waystone: ['rune-stone', '#2f6487'], village: ['huts-village', '#7d5d2e'], poi: ['castle-ruins', '#5f574d'], cave: ['cave-entrance', '#35323c'], shrine: ['star-altar', '#a37a1f'], person: ['hood', '#4c7079'], shop: ['shop', '#5f7a31'], craft: ['campfire', '#9a5520'], door: ['wooden-door', '#4a443c'] };
(async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 96, height: 96 } });
  fs.mkdirSync('icons/mapa/avalon', { recursive: true });
  for (const [n, [g, c]] of Object.entries(I)) {
    if (!src[g]) throw new Error('sem glifo ' + g);
    await p.setContent(`<body style="margin:0;background:transparent"><svg width="96" height="96" viewBox="0 0 96 96" style="display:block"><circle cx="48" cy="48" r="45" fill="#14110e"/><circle cx="48" cy="48" r="41" fill="${c}"/><circle cx="48" cy="48" r="41" fill="none" stroke="#e8dcc0" stroke-width="3.5"/><svg x="19" y="19" width="58" height="58" viewBox="0 0 512 512" color="#fff6e0">${src[g].body}</svg></svg></body>`);
    const png = await p.screenshot({ omitBackground: true });
    const webp = await p.evaluate(async (d) => { const i = new Image(); i.src = d; await i.decode(); const k = document.createElement('canvas'); k.width = k.height = 96; k.getContext('2d').drawImage(i, 0, 0); return k.toDataURL('image/webp', 0.9); }, 'data:image/png;base64,' + png.toString('base64'));
    fs.writeFileSync(`icons/mapa/avalon/${n}.webp`, Buffer.from(webp.split(',')[1], 'base64'));
  }
  await b.close();
})();
