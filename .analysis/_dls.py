import json, urllib.request
m = json.load(urllib.request.urlopen('http://127.0.0.1:8802/v2/matches/162961', timeout=20))['data']['match']
print('162961 state', m['state'], '| live', m.get('live'), '| short', repr(m['shortStatus']))
print('result', json.dumps(m.get('result'))[:200])
print('wp', m.get('winProbability'))
d = json.load(urllib.request.urlopen('http://127.0.0.1:8802/v2/matches/162963', timeout=20))['data']['match']
print('162963 state', d['state'], 'raw', repr(d.get('rawState')), '| isUpcoming', d['isUpcoming'], '| isLive', d['isLive'], '| toss', d.get('toss'), '| short', repr(d['shortStatus']))
