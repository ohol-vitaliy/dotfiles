#!/usr/bin/env sh
[ $# -eq 2 ] || { echo "usage: qdrc.sh board.kicad_pcb project.kicad_pro" >&2; exit 2; }
T=$(mktemp -d)
command cp -f "$1" "$T/b.kicad_pcb"
command cp -f "$2" "$T/b.kicad_pro"
timeout 300 "$HOME/.local/bin/kicad" kicad-cli pcb drc --severity-error --output "$T/r.rpt" "$T/b.kicad_pcb" >/dev/null 2>&1
grep -e '^\[' "$T/r.rpt" | grep -v unconnected_items | sort | uniq -c | sort -rn | head -40
echo "unconnected: $(grep -c unconnected_items "$T/r.rpt")"
grep -A3 unconnected_items "$T/r.rpt" | grep -e '@(' | head -60
command rm -rf "$T"
