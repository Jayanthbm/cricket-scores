import json, sys, time, urllib.request
from datetime import datetime
from pathlib import Path

MID = sys.argv[1]
INTERVAL = float(sys.argv[2]) if len(sys.argv) > 2 else 60.0
MINUTES = float(sys.argv[3]) if len(sys.argv) > 3 else 25.0
TRACE = Path('.analysis/poll') / f'comm-{MID}-trace.jsonl'
DEADLINE = time.time() + MINUTES * 60


def get(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=20) as r:
            body = r.read()
            return json.loads(body) if body else None
    except Exception as e:
        return {'__error__': str(e)}


prev = None
while True:
    now = datetime.now().astimezone()
    v2 = get(f'http://127.0.0.1:8802/v2/matches/{MID}/commentary')
    rec = {'ts': now.isoformat(timespec='seconds')}
    if isinstance(v2, dict) and 'data' in v2:
        c = v2['data']['commentary']
        head = c['entries'][0] if c['entries'] else None
        rec.update({
            'available': c['available'], 'inningsId': c['inningsId'], 'count': len(c['entries']),
            'topType': (head or {}).get('type'), 'topText': (head or {}).get('text'),
            'topAt': (head or {}).get('timestamp'), 'updatedAt': c.get('updatedAt'),
        })
        if rec['topText'] != prev:
            print(f"{now:%H:%M:%S} {rec['topType']:<5} {str(rec['topAt'])[11:19]} | {str(rec['topText'])[:100]}", flush=True)
        prev = rec['topText']
    else:
        print(now.strftime('%H:%M:%S'), 'error', str(v2)[:100], flush=True)
    with TRACE.open('a') as fh:
        fh.write(json.dumps(rec) + chr(10))
    if time.time() > DEADLINE:
        print('window elapsed', flush=True)
        break
    time.sleep(INTERVAL)
