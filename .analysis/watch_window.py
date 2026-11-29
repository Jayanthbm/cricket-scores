import json, sys, time, urllib.request
from datetime import datetime
from pathlib import Path

BASE = 'http://127.0.0.1:8802'
MID = sys.argv[1]
INTERVAL = float(sys.argv[2]) if len(sys.argv) > 2 else 15.0
MINUTES = float(sys.argv[3]) if len(sys.argv) > 3 else 15.0
STOP_OVER = float(sys.argv[4]) if len(sys.argv) > 4 else 11.0
POLL = Path('.analysis/poll')
TRACE = POLL / f'window-{MID}-trace.jsonl'
DEADLINE = time.time() + MINUTES * 60


def get(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=20) as r:
            body = r.read()
            return json.loads(body) if body else None
    except Exception as e:
        return {'__error__': str(e)}


def over_number(score):
    if not score:
        return 0.0
    try:
        return float(str(score['overs']))
    except Exception:
        return 0.0


prev = None
seen_break = False
while True:
    v2 = get(f'{BASE}/v2/matches/{MID}')
    now = datetime.now().astimezone()
    rec = {'ts': now.isoformat(timespec='seconds')}
    if isinstance(v2, dict) and 'data' in v2:
        m = v2['data']['match']
        L = m.get('live') or {}
        score = L.get('score') or {}
        tgt = L.get('target')
        rec.update({
            'state': m['state'], 'rawState': m.get('rawState'), 'status': m['status'],
            'shortStatus': m.get('shortStatus'), 'score': score.get('display'), 'overs': score.get('overs'),
            'events': L.get('events'), 'target': tgt, 'updatedAt': L.get('updatedAt'),
            'wp': ((m.get('winProbability') or {}).get('team1') or {}).get('percent'),
        })
        key = (m['state'], m['status'], rec['rawState'], json.dumps(rec['events']))
        print(f"{now:%H:%M:%S} {m['state']:<13} raw={str(rec['rawState']):<18} {str(rec['score']):<14} ev={rec['events']}", flush=True)
        if key != prev:
            print('  CHANGE', str(prev)[:110], '->', str(key)[:110], flush=True)
            print('  target', json.dumps(tgt), flush=True)
            (POLL / f"window-{MID}-{m['state']}-{now.strftime('%H%M%S')}.json").write_text(json.dumps(v2, indent=1))
        if m['state'] in ('SESSION_BREAK', 'INNINGS_BREAK', 'DELAYED'):
            seen_break = True
            print('  BREAK SEEN', m['state'], '|', m['status'], '| raw', rec['rawState'], flush=True)
        prev = key
        over = over_number(score)
        if over >= STOP_OVER:
            print(f'  reached over {over}; stopping', flush=True)
            break
    else:
        print(now.strftime('%H:%M:%S'), 'v2 error', str(v2)[:120], flush=True)
    with TRACE.open('a') as fh:
        fh.write(json.dumps(rec) + chr(10))
    if rec.get('state') in ('COMPLETE', 'ABANDONED'):
        print('FINAL', rec.get('status'), flush=True)
        break
    if time.time() > DEADLINE:
        print(f'window of {MINUTES} min elapsed; seen_break={seen_break}', flush=True)
        break
    time.sleep(INTERVAL)
