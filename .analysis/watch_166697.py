import json, sys, urllib.request
from datetime import datetime, timezone
from pathlib import Path

MID = '166697'
BASE = 'http://127.0.0.1:8801'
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


label = sys.argv[1] if len(sys.argv) > 1 else 'cycle'
stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
ls = fetch(f'https://www.cricbuzz.com/api/mcenter/livescore/{MID}', UA)
sc = fetch(f'https://www.cricbuzz.com/api/mcenter/scorecard/{MID}', UA)
res = fetch(f'{BASE}/v2/matches/{MID}')

print('=== sample', label, stamp)
if isinstance(res, dict) and '__error__' in res:
    print('v2 error:', res['__error__'])
else:
    m = res['data']['match']
    live = m.get('live') or {}
    print('v2 state', m['state'], '| raw', repr(m.get('rawState')), '| live', m['isLive'], '| complete', m['isComplete'], '| day', m.get('dayNumber'))
    print('v2 status:', m['status'])
    print('v2 innings:', [(i['inningsId'], i['team']['shortName'], i['score']['display'], i['score'].get('revisedOvers')) for i in m['inningsSummary']])
    print('v2 teams:', [(t['shortName'], t['score'], t['overs'], t['isBatting']) for t in m['teams']])
    if live:
        print('v2 live: inningsId', live['inningsId'], '| score', live['score']['display'], '| target', live.get('target'))
        print('v2 live.test:', live.get('test'))
        print('v2 partnership', live.get('partnership'), '| lastWicket', (live.get('lastWicket') or {}).get('text'))
    else:
        print('v2 live: null')
    print('v2 result:', m.get('result'), '| pom', [(p['name'], p.get('batting'), p.get('bowling')) for p in m['playerOfMatch']])

if isinstance(ls, dict) and '__error__' not in ls:
    ms = ls.get('miniscore') or {}
    print('raw:', {k: ms.get(k) for k in ('inningsId', 'target', 'remRunsToWin', 'requiredRunRate', 'overs', 'currentRunRate')})
    print('raw state', repr((ms.get('matchScoreDetails') or {}).get('state')), '| status', repr(ms.get('status')))
    print('raw batTeam', ms.get('batTeam'))
else:
    print('raw livescore error:', ls)

Path(POLL / f'{MID}-{stamp}-{label}.v2.json').write_text(json.dumps(res, indent=1))
Path(POLL / f'{MID}-{stamp}-{label}.raw.json').write_text(json.dumps({'livescore': ls, 'scorecard': sc}, indent=1))