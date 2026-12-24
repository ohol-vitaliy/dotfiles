#!/usr/bin/env python3
import sys
import pcbnew
from collections import defaultdict
b = pcbnew.LoadBoard(sys.argv[1])
L = defaultdict(float); V = defaultdict(int)
for t in b.GetTracks():
    n = t.GetNetname()
    if t.GetClass() == 'PCB_VIA':
        V[n] += 1
    else:
        L[n] += pcbnew.ToMM(t.GetLength())
print('total %.0f mm, %d vias' % (sum(L.values()), sum(V.values())))
print(' '.join('%s:%.0f/%d' % (n.replace('Net-(U2-', '').replace(')', ''), L[n], V[n]) for n in sorted(L, key=lambda n: -L[n]) if L[n] > 15))
