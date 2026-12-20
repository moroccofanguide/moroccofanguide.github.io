"""Publie le dernier commit du dépôt GitHub (pages du site seules) sur le Worker Cloudflare « moroccofanguide »,
qui sert moroccofanguide.com. Appelé par publier.py ; à lancer aussi après tout autre push.
Usage : python3 -I outils/cloudflare/deployer.py [--si-nouveau] [--liste]   (ne touche ni DNS, ni route, ni domaine)"""
import base64, hashlib, json, mimetypes, os, subprocess, sys, urllib.request, urllib.error, uuid
ICI = os.path.dirname(os.path.abspath(__file__))
DEPOT = os.path.join(ICI, '..', '..', 'depot-cloudflare')
ORIGINE = 'https://github.com/moroccofanguide/moroccofanguide.github.io.git'
TEMOIN = os.path.join(ICI, '..', '..', '.cloudflare-deploye')
NOM, SOUS_DOMAINE = 'moroccofanguide', 'mfg-moveon'
A = 'https://api.cloudflare.com/client/v4'
TYPES = {'.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8', '.md': 'text/markdown; charset=utf-8',
         '.txt': 'text/plain; charset=utf-8', '.json': 'application/json; charset=utf-8', '.xml': 'application/xml',
         '.js': 'application/javascript; charset=utf-8', '.webmanifest': 'application/manifest+json; charset=utf-8',
         '.svg': 'image/svg+xml', '.ico': 'image/vnd.microsoft.icon', '.woff2': 'font/woff2', '.webp': 'image/webp',
         '.gz': 'application/gzip'}


def git(*a):
    return subprocess.run(['git', '-C', DEPOT, *a], check=True, capture_output=True).stdout


def public(p):
    parties = p.split('/')
    if p in ('_config.yml', 'CNAME') or parties[0].startswith('_'):
        return False
    return all(not x.startswith('.') or x == '.well-known' for x in parties)


if not os.path.isdir(DEPOT):
    subprocess.run(['git', 'clone', '-q', ORIGINE, DEPOT], check=True)
git('fetch', '-q', 'origin', 'main')
commit = git('rev-parse', 'origin/main').decode().strip()
version = commit + ' ' + hashlib.sha256(open(os.path.join(ICI, 'worker.js'), 'rb').read()).hexdigest()[:12]
if '--si-nouveau' in sys.argv and os.path.exists(TEMOIN) and open(TEMOIN).read() == version:
    print('Cloudflare déjà à jour', commit[:7])
    sys.exit(0)

fichiers = {}
for p in git('ls-tree', '-r', '-z', '--name-only', commit).decode().split('\0'):
    if p and public(p):
        fichiers['/' + p] = git('cat-file', 'blob', commit + ':' + p)
if len(fichiers) < 100 or not {'/index.html', '/404.html', '/sitemap.xml'} <= set(fichiers):
    sys.exit(f'REFUS : dépôt incomplet ({len(fichiers)} fichiers), rien envoyé à Cloudflare')
if '--liste' in sys.argv:
    print('\n'.join(fichiers))
    sys.exit(0)

T = open('/srv/agent/.cloudflare-moveon').read().strip()


def api(m, p, body=None, ctype='application/json', jeton=None):
    data = json.dumps(body).encode() if isinstance(body, dict) else body
    r = urllib.request.Request(A + p, data=data, method=m,
                               headers={'Authorization': 'Bearer ' + (jeton or T), 'Content-Type': ctype})
    try:
        return json.load(urllib.request.urlopen(r, timeout=120))
    except urllib.error.HTTPError as e:
        return json.load(e)


def ok(r, quoi):
    print(quoi, r['success'], r.get('errors') or '')
    if not r['success']:
        sys.exit(1)
    return r['result']


def multipart(parties):
    b = uuid.uuid4().hex
    corps = b''
    for nom, type_, contenu in parties:
        corps += (f'--{b}\r\nContent-Disposition: form-data; name="{nom}"; filename="{nom}"\r\n'
                  f'Content-Type: {type_}\r\n\r\n').encode() + contenu + b'\r\n'
    return corps + f'--{b}--\r\n'.encode(), 'multipart/form-data; boundary=' + b


acc = api('GET', '/zones?name=moroccofanguide.com')['result'][0]['account']['id']
W = f'/accounts/{acc}/workers'
if not api('GET', W + '/subdomain')['success']:
    ok(api('PUT', W + '/subdomain', {'subdomain': SOUS_DOMAINE}), 'sous-domaine workers.dev')

manifeste, par_hash = {}, {}
for p, c in fichiers.items():
    ext = os.path.splitext(p)[1]
    h = hashlib.sha256(c + ext.encode()).hexdigest()[:32]
    manifeste[p] = {'hash': h, 'size': len(c)}
    par_hash[h] = (TYPES.get(ext) or mimetypes.guess_type(p)[0] or 'application/octet-stream', c)
s = ok(api('POST', f'{W}/scripts/{NOM}/assets-upload-session', {'manifest': manifeste}), 'manifeste')
jeton = fin = s['jwt']
for lot in s.get('buckets') or []:
    corps, ct = multipart([(h, par_hash[h][0], base64.b64encode(par_hash[h][1])) for h in lot])
    r = ok(api('POST', W + '/assets/upload?base64=true', corps, ct, jeton), f'envoi de {len(lot)} fichiers')
    fin = (r or {}).get('jwt') or fin

meta = {'main_module': 'worker.js', 'compatibility_date': '2026-10-01',
        'assets': {'jwt': fin, 'config': {'html_handling': 'none', 'not_found_handling': 'none', 'run_worker_first': True}},
        'bindings': [{'type': 'assets', 'name': 'ASSETS'}]}
corps, ct = multipart([('metadata', 'application/json', json.dumps(meta).encode()),
                       ('worker.js', 'application/javascript+module', open(os.path.join(ICI, 'worker.js'), 'rb').read())])
ok(api('PUT', f'{W}/scripts/{NOM}', corps, ct), 'script')
ok(api('POST', f'{W}/scripts/{NOM}/subdomain', {'enabled': True, 'previews_enabled': False}), 'adresse workers.dev')
sous = api('GET', W + '/subdomain')['result']['subdomain']
open(TEMOIN, 'w').write(version)
print(f'{len(fichiers)} fichiers, commit {commit[:7]} : https://{NOM}.{sous}.workers.dev/')
for n in ('markdown-agents', 'spf-mcp'):
    print(n, 'sur workers.dev :', (api('GET', f'{W}/scripts/{n}/subdomain').get('result') or {}).get('enabled'))
