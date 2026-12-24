#!/usr/bin/env python3
import os, sys, importlib
import pcbnew
src, dst, plan = sys.argv[1], sys.argv[2], sys.argv[3]
pdir, pfile = os.path.split(os.path.abspath(plan))
sys.path.insert(0, pdir)
P = importlib.import_module(pfile[:-3] if pfile.endswith('.py') else pfile)
b = pcbnew.LoadBoard(src)
f = pcbnew.FromMM
L = {'F': pcbnew.F_Cu, 'B': pcbnew.B_Cu}
for e in P.R:
    net = b.FindNet(e[1])
    if net is None:
        raise SystemExit('no net ' + e[1])
    if e[0] == 'v':
        d, drill = e[4:6] if len(e) > 4 else (0.6, 0.3)
        v = pcbnew.PCB_VIA(b)
        v.SetPosition(pcbnew.VECTOR2I(f(e[2]), f(e[3])))
        v.SetWidth(f(d)); v.SetDrill(f(drill)); v.SetNet(net)
        b.Add(v)
        continue
    _, _, lay, w, pts = e
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(pcbnew.VECTOR2I(f(a[0]), f(a[1])))
        t.SetEnd(pcbnew.VECTOR2I(f(c[0]), f(c[1])))
        t.SetWidth(f(w)); t.SetLayer(L[lay]); t.SetNet(net)
        b.Add(t)
b.Save(dst)
