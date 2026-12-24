#!/usr/bin/env python3
import sys
import pcbnew

if len(sys.argv) not in (2, 3):
    sys.exit('usage: frag.py board.kicad_pcb [net=GND]')
b = pcbnew.LoadBoard(sys.argv[1])
name = sys.argv[2] if len(sys.argv) > 2 else 'GND'
mm = pcbnew.ToMM
items = []
for fp in b.GetFootprints():
    for p in fp.Pads():
        if p.GetNetname() == name:
            r = max(p.GetBoundingBox().GetWidth(), p.GetBoundingBox().GetHeight()) // 2
            items.append(('%s.%s' % (fp.GetReference(), p.GetNumber()), p, r))
for t in b.GetTracks():
    if t.GetNetname() == name and t.Type() == pcbnew.PCB_VIA_T:
        items.append(('via(%.2f,%.2f)' % (mm(t.GetPosition().x), mm(t.GetPosition().y)), t, 0))
for z in b.Zones():
    if z.GetNetname() != name:
        continue
    lay = b.GetLayerName(z.GetLayer())
    fp = z.GetFilledPolysList(z.GetLayer())
    for i in range(fp.OutlineCount()):
        o = fp.Outline(i)
        bb = o.BBox()
        hits = []
        for n, it, r in items:
            if not it.IsOnLayer(z.GetLayer()):
                continue
            pos = it.GetPosition()
            if fp.Contains(pos, i, r + pcbnew.FromMM(0.4)) or o.PointInside(pos):
                hits.append(n)
        print(lay, i, 'bbox %.2f,%.2f..%.2f,%.2f' % (mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())), ' '.join(hits[:12]))
