#!/usr/bin/env python3
import sys
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
mm = pcbnew.ToMM
for fp in b.GetFootprints():
    if fp.GetReference() not in sys.argv[2:]:
        continue
    p0 = fp.GetPosition()
    for z in fp.Zones():
        o = z.Outline()
        pts = []
        for i in range(o.OutlineCount()):
            ch = o.Outline(i)
            pts.append([(round(mm(ch.CPoint(k).x) - mm(p0.x), 3), round(mm(ch.CPoint(k).y) - mm(p0.y), 3)) for k in range(ch.PointCount())])
        print(fp.GetReference(), 'rule' if z.GetIsRuleArea() else 'zone', 'layers', [b.GetLayerName(l) for l in z.GetLayerSet().Seq()], 'tracks' if z.GetDoNotAllowTracks() else '', 'vias' if z.GetDoNotAllowVias() else '', 'pads' if z.GetDoNotAllowPads() else '', 'pour' if z.GetDoNotAllowZoneFills() else '')
        for c in pts:
            print('   rel pts', c)
