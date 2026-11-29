import json, urllib.request
for mid in ('175290','162963','162961'):
    m = json.load(urllib.request.urlopen(f'http://127.0.0.1:8802/v2/matches/{mid}', timeout=25))['data']['match']
    print(mid, m['state'], [(t['shortName'], t.get('score')) for t in m['teams']])
