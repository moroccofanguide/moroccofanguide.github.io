"""Publie un Reel (mp4) sur la Page Facebook Morocco Fan Guide. Usage : reel_fb.py <mp4> <legende.txt> [--essai]
Suivi : ../reels-publies.json (jamais deux fois le même fichier). Jeton : /srv/agent/.meta-moveon.json (jamais affiché)."""
import json, os, sys, time, uuid, urllib.request, urllib.error
C = json.load(open('/srv/agent/.meta-moveon.json'))
SUIVI = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'reels-publies.json')
mp4, leg = os.path.realpath(sys.argv[1]), open(sys.argv[2], encoding='utf-8').read().strip()
deja = json.load(open(SUIVI)) if os.path.exists(SUIVI) else []
if any(d['fichier'] == mp4 for d in deja):
    raise SystemExit('déjà publié')
if '--essai' in sys.argv:
    raise SystemExit(f'ESSAI : {os.path.getsize(mp4)//1024} Ko, légende {len(leg)} car.')
b = uuid.uuid4().hex
champs = {'access_token': C['page_token'], 'description': leg}
corps = b''.join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in champs.items())
corps += f'--{b}\r\nContent-Disposition: form-data; name="source"; filename="reel.mp4"\r\nContent-Type: video/mp4\r\n\r\n'.encode()
corps += open(mp4, 'rb').read() + f'\r\n--{b}--\r\n'.encode()
req = urllib.request.Request(f"https://graph-video.facebook.com/v23.0/{C['page_id']}/videos", data=corps,
                             headers={'Content-Type': f'multipart/form-data; boundary={b}'})
try:
    r = json.load(urllib.request.urlopen(req, timeout=600))
except urllib.error.HTTPError as e:
    raise SystemExit(f"Refus de Meta ({e.code}) : {json.load(e).get('error', {}).get('message')}")
deja.append({'fichier': mp4, 'id': r.get('id'), 'date': time.strftime('%Y-%m-%d')})
json.dump(deja, open(SUIVI, 'w'), indent=1)
print('publié :', r.get('id'))
