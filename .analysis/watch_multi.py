import json, subprocess, sys, time, argparse
from datetime import datetime, timedelta
from pathlib import Path

POLL = Path('.analysis/poll')
POLL.mkdir(parents=True, exist_ok=True)


def now():
    return datetime.now().astimezone()


def hhmm(text):
    h, m = text.split(':')
    return now().replace(hour=int(h), minute=int(m), second=0, microsecond=0)


def fetch(url):
    try:
        proc = subprocess.run(['curl', '-s', '-m', '12', '-H', 'Connection: close', url], capture_output=True, text=True, timeout=20)
        return json.loads(proc.stdout)
    except Exception as exc:
        return {'__error__': str(exc)}


def snapshot(mid):
    payload = fetch(f'http://127.0.0.1:8802/v2/matches/{mid}')
    rec = {'ts': now().isoformat(timespec='seconds'), 'id': mid}
    if 'data' not in payload:
        rec['error'] = payload.get('__error__', 'no data')
        return rec, None
    m = payload['data']['match']
    live = m.get('live') or {}
    score = live.get('score') or {}
    wp = m.get('winProbability') or {}
    rec.update({
        'state': m.get('state'), 'rawState': m.get('rawState'), 'status': m.get('status'),
        'shortStatus': m.get('shortStatus'), 'dayNumber': m.get('dayNumber'),
        'inningsId': live.get('inningsId'), 'score': score.get('display'), 'balls': score.get('balls'),
        'events': live.get('events'), 'wp1': (wp.get('team1') or {}).get('percent'),
        'wp2': (wp.get('team2') or {}).get('percent'), 'endTime': m.get('endTime'),
    })
    return rec, payload


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ids')
    ap.add_argument('start')
    ap.add_argument('end', nargs='?')
    ap.add_argument('--minutes', type=float, default=None)
    ap.add_argument('--interval', type=float, default=25)
    ap.add_argument('--plan', action='store_true')
    args = ap.parse_args()
    ids = args.ids.split(',')
    start = hhmm(args.start)
    end = start + timedelta(minutes=args.minutes) if args.minutes else hhmm(args.end)

    if args.plan:
        print(f'{ids}: {start:%H:%M} -> {end:%H:%M} every {args.interval:.0f}s')
        return

    prev = {mid: None for mid in ids}
    live = set()
    samples = 0

    while True:
        t = now()
        if t >= end:
            print(f'{t:%H:%M:%S} window closed after {samples} rounds', flush=True)
            break

        for mid in ids:
            rec, payload = snapshot(mid)
            samples += 1
            with (POLL / f'test-{mid}-trace.jsonl').open('a') as fh:
                fh.write(json.dumps(rec) + chr(10))
            if rec.get('error'):
                print(f"{t:%H:%M:%S} {mid} error {rec['error'][:60]}", flush=True)
                continue
            key = (rec.get('state'), rec.get('rawState'), rec.get('status'), rec.get('score'), rec.get('dayNumber'))
            if key != prev[mid]:
                print(f"{t:%H:%M:%S} {mid} {rec.get('state'):<10} raw={str(rec.get('rawState')):<10} day={rec.get('dayNumber')} {str(rec.get('score')):<16} wp={rec.get('wp1')}/{rec.get('wp2')} | {str(rec.get('status'))[:58]}", flush=True)
                (POLL / f"test-{mid}-{t:%H%M%S}.json").write_text(json.dumps(payload, indent=1))
                prev[mid] = key
            if rec.get('state') == 'LIVE':
                live.add(mid)

        if len(live) == len(ids):
            print(f'{t:%H:%M:%S} all {len(ids)} matches live; stopping', flush=True)
            break

        time.sleep(args.interval)

    print(f'finished: {samples} samples', flush=True)


if __name__ == '__main__':
    main()
