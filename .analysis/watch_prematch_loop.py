import json, time, urllib.request
from datetime import datetime
from pathlib import Path

BASE = 'http://127.0.0.1:8802'
UA = {'User-Agent': 'Mozilla/5.0'}
POLL = Path('.analysis/poll')
POLL.mkdir(parents=True, exist_ok=True)
TRACE = POLL / 'prematch-177214-162951-trace.jsonl'
IDS = ['177214', '162951']
START = 1795771800  # 15:00 IST
STOP = 1795774800  # 15:50 IST


def get(url, headers=None):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers or {}), timeout=25) as r:
            body = r.read()
            return json.loads(body) if body else None
    except Exception as e:
        return {'__error__': str(e)}


now_epoch = time.time()
if now_epoch < START:
    print(f'waiting {int(START - now_epoch)}s until 15:00 IST', flush=True)
    time.sleep(START - now_epoch)

prev = {}
while True:
    now = datetime.now().astimezone()
    home = get('https://www.cricbuzz.com/api/home', UA)
    home_ids = {}
    for t in (home or {}).get('typeMatches') or []:
        for s in t.get('seriesMatches') or []:
            for mm in ((s.get('seriesAdWrapper') or {}).get('matches') or []):
                info = mm.get('matchInfo') or {}
                home_ids[str(info.get('matchId'))] = {
                    'state': info.get('state'), 'shortStatus': info.get('shortStatus'),
                    'team1': (info.get('team1') or {}).get('imageId'), 'team2': (info.get('team2') or {}).get('imageId'),
                }
    print(f'=== {now:%H:%M:%S} home carries {sorted(home_ids)}', flush=True)
    rec = {'ts': now.isoformat(timespec='seconds'), 'home_ids': sorted(home_ids), 'matches': {}}
    for mid in IDS:
        v2 = get(f'{BASE}/v2/matches/{mid}')
        ls = get(f'https://www.cricbuzz.com/api/mcenter/livescore/{mid}', UA)
        sc = get(f'https://www.cricbuzz.com/api/mcenter/scorecard/{mid}', UA)
        if not (isinstance(v2, dict) and 'data' in v2):
            print(' ', mid, 'v2 error', str(v2)[:120], flush=True)
            continue
        m = v2['data']['match']
        live = m.get('live') or {}
        toss = m.get('toss') or {}
        entry = {
            'state': m['state'], 'status': m['status'], 'shortStatus': m.get('shortStatus'),
            'isUpcoming': m['isUpcoming'], 'startTime': m.get('startTime'), 'format': m['format'],
            'toss': toss or None, 'wp': m.get('winProbability'),
            'teams': [(t['shortName'], t['score'], t['overs'], t['isBatting'], bool(t.get('icon'))) for t in m['teams']],
            'home': bool(home_ids.get(mid)), 'home_entry': home_ids.get(mid),
        }
        rec['matches'][mid] = entry
        print(f"  {mid} {m['format']:<5} {m['state']:<10} up={str(m['isUpcoming']):<5} toss={toss.get('winnerTeamShortName') or '-':<5} {toss.get('decision') or '-':<7} short={str(m.get('shortStatus'))[:24]:<24} home={bool(home_ids.get(mid))} wp={(m.get('winProbability') or {}).get('team1', {}).get('percent')}/{((m.get('winProbability') or {}).get('team2') or {}).get('percent')}", flush=True)
        old = prev.get(mid)
        if not old or old['state'] != entry['state'] or old['status'] != entry['status']:
            print(f"  CHANGE {mid} {old['state'] if old else None} -> {entry['state']} | {entry['status']}", flush=True)
            (POLL / f"prematch-{mid}-{entry['state']}-{now.strftime('%H%M%S')}.json").write_text(json.dumps({'v2': v2, 'livescore': ls, 'scorecard': sc}, indent=1))
        prev[mid] = entry
    with TRACE.open('a') as fh:
        fh.write(json.dumps(rec) + chr(10))
    if time.time() >= STOP:
        print('window closed at 15:50', flush=True)
        break
    time.sleep(300)
