# Phone capture rig

The spare OnePlus (Android 12, Magisk root, `192.168.31.64:5555` over WiFi adb)
does the polling so nothing depends on this machine staying awake. It is a
recorder, not a server: we pull the traces when we want to analyse them.

## Why it exists

The local watchers kept dying with the environment (three restarts in one day),
and each restart lost a window we cared about. Polling from a phone on the
charger survives laptop sleep, session restarts and USB disconnects.

## What runs on the phone

```
/data/local/tmp/cap/
  watch.sh          one watcher per match: curl -> signal -> gzip -> trace
  watchdog.sh       every 5 min, restarts a window that should be open
  watchlist         "<id> <from> <to> <backbone> <fast> <burst_for> <note> [YYYY-MM-DD]"
  trace/<id>.jsonl  one line per signal change: epoch state|runs/wkts|overs|status
  raw/<id>/<ts>-{ls,sc}.json.gz   the two upstream payloads for that change
  log/              per-match log, watchdog log, heartbeat
  run/<id>.pid      pid files, also used as the liveness check
  bin/busybox       static busybox 1.34.1, only for the local httpd
  ui/               localhost page + CGI (index.html, cgi-bin/status, cgi-bin/schedule)
```

`/data/adb/service.d/99-capture.sh` re-arms everything on boot: disables doze,
takes the PM wakelock, turns off the phantom-process killer, starts the watchdog.

## Phone UI

`ui/` is served by the static busybox on `0.0.0.0:8080`. Open
`http://127.0.0.1:8080` on the phone, or `http://192.168.31.64:8080` from
another device on the home WiFi. There is no authentication: anyone on the
LAN can read traces and change the watchlist, which is only acceptable
because the network is trusted. `adb forward tcp:18080 tcp:8080` still works
if you want the laptop without relying on the phone's IP.

It lists every watchlist line with its computed state (running, due, starts
in Nm, stopped, window passed, dated, passed), the pid, the last trace/log line,
watchdog heartbeat age and disk use; refreshes every 3 s. The form appends a
watchlist line, and `remove` deletes by id+date. `stop now` kills the watcher
and leaves a marker in `run/<id>.stop` until the window ends, so the watchdog
does not re-arm it; a stopped row offers `resume` and `remove` instead of
`edit`, and resume clears the marker for the watchdog to pick up within a
minute.

The watchdog starts httpd whenever `run/httpd.pid` is dead, so the page
comes back after a reboot without touching the boot hook. Start it by hand
with `sh ui/start.sh`.

If `:8080` refuses, the whole stack is gone (watchdog, watchers and httpd),
not one job: run `cd /data/local/tmp/cap && setsid nohup ./watchdog.sh >>
log/watchdog.log 2>&1 &` over adb. A reboot does the same through the
Magisk hook. The whole stack disappeared once at 08:02 on 30 Nov right
after adbd was restarted (wireless debugging); after toggling that, check
the page before trusting the capture.

Windows are ordered by the clock, not by insertion: live first, then due, then
upcoming by soonest start, then finished with the most recent first. The page
polls every 3 s; there is no refresh button. Scheduling takes a start date
(today or later, blank for a daily slot), a start time and an end time; the
form shows the computed end date, rolling to the next day when the end time is
before the start, plus the window length. base/fast/burst have presets but
still accept any number. `edit` loads a row into the form
and rewrites that line in place, so duplicate match ids are safe. Editing a
running watcher does not change its current arguments: stop it and let the
watchdog re-arm with the new line.

Chrome on macOS may not reach the phone's LAN address until the browser is
allowed in System Settings -> Privacy & Security -> Local Network; the adb
forward on 127.0.0.1:18080 works without that permission.

## Host commands

```bash
./scripts/device.sh status                 # pids, heartbeat age, last trace lines
./scripts/device.sh arm 161296 03:10 06:20 60 15                  # daily
./scripts/device.sh arm 179479 16:15 20:15 300 60 2026-12-03     # once
./scripts/device.sh stop all               # or: stop 161296
./scripts/device.sh pull                   # -> .analysis/device/{trace,raw}
./scripts/device.sh logs 40 watchdog
```

Only `arm` and `stop` change the phone. Trace lines are tiny; `pull` tars the
whole capture dir, so pull before analysing and prune raw gzips if it grows.

## Laptop mirror

`scripts/watch.mjs <id> <from> <to> <date> [base] [fast] [burst]` records the
same `state|inningsId|runs/wkts|overs|status` signal as the phone, into
`.analysis/laptop/`, so an early fixture still lands if the phone is busy or
offline. Start it detached for the window:

```bash
( nohup caffeinate -s node scripts/watch.mjs 161296 03:25 11:10 2026-11-29 300 60 900 \
    >> .analysis/laptop/log/161296.log 2>&1 & )
```

