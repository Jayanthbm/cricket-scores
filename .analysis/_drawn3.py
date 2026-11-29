import json, urllib.request
for mid in ('161285','166643'):
    m = json.load(urllib.request.urlopen(f'http://127.0.0.1:8802/v2/matches/{mid}', timeout=25))['data']['match']
    print(mid, m['state'], '|', str(m['status'])[:60], '| result', (m.get('result') or {}).get('type'))
    print('   teams', [(t['shortName'], t.get('score')) for t in m['teams']])
