#!/usr/bin/env python3
import sys
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
mm = pcbnew.ToMM
for d in b.GetDrawings():
    if d.GetLayer() != pcbnew.Edge_Cuts:
        continue
    sh = d.GetShape()
    s, e = d.GetStart(), d.GetEnd()
    if sh == pcbnew.SHAPE_T_CIRCLE:
        print('circle c (%.3f,%.3f) r %.3f' % (mm(s.x), mm(s.y), mm(d.GetRadius())))
    elif sh == pcbnew.SHAPE_T_ARC:
        m = d.GetArcMid()
        print('arc (%.3f,%.3f) mid (%.3f,%.3f) (%.3f,%.3f)' % (mm(s.x), mm(s.y), mm(m.x), mm(m.y), mm(e.x), mm(e.y)))
    elif sh == pcbnew.SHAPE_T_RECT:
        print('rect (%.3f,%.3f)-(%.3f,%.3f)' % (mm(s.x), mm(s.y), mm(e.x), mm(e.y)))
    else:
        print('%s (%.3f,%.3f)-(%.3f,%.3f)' % (d.GetShapeStr(), mm(s.x), mm(s.y), mm(e.x), mm(e.y)))
for fp in b.GetFootprints():
    p = fp.GetPosition()
    print('fp', fp.GetReference(), fp.GetFPIDAsString(), '(%.3f,%.3f)' % (mm(p.x), mm(p.y)), 'B' if fp.IsFlipped() else 'F')
