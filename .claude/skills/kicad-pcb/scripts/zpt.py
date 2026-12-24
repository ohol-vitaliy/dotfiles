#!/usr/bin/env python3
import sys
import pcbnew

if len(sys.argv) < 4:
    sys.exit('usage: zpt.py board.kicad_pcb F|B x,y [x,y ...]')
b = pcbnew.LoadBoard(sys.argv[1])
lay = pcbnew.B_Cu if sys.argv[2] == 'B' else pcbnew.F_Cu
pts = [tuple(map(float, a.split(','))) for a in sys.argv[3:]]
for z in b.Zones():
    if z.GetLayer() != lay:
        continue
    fp = z.GetFilledPolysList(lay)
    for x, y in pts:
        v = pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))
        hit = [i for i in range(fp.OutlineCount()) if fp.Contains(v, i)]
        print(z.GetNetname(), x, y, hit)
