#!/usr/bin/env python3
import sys
import pcbnew
mm = pcbnew.ToMM
def key(t):
    a, c = t.GetStart(), t.GetEnd()
    return (t.GetNetname(), t.GetLayer(), round(mm(a.x), 2), round(mm(a.y), 2), round(mm(c.x), 2), round(mm(c.y), 2))
old = set(key(t) for t in pcbnew.LoadBoard(sys.argv[1]).GetTracks())
by = {}
for t in pcbnew.LoadBoard(sys.argv[2]).GetTracks():
    k = key(t)
    if k in old:
        continue
    lay = 'V' if t.Type() == pcbnew.PCB_VIA_T else ('F' if k[1] == pcbnew.F_Cu else 'B')
    by.setdefault(k[0], []).append((lay,) + k[2:] if lay != 'V' else ('V', k[2], k[3]))
for n, L in sorted(by.items()):
    ln = sum(((x[3] - x[1]) ** 2 + (x[4] - x[2]) ** 2) ** 0.5 for x in L if x[0] != 'V')
    print('%s  len %.1f  vias %d' % (n, ln, sum(1 for x in L if x[0] == 'V')))
    for x in L:
        print('   ', x)
