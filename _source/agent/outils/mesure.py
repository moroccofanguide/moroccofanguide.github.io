"""Relevé quotidien de portée (lecture seule) : abonnés et vues Facebook MFG, abonnés et portée Instagram.
Écrit une ligne dans ../donnees/portee.csv. N'affiche jamais de jeton. Usage : python3 -I outils/mesure.py"""
import csv, datetime, json, os, urllib.parse, urllib.request
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'donnees', 'portee.csv')
ig, fb = json.load(open('/srv/agent/.instagram-moveon.json')), json.load(open('/srv/agent/.meta-moveon.json'))
def g(h, p, t, **q):
    q['access_token'] = t
    with urllib.request.urlopen(f'https://{h}/v26.0/{p}?' + urllib.parse.urlencode(q), timeout=60) as r:
        return json.load(r)
def somme(d):
    return sum(v['value'] for v in d['data'][0]['values'])
j = datetime.date.today()
since = (j - datetime.timedelta(days=7)).isoformat()
me = g('graph.instagram.com', 'me', ig['token'], fields='followers_count,media_count')
reach = somme(g('graph.instagram.com', 'me/insights', ig['token'], metric='reach', period='day', since=since))
fbp = g('graph.facebook.com', fb['page_id'], fb['page_token'], fields='followers_count')
vues = g('graph.facebook.com', fb['page_id'] + '/insights', fb['page_token'], metric='page_media_view', period='days_28')['data'][0]['values'][-1]['value']
neuf = not os.path.exists(D)
with open(D, 'a', newline='') as f:
    w = csv.writer(f)
    if neuf:
        w.writerow(['date', 'ig_abonnes', 'ig_posts', 'ig_portee_7j', 'fb_abonnes', 'fb_vues_28j'])
    w.writerow([j, me['followers_count'], me['media_count'], reach, fbp['followers_count'], vues])
print('ok', j, me['followers_count'], me['media_count'], reach, fbp['followers_count'], vues)
