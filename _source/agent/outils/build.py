"""Génère site/ à partir de contenu/<langue>/*.html et static/.

Chaque fichier de contenu commence par un commentaire de métadonnées JSON :
<!--meta {"path": "/slug/", "title": "...", "description": "...", "alt": "/en/slug/",
          "type": "home|article", "updated": "2026-10-15", "crumb": "Venir au Maroc", "image": "jemaa"} -->
suivi du HTML de la page (sans en-tête ni pied de page).
"image" : clé de outils/images.json (photo libre de droits, crédit affiché automatiquement).
Dans le corps : [[img:clé]] insère une photo, [[articles]] la liste des articles de la langue (accueil).
Usage : python3 -I outils/build.py
"""
import hashlib, html, json, os, re, shutil
from html.parser import HTMLParser

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
SITE = os.path.join(BASE, 'site')
DOMAIN = 'https://moroccofanguide.com'
IMAGES = json.load(open(os.path.join(BASE, 'outils', 'images.json'), encoding='utf-8'))
# Photo par défaut d'un article sans clé "image", selon sa rubrique (crumb)
DEFAULT_IMG = {'Marrakech': 'marrakech', 'Venir au Maroc': 'ferry', 'Getting there': 'ferry'}
DRIVE = '''  <script nowprocket data-noptimize="1" data-cfasync="false" data-wpfc-render="false" seraph-accel-crit="1" data-no-defer="1" data-cmp-ab="2">
    (function () {
        var script = document.createElement("script");
        script.async = 1;
        script.setAttribute("data-cmp-ab","2");
        script.src = 'https://emrld.ltd/NTg2OTY0.js?t=586964';
        document.head.appendChild(script);
    })();
  </script>
  <script src="https://analytics.ahrefs.com/analytics.js" data-key="boM5zPeFGd5q5gQU6rGUxA" async></script>
'''
T = {
    'fr': {
        'home': '/', 'skip': 'Aller au contenu',
        'nav': [('/traversee-bateau-espagne-maroc/', 'Venir au Maroc'), ('/que-faire-a-marrakech/', 'Marrakech'),
                ('/#villes', 'Les villes'), ('/#cdm2030', '2030')],
        'other': 'EN', 'crumb_home': 'Accueil', 'updated': 'Mis à jour le', 'published': 'Publié le', 'by': 'Par la rédaction de Morocco Fan Guide',
        'photo': 'Photo', 'photos': 'Crédits photo', 'read': 'min de lecture', 'share': 'Utile à un proche qui voyage ? Envoie-lui ce guide', 'share_msg': 'Ce guide pourrait t\'aider :',
        'f_about': ('Morocco Fan Guide', "Guide indépendant tenu par un passionné de football qui vit au Maroc. Gratuit, en français et en anglais, avec la date de mise à jour sur chaque guide."),
        'f_links': 'À lire', 'f_info': 'Transparence', 'about': ('/a-propos/', 'À propos'), 'privacy': ('/confidentialite/', 'Confidentialité'),
        'indep': 'Site indépendant, sans lien avec la FIFA, la Fédération royale marocaine de football ni les organisateurs du tournoi.',
        'aff': "Certains liens peuvent être des liens affiliés : si vous réservez par leur intermédiaire, nous pouvons recevoir une commission, sans surcoût pour vous.",
        'cookies': "Les outils de notre partenaire d'affiliation (Travelpayouts) peuvent déposer des cookies pour attribuer les réservations.",
        'months': ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre'],
    },
    'en': {
        'home': '/en/', 'skip': 'Skip to content',
        'nav': [('/en/ferry-spain-morocco/', 'Getting there'), ('/en/things-to-do-in-marrakech/', 'Marrakech'),
                ('/en/#cities', 'Cities'), ('/en/#wc2030', '2030')],
        'other': 'FR', 'crumb_home': 'Home', 'updated': 'Updated', 'published': 'Published', 'by': 'By the Morocco Fan Guide team',
        'photo': 'Photo', 'photos': 'Photo credits', 'read': 'min read', 'share': 'Know someone travelling? Send them this guide', 'share_msg': 'This guide might help you:',
        'f_about': ('Morocco Fan Guide', 'An independent guide run by a football fan who lives in Morocco. Free, in English and French, with the update date on every guide.'),
        'f_links': 'Read next', 'f_info': 'Transparency', 'about': ('/en/about/', 'About'), 'privacy': ('/en/privacy/', 'Privacy'),
        'indep': 'Independent website, not affiliated with FIFA, the Royal Moroccan Football Federation or the tournament organisers.',
        'aff': 'Some links may be affiliate links: if you book through them, we may earn a commission at no extra cost to you.',
        'cookies': 'Tools from our affiliate partner (Travelpayouts) may set cookies to attribute bookings.',
        'months': ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'],
    },
}
# Icônes d'onglets au trait (même épaisseur, même grille 24 px), dessinées pour ce site
TAB_ICONS = {
    'home': '<path d="M4 11.5 12 5l8 6.500V19a1 1 0 0 1-1 1h-4v-5.500H9V20H5a1 1 0 0 1-1-1z"/>',
    'boat': '<path d="M3 16.500 4.500 12h15L21 16.500M12 12V4.500l4.500 3.500H12M3 20c1.500 0 1.500-1 3-1s1.500 1 3 1 1.500-1 3-1 1.500 1 3 1 1.500-1 3-1 1.500 1 3 1"/>',
    'arch': '<path d="M5 20V11a7 7 0 0 1 14 0v9M9 20v-6a3 3 0 0 1 6 0v6M3 20h18"/>',
    'pin': '<path d="M12 21s6.500-5.700 6.500-11A6.500 6.500 0 0 0 5.500 10C5.500 15.300 12 21 12 21zM12 12.500a2.500 2.500 0 1 0 0-5 2.500 2.500 0 0 0 0 5z"/>',
    'cup': '<path d="M8 4h8v5a4 4 0 0 1-8 0zM8 6H4.500c0 3 1.500 4.500 4 4.700M16 6h3.500c0 3-1.500 4.500-4 4.700M12 13v4M8.500 20h7M10 17h4"/>',
}
TAB_KEYS = ['boat', 'arch', 'pin', 'cup']
TAB_HOME = {'fr': 'Accueil', 'en': 'Home'}
e = html.escape


