#!/bin/sh
# notify.sh — beep and pop up a message with dzen2
#
# Usage:  notify.sh message...
#
# Requires: dzen2, speaker-test (alsa-utils)

timeout 0.1 speaker-test -t sine -f 880 -s 1 -S 10 >/dev/null 2>&1   # alarm beep, 10% volume
printf '%s\n' "$*" | sed 's/\^/^^/g' | dzen2 -p 8 -bg '#c1121f' -fg '#fdf0d5'   # escape dzen2 markup
