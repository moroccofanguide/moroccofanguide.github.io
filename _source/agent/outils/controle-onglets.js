// Contrôle : le libellé de l'onglet actif de la barre mobile n'est jamais coupé.
// Usage : node outils/controle-onglets.js <base> [css local à essayer]. Police élargie de 15 % en 2e passe (polices Android plus larges).
process.env.PLAYWRIGHT_BROWSERS_PATH = '/srv/agent/.local/ms-playwright';
process.env.LD_LIBRARY_PATH = '/srv/agent/.local/chrome-libs/usr/lib/x86_64-linux-gnu';
const { chromium } = require('/srv/agent/.local/node_modules/playwright');
const fs = require('fs');
(async () => {
  const [base, css] = process.argv.slice(2);
  const xml = await (await fetch(base + '/sitemap.xml')).text();
  const paths = [...xml.matchAll(/<loc>([^<]+)<\/loc>/g)].map(m => new URL(m[1]).pathname);
  const b = await chromium.launch(); let n = 0; const ko = [];
  for (const w of [320, 360, 390, 412]) {
    const p = await b.newPage({ viewport: { width: w, height: 800 }, reducedMotion: 'reduce' });
    if (css) await p.route('**/style.css*', r => r.fulfill({ contentType: 'text/css', body: fs.readFileSync(css) }));
    for (const path of paths) {
      await p.goto(base + path);
      for (const large of [false, true]) {
        if (large) await p.addStyleTag({ content: '.nav a .t-lab{letter-spacing:.08em !important}' });
        await p.evaluate(() => dispatchEvent(new Event('resize')));
        await p.waitForTimeout(450);
        const r = await p.evaluate(() => {
          const a = document.querySelector('.nav a.on'); if (!a) return null;
          const l = a.querySelector('.t-lab'), ar = a.getBoundingClientRect(), lr = l.getBoundingClientRect(),
            ir = a.querySelector('.t-ico').getBoundingClientRect(), pr = document.querySelector('.t-pill').getBoundingClientRect(),
            o = [...document.querySelectorAll('.nav a:not(.on)')].map(x => x.getBoundingClientRect().width);
          return { t: l.textContent, coupe: l.scrollWidth > l.clientWidth + 1 || lr.right > ar.right - 4 || ir.left < ar.left + 4,
            pastille: Math.abs(pr.width - ar.width) > 2 || Math.abs(pr.left - ar.left) > 2, etroit: Math.min(...o) < 24,
            deborde: document.documentElement.scrollWidth > innerWidth };
        });
        if (!r) continue;
        n++;
        if (r.coupe || r.pastille || r.etroit || r.deborde) ko.push(`${w} ${large ? 'large ' : ''}${path} « ${r.t} »${r.coupe ? ' coupé' : ''}${r.pastille ? ' pastille' : ''}${r.etroit ? ' étroit' : ''}${r.deborde ? ' déborde' : ''}`);
      }
    }
    await p.close();
  }
  await b.close();
  console.log(n, 'mesures,', ko.length, 'défauts'); console.log(ko.slice(0, 12).join('\n'));
  process.exit(ko.length ? 1 : 0);
})();
