#!/system/bin/sh
# Start the capture UI (busybox httpd) on the home LAN.
DIR=/data/local/tmp/cap
PIDF="$DIR/run/httpd.pid"
if [ -f "$PIDF" ] && kill -0 "$(cat "$PIDF")" 2>/dev/null; then
	echo "httpd already running as $(cat "$PIDF")"
	exit 0
fi
mkdir -p "$DIR/log" "$DIR/run"
setsid nohup "$DIR/bin/busybox" httpd -f -p 0.0.0.0:8080 -h "$DIR/ui" >> "$DIR/log/httpd.log" 2>&1 &
echo $! > "$PIDF"
sleep 1
echo "httpd pid $(cat "$PIDF")"
