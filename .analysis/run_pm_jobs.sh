#!/bin/bash
set -u
cd /Users/jayanthbharadwajm/development/cricket-scores
mkdir -p .analysis/poll
HEART=.analysis/poll/pm-jobs-heartbeat.log
echo "$(date '+%F %T') armed" >> "$HEART"

python3 -c "import datetime, time; now = datetime.datetime.now(); target = now.replace(hour=13, minute=22, second=0, microsecond=0); time.sleep(max(0.0, (target - now).total_seconds())); print(f'woke {datetime.datetime.now():%H:%M:%S}', flush=True)"
echo "$(date '+%F %T') woke" >> "$HEART"

code=$(curl -s -m 5 -o /dev/null -w '%{http_code}' http://127.0.0.1:8802/v2/matches/171830)
if [ "$code" != "200" ]; then
  echo "$(date '+%F %T') server down, starting one" >> "$HEART"
  nohup npx wrangler dev --port 8802 --ip 127.0.0.1 > .analysis/poll/server-pm.log 2>&1 &
  for i in $(seq 1 60); do
    code=$(curl -s -m 3 -o /dev/null -w '%{http_code}' http://127.0.0.1:8802/v2/matches/171830)
    [ "$code" = "200" ] && break
    sleep 3
  done
fi
echo "$(date '+%F %T') server http $code" >> "$HEART"

python3 -u .analysis/watch_test.py 162963 13:22 14:05 --fast 13:22-14:05:20 &
WBBL=$!
python3 -u .analysis/watch_multi.py 171830,171807,171827 13:22 13:58 --interval 25
wait $WBBL
echo "$(date '+%F %T') done" >> "$HEART"
