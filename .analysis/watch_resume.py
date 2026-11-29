import json, time, urllib.request
from datetime import datetime
from pathlib import Path

BASE = 'http://127.0.0.1:8802'
UA = {'User-Agent': 'Mozilla/5.0'}
POLL = Path('.analysis/poll')
TRACE = POLL / 'resume-151352-trace.jsonl'
MID = '151352'
DEADLINE = time.time() + 6 * 60 * 60


def get(url, headers=None):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers or {}), timeout=20) as r:
            body = r.read()
            return json.loads(body) if body else None
    except Exception as e:
        return {'__error__': str(e)}


prev_state = None
prev_status = None
prev_target = None
while True:
    v2 = get(f'{BASE}/v2/matches/{MID}')
    now = datetime.now().astimezone()
    rec = {'ts': now.isoformat(timespec='seconds')}
    if isinstance(v2, dict) and 'data' in v2:
        m = v2['data']['match']
        L = m.get('live') or {}
        tgt = L.get('target')
        key = json.dumps(tgt, sort_keys=True)
        rec.update({
            'state': m['state'], 'status': m['status'], 'shortStatus': m.get('shortStatus'),
            'score': (L.get('score') or {}).get('display'), 'target': tgt,
            'innings': [(i['inningsId'], i['team']['shortName'], i['score']['display'], i['score'].get('revisedOvers')) for i in m['inningsSummary']],
            'wp': m.get('winProbability'), 'updatedAt': L.get('updatedAt'),
        })
        print(f"{now:%H:%M:%S} {m['state']:<12} {str(rec['score']):<14} need={str((tgt or {}).get('runsNeeded')):<4} balls={str((tgt or {}).get('ballsRemaining')):<4} revised={[i[3] for i in rec['innings']]} wp={(m.get('winProbability') or {}).get('team2', {}).get('percent')}", flush=True)
        if m['state'] != prev_state or m['status'] != prev_status:
            print('  CHANGE', prev_state, '->', m['state'], '|', rec['status'], flush=True)
            (POLL / f"resume-151352-{m['state']}-{now.strftime('%H%M%S')}.json").write_text(json.dumps(v2, indent=1))
        if prev_target and key != prev_target:
            print('  TARGET CHANGED', prev_target, '->', key, flush=True)
        prev_state = m['state']
        prev_status = m['status']
        prev_target = key
    else:
        print(now.strftime('%H:%M:%S'), 'v2 error', str(v2)[:100], flush=True)
    with TRACE.open('a') as fh:
        fh.write(json.dumps(rec) + chr(10))
    if rec.get('state') in ('COMPLETE', 'ABANDONED'):
        print('FINAL', rec.get('result'), flush=True)
        break
    if time.time() > DEADLINE:
        print('deadline 6h reached', flush=True)
        break
    time.sleep(45)