def fmt_date(d, lang):
    y, m, j = d.split('-')
    mois = T[lang]['months'][int(m) - 1]
    return f'{int(j)} {mois} {y}'


def load():
    pages = []
    for lang in ('fr', 'en'):
        folder = os.path.join(BASE, 'contenu', lang)
        for f in sorted(os.listdir(folder)):
            if not f.endswith('.html'):
                continue
            raw = open(os.path.join(folder, f), encoding='utf-8').read()
            m = re.match(r'\s*<!--meta\s+(\{.*?\})\s*-->\s*', raw, re.S)
            if not m:
                raise SystemExit(f'métadonnées absentes : {lang}/{f}')
            meta = json.loads(m.group(1))
            meta['lang'] = lang
            meta['body'] = raw[m.end():]
            meta.setdefault('image', DEFAULT_IMG.get(meta.get('crumb', ''), 'benhaddou'))
            if meta['image'] not in IMAGES:
                raise SystemExit(f'image inconnue dans outils/images.json : {meta["image"]} ({lang}/{f})')
            pages.append(meta)
    return pages


def img(key, lang, used, cls='', big=False, eager=False):
    """Balise <img> d'une photo de images.json ; enregistre la clé pour les crédits."""
    i = IMAGES[key]
    used.append(key)
    src = i['file'] if big else i['small']
    srcset = f'{i["small"]} 500w, {i["file"]} {i["w"]}w'
    sizes = '(max-width: 1100px) 100vw, 1100px' if big else '(max-width: 640px) 100vw, 360px'
    load = 'fetchpriority="high"' if eager else 'loading="lazy"'
    c = f' class="{cls}"' if cls else ''
    return (f'<img{c} src="{src}" srcset="{srcset}" sizes="{sizes}" width="{i["w"]}" height="{i["h"]}" '
            f'alt="{e(i["alt_" + lang])}" {load} decoding="async">')


def credit(key, lang):
    i = IMAGES[key]
    lic = f'<a href="{i["license_url"]}" rel="license noopener">{e(i["license"])}</a>'
    return f'{T[lang]["photo"]} : <a href="{i["source"]}" rel="noopener">{e(i["author"])}</a>, {lic}, {i.get("site", "Wikimedia Commons")}'


def reading_time(body):
    words = len(re.sub('<[^>]+>', ' ', body).split())
    return max(1, round(words / 220))


def faq(body, lang):
    """Données structurées FAQPage tirées de la section id="faq" (questions en h3, réponse au premier paragraphe)."""
    if 'id="faq"' not in body:
        return None
    qs = re.findall(r'<h3>(.*?)</h3>\s*<p>(.*?)</p>', body.split('id="faq"', 1)[1], re.S)
    strip = lambda x: html.unescape(re.sub(r'<[^>]+>', '', x)).strip()
    return {'@context': 'https://schema.org', '@type': 'FAQPage', 'inLanguage': lang,
            'mainEntity': [{'@type': 'Question', 'name': strip(q), 'acceptedAnswer': {'@type': 'Answer', 'text': strip(a)}}
                           for q, a in qs]} if qs else None


def by_date(pages):
    return sorted(pages, key=lambda q: (q.get('published', q['updated']), q['path']), reverse=True)


def cards(p, pages, used):
    arts = by_date(q for q in pages if q['lang'] == p['lang'] and q['type'] == 'article')
    out = []
    for q in arts:
        out.append(f'''<article class="post">
  <a class="post-img" href="{q['path']}" tabindex="-1" aria-hidden="true">{img(q['image'], p['lang'], used)}</a>
  <p class="kicker">{e(q.get('crumb', ''))}</p>
  <h3><a href="{q['path']}">{e(q.get('short', q['title']))}</a></h3>
  <p>{e(q['description'])}</p>
  <p class="post-meta">{fmt_date(q['updated'], p['lang'])} · {reading_time(q['body'])} {T[p['lang']]['read']}</p>
</article>''')
    return '<div class="posts">' + '\n'.join(out) + '</div>'


