import json, sys, urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE = 'http://127.0.0.1:8802'
UA = {'User-Agent': 'Mozilla/5.0'}
POLL = Path('.analysis/poll')
POLL.mkdir(parents=True, exist_ok=True)


def fetch(url, headers=None):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers or {}), timeout=25) as r:
            body = r.read()
            return json.loads(body) if body else None
    except Exception as e:
        return {'__error__': str(e)}


label = sys.argv[1]
ids = sys.argv[2:]
stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
out = {'label': label, 'stamp': stamp, 'matches': {}}
print('=== sample', label, stamp, '| local', datetime.now().astimezone().strftime('%H:%M:%S %Z'))
for mid in ids:
    ls = fetch(f'https://www.cricbuzz.com/api/mcenter/livescore/{mid}', UA)
    sc = fetch(f'https://www.cricbuzz.com/api/mcenter/scorecard/{mid}', UA)
    res = fetch(f'{BASE}/v2/matches/{mid}')
    out['matches'][mid] = {'livescore': ls, 'scorecard': sc, 'v2': res}
    print('---', mid)
    if isinstance(res, dict) and '__error__' in res:
        print('  v2 error:', res['__error__'])
    else:
        m = res['data']['match']
        live = m.get('live') or {}
        print('  v2', m['state'], '|', m.get('format'), '|', m.get('stateLabel'), '| live', m['isLive'], '| day', m.get('dayNumber'))
        print('  status:', m['status'])
        print('  toss:', m.get('toss'))
        print('  teams:', [(t['shortName'], t['score'], t['overs'], t['isBatting']) for t in m['teams']])
        print('  innings:', [(i['inningsId'], i['team']['shortName'], i['score']['display']) for i in m['inningsSummary']])
        if live:
            print('  live:', live['inningsId'], live['score']['display'], '| target', live.get('target'))
            print('  live.test:', live.get('test'), '| partnership', live.get('partnership'))
            print('  lastWicket:', (live.get('lastWicket') or {}).get('text'))
            print('  batsmen:', [(k, (v or {}).get('name'), (v or {}).get('runs'), (v or {}).get('balls')) for k, v in live['batsmen'].items()])
            print('  bowlers:', [(k, (v or {}).get('name'), (v or {}).get('overs')) for k, v in live['bowlers'].items()])
            print('  drs:', live.get('drs'), '| wp:', live.get('winProbability'))
        else:
            print('  live: null')
        print('  result:', m.get('result'), '| pom:', [p['name'] for p in m['playerOfMatch']])
    if isinstance(ls, dict) and '__error__' not in ls:
        ms = ls.get('miniscore') or {}
        sd = ms.get('matchScoreDetails') or {}
        print('  raw:', repr(sd.get('state')), '|', repr(ms.get('status')), '| toss?', bool(sd.get('tossResults') or {}))
    else:
        print('  raw error:', ls)
Path(POLL / f'live-{stamp}-{label}.json').write_text(json.dumps(out, indent=1))