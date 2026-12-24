#!/usr/bin/env python3
import sys
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
mm = pcbnew.ToMM
for fp in b.GetFootprints():
    for g in fp.GraphicalItems():
        if g.GetLayer() == pcbnew.Edge_Cuts:
            bb = g.GetBoundingBox()
            print('fp-edge', fp.GetReference(), g.GetShapeStr(), '(%.2f,%.2f)-(%.2f,%.2f)' % (mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())))
    for p in fp.Pads():
        d = p.GetDrillSize()
        if d.x != d.y or p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
            q = p.GetPosition()
            print('pad', fp.GetReference(), p.GetNumber(), 'npth' if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH else 'pth', 'drill %.2fx%.2f' % (mm(d.x), mm(d.y)), 'at (%.2f,%.2f)' % (mm(q.x), mm(q.y)), 'rot', p.GetOrientationDegrees())
for z in b.Zones():
    if z.GetIsRuleArea():
        bb = z.GetBoundingBox()
        print('rule area', z.GetZoneName(), '(%.2f,%.2f)-(%.2f,%.2f)' % (mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())))
for d in b.GetDrawings():
    if d.GetLayer() not in (pcbnew.Edge_Cuts,):
        bb = d.GetBoundingBox()
        if mm(bb.GetHeight()) > 20 or mm(bb.GetWidth()) > 20:
            print('drawing', b.GetLayerName(d.GetLayer()), d.GetClass(), '(%.2f,%.2f)-(%.2f,%.2f)' % (mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())))
