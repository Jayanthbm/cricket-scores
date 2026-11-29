import json, urllib.request
d = json.load(urllib.request.urlopen('http://127.0.0.1:8802/v2/matches/162961', timeout=15))['data']
m = d['match']
print('match keys', sorted(m.keys()))
print('team keys', sorted(m['teams'][0].keys()))
L = m.get('live') or {}
print('live keys', sorted(L.keys()))
print('batsmen', [(v or {}).get('name') for v in (L.get('batsmen') or {}).values()])
print('bowler', (L.get('bowler') or {}).get('name'))
blob = json.dumps(m).lower()
print('mentions squad/player keys:', 'squad' in blob, 'player' in blob)
