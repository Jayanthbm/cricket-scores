#!/bin/bash
set -u
cd /Users/jayanthbharadwajm/development/cricket-scores

python3 -c "import datetime, time; now = datetime.datetime.now(); target = now.replace(hour=3, minute=24, second=0, microsecond=0); target += datetime.timedelta(days=1) if target <= now else datetime.timedelta(); print(f'sleeping until {target:%Y-%m-%d %H:%M}', flush=True); time.sleep((target - now).total_seconds())"

pkill -f 'wrangler dev --port 8802' 2>/dev/null
sleep 2
nohup npx wrangler dev --port 8802 --ip 127.0.0.1 > .analysis/poll/server-161296.log 2>&1 &

code=000
for i in $(seq 1 60); do
  code=$(curl -s -m 3 -o /dev/null -w '%{http_code}' http://127.0.0.1:8802/v2/matches/161296)
  [ "$code" = "200" ] && break
  sleep 3
done
echo "server http $code at $(date +%H:%M:%S)"

python3 -u .analysis/watch_test.py 161296 03:25 05:55 --fast 03:25-03:50:15 --fast 05:20-05:55:20
