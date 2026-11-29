import json, urllib.request
m = json.load(urllib.request.urlopen('http://127.0.0.1:8802/v2/matches/166697', timeout=25))['data']['match']
print('state', m['state'], '| isComplete', m['isComplete'], '| isLive', m['isLive'], '| isUpcoming', m['isUpcoming'])
print('rawState', repr(m['rawState']), '| stateLabel', m['stateLabel'])
print('status', repr(m['status']))
print('shortStatus', repr(m['shortStatus']), '| result', json.dumps(m['result']))
print('winProbability', json.dumps(m['winProbability']), '| live', json.dumps(m['live']))
print('teams', [(t['shortName'], t.get('score'), t.get('innings')) for t in m['teams']])
print('dayNumber', m.get('dayNumber'), '| matchDesc', m['matchDesc'], '| start', m['startTime'])
