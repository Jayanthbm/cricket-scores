import json, sys, time, urllib.request
from datetime import datetime
from pathlib import Path

MID = sys.argv[1]
BASE = 'http://127.0.0.1:8802'
TRACE = Path('.analysis/poll') / f'pom-{MID}-trace.jsonl'
DEADLINE = time.time() + 60 * 60


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=20) as r:
        body = r.read()
        return json.loads(body) if body else None


while True:
    now = datetime.now().astimezone()
    v2 = get(f'{BASE}/v2/matches/{MID}')
    m = v2['data']['match']
    pom = m.get('playerOfMatch') or []
    rec = {'ts': now.isoformat(timespec='seconds'), 'state': m['state'], 'pom': pom, 'pos': m.get('playerOfSeries') or [], 'result': (m.get('result') or {}).get('text')}
    print(f"{now:%H:%M:%S} {m['state']:<9} pom={len(pom)} pos={len(rec['pos'])}", flush=True)
    with TRACE.open('a') as fh:
        fh.write(json.dumps(rec) + chr(10))
    if pom:
        print('POM APPEARED', json.dumps(pom)[:300], flush=True)
        (Path('.analysis/poll') / f'pom-{MID}-{now.strftime("%H%M%S")}.json').write_text(json.dumps(v2, indent=1))
        break
    if time.time() > DEADLINE:
        print('deadline 1h reached with no POM', flush=True)
        break
    time.sleep(20)
