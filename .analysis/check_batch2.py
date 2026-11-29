
import json, os, urllib.request

ids = ['162088', '161476', '161487']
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
        print(mid, 'ERR', sc['__error__']); continue
    if sc is None:
        print(mid, '204 scorecard'); sc = {}
    base = f'.analysis/raw/{mid}.scorecard.json'
    path = base if not os.path.exists(base) else f'.analysis/raw/{mid}.now.scorecard.json'
    json.dump(sc, open(path, 'w'))
    if ls:
        b = f'.analysis/raw/{mid}.livescore.json'
        p = b if not os.path.exists(b) else f'.analysis/raw/{mid}.now.livescore.json'
        json.dump(ls, open(p, 'w'))
    h = sc.get('matchHeader') or {}
    ms = (ls or {}).get('matchScoreDetails') or {}
    mini = (ls or {}).get('miniscore') or {}
    print('=' * 20, mid)
    print(' fmt', h.get('matchFormat'), '| state', repr(h.get('state')), '/', repr(ms.get('state')), '| complete', h.get('complete'), '| day', h.get('dayNumber'))
    print(' series', h.get('seriesName'), '|', h.get('matchDescription'), '|', h.get('matchType'))
    print(' status', h.get('status'), '| short', h.get('shortStatus'))
    print(' start', h.get('startDate'), '| venue', ((h.get('venueInfo') or {}).get('ground')), (h.get('venueInfo') or {}).get('city'))
    print(' toss', h.get('tossResults'))
    print(' result', h.get('result'))
    print(' pom', [p.get('name') for p in (h.get('playersOfTheMatch') or [])])
    print(' innings', [(i.get('inningsId'), (i.get('scoreDetails') or {}).get('runs'), (i.get('scoreDetails') or {}).get('wickets'), (i.get('scoreDetails') or {}).get('overs'), (i.get('scoreDetails') or {}).get('isDeclared'), (i.get('scoreDetails') or {}).get('isFollowOn'), (i.get('scoreDetails') or {}).get('revisedOvers')) for i in (sc.get('scoreCard') or [])])
    print(' live inningsId', ms.get('inningsId'), '| target', mini.get('target'), '| udrs', bool(mini.get('matchUdrs')), '| wp', (ls or {}).get('winProbability') is not None, '| current bat', [(v.get('name'), v.get('runs'), v.get('balls')) for k, v in ((mini.get('batsmenData') or {}).items())][:2])
    print(' pp', [(p.get('ppType'), p.get('ppOversFrom'), p.get('ppOversTo')) for p in (mini.get('powerplay') or [])])
