import json, urllib.request
d = json.load(urllib.request.urlopen('http://127.0.0.1:8802/v2/matches/162961', timeout=20))['data']['match']
print('state    ', d['state'], '| rawState', repr(d.get('rawState')), '| stateLabel', repr(d.get('stateLabel')))
print('isLive', d['isLive'], '| isDelayed', d['isDelayed'], '| isComplete', d['isComplete'])
print('status   ', repr(d['status']))
print('short    ', repr(d['shortStatus']))
L = d.get('live') or {}
print('live', 'null' if L is None else {'inningsId': L.get('inningsId'), 'score': (L.get('score') or {}).get('display'), 'events': L.get('events'), 'updatedAt': L.get('updatedAt')})
print('wp', json.dumps(d.get('winProbability'))[:120])
