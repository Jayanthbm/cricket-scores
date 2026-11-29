#!/system/bin/sh
# watchdog.sh - restarts any watch window that should be running but is not.
DIR=/data/local/tmp/cap
WL="$DIR/watchlist"
# A pid file alone is not proof of life after a reboot: the pid may have been
# reused. Match the process command line as well.
alive_with() {
	[ -f "$1" ] || return 1
	local P
	P=$(cat "$1" 2>/dev/null)
	[ -n "$P" ] || return 1
	kill -0 "$P" 2>/dev/null || return 1
	tr '\0' ' ' < "/proc/$P/cmdline" 2>/dev/null | grep -q "$2"
}
echo $$ > "$DIR/run/watchdog.pid"
N=0
while :; do
  N=$((N + 1))
  # Beat every five cycles so the UI's staleness check still sees 300 s.
  [ $((N % 5)) -eq 1 ] && echo "$(date +%s) alive" >> "$DIR/log/watchdog-heartbeat.log"
  if [ -f "$WL" ]; then
    while read -r ID START END BASE FAST BFOR NOTE DATE; do
      [ -z "$ID" ] && continue
      case "$ID" in \#*) continue ;; esac
      NOW=$(date +%s)
      TOD=$(date +%Y-%m-%d)
      # A dated line is a one-off fixture: ignore it on any other day.
      if [ -n "$DATE" ] && [ "$DATE" != "$TOD" ]; then continue; fi
      DAY=${DATE:-$TOD}
      S=$(date -d "$DAY $START:00" +%s); E=$(date -d "$DAY $END:00" +%s)
      if [ -z "$DATE" ] && [ "$E" -le "$NOW" ]; then S=$((S + 86400)); E=$((E + 86400)); fi
      [ "$E" -lt "$S" ] && E=$((E + 86400))
      [ "$NOW" -lt "$S" ] || [ "$NOW" -gt "$E" ] && continue
      if [ -f "$DIR/run/$ID.stop" ]; then
        SE=$(cat "$DIR/run/$ID.stop" 2>/dev/null)
        [ -n "$SE" ] && [ "$NOW" -lt "$SE" ] && continue
      fi
      PIDF="$DIR/run/$ID.pid"
      if alive_with "$PIDF" 'watch\.sh'; then continue; fi
      echo "$(date +%H:%M:%S) restarting $ID" >> "$DIR/log/watchdog.log"
      setsid nohup "$DIR/watch.sh" "$ID" "$START" "$END" "${BASE:-60}" "${FAST:-8}" "${BFOR:-600}" "$DATE" >> "$DIR/log/$ID.log" 2>&1 &
    done < "$WL"
  fi
  # Keep the localhost capture UI up; harmless when busybox is absent.
  if [ -x "$DIR/bin/busybox" ] && ! alive_with "$DIR/run/httpd.pid" 'httpd'; then
    setsid nohup "$DIR/bin/busybox" httpd -f -p 0.0.0.0:8080 -h "$DIR/ui" >> "$DIR/log/httpd.log" 2>&1 &
    echo $! > "$DIR/run/httpd.pid"
  fi
  sleep 60
done