# Version du CSS dans son URL : une page neuve ne s'affiche jamais avec une ancienne feuille de style en cache
CSS_V = hashlib.sha256(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'static', 'style.css'), 'rb').read()).hexdigest()[:8]


def webmcp(pages):
    """Outils WebMCP de l'accueil (outils/webmcp.js) : lister les guides et lire un guide en Markdown."""
    guides = [{'title': q.get('seo_title', q['title']), 'url': DOMAIN + q['path'], 'lang': q['lang'], 'topic': q.get('crumb', ''),
               'description': q['description'], 'updated': q['updated']} for q in by_date(x for x in pages if x['type'] == 'article')]
    js = open(os.path.join(BASE, 'outils', 'webmcp.js'), encoding='utf-8').read()
    return '  <script>' + js.replace('__GUIDES__', json.dumps(guides, ensure_ascii=False).replace('</', '<\\/')) + '</script>\n'


SHARE_ICONS = {
    'whatsapp': '<path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2zm5.2 14.1c-.2.6-1.2 1.2-1.7 1.2-.4.1-1 .1-1.6-.1-.4-.1-.9-.3-1.5-.6-2.6-1.1-4.3-3.8-4.4-4-.1-.2-1-1.3-1-2.5s.6-1.800.9-2c.2-.2.5-.3.7-.3h.5c.2 0 .4 0 .6.5l.8 1.900c.1.200.1.300 0 .500l-.3.400-.4.500c-.1.100-.3.300-.1.600.2.300.7 1.200 1.500 1.900 1 .9 1.900 1.200 2.200 1.300.3.100.4.100.6-.1l.8-1c.2-.3.400-.2.600-.1l1.800.9c.3.100.5.200.5.300.1.200.1.800-.1 1.400z"/>',
    'facebook': '<path d="M13.5 22v-8.200h2.800l.4-3.300h-3.200V8.400c0-.9.300-1.600 1.600-1.600h1.700V3.900c-.3 0-1.300-.1-2.500-.1-2.500 0-4.200 1.500-4.200 4.300v2.400H7.300v3.300h2.800V22h3.400z"/>',
    'telegram': '<path d="M21.500 4.300 2.900 11.500c-1.300.5-1.200 1.200-.2 1.500l4.700 1.500 1.800 5.600c.2.600.1.800.7.800.5 0 .7-.2 1-.5l2.300-2.300 4.800 3.600c.9.500 1.500.2 1.700-.8l3.100-14.900c.3-1.200-.5-1.800-1.300-1.400zM9 14.200l9.500-6c.4-.3.800-.1.500.2l-7.800 7.100-.3 3.200L9 14.200z"/>',
    'mail': '<path d="M3 5h18a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1H3a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1zm1.300 2 7.700 6 7.700-6H4.300z"/>',
    'link': '<path d="M10 14a4 4 0 0 0 5.700 0l3-3a4 4 0 0 0-5.700-5.700l-1 1M14 10a4 4 0 0 0-5.700 0l-3 3a4 4 0 0 0 5.700 5.700l1-1" fill="none" stroke="currentColor" stroke-width="2.200" stroke-linecap="round"/>',
}
SHARE_TXT = {'fr': {'mail': 'E-mail', 'copy': 'Copier le lien', 'done': 'Lien copié', 'sub': 'Un clic suffit, rien n\'est chargé avant.'},
             'en': {'mail': 'Email', 'copy': 'Copy link', 'done': 'Link copied', 'sub': 'One click, nothing loads before.'}}


def share_bar(p, t, url):
    """Barre de partage sans traceur ni script tiers : liens directs, rien n'est chargé avant le clic.
    Le bouton « copier le lien » n'apparaît que si le navigateur a JavaScript (voir le script du pied de page)."""
    from urllib.parse import quote
    x = SHARE_TXT[p['lang']]
    msg = quote(t['share_msg'] + ' ' + p['title'] + ' ' + url)
    fb = quote(url, safe='')
    def ico(k):
        return f'<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" focusable="false" fill="currentColor">{SHARE_ICONS[k]}</svg>'
    def a(k, label, href):
        return f'<a class="s-{k}" rel="noopener nofollow" target="_blank" href="{href}">{ico(k)}<span>{label}</span></a>'
    return (f'<aside class="wrap share" aria-label="{e(t["share"])}"><p class="share-title">{e(t["share"])}</p>'
            f'<p class="share-btns">'
            + a('whatsapp', 'WhatsApp', f'https://wa.me/?text={msg}')
            + a('facebook', 'Facebook', f'https://www.facebook.com/sharer/sharer.php?u={fb}')
            + a('telegram', 'Telegram', f'https://t.me/share/url?url={fb}&text={quote(t["share_msg"])}')
            + f'<!--email_off--><a class="s-mail" href="mailto:?subject={quote(p["title"])}&body={msg}">{ico("mail")}<span>{x["mail"]}</span></a><!--/email_off-->'
            + f'<button type="button" class="s-copy" hidden data-url="{e(url)}" data-done="{x["done"]}">{ico("link")}<span>{x["copy"]}</span></button>'
            + '</p></aside>')


