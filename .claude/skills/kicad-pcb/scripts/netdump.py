#!/usr/bin/env python3
import sys
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
mm = pcbnew.ToMM
for name in sys.argv[2:]:
    print('==', name)
    for t in b.GetTracks():
        if t.GetNetname() != name:
            continue
        if t.GetClass() == 'PCB_VIA':
            print('  via (%.1f,%.1f)' % (mm(t.GetPosition().x), mm(t.GetPosition().y)))
        else:
            print('  %s (%.1f,%.1f)-(%.1f,%.1f)' % ('F' if t.GetLayer() == pcbnew.F_Cu else 'B', mm(t.GetStart().x), mm(t.GetStart().y), mm(t.GetEnd().x), mm(t.GetEnd().y)))
