#!/usr/bin/env python3
import sys
import pcbnew
mm = pcbnew.ToMM
def dump(path):
    b = pcbnew.LoadBoard(path)
    out = set()
    for fp in b.GetFootprints():
        p = fp.GetPosition()
        out.add(('fp', fp.GetReference(), fp.GetFPIDAsString(), round(mm(p.x), 3), round(mm(p.y), 3), round(fp.GetOrientationDegrees(), 1), fp.IsFlipped(), fp.GetValue()))
        for t in [fp.Reference()]:
            q = t.GetPosition()
            out.add(('reftext', fp.GetReference(), round(mm(q.x), 3), round(mm(q.y), 3), t.IsVisible()))
    for t in b.GetTracks():
        s, e = t.GetStart(), t.GetEnd()
        out.add(('trk', t.GetClass(), t.GetNetname(), b.GetLayerName(t.GetLayer()), round(mm(s.x), 3), round(mm(s.y), 3), round(mm(e.x), 3), round(mm(e.y), 3), round(mm(t.GetWidth()), 3)))
    for d in b.GetDrawings():
        bb = d.GetBoundingBox()
        out.add(('draw', b.GetLayerName(d.GetLayer()), d.GetClass(), round(mm(bb.GetLeft()), 2), round(mm(bb.GetTop()), 2), round(mm(bb.GetRight()), 2), round(mm(bb.GetBottom()), 2)))
    for z in b.Zones():
        out.add(('zone', z.GetNetname(), z.GetIsRuleArea()))
    return out
a, c = dump(sys.argv[1]), dump(sys.argv[2])
for x in sorted(a - c, key=str):
    print('-', x)
for x in sorted(c - a, key=str):
    print('+', x)
print('only-old', len(a - c), 'only-new', len(c - a))
