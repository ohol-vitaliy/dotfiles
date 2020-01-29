#!/bin/sh
# battery-dzen.sh — run from cron every minute; while on battery and the combined
# charge of all batteries is below LOW, pop up a dzen2 alert with a beep
#
# crontab:  * * * * *  DISPLAY=:0 /home/zeroring/.local/bin/battery-dzen.sh
#
# Requires: notify.sh (next to this script)

LOW=15   # percent

now=0 full=0 discharging=
for b in /sys/class/power_supply/BAT*; do
    # batteries report either energy_* (uWh) or charge_* (uAh)
    t=charge; [ -r "$b/energy_now" ] && t=energy
    now=$(( now + $(cat "$b/${t}_now") ))
    full=$(( full + $(cat "$b/${t}_full") ))
    [ "$(cat "$b/status")" = Discharging ] && discharging=1
done

[ -n "$discharging" ] && [ "$full" -gt 0 ] || exit 0
pct=$(( (now * 100 + full / 2) / full ))
[ "$pct" -lt "$LOW" ] || exit 0

"$(dirname "$0")/notify.sh" "battery low: $pct%"
