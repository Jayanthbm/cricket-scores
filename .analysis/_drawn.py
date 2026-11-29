import json, urllib.request
for mid in ('166697','175273','161296'):
    try:
        m = json.load(urllib.request.urlopen(f'http://127.0.0.1:8802/v2/matches/{mid}', timeout=25))['data']['match']
    except Exception as e:
        print(mid, 'ERR', str(e)[:50]); continue
    print(mid, m['state'], '|', m['format'], '|', str(m['status'])[:70])
    print('   result', json.dumps(m.get('result'))[:120], '| live', 'null' if m.get('live') is None else 'set', '| short', repr(m.get('shortStatus')))
