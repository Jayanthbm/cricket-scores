import json, urllib.request
m = json.load(urllib.request.urlopen('http://127.0.0.1:8802/v2/matches/175290', timeout=20))['data']['match']
print('state', m['state'], '| rawState', repr(m.get('rawState')), '| isUpcoming', m['isUpcoming'], '| isDelayed', m['isDelayed'])
print('series', m['series'].get('name'), '|', m['matchDesc'], '|', m['format'])
print('teams', [(t['shortName'], t.get('score')) for t in m['teams']])
print('status', repr(m['status']), '| short', repr(m['shortStatus']))
print('start', m['startTime'], '| startText', m.get('startTimeText'), '| end', m.get('endTime'))
print('toss', m.get('toss'), '| wp', json.dumps(m.get('winProbability'))[:90])
