#!/usr/bin/env sh
[ $# -eq 3 ] || { echo "usage: check.sh board.kicad_pcb schematic.kicad_sch project.kicad_pro" >&2; exit 2; }
KC="$HOME/.local/bin/kicad"
n=$(basename "$3" .kicad_pro)
d=$(dirname "$2")
T=$(mktemp -d)
for f in "$d"/*.kicad_sch "$d"/sym-lib-table "$d"/fp-lib-table; do
    [ -f "$f" ] && command cp -f "$f" "$T/"
done
for f in "$d"/*.pretty; do
    [ -d "$f" ] && command cp -rf "$f" "$T/"
done
command cp -f "$1" "$T/$n.kicad_pcb"
command cp -f "$2" "$T/$n.kicad_sch"
command cp -f "$3" "$T/$n.kicad_pro"
timeout 300 "$KC" kicad-cli pcb drc --schematic-parity --output "$T/drc.rpt" "$T/$n.kicad_pcb" 2>&1 | grep -e Found -e Failed
awk '/^\[/{t=$1; getline; getline; a=$0; getline; b=$0; sub(/.*: /,"",a); sub(/.*: /,"",b); print t" | "a" | "b}' "$T/drc.rpt" | sort | uniq -c
timeout 300 "$KC" kicad-cli sch erc --output "$T/erc.rpt" "$T/$n.kicad_sch" 2>&1 | grep -i 'found'
echo "reports: $T"
