import json, urllib.request
m = json.load(urllib.request.urlopen('http://127.0.0.1:8802/v2/matches/162963', timeout=20))['data']['match']
print('state', m['state'], '| rawState', repr(m.get('rawState')), '| isUpcoming', m['isUpcoming'], '| isLive', m['isLive'], '| isDelayed', m['isDelayed'])
print('status', repr(m['status']), '| short', repr(m['shortStatus']))
print('toss', json.dumps(m.get('toss')))
print('wp', json.dumps(m.get('winProbability'))[:100])
L = m.get('live') or {}
print('live', 'null' if L is None else {'inningsId': L.get('inningsId'), 'score': (L.get('score') or {}).get('display')})
print('startTime', m['startTime'], '| endTime', m.get('endTime'))
