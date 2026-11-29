
import json, os, urllib.request, time

ids = ['171807', '171830', '171817', '171331', '178440']
UA = {'User-Agent': 'Mozilla/5.0'}

def get(kind, mid, timeout=15):
    url = f'https://www.cricbuzz.com/api/mcenter/{kind}/{mid}'
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read()
            return json.loads(body) if body else None
    except Exception as e:
        return {'__error__': str(e)}

for mid in ids:
    out = {}
    for kind in ('livescore', 'scorecard', 'comm'):
        data = get(kind, mid)
        out[kind] = data
        if isinstance(data, dict) and '__error__' not in data:
            base = f'.analysis/raw/{mid}.{kind}.json'
            path = base if not os.path.exists(base) else f'.analysis/raw/{mid}.now.{kind}.json'
            with open(path, 'w') as f:
                json.dump(data, f)
        time.sleep(0.3)
    sc = out['scorecard'] or {}
    if '__error__' in sc:
        print('====', mid, 'ERROR', sc['__error__'])
        continue
    h = sc.get('matchHeader') or {}
    ls = (out['livescore'] or {}).get('miniscore') or {}
    print('====', mid)
    print('  format', h.get('matchFormat'), '| type', h.get('matchType'), '| state', h.get('state'), '| day', h.get('dayNumber'), '| series', h.get('seriesName'), '|', h.get('matchDescription'))
    print('  status', h.get('status'))
    print('  live state', (ls.get('matchScoreDetails') or {}).get('state'), '| inningsId', ls.get('inningsId'), '| overs', ls.get('overs'), '| target', ls.get('target'), '| remRuns', ls.get('remRunsToWin'))
    print('  innings', [(i.get('inningsId'), (i.get('scoreDetails') or {}).get('runs'), (i.get('scoreDetails') or {}).get('wickets'), (i.get('scoreDetails') or {}).get('overs'), (i.get('scoreDetails') or {}).get('isDeclared'), (i.get('scoreDetails') or {}).get('isFollowOn'), (i.get('scoreDetails') or {}).get('revisedOvers')) for i in (sc.get('scoreCard') or [])])
    print('  toss', h.get('tossResults'))
    print('  result', h.get('result'))
    print('  pom', [p.get('name') for p in (h.get('playersOfTheMatch') or [])])
    print('  wp', sc.get('winProbability') is not None, '| udrs', bool(ls.get('matchUdrs')), '| pp', [(k, (v or {}).get('ppType'), (v or {}).get('ppOversFrom'), (v or {}).get('ppOversTo')) for k, v in ((sc.get('scoreCard') or [{}])[0].get('ppData') or {}).items()])
    print('  comm', len((out['comm'] or {}).get('matchCommentary') or {}))
