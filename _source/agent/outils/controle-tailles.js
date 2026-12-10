// Contrôle de la règle « taille minimale du texte » (README.md, section Règles du site).
// Usage : node outils/controle-tailles.js https://moroccofanguide.com / /en/ /taxis-maroc/ ...
// Sans chemin : toutes les pages du sitemap. Mesure la taille servie (px calculés) de tout texte visible à 320, 390 et 1280 px.
// Sort 0 si aucun texte < 14 px, sinon 1 avec la liste (page, largeur, taille, élément).
process.env.PLAYWRIGHT_BROWSERS_PATH = '/srv/agent/.local/ms-playwright';
process.env.LD_LIBRARY_PATH = '/srv/agent/.local/chrome-libs/usr/lib/x86_64-linux-gnu';
const { chromium } = require('/srv/agent/.local/node_modules/playwright');
const MIN = 14;
(async () => {
  const [base, ...args] = process.argv.slice(2);
  let paths = args;
  if (!paths.length) {
    const x = await (await fetch(base + '/sitemap.xml?nc=' + Date.now())).text();
    paths = [...x.matchAll(/<loc>([^<]+)<\/loc>/g)].map(m => new URL(m[1]).pathname);
  }
  const b = await chromium.launch(); let ko = 0;
  for (const w of [320, 390, 1280]) {
    const pg = await (await b.newContext({ viewport: { width: w, height: 900 } })).newPage();
    for (const p of paths) {
      await pg.goto(base + p + '?nc=' + Date.now(), { waitUntil: 'networkidle' });
      const bad = await pg.evaluate(min => {
        const o = [], t = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
        while (t.nextNode()) { const n = t.currentNode, e = n.parentElement; if (!n.textContent.trim()) continue;
          const r = e.getBoundingClientRect(), cs = getComputedStyle(e); if (!r.width || !r.height || cs.display === 'none' || cs.visibility === 'hidden') continue;
          const px = parseFloat(cs.fontSize); if (px < min - 0.01) o.push(px.toFixed(1) + 'px ' + e.tagName.toLowerCase() + '.' + e.className + ' « ' + n.textContent.trim().slice(0, 30) + ' »'); }
        return [...new Set(o)];
      }, MIN);
      for (const l of bad) { ko++; console.log(`KO ${p} ${w}px ${l}`); }
    }
  }
  await b.close(); console.log(ko ? `${ko} texte(s) sous ${MIN} px` : `OK : aucun texte sous ${MIN} px (${paths.length} pages, 320/390/1280 px)`);
  process.exit(ko ? 1 : 0);
})();
