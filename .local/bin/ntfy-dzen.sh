#!/bin/sh
# ntfy-dzen.sh — subscribe to any number of ntfy topics and pop up new messages with dzen2
#
# Usage:  ./ntfy-dzen.sh topic1 [topic2 ...]
#         ./ntfy-dzen.sh topic1,topic2,topicX
#
# Uses the /json endpoint (one JSON object per line); title and message are cut out with sed.
#
# Requires: curl, pkill, notify.sh next to this script (dzen2, speaker-test)

set -u

# join args with commas, strip spaces, collapse repeated/leading/trailing commas
TOPICS=$(IFS=,; printf '%s' "$*" | tr -d ' \t' | tr -s ',' | sed 's/^,//; s/,$//')

if [ -z "$TOPICS" ]; then
    echo "usage: $0 topic1 [topic2 ...]" >&2
    exit 1
fi

for cmd in curl dzen2 pkill speaker-test; do
    command -v "$cmd" >/dev/null 2>&1 || { echo "missing: $cmd" >&2; exit 1; }
done

# file holding the unix time just after the last seen message, so reconnects don't lose anything
STATE=$(mktemp) || exit 1
# stop only our own children (curl, reader loop), not the whole process group
trap 'exit' INT TERM
trap 'rm -f "$STATE"; pkill -P $$' EXIT

while :; do
    url="https://ntfy.sh/$TOPICS/json"
    [ -s "$STATE" ] && url="$url?since=$(cat "$STATE")"

    # keepalive flags: notice a dead connection (suspend, network change) in ~40s
    # pipeline runs in background + wait, so INT/TERM are handled immediately
    curl -sSN --fail --keepalive-time 10 --keepalive-cnt 3 "$url" \
    | while IFS= read -r line; do
        case $line in *'"event":"message"'*) ;; *) continue ;; esac   # skip open/keepalive/...
        echo $(( $(date +%s) + 1 )) > "$STATE"         # since= includes that second
        line=${line%%',"actions":['*}    # cut action buttons: their headers/extras may have "title"/"message" keys
        title=$(printf '%s\n' "$line" | sed -nE 's/.*"title":"(([^"\\]|\\.)*)".*/\1/p')
        msg=$(printf '%s\n' "$line" | sed -nE 's/.*"message":"(([^"\\]|\\.)*)".*/\1/p')
        [ -n "$title" ] && msg="$title: $msg"
        msg=$(printf '%s\n' "$msg" | sed 's/\\[nt]/ /g; s/\\"/"/g; s/\\\\/\\/g')   # undo JSON escapes
        printf '%s %s\n' "$(date '+%H:%M:%S')" "$msg"
        "$(dirname "$0")/notify.sh" "$msg" &
    done &
    wait $!

    echo "connection lost, reconnecting in 5s..." >&2
    sleep 5
done