def render(p, pages):
    t = T[p['lang']]
    lang = p['lang']
    url = DOMAIN + p['path']
    used = []
    fr_path, en_path = (p['path'], p['alt']) if lang == 'fr' else (p['alt'], p['path'])
    def tab(h, l, k, cls=''):
        cur = ' aria-current="page"' if (h == p['path'] or (k != 'home' and l == p.get('crumb'))) else ''
        return (f'<a{(" class=" + chr(34) + cls + chr(34)) if cls else ""} href="{h}" data-tab="{k}"{cur}><svg class="t-ico" viewBox="0 0 24 24" aria-hidden="true" focusable="false">'
                f'{TAB_ICONS[k]}</svg><span class="t-lab">{e(l)}</span></a>')
    nav = (tab(t['home'], TAB_HOME[lang], 'home', 'nav-home')
           + ''.join(tab(h, l, k) for (h, l), k in zip(t['nav'], TAB_KEYS)) + '<span class="t-pill" aria-hidden="true"></span>')
    other_lang = 'en' if lang == 'fr' else 'fr'
    lang_lab = {'en': 'Passer le site en anglais', 'fr': 'Switch the site to French'}[other_lang]
    lang_link = (f'<div class="lang-switch" role="group" aria-label="{"Langue" if lang == "fr" else "Language"}">'
                 f'<span class="lang-opt on" lang="{lang}" aria-current="true">{lang.upper()}</span>'
                 f'<a class="lang-opt" href="{p["alt"]}" hreflang="{other_lang}" aria-label="{lang_lab}">{other_lang.upper()}</a></div>')
    articles = by_date(q for q in pages if q['lang'] == lang and q['type'] == 'article')
    links = ''.join(f'<li><a href="{q["path"]}">{e(q.get("short", q["title"]))}</a></li>' for q in articles)
    nb = str(sum(q['lang'] == lang and q['type'] == 'article' for q in pages))
    body = p['body'].replace('[[nb]]', nb).replace('[[articles]]', cards(p, pages, used) if '[[articles]]' in p['body'] else '')
    body = re.sub(r'\[\[img:([a-z0-9-]+)(?:\|([a-z -]+))?\]\]',
                  lambda m: img(m.group(1), lang, used, m.group(2) or '', big='big' in (m.group(2) or ''),
                                eager='eager' in (m.group(2) or '')), body)
    p['md'] = markdown(p, body)
    # Encadré de réservation : la description d'un lien est un texte à part, petit, sous le lien (après le Markdown, inchangé)
    body = re.sub(r'<aside class="book">.*?</aside>', lambda m: re.sub(r'</a> — (.*?)</li>', r'</a> <span class="book-d">\1</span></li>', m.group(0), flags=re.S), body, flags=re.S)
    body = body.replace('<nav class="toc">', f'<nav class="toc" aria-label="{"Sommaire" if lang == "fr" else "Contents"}">')
    body = body.replace('<div class="table-wrap">', f'<div class="table-wrap" tabindex="0" role="group" aria-label="{"Tableau" if lang == "fr" else "Table"}">')
    hero = IMAGES[p['image']]
    ld = {'@context': 'https://schema.org', 'inLanguage': lang, 'url': url, 'description': p['description'],
          'image': DOMAIN + hero['file']}
    if p['type'] == 'article':
        ld.update({'@type': 'Article', 'headline': p['title'], 'dateModified': p['updated'],
                   'datePublished': p.get('published', p['updated']),
                   'author': {'@type': 'Organization', 'name': 'Morocco Fan Guide', 'url': DOMAIN + t['about'][0]},
                   'publisher': {'@type': 'Organization', 'name': 'Morocco Fan Guide'}})
        figure = (f'<figure class="lead-img">{img(p["image"], lang, [], big=True, eager=True)}'
                  f'<figcaption>{credit(p["image"], lang)}</figcaption></figure>')
        top = (f'<div class="article-head wrap" role="region" aria-label="{"Titre" if lang == "fr" else "Title"}"><p class="crumbs"><a href="{t["home"]}">{t["crumb_home"]}</a> / '
               f'{e(p.get("crumb", ""))}</p><h1>{re.sub(" ([:;?!])", "\u00a0\\1", e(p["title"]))}</h1>'
               f'<p class="byline">{t["by"]} · {t["published" if p["updated"] == p.get("published") else "updated"]} '
               f'{fmt_date(p["updated"], lang)} · '
               f'{reading_time(p["body"])} {t["read"]}</p></div>'
               f'<div class="wrap wide" role="region" aria-label="{"Photo" if lang == "fr" else "Lead photo"}">{figure}</div>'
               f'<main id="contenu" class="wrap article">{body}</main>'
               f'{share_bar(p, t, url)}')
    elif p['type'] == 'page':
        ld.update({'@type': 'WebPage', 'name': p['title'], 'dateModified': p['updated']})
        top = (f'<div class="article-head wrap" role="region" aria-label="{"Titre" if lang == "fr" else "Title"}"><p class="crumbs"><a href="{t["home"]}">{t["crumb_home"]}</a> / '
               f'{e(p.get("crumb", ""))}</p><h1>{re.sub(" ([:;?!])", "\u00a0\\1", e(p["title"]))}</h1></div>'
               f'<main id="contenu" class="wrap article">{body}</main>')
    else:
        ld.update({'@type': 'WebSite', 'name': 'Morocco Fan Guide'})
        top = f'<main id="contenu">{body}</main>{share_bar(p, t, url)}'
    # Crédits des photos de la page qui n'ont pas déjà leur légende (accueil : vignettes, villes)
    seen = []
    for k in used:
        if k not in seen:
            seen.append(k)
    credits = ''
    if seen:
        credits = (f'<aside class="wrap photo-credits" aria-label="{e(t["photos"])}"><p><strong>{t["photos"]}</strong> — '
                   + ' · '.join(f'{e(IMAGES[k]["alt_" + lang])} : {credit(k, lang).split(" : ", 1)[1]}' for k in seen)
                   + '</p></aside>')
    fq = faq(p['body'], lang) if p['type'] == 'article' else None
    faq_ld = f'  <script type="application/ld+json">{json.dumps(fq, ensure_ascii=False)}</script>\n' if fq else ''
    band = f'<p class="topband"><span class="wrap">{e(p["band"])}</span></p>' if p.get('band') else ''
    return f'''<!doctype html>
<html lang="{lang}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="p:domain_verify" content="b4d51b3210500f942687322ba8b475f9"/>
{DRIVE}  <title>{e(p.get('seo_title', p['title']))}</title>
  <meta name="description" content="{e(p['description'])}">
  <link rel="canonical" href="{url}">
  <link rel="alternate" type="text/markdown" href="{url}index.md">
  <link rel="alternate" hreflang="fr" href="{DOMAIN}{fr_path}">
  <link rel="alternate" hreflang="en" href="{DOMAIN}{en_path}">
  <link rel="alternate" hreflang="x-default" href="{DOMAIN}{fr_path}">
  <meta property="og:type" content="{'article' if p['type'] == 'article' else 'website'}">
  <meta property="og:title" content="{e(p.get('seo_title', p['title']))}">
  <meta property="og:description" content="{e(p['description'])}">
  <meta property="og:url" content="{url}">
  <meta property="og:image" content="{DOMAIN}{hero['file']}">
  <meta property="og:image:width" content="{hero['w']}">
  <meta property="og:image:height" content="{hero['h']}">
  <meta property="og:site_name" content="Morocco Fan Guide">
  <meta property="og:locale" content="{'fr_FR' if lang == 'fr' else 'en_GB'}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="theme-color" content="#ffffff">
  <link rel="icon" href="/favicon-b.ico" sizes="48x48">
  <link rel="icon" href="/favicon-b.svg" type="image/svg+xml">
  <link rel="apple-touch-icon" href="/apple-touch-icon-b.png">
  <link rel="manifest" href="/site.webmanifest">
  <link rel="preload" href="/fonts/source-serif-4-latin-700.woff2" as="font" type="font/woff2" crossorigin>
  <link rel="stylesheet" href="/style.css?v={CSS_V}">
  <script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
{faq_ld}</head>
<body>
  <a class="skip" href="#contenu">{t['skip']}</a>
  <header class="site-header">{band}<div class="wrap">
    <a class="brand" href="{t['home']}"><svg class="logo" width="30" height="30" viewBox="0 0 256 256" aria-hidden="true"><rect width="256" height="256" rx="58" fill="#1F3D36"/><path d="M62 206 L62 76 L128 150 L194 76" fill="none" stroke="#F6F2EC" stroke-width="26" stroke-linecap="round" stroke-linejoin="round" transform="translate(-6 0)"/><circle cx="194" cy="200" r="24" fill="#E0B25C"/><circle cx="194" cy="200" r="9" fill="#1F3D36"/></svg>Morocco Fan Guide</a>
    {lang_link}
    <button class="menu-btn" type="button" aria-expanded="false" aria-controls="nav"><span class="burger" aria-hidden="true"></span>Menu</button>
    <nav class="nav" id="nav" aria-label="{"Menu principal" if lang == "fr" else "Main menu"}">{nav}</nav>
  </div></header>
  {top}
  {credits}
  <footer class="site-footer">
    <div class="wrap">
      <div><h3>{t['f_about'][0]}</h3><p>{t['f_about'][1]}</p></div>
      <div><h3>{t['f_links']}</h3><ul>{links}</ul></div>
      <div><h3>{t['f_info']}</h3><p>{t['aff']}</p><p>{t['cookies']}</p><p><a href="{t['about'][0]}">{t['about'][1]}</a> · <a href="{t['privacy'][0]}">{t['privacy'][1]}</a></p></div>
    </div>
    <div class="legal"><div class="wrap">{t['indep']}</div></div>
  </footer>
  <script>(function(){{var d=document,de=d.documentElement,b=d.querySelector('.menu-btn'),n=d.getElementById('nav');de.classList.add('js');
var c=d.querySelector('.s-copy');if(c&&navigator.clipboard){{c.hidden=false;c.addEventListener('click',function(){{if(c.classList.contains('busy'))return;c.classList.add('busy');navigator.clipboard.writeText(c.dataset.url).then(function(){{var l=c.querySelector('span');l.textContent=c.dataset.done;c.classList.add('ok')}}).then(function(){{c.classList.remove('busy')}},function(){{c.classList.remove('busy')}})}})}}
b.addEventListener('click',function(){{var o=n.classList.toggle('open');b.setAttribute('aria-expanded',o)}});
var m=matchMedia('(prefers-reduced-motion: reduce)').matches,P=n.querySelector('.t-pill'),T=[].slice.call(n.querySelectorAll('a')),H=location.pathname;
function cur(){{var h=location.hash,a=null;T.forEach(function(x){{if(h&&x.getAttribute('href').split('#')[1]==h.slice(1)&&x.pathname==H)a=x}});if(!a)a=n.querySelector('a[aria-current]')||(H==T[0].pathname?T[0]:null);return a}}
function go(a,still){{T.forEach(function(x){{x.classList.toggle('on',x==a)}});if(!a)return;P.classList.toggle('still',!!still);P.style.width=a.offsetWidth+'px';P.style.transform='translateX('+a.offsetLeft+'px)'}}
function follow(a){{var t=performance.now(),x=parseFloat((P.style.transform.match(/-?[0-9.]+/)||[a.offsetLeft])[0]),w=parseFloat(P.style.width)||a.offsetWidth;(function f(){{var k=m?1:.22;x+=(a.offsetLeft-x)*k;w+=(a.offsetWidth-w)*k;P.style.width=w+'px';P.style.transform='translateX('+x+'px)';if(performance.now()-t<520)requestAnimationFrame(f);else{{P.style.width=a.offsetWidth+'px';P.style.transform='translateX('+a.offsetLeft+'px)'}}}})()}}
function place(a,still){{go(a,true);follow(a);try{{sessionStorage.setItem('mfgTab',T.indexOf(a))}}catch(x){{}}}}
var a=cur(),pv=null;try{{pv=T[+sessionStorage.getItem('mfgTab')]}}catch(x){{}}
if(a){{if(pv&&pv!=a&&!m){{go(pv,true);requestAnimationFrame(function(){{requestAnimationFrame(function(){{place(a,false)}})}})}}else place(a,true)}}
setTimeout(function(){{var q=cur();if(q)go(q,true)}},450);addEventListener('resize',function(){{var q=cur();if(q)go(q,true)}});addEventListener('hashchange',function(){{var q=cur();if(q)place(q,false)}});
T.forEach(function(x){{x.addEventListener('click',function(){{place(x,false)}})}});
function lz(i){{if(i.complete)return;i.classList.add('lz');var f=function(){{i.classList.remove('lz');i.classList.add('lz-ok')}};i.addEventListener('load',f);i.addEventListener('error',f)}}
[].forEach.call(d.images,lz);
if('IntersectionObserver' in window&&!m){{var io=new IntersectionObserver(function(es){{es.forEach(function(x){{if(x.isIntersecting){{x.target.classList.add('in');io.unobserve(x.target)}}}})}},{{rootMargin:'0px 0px -6% 0px'}}),k=0;[].forEach.call(d.querySelectorAll('.post,.city'),function(x){{var r=x.getBoundingClientRect();if(r.top>innerHeight){{x.classList.add('rv');x.style.setProperty('--d',(k++%3)*.08+'s');io.observe(x)}}}})}}
}})();</script>
{webmcp(pages) if p['type'] == 'home' else ''}</body>
</html>
'''


