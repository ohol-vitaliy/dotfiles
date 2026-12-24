#!/usr/bin/env python3
import sys
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
mm = pcbnew.ToMM
for fp in sorted(b.GetFootprints(), key=lambda f: f.GetReference()):
    p0 = fp.GetPosition()
    print('%s %s (%.3f,%.3f) rot %.0f %s' % (fp.GetReference(), fp.GetValue(), mm(p0.x), mm(p0.y), fp.GetOrientationDegrees(), 'B' if fp.IsFlipped() else 'F'))
    for p in fp.Pads():
        q = p.GetPosition()
        L = pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
        s = p.GetSize(L)
        print('   %s %-16s (%.3f,%.3f) %.2fx%.2f' % (p.GetNumber(), p.GetNetname(), mm(q.x), mm(q.y), mm(s.x), mm(s.y)))
