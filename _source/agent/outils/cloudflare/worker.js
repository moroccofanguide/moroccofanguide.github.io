// Sert le site statique comme GitHub Pages le fait aujourd'hui (301 vers la barre finale, /index.html et .html à leur
// adresse exacte, page 404 du site). Hors moroccofanguide.com : fermé aux moteurs.
const PRINCIPAL = 'moroccofanguide.com';

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const essai = url.hostname !== PRINCIPAL; // workers.dev et sous-domaine d'essai
    if (url.hostname === 'www.' + PRINCIPAL || (url.hostname === PRINCIPAL && url.protocol === 'http:')) {
      return Response.redirect(`https://${PRINCIPAL}${url.pathname}${url.search}`, 301);
    }
    if (request.method !== 'GET' && request.method !== 'HEAD') {
      return finir(new Response('Method not allowed\n', { status: 405, headers: { Allow: 'GET, HEAD' } }), essai);
    }
    const lire = (chemin) => env.ASSETS.fetch(new Request(new URL(chemin, url.origin), request));
    const dossier = url.pathname.endsWith('/');
    let r = await lire(dossier ? url.pathname + 'index.html' : url.pathname);
    if (r.status === 404 && !dossier) {
      const index = await env.ASSETS.fetch(new URL(url.pathname + '/index.html', url.origin), { method: 'HEAD' });
      if (index.ok) {
        return finir(new Response(null, { status: 301, headers: { Location: url.origin + url.pathname + '/' + url.search } }), essai);
      }
    }
    if (r.status === 404) {
      const page = await env.ASSETS.fetch(new URL('/404.html', url.origin));
      r = new Response(page.body, { status: 404, headers: page.headers });
    }
    return finir(r, essai);
  },
};

function finir(r, essai) {
  const h = new Headers(r.headers);
  if (r.status === 200 || r.status === 304) h.set('Cache-Control', 'public, max-age=600');
  h.set('Access-Control-Allow-Origin', '*');
  if (essai) h.set('X-Robots-Tag', 'noindex');
  const type = h.get('Content-Type') || '';
  if (/^(text\/|application\/(json|manifest\+json))/.test(type) && !/charset/i.test(type)) h.set('Content-Type', type + '; charset=utf-8');
  return new Response(r.body, { status: r.status, statusText: r.statusText, headers: h });
}