class Markdown(HTMLParser):
    """Version Markdown d'un corps de page, servie aux agents qui envoient Accept: text/markdown (Worker Cloudflare)."""
    SKIP = {'script', 'style', 'svg'}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.lists, self.skip, self.href, self.row, self.cell, self.head_row = [], [], 0, [], None, None, False
        self.pre = False

    def w(self, s):
        if self.cell is not None:
            self.cell.append(s)
        else:
            self.out.append(s)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in self.SKIP:
            self.skip += 1
        elif self.skip:
            return
        elif tag in ('h1', 'h2', 'h3', 'h4'):
            self.w('\n\n' + '#' * int(tag[1]) + ' ')
        elif tag in ('p', 'div', 'section', 'aside', 'fieldset', 'figure', 'nav'):
            self.w('\n\n')
        elif tag == 'br':
            self.w('  \n')
        elif tag in ('strong', 'b', 'legend'):
            self.w('**')
        elif tag in ('em', 'i'):
            self.w('*')
        elif tag in ('ul', 'ol'):
            self.lists.append([tag, 0])
            self.w('\n')
        elif tag == 'li':
            l = self.lists[-1] if self.lists else ['ul', 0]
            l[1] += 1
            self.w('\n' + '  ' * (len(self.lists) - 1) + (f'{l[1]}. ' if l[0] == 'ol' else '- '))
        elif tag == 'a':
            h = a.get('href', '')
            self.href.append(DOMAIN + h if h.startswith('/') else h)
            self.w('[')
        elif tag == 'img':
            src = a.get('src', '')
            self.w(f'![{a.get("alt", "")}]({DOMAIN + src if src.startswith("/") else src})')
        elif tag == 'table':
            self.w('\n\n')
        elif tag == 'tr':
            self.row, self.head_row = [], False
        elif tag in ('td', 'th'):
            self.cell = []
            self.head_row |= tag == 'th'
        elif tag == 'figcaption':
            self.w('\n\n*')
        elif tag == 'pre':
            self.pre = True
            self.w('\n\n```\n')
        elif tag == 'code' and not self.pre:
            self.w('`')

    def handle_endtag(self, tag):
        if tag in self.SKIP:
            self.skip = max(0, self.skip - 1)
        elif self.skip:
            return
        elif tag in ('strong', 'b', 'legend'):
            self.w('**')
        elif tag in ('em', 'i'):
            self.w('*')
        elif tag in ('ul', 'ol'):
            if self.lists:
                self.lists.pop()
            self.w('\n\n')
        elif tag == 'a':
            self.w(f']({self.href.pop() if self.href else ""})')
        elif tag in ('td', 'th') and self.cell is not None:
            self.row.append(' '.join(''.join(self.cell).split()).replace('|', '\\|'))
            self.cell = None
        elif tag == 'tr' and self.row is not None:
            self.out.append('| ' + ' | '.join(self.row) + ' |\n')
            if self.head_row:
                self.out.append('|' + ' --- |' * len(self.row) + '\n')
            self.row = None
        elif tag == 'figcaption':
            self.w('*')
        elif tag == 'pre':
            self.pre = False
            self.w('\n```\n\n')
        elif tag == 'code' and not self.pre:
            self.w('`')
        elif tag in ('p', 'h1', 'h2', 'h3', 'h4', 'table'):
            self.w('\n\n')

    def handle_data(self, data):
        if self.skip or (self.row is not None and self.cell is None):
            return
        self.w(data.strip('\n') if self.pre else re.sub(r'\s+', ' ', data))

    def text(self):
        md = re.sub(r'[ \t]+\n', '\n', ''.join(self.out))
        md = re.sub(r'\n +(?=[^-\d ])', '\n', md)
        return re.sub(r'\n{3,}', '\n\n', md).strip() + '\n'


