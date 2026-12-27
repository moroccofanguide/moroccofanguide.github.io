"""Publie les articles du site sur le compte Instagram « moroccofanguide » (Instagram API with Instagram Login), un par appel.
Accès : /srv/agent/.instagram-moveon.json (jeton IGAA de 60 jours, installé et renouvelé par
/srv/agent/depot/moveon-jeton-instagram.py, jamais affiché ni copié dans le dépôt).
Déjà publiés : ../instagram-publies.json (hors dépôt GitHub), pour ne jamais republier le même article.
Usage :
  python3 -I outils/instagram.py              -> vérifie l'accès au compte (lecture seule)
  python3 -I outils/instagram.py --publier    -> publie la photo du prochain article pas encore partagé
  python3 -I outils/instagram.py --natif <chemin article> --texte-fichier <f> [--essai]
                                              -> même conseil que le post natif Facebook (photo de l'article, sans lien)
  python3 -I outils/instagram.py --reel <mp4> --texte-fichier <f> [--essai]
                                              -> publie un Reel (mp4 9:16, envoi direct, jamais deux fois le même fichier)
  python3 -I outils/instagram.py --renouveler-si-besoin  -> prolonge le jeton s'il expire dans moins de 30 jours
Même choix d'article que social.py. Le lien n'est pas cliquable dans une légende Instagram : « lien dans la bio ».
"""
import datetime, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from social import DOMAIN, PROJET, articles, prochain  # noqa: E402

CONF = json.load(open('/srv/agent/.instagram-moveon.json'))
DEJA = os.path.join(PROJET, 'instagram-publies.json')
IMAGES = json.load(open(os.path.join(HERE, 'images.json')))
G = 'https://graph.instagram.com/v26.0/'
BIO = {'fr': 'Le guide complet : lien dans la bio.', 'en': 'Full guide: link in bio.'}
TAGS = {'fr': '#Maroc #VoyageMaroc #Marrakech', 'en': '#Morocco #MoroccoTravel #Marrakech'}


