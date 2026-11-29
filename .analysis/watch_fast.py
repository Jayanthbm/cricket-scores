import json, sys, time, urllib.request
from datetime import datetime
from pathlib import Path

BASE = 'http://127.0.0.1:8802'
MID = sys.argv[1]
INTERVAL = float(sys.argv[2]) if len(sys.argv) > 2 else 30.0
POLL = Path('.analysis/poll')
TRACE = POLL / f'fast-{MID}-trace.jsonl'
DEADLINE = time.time() + 5 * 60 * 60


def get(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=20) as r:
            body = r.read()
            return json.loads(body) if body else None
    except Exception as e:
        return {'__error__': str(e)}


prev_state = prev_status = prev_target = None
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
        print(f"{now:%H:%M:%S} {m['state']:<13} {str(rec['score']):<15} target={str((tgt or {}).get('runs'))}/{str((tgt or {}).get('ballsRemaining'))}b revised={[i[3] for i in rec['innings']]}", flush=True)
        if m['state'] != prev_state or m['status'] != prev_status:
            print('  CHANGE', prev_state, '->', m['state'], '|', rec['status'], flush=True)
            print('  innings', rec['innings'], flush=True)
            (POLL / f"fast-{MID}-{m['state']}-{now.strftime('%H%M%S')}.json").write_text(json.dumps(v2, indent=1))
        if prev_target and key != prev_target:
            print('  TARGET CHANGED', prev_target, '->', key, flush=True)
        prev_state, prev_status, prev_target = m['state'], m['status'], key
    else:
        print(now.strftime('%H:%M:%S'), 'v2 error', str(v2)[:120], flush=True)
    with TRACE.open('a') as fh:
        fh.write(json.dumps(rec) + chr(10))
    if rec.get('state') in ('COMPLETE', 'ABANDONED'):
        print('FINAL', rec.get('status'), flush=True)
        break
    if time.time() > DEADLINE:
        print('deadline 5h reached', flush=True)
        break
    time.sleep(INTERVAL)