def markdown(p, body):
    """Fichier index.md d'une page : en-tête (titre, URL, date, description) puis le corps converti."""
    t = T[p['lang']]
    m = Markdown()
    m.feed(body)
    m.close()
    head = f'# {p["title"]}\n\n> {p["description"]}\n\n'
    meta = [f'URL: {DOMAIN}{p["path"]}']
    if p['type'] != 'home':
        meta.append(f'{"Mis à jour" if p["lang"] == "fr" else "Updated"}: {p["updated"]}')
    md = head + '  \n'.join(meta) + '\n\n' + m.text()
    return md + f'\n---\n\n{re.sub("<[^>]+>", "", t["aff"])}\n'


def main():
    pages = load()
    paths = {p['path'] for p in pages}
    for p in pages:
        if p['alt'] not in paths:
            raise SystemExit(f'traduction manquante : {p["path"]} -> {p["alt"]}')
    if os.path.isdir(SITE):
        shutil.rmtree(SITE)
    shutil.copytree(os.path.join(BASE, 'static'), SITE)
    for p in pages:
        out = os.path.join(SITE, p['path'].strip('/'), 'index.html')
        os.makedirs(os.path.dirname(out), exist_ok=True)
        open(out, 'w', encoding='utf-8').write(render(p, pages))
        open(out[:-len('html')] + 'md', 'w', encoding='utf-8').write(p['md'])
    urls = []
    for p in pages:
        fr_path, en_path = (p['path'], p['alt']) if p['lang'] == 'fr' else (p['alt'], p['path'])
        urls.append(f'''  <url>
    <loc>{DOMAIN}{p['path']}</loc>
    <lastmod>{p['updated']}</lastmod>
    <xhtml:link rel="alternate" hreflang="fr" href="{DOMAIN}{fr_path}"/>
    <xhtml:link rel="alternate" hreflang="en" href="{DOMAIN}{en_path}"/>
  </url>''')
    open(os.path.join(SITE, 'sitemap.xml'), 'w', encoding='utf-8').write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + '\n'.join(urls) + '\n</urlset>\n')
    # Découverte par les agents IA : index des skills (empreinte calculée ici) et catalogue ARD
    # Skills en archive .tar.gz reproductible : Jekyll (actif, pour garder _source/ hors du site) transformerait un SKILL.md à en-tête YAML
    import gzip, io, tarfile
    wk = os.path.join(SITE, '.well-known')
    os.makedirs(os.path.join(wk, 'agent-skills'), exist_ok=True)
    skills = []
    src = os.path.join(BASE, 'outils', 'skills')
    for nom in sorted(os.listdir(src)):
        f = os.path.join(src, nom, 'SKILL.md')
        if not os.path.isfile(f):
            continue
        raw = open(f, 'rb').read()
        tar = io.BytesIO()
        with tarfile.open(fileobj=tar, mode='w', format=tarfile.USTAR_FORMAT) as t:
            for chemin, data in ((nom + '/', None), (nom + '/SKILL.md', raw)):
                ti = tarfile.TarInfo(chemin)
                ti.mtime, ti.uid, ti.gid, ti.uname, ti.gname = 0, 0, 0, '', ''
                if data is None:
                    ti.type, ti.mode = tarfile.DIRTYPE, 0o755
                    t.addfile(ti)
                else:
                    ti.size, ti.mode = len(data), 0o644
                    t.addfile(ti, io.BytesIO(data))
        gz = io.BytesIO()
        with gzip.GzipFile(filename='', mode='wb', fileobj=gz, mtime=0) as g:
            g.write(tar.getvalue())
        arch = gz.getvalue()
        open(os.path.join(wk, 'agent-skills', nom + '.tar.gz'), 'wb').write(arch)
        desc = re.search(r'^description: (.+)$', raw.decode('utf-8'), re.M).group(1)
        skills.append({'name': nom, 'type': 'archive', 'description': desc,
                       'url': f'/.well-known/agent-skills/{nom}.tar.gz', 'digest': 'sha256:' + hashlib.sha256(arch).hexdigest()})
    json.dump({'$schema': 'https://schemas.agentskills.io/discovery/0.2.0/schema.json', 'skills': skills},
              open(os.path.join(wk, 'agent-skills', 'index.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    host = DOMAIN.split('//')[1]
    entries = [{'identifier': f'urn:air:{host}:skill:{s["name"]}', 'displayName': 'Morocco Fan Guide: ' + s['name'].replace('-', ' '),
                'type': 'application/gzip', 'url': DOMAIN + s['url'], 'description': s['description'],
                'representativeQueries': ['how much is a taxi in Marrakech', 'is Marrakech safe at night',
                                          'best day trips from Marrakech', 'ferry from Spain to Morocco']} for s in skills]
    entries.append({'identifier': f'urn:air:{host}:docs:llms-txt', 'displayName': 'Morocco Fan Guide: overview for language models',
                    'type': 'text/plain', 'url': DOMAIN + '/llms.txt',
                    'representativeQueries': ['Morocco travel guide for visitors', 'prices in Morocco', 'things to do in Marrakech']})
    json.dump({'specVersion': '1.0', 'host': {'displayName': 'Morocco Fan Guide', 'identifier': f'did:web:{host}'}, 'entries': entries},
              open(os.path.join(wk, 'ai-catalog.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    # Flux RSS pour la publication automatique d'épingles Pinterest (un flux par langue, un item par article)
    import email.utils, datetime
    for lang, out in (('fr', 'pinterest.xml'), ('en', 'en/pinterest.xml')):
        items = []
        for q in by_date(q for q in pages if q['lang'] == lang and q['type'] == 'article'):
            i = IMAGES[q['image']]
            size = os.path.getsize(os.path.join(BASE, 'static', i['file'].lstrip('/')))
            pub = datetime.datetime.fromisoformat(q.get('published', q['updated']) + 'T08:00:00+00:00')
            items.append(f'''  <item>
    <title>{e(q.get('seo_title', q['title']))}</title>
    <link>{DOMAIN}{q['path']}</link>
    <guid isPermaLink="true">{DOMAIN}{q['path']}</guid>
    <description>{e(q['description'])}</description>
    <pubDate>{email.utils.format_datetime(pub)}</pubDate>
    <enclosure url="{DOMAIN}{i['file']}" length="{size}" type="image/jpeg"/>
    <media:content url="{DOMAIN}{i['file']}" medium="image" type="image/jpeg" width="{i['w']}" height="{i['h']}"/>
  </item>''')
        home = DOMAIN + T[lang]['home']
        desc = T[lang]['f_about'][1]
        open(os.path.join(SITE, out), 'w', encoding='utf-8').write(
            '<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/" '
            'xmlns:atom="http://www.w3.org/2005/Atom">\n<channel>\n'
            f'  <title>Morocco Fan Guide{"" if lang == "fr" else " (English)"}</title>\n  <link>{home}</link>\n'
            f'  <description>{e(desc)}</description>\n  <language>{"fr-FR" if lang == "fr" else "en-GB"}</language>\n'
            f'  <atom:link href="{DOMAIN}/{out}" rel="self" type="application/rss+xml"/>\n'
            + '\n'.join(items) + '\n</channel>\n</rss>\n')
    print(f'{len(pages)} pages générées')


main()