`caffeinate -s` only blocks sleep while on AC power, so on battery the laptop
can still sleep through the window: on 29 Nov it sat at 9% on battery, slept,
and the 03:25 watcher never fired - the phone captured that window. Treat the
laptop as the backup, not the primary. The two captures share no state and both
write only on a signal change, so running them in parallel is safe.

## Signal, not hash

Every payload embeds commentary with live timestamps, so a sha256 changes on
every poll and would store a file every time. `watch.sh` instead compares
`state|runs/wkts|overs|status` and stores a pair only when that changes, which
is 1 line per ball-ish event instead of 4-12 per minute. The first successful
poll of a window also switches to the fast cadence for the burst window
(default 900 s) before falling back to base, so a day start or a match that
begins on time is sampled every `fast` seconds instead of once per `base`.

## Survival measures, and what each protects against

| measure                                       | protects against                                                                              |
| --------------------------------------------- | --------------------------------------------------------------------------------------------- |
| `setsid nohup`                                | adb shell exit / USB unplug                                                                   |
| `/sys/power/wake_lock`                        | CPU sleeping with the screen off                                                              |
| `dumpsys deviceidle disable`                  | Doze freezing the network                                                                     |
| `settings_enable_monitor_phantom_procs false` | Android 12 killing child shells                                                               |
| watchdog every 60 s                           | crash, OOM, accidental kill, stale pid after reboot; arms a start-time window within a minute |
| Magisk `service.d` hook                       | reboot                                                                                        |
| stop escalates SIGTERM to SIGKILL             | a shell ignoring SIGTERM in `sleep`                                                           |

A reboot is the one case capture cannot ride through seamlessly. The hook
fires about 20 s after boot, takes the wake lock and starts the watchdog; the
watchdog re-arms any window dated today whose end has not passed, so a watcher
that was running resumes within seconds of the hook. What is lost is the
reboot itself: polls stop while the phone is down, and a transition that
starts and ends inside that gap is never seen. Trace files show it as a jump
in epochs; nothing is backfilled. A dated line is skipped once the phone's
date is past it, so a window ending after midnight (147972 runs to 00:30) can
only be restarted before midnight - the running watcher itself does cross
midnight.

WiFi loss needs no restart. The watcher keeps looping; a failed poll logs
`<epoch> http 000/000` and sleeps its cadence, and the next good payload is
compared with the last signal recorded before the outage, so the net change
is captured and the fast burst still fires. If the phone rejoins with a new
address the LAN bookmark changes, but httpd is bound to `0.0.0.0` and needs no
action.

Liveness after a reboot uses the pid files, and a pid can be reused. Every
check therefore also matches `/proc/<pid>/cmdline` (`watch.sh`, `httpd`,
`watchdog.sh`): a stale file cannot suppress a restart or mark a dead window
as running, and "stop now" cannot kill an unrelated process.

## Root over WiFi, and why the watcher does not need it

Magisk authorises by UID (the `shell` user), not by transport, so
`adb -s 192.168.31.64:5555 shell su -c id` returns 0 exactly like USB. The
first call may raise a Superuser prompt on the phone; allow it once and it
persists.

The watcher and watchdog run as `shell` (uid 2000) on purpose: polling and
writing under `/data/local/tmp` needs no root. Root was only needed at setup
time, for four things:

- `/data/adb/service.d/99-capture.sh` (boot hook)
- `dumpsys deviceidle disable` (doze)
- `/sys/power/wake_lock` (CPU stays awake)
- `settings put global settings_enable_monitor_phantom_procs false`

Reading those same paths back as `shell` gives "Permission denied"; that is
expected and not a sign the rig broke - prefix with `su -c`.

## Gotchas learned the hard way

- `/data/local/tmp/cap` created as root is not writable by the `shell` user;
  create it, then `chown -R shell:shell` and `chmod -R 775`.
- A redirect after `su -c "..."` is evaluated by the outer shell, before the
  inner `mkdir` runs. Make the directory first, then redirect.
- `pgrep -f watchdog.sh` matches the adb command line that contains that string;
  check `run/watchdog.pid` instead.
- A window whose end is already in the past belongs to tomorrow; `watch.sh` and
  `watchdog.sh` both roll it forward a day. That is only for **undated** lines:
  a trailing `YYYY-MM-DD` makes the line a one-off, ignored on every other day.
  Without it a single league fixture keeps polling its slot every day until the
  line is removed, which is why one-off matches are now armed with a date.
- A bare `"overs":` in livescore matches each **bowler's** overs first, so the
  first hit at an innings break was the striker's `4`, not the innings' `20`.
  The trace now reads the scorecard's last `scoreDetails` (innings-ordered)
  instead, and carries `inningsId` so an innings flip is visible on its own.
