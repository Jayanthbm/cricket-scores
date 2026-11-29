
import json, os, urllib.request

mid = '147964'
UA = {'User-Agent': 'Mozilla/5.0'}

def get(kind):
    req = urllib.request.Request(f'https://www.cricbuzz.com/api/mcenter/{kind}/{mid}', headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            body = r.read()
            return json.loads(body) if body else None
    except Exception as e:
        return {'__error__': str(e)}

out = {}
for kind in ('livescore', 'scorecard', 'comm'):
    data = get(kind)
    out[kind] = data
    if isinstance(data, dict) and '__error__' not in data:
        base = f'.analysis/raw/{mid}.{kind}.json'
        path = base if not os.path.exists(base) else f'.analysis/raw/{mid}.now.{kind}.json'
        with open(path, 'w') as f:
            json.dump(data, f)

sc = out['scorecard'] or {}
h = sc.get('matchHeader') or {}
ls = (out['livescore'] or {}).get('miniscore') or {}
print('format', h.get('matchFormat'), '| state', h.get('state'), '| series', h.get('seriesName'), '|', h.get('matchDescription'))
print('status', h.get('status'))
print('result', h.get('result'))
print('toss', h.get('tossResults'))
print('pom', [(p.get('name'), p.get('batting'), p.get('bowling')) for p in (h.get('playersOfTheMatch') or [])])
print('pos', [p.get('name') for p in (h.get('playersOfTheSeries') or [])])
print('innings', [(i.get('inningsId'), (i.get('scoreDetails') or {}).get('runs'), (i.get('scoreDetails') or {}).get('wickets'), (i.get('scoreDetails') or {}).get('overs'), (i.get('scoreDetails') or {}).get('isDeclared'), (i.get('scoreDetails') or {}).get('isFollowOn'), (i.get('scoreDetails') or {}).get('revisedOvers')) for i in (sc.get('scoreCard') or [])])
print('live state', (ls.get('matchScoreDetails') or {}).get('state'), '| inningsId', ls.get('inningsId'), '| target', ls.get('target'), '| udrs', bool(ls.get('matchUdrs')), '| wp', sc.get('winProbability') is not None)
print('comm', len((out['comm'] or {}).get('matchCommentary') or {}))
print('day', h.get('dayNumber'), '| venue', ((h.get('venueInfo') or {}).get('ground')), (h.get('venueInfo') or {}).get('city'))
print('dnb/bat counts', [(i.get('inningsId'), len((i.get('batTeamDetails') or {}).get('batsmenData') or {})) for i in (sc.get('scoreCard') or [])])
