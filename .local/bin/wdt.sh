#!/bin/sh
# Cron watchdog: start <command> unless it is already running.
#   * * * * * sh /path/to/wdt.sh "<command> [args]"
# root:     lock/pid in /run, log in /var/log
# non-root: lock/pid/log in ${XDG_STATE_HOME:-~/.local/state}/wdt
# The command is split on whitespace, not parsed: no quotes, pipes or VAR=x.

if [ $# -ne 1 ] || [ -z "$1" ]; then
    echo "Usage: $0 \"<command> [args]\"  (quote the whole command)" >&2
    exit 1
fi
set -f # split the command into words, never glob it
# shellcheck disable=SC2086
set -- $1
SERVICE_CMD="$*" # single spaces, as it appears in /proc/<pid>/cmdline

SAFE_NAME="$(printf '%s' "$SERVICE_CMD" | tr -cd '[:alnum:]_-')"
[ -z "$SAFE_NAME" ] && SAFE_NAME="svc_$(date +%s%N)"
if [ ${#SAFE_NAME} -gt 200 ]; then # file names are limited to 255 bytes
    SAFE_NAME="$(printf '%s' "$SAFE_NAME" | cut -c1-200)_$(printf '%s' "$SERVICE_CMD" | cksum | cut -d' ' -f1)"
fi

if [ "$(id -u)" = 0 ]; then
    RUNDIR=/run
    LOGDIR=/var/log
else
    RUNDIR="${XDG_STATE_HOME:-$HOME/.local/state}/wdt"
    LOGDIR="$RUNDIR"
fi
mkdir -p "$RUNDIR" "$LOGDIR" || exit 1
PIDFILE="$RUNDIR/${SAFE_NAME}.pid"
LOCKFILE="$RUNDIR/${SAFE_NAME}.lock"
LOGFILE="$LOGDIR/${SAFE_NAME}.log"
LOG_MAX=1048576 # bytes; the previous chunk is kept in $LOGFILE.1

# Cap the log. This runs before the lock because a running service holds it.
# Truncating is safe while the service writes: it appends (>>), so it just
# carries on at the new end of the file.
if [ -f "$LOGFILE" ] && [ "$(wc -c <"$LOGFILE")" -gt "$LOG_MAX" ]; then
    cp "$LOGFILE" "$LOGFILE.1" && : >"$LOGFILE"
fi

# The lock is the real "is it running" check. The service inherits fd 9, so
# the lock stays held while anything that inherited it is alive: the service,
# a daemon it forked into the background, or a leftover child of a crashed
# service (which then blocks restarts until it exits). Don't close fd 9 for
# the service. The /proc check below only covers a service started outside
# wdt, or one that closed its inherited fds.
exec 9>"$LOCKFILE" || exit 1
flock -n 9 || exit 0

# True if process $1 runs exactly SERVICE_CMD: directly ("svc args"), as a
# script ("/bin/sh ./svc args") or found via PATH ("/bin/sh /usr/bin/svc args").
# This script and its caller (sudo, timeout, sh -c ...) never count.
matches() {
    case "$1" in "$$" | "$PPID") return 1 ;; esac
    CMDLINE=$(tr '\0' ' ' 2>/dev/null </proc/"$1"/cmdline)
    case "$CMDLINE" in
        "$SERVICE_CMD " | *" $SERVICE_CMD " | */"$SERVICE_CMD ") return 0 ;;
    esac
    return 1
}

is_running() {
    PID=$(cat "$PIDFILE" 2>/dev/null)
    [ -n "$PID" ] && matches "$PID" && return 0
    # shellcheck disable=SC2010
    for pid in $(ls /proc 2>/dev/null | grep -E '^[0-9]+$'); do
        matches "$pid" && return 0
    done
    return 1
}

if ! is_running; then
    (: >>"$LOGFILE") || exit 1 # fail loudly instead of silently never starting
    echo "[$(date)] Starting: $SERVICE_CMD" >>"$LOGFILE"
    # shellcheck disable=SC2086
    nohup $SERVICE_CMD >>"$LOGFILE" 2>&1 &
    echo $! >"$PIDFILE"
fi
