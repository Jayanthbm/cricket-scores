
import json, os, urllib.request

ids = ['161245', '161256', '161260', '161285']
UA = {'User-Agent': 'Mozilla/5.0'}

def get(mid, kind):
    req = urllib.request.Request(f'https://www.cricbuzz.com/api/mcenter/{kind}/{mid}', headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            body = r.read()
            return json.loads(body) if body else None
    except Exception as e:
        return {'__error__': str(e)}

for mid in ids:
    sc = get(mid, 'scorecard')
    ls = get(mid, 'livescore')
    if isinstance(sc, dict) and '__error__' in sc:
        print(mid, 'ERR', sc['__error__'])
        continue
    if sc is None:
        print(mid, '204 no content')
        continue
    base = f'.analysis/raw/{mid}.scorecard.json'
    path = base if not os.path.exists(base) else f'.analysis/raw/{mid}.now.scorecard.json'
    with open(path, 'w') as f:
        json.dump(sc, f)
    if ls:
        b = f'.analysis/raw/{mid}.livescore.json'
        p = b if not os.path.exists(b) else f'.analysis/raw/{mid}.now.livescore.json'
        with open(p, 'w') as f:
            json.dump(ls, f)
    h = sc.get('matchHeader') or {}
    ms = (ls or {}).get('matchScoreDetails') or {}
    print('=' * 20, mid)
    print(' fmt', h.get('matchFormat'), '| state', h.get('state'), '/', ms.get('state'), '| complete', h.get('complete'), '| day', h.get('dayNumber'))
    print(' series', h.get('seriesName'), '|', h.get('matchDescription'), '|', h.get('matchType'))
    print(' status', h.get('status'), '| short', h.get('shortStatus'))
    print(' venue', ((h.get('venueInfo') or {}).get('ground')), (h.get('venueInfo') or {}).get('city'), '| start', h.get('startDate'))
    print(' toss', h.get('tossResults'))
    print(' result', h.get('result'))
    print(' pom', [p.get('name') for p in (h.get('playersOfTheMatch') or [])])
    print(' innings', [(i.get('inningsId'), (i.get('scoreDetails') or {}).get('runs'), (i.get('scoreDetails') or {}).get('wickets'), (i.get('scoreDetails') or {}).get('overs'), (i.get('scoreDetails') or {}).get('isDeclared'), (i.get('scoreDetails') or {}).get('isFollowOn'), (i.get('scoreDetails') or {}).get('revisedOvers')) for i in (sc.get('scoreCard') or [])])
    ms_mini = (ls or {}).get('miniscore') or {}
    print(' live inningsId', ms.get('inningsId'), '| target', ms_mini.get('target'), '| udrs', bool(ms_mini.get('matchUdrs')), '| wp', (ls or {}).get('winProbability') is not None)
    print(' current bat', (ms_mini.get('batsmenData') or {}).get('bat_1', {}).get('name') if ms_mini.get('batsmenData') else None)
