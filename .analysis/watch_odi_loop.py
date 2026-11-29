import json, time, urllib.request
from datetime import datetime
from pathlib import Path

BASE = 'http://127.0.0.1:8802'
UA = {'User-Agent': 'Mozilla/5.0'}
POLL = Path('.analysis/poll')
POLL.mkdir(parents=True, exist_ok=True)
TRACE = POLL / 'odi-175843-trace.jsonl'
MID = '175843'
DEADLINE = time.time() + 6 * 3600


def get(url, headers=None):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers or {}), timeout=25) as r:
            body = r.read()
            return json.loads(body) if body else None
    except Exception as e:
        return {'__error__': str(e)}


prev_state = None
prev_innings = None
while True:
    v2 = get(f'{BASE}/v2/matches/{MID}')
    ls = get(f'https://www.cricbuzz.com/api/mcenter/livescore/{MID}', UA)
    sc = get(f'https://www.cricbuzz.com/api/mcenter/scorecard/{MID}', UA)
    now = datetime.now().astimezone()
    rec = {'ts': now.isoformat(timespec='seconds')}
    if isinstance(v2, dict) and 'data' in v2:
        m = v2['data']['match']
        live = m.get('live') or {}
        wp = m.get('winProbability') or {}
        rec.update({
            'state': m['state'], 'status': m['status'], 'shortStatus': m.get('shortStatus'),
            'inningsId': live.get('inningsId'), 'score': (live.get('score') or {}).get('display'),
            'target': live.get('target'), 'wp': m.get('winProbability'), 'drs': live.get('drs'),
            'events': live.get('events'),
            'teams': [(t['shortName'], t['score'], t['overs'], t['isBatting']) for t in m['teams']],
            'innings': [(i['inningsId'], i['team']['shortName'], i['score']['display']) for i in m['inningsSummary']],
            'pom': [p['name'] for p in m['playerOfMatch']], 'result': m.get('result'),
        })
        print(f"{now:%H:%M} {m['state']:<14} {str(rec['score']):<14} {str(rec['shortStatus'])[:20]:<20} wp={wp.get('team1', {}).get('percent')}/{wp.get('team2', {}).get('percent')} inn={len(m['inningsSummary'])}", flush=True)
        if m['state'] != prev_state or (prev_innings is not None and rec['inningsId'] != prev_innings):
            print('CHANGE', prev_state, '->', m['state'], '| innings', prev_innings, '->', rec['inningsId'], '|', rec['status'], flush=True)
            (POLL / f"odi-175843-{m['state']}-{now.strftime('%H%M%S')}.json").write_text(json.dumps({'v2': v2, 'livescore': ls, 'scorecard': sc}, indent=1))
        if rec['drs']:
            print('DRS', json.dumps(rec['drs']), flush=True)
        prev_state = m['state']
        prev_innings = rec['inningsId']
    else:
        print(now.strftime('%H:%M'), 'v2 error', v2, flush=True)
    with TRACE.open('a') as fh:
        fh.write(json.dumps(rec) + chr(10))
    if rec.get('state') in ('COMPLETE', 'ABANDONED'):
        print('FINAL', json.dumps({k: rec.get(k) for k in ('state', 'status', 'result', 'pom', 'teams', 'innings')}, indent=1), flush=True)
        break
    if time.time() > DEADLINE:
        print('TIMEOUT after 6h', flush=True)
        break
    time.sleep(1200)
