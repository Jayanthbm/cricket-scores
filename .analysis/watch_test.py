import json, subprocess, sys, time, argparse
from datetime import datetime, timedelta
from pathlib import Path
from urllib.request import Request, urlopen

POLL = Path('.analysis/poll')
POLL.mkdir(parents=True, exist_ok=True)


def now():
    return datetime.now().astimezone()


def hhmm(text):
    h, m = text.split(':')
    t = now().replace(hour=int(h), minute=int(m), second=0, microsecond=0)
    return t


def parse_fast(spec):
    window, sec = spec.rsplit(':', 1)
    start, end = window.split('-')
    return (hhmm(start), hhmm(end), float(sec))


def fetch(url):
    # urllib can sit on a half-open keep-alive from wrangler dev (a watcher did
    # exactly that for 5 minutes), so go through curl with a hard deadline.
    try:
        proc = subprocess.run(
            ['curl', '-s', '-m', '12', '-H', 'Connection: close', url],
            capture_output=True,
            text=True,
            timeout=20,
        )
        return json.loads(proc.stdout)
    except Exception as exc:
        return {'__error__': str(exc)}


def snapshot(mid):
    payload = fetch(f'http://127.0.0.1:8802/v2/matches/{mid}')
    rec = {'ts': now().isoformat(timespec='seconds')}
    if '__error__' in payload or 'data' not in payload:
        rec['error'] = payload.get('__error__') or payload.get('error') or 'no data'
        return rec, None
    m = payload['data']['match']
    live = m.get('live') or {}
    score = live.get('score') or {}
    wp = m.get('winProbability') or {}
    rec.update({
        'state': m.get('state'), 'rawState': m.get('rawState'),
        'status': m.get('status'), 'shortStatus': m.get('shortStatus'),
        'inningsId': live.get('inningsId'), 'score': score.get('display'),
        'balls': score.get('balls'), 'events': live.get('events'),
        'wp1': (wp.get('team1') or {}).get('percent'),
        'wp2': (wp.get('team2') or {}).get('percent'),
        'xi': len(m.get('squads') or []),
    })
    return rec, payload


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('match_id')
    ap.add_argument('start')
    ap.add_argument('end', nargs='?')
    ap.add_argument('--minutes', type=float, default=None)
    ap.add_argument('--fast', action='append', default=[])
    ap.add_argument('--backbone', type=float, default=300)
    ap.add_argument('--burst-sec', type=float, default=15)
    ap.add_argument('--burst-for', type=float, default=600)
    ap.add_argument('--stop', action='append', default=[])
    ap.add_argument('--plan', action='store_true')
    args = ap.parse_args()

    start = hhmm(args.start)

    if args.minutes:
        end = start + timedelta(minutes=args.minutes)
    else:
        end = hhmm(args.end or args.start)

        if end <= start:
            end += timedelta(days=1)
    fast = [parse_fast(spec) for spec in args.fast]
    trace = POLL / f'test-{args.match_id}-trace.jsonl'

    if args.plan:
        print(f'{args.match_id}: {start:%H:%M} -> {end:%H:%M}, backbone {args.backbone:.0f}s')
        for a, b, sec in fast:
            print(f'  fast {a:%H:%M}-{b:%H:%M} every {sec:.0f}s')
        print(f'  auto-burst every {args.burst_sec}s for {args.burst_for:.0f}s on an innings change')
        return

    if now() < start:
        wait = (start - now()).total_seconds()
        print(f'sleeping {wait / 60:.1f} min until {start:%H:%M}', flush=True)
        time.sleep(wait)

    seen = {}
    prev_key = None
    prev_innings = None
    burst_until = None
    prev_state = None
    samples = 0

    while True:
        t = now()
        if t >= end:
            print(f'{t:%H:%M:%S} window closed', flush=True)
            break

        rec, payload = snapshot(args.match_id)
        samples += 1
        with trace.open('a') as fh:
            fh.write(json.dumps(rec) + chr(10))

        key = (rec.get('state'), rec.get('rawState'), rec.get('status'), rec.get('inningsId'), rec.get('score'), tuple(rec.get('events') or ()))
        if rec.get('error'):
            print(f"{t:%H:%M:%S} error {rec['error'][:80]}", flush=True)
        elif key != prev_key:
            print(f"{t:%H:%M:%S} {rec.get('state'):<13} raw={str(rec.get('rawState')):<12} {str(rec.get('score')):<18} i={rec.get('inningsId')} wp={rec.get('wp1')}/{rec.get('wp2')} ev={rec.get('events')} | {str(rec.get('status'))[:60]}", flush=True)
            dump = POLL / f"test-{args.match_id}-{t:%H%M%S}.json"
            dump.write_text(json.dumps(payload, indent=1))
            prev_key = key

        state = rec.get('state')
        if prev_state is not None and state != prev_state and state in ('TOSS', 'LIVE'):
            burst_until = t + timedelta(seconds=args.burst_for)
            print(f'{t:%H:%M:%S} state {prev_state} -> {state}: bursting every {args.burst_sec:.0f}s', flush=True)
        prev_state = state

        if rec.get('inningsId') is not None:
            if prev_innings is not None and rec['inningsId'] != prev_innings:
                burst_until = t + timedelta(seconds=args.burst_for)
                print(f'{t:%H:%M:%S} innings {prev_innings} -> {rec["inningsId"]}: bursting every {args.burst_sec:.0f}s', flush=True)
            prev_innings = rec['inningsId']

        stop_states = {'COMPLETE', 'ABANDONED'} | set(args.stop)

        if rec.get('state') in stop_states:
            print(f'{t:%H:%M:%S} match {rec["state"]}; stopping', flush=True)
            break

        interval = args.backbone
        for a, b, sec in fast:
            if a <= t <= b:
                interval = sec
                break
        if burst_until and t <= burst_until:
            interval = min(interval, args.burst_sec)

        time.sleep(interval)

    print(f'finished: {samples} samples', flush=True)


if __name__ == '__main__':
    main()
