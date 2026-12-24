#!/usr/bin/env sh
L=${3:-B.Cu,F.Cu,Edge.Cuts,F.Fab,F.Courtyard,B.Courtyard}
timeout 120 "$HOME/.local/bin/kicad" kicad-cli pcb export pdf --mode-single --scale "${4:-0}" --drill-shape-opt 2 --sp -l "$L" -o "$2" "$1" 2>&1 | grep -v Fontconfig
