import json, urllib.request
for mid in ('162963','175290','161296'):
    try:
        m = json.load(urllib.request.urlopen(f'http://127.0.0.1:8802/v2/matches/{mid}', timeout=20))['data']['match']
    except Exception as e:
        print(mid, 'ERR', str(e)[:40]); continue
    L = m.get('live') or {}
    print(mid, m['state'], '|', str((L.get('score') or {}).get('display')), '|', str(m.get('status'))[:60])