def graph(method, path, **q):
    q['access_token'] = CONF['token']
    data = urllib.parse.urlencode(q).encode()
    url = G + path + ('' if method == 'POST' else '?' + data.decode())
    req = urllib.request.Request(url, data=data if method == 'POST' else None, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        err = json.load(e).get('error', {})
        raise SystemExit(f'Refus d\'Instagram ({e.code}) : {err.get("message")}')


def arg(nom):
    return sys.argv[sys.argv.index(nom) + 1] if nom in sys.argv else None


def en_ligne(url):
    try:
        req = urllib.request.Request(url, method='HEAD', headers={'User-Agent': 'curl/8'})
        return urllib.request.urlopen(req, timeout=30).status == 200
    except urllib.error.HTTPError:
        return False


def attendre(cid):
    for _ in range(40):
        etat = graph('GET', cid, fields='status_code').get('status_code')
        if etat == 'FINISHED':
            return
        if etat in ('ERROR', 'EXPIRED'):
            raise SystemExit(f'Média refusé par Instagram ({etat})')
        time.sleep(5)
    raise SystemExit('Média toujours en traitement après 200 s : rien publié')


def enregistrer(cle, entree):
    deja = json.load(open(DEJA)) if os.path.exists(DEJA) else {}
    deja[cle] = entree
    json.dump(deja, open(DEJA, 'w'), ensure_ascii=False, indent=1)


def publier_media(cid, cle, lang, extra=None):
    attendre(cid)
    r = graph('POST', str(CONF['user_id']) + '/media_publish', creation_id=cid)
    lien = graph('GET', r['id'], fields='permalink').get('permalink')
    e = {'lang': lang, 'media_id': r.get('id'), 'permalink': lien, 'date': datetime.date.today().isoformat()}
    e.update(extra or {})
    enregistrer(cle, e)
    print('Publié sur Instagram :', cle, '->', lien)


def legende_texte():
    t = open(arg('--texte-fichier'), encoding='utf-8').read().strip()
    if re.search(r'https?://', t):
        raise SystemExit('Pas de lien dans la légende Instagram (non cliquable) : « lien dans la bio ».')
    return t


def natif_ig():
    chemin = arg('--natif')
    a = next((x for x in articles() if x['path'] == chemin), None)
    if not a or not a.get('image'):
        raise SystemExit(f'Article introuvable ou sans image : {chemin}')
    cle = 'natif:' + chemin
    deja = json.load(open(DEJA)) if os.path.exists(DEJA) else {}
    if cle in deja:
        raise SystemExit(f'Déjà publié sur Instagram pour {chemin} le {deja[cle]["date"]}')
    i = IMAGES[a['image']]
    leg = f"{legende_texte()}\n\n{BIO[a['lang']]}\n\nPhoto : {i['author']}, {i['license']}\n\n{TAGS[a['lang']]}"
    print('Image :', DOMAIN + i['file'], '\nLégende :\n' + leg)
    if '--essai' in sys.argv:
        return
    c = graph('POST', str(CONF['user_id']) + '/media', image_url=DOMAIN + i['file'], caption=leg)
    publier_media(c['id'], cle, a['lang'], {'natif': True})


def reel_ig():
    mp4 = os.path.realpath(arg('--reel'))
    cle = 'reel:' + mp4
    deja = json.load(open(DEJA)) if os.path.exists(DEJA) else {}
    if cle in deja:
        raise SystemExit(f'Reel déjà publié sur Instagram le {deja[cle]["date"]}')
    leg = legende_texte()
    lang = 'fr' if re.search(r'[éèàùç]| le | la | les ', leg) else 'en'
    leg = f"{leg}\n\n{BIO[lang]}"
    # L'API Instagram Login exige une adresse publique : le fichier est hébergé sur le site (static/video/, voir publier.py).
    nom = os.path.basename(mp4)
    url = DOMAIN + '/video/' + nom
    print('Reel :', url, '\nLégende :\n' + leg)
    if '--essai' in sys.argv:
        return
    if urllib.request.urlopen(urllib.request.Request(url, method='HEAD', headers={'User-Agent': 'curl/8'}), timeout=30).status != 200:
        raise SystemExit('Fichier absent du site : copie-le dans static/video/ et publie le site avant')
    c = graph('POST', str(CONF['user_id']) + '/media', media_type='REELS', video_url=url, caption=leg, share_to_feed='true')
    publier_media(c['id'], cle, lang, {'reel': True})


def renouveler_si_besoin():
    import subprocess
    reste = (datetime.date.fromisoformat(CONF['expire']) - datetime.date.today()).days
    print(f'Jeton Instagram : expire dans {reste} jours ({CONF["expire"]})')
    if reste < 30:
        subprocess.run(['python3', '-I', '/srv/agent/depot/moveon-jeton-instagram.py', '--renouveler'], check=True)


if __name__ == '__main__':
    if '--natif' in sys.argv:
        natif_ig()
        sys.exit(0)
    if '--reel' in sys.argv:
        reel_ig()
        sys.exit(0)
    if '--renouveler-si-besoin' in sys.argv:
        renouveler_si_besoin()
        sys.exit(0)
    me = graph('GET', 'me', fields='user_id,username,followers_count,media_count')
    print('Compte :', me.get('username'), '-', me.get('followers_count'), 'abonnés,',
          me.get('media_count'), 'publications | jeton valable jusqu\'au', CONF.get('expire'))
    if '--publier' not in sys.argv:
        sys.exit(0)
    deja = json.load(open(DEJA)) if os.path.exists(DEJA) else {}
    # Un article construit mais pas encore en ligne (404) n'est pas partagé.
    absents = {}
    while (a := prochain({**deja, **absents})) and not en_ligne(a['url']):
        print('Pas en ligne, ignoré :', a['url'])
        absents[a['url']] = {}
    if not a:
        print('Tous les articles sont déjà partagés sur Instagram.')
        sys.exit(0)
    img = IMAGES[a['image']]
    credit = f"Photo : {img['author']}, {img['license']}" if a['lang'] == 'fr' else f"Photo: {img['author']}, {img['license']}"
    legende = f"{a['title']}\n\n{a['description']}\n\n{BIO[a['lang']]}\n\n{credit}\n\n{TAGS[a['lang']]}"
    uid = str(CONF['user_id'])
    c = graph('POST', uid + '/media', image_url=DOMAIN + img['file'], caption=legende)
    for _ in range(12):
        etat = graph('GET', c['id'], fields='status_code').get('status_code')
        if etat == 'FINISHED':
            break
        if etat in ('ERROR', 'EXPIRED'):
            raise SystemExit(f'Image refusée par Instagram ({etat}) : {img["file"]}')
        time.sleep(5)
    else:
        raise SystemExit('Image toujours en traitement après 60 s : rien publié')
    r = graph('POST', uid + '/media_publish', creation_id=c['id'])
    lien = graph('GET', r['id'], fields='permalink').get('permalink')
    deja[a['url']] = {'lang': a['lang'], 'media_id': r.get('id'), 'permalink': lien,
                      'date': __import__('datetime').date.today().isoformat()}
    json.dump(deja, open(DEJA, 'w'), ensure_ascii=False, indent=1)
    print('Publié sur Instagram :', a['url'], '->', lien)
