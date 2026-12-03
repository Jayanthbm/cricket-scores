#!/usr/bin/env bash
# On-demand laptop monitor for one match, bounded to a few minutes.
# Usage: scripts/check-match.sh <matchId> [minutes=8] [intervalSeconds=15]
# Runs the real v2 API under wrangler dev and prints one line per state change.
set -euo pipefail

ID=${1:?usage: check-match.sh <matchId> [minutes] [interval]}
MINUTES=${2:-8}
INTERVAL=${3:-15}
ROOT=$(cd "$(dirname "$0")/.." && pwd)
OUT="$ROOT/.analysis/watch/$ID"
mkdir -p "$OUT"

PORT=8799
while curl -s -o /dev/null "http://127.0.0.1:$PORT/"; do PORT=$((PORT + 1)); done

cd "$ROOT"
npx wrangler dev --port "$PORT" --ip 127.0.0.1 >"$OUT/dev.log" 2>&1 &
DEV_PID=$!
trap 'kill "$DEV_PID" 2>/dev/null || true' EXIT

for _ in $(seq 1 60); do
	curl -sf -o /dev/null "http://127.0.0.1:$PORT/v2/matches/$ID" && break
	sleep 0.5
done

deadline=$(($(date +%s) + MINUTES * 60))
last=""
while [ "$(date +%s)" -lt "$deadline" ]; do
	ts=$(date +%H:%M:%S)
	file="$OUT/$(date +%H%M%S).json"
	if ! curl -sf -m 20 "http://127.0.0.1:$PORT/v2/matches/$ID" -o "$file"; then
		echo "$ts fetch failed"
		sleep "$INTERVAL"
		continue
	fi
	sig=$(node -e 'const j=require(process.argv[1]);const m=j.data?.match||{};const t=m.live?.test||{};console.log([m.state,m.status,m.dayNumber??"",m.inningsSummary?.length??"",t.inningsNumber??"",t.leadRuns??"",t.trailRuns??""].join("|"))' "$file")
	if [ "$sig" != "$last" ]; then
		echo "$ts $sig"
		last="$sig"
	fi
	case "$sig" in
	COMPLETE* | ABANDONED*)
		echo "$ts terminal state, stopping"
		break
		;;
	esac
	sleep "$INTERVAL"
done
echo "snapshots: $OUT"
