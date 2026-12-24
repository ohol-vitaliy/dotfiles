#!/usr/bin/env python3
import sys
import pcbnew

if len(sys.argv) not in (2, 3):
    sys.exit('usage: silkchk.py board.kicad_pcb [F|B]')
b = pcbnew.LoadBoard(sys.argv[1])
back = len(sys.argv) > 2 and sys.argv[2] == 'B'
silk, cu = (pcbnew.B_SilkS, pcbnew.B_Cu) if back else (pcbnew.F_SilkS, pcbnew.F_Cu)
mm = pcbnew.ToMM
texts = []
for d in b.GetDrawings():
    if d.GetLayer() == silk and d.Type() == pcbnew.PCB_TEXT_T:
        texts.append(('board', d.GetText(), d.GetEffectiveTextShape().BBox()))
for fp in b.GetFootprints():
    for f in fp.GetFields():
        if f.IsVisible() and f.GetLayer() == silk:
            texts.append((fp.GetReference() + ':' + f.GetName(), f.GetText(), f.GetEffectiveTextShape().BBox()))
    for g in fp.GraphicalItems():
        if g.Type() == pcbnew.PCB_TEXT_T and g.GetLayer() == silk and g.IsVisible():
            texts.append((fp.GetReference() + ':text', g.GetText(), g.GetEffectiveTextShape().BBox()))
pads = []
for fp in b.GetFootprints():
    for p in fp.Pads():
        if p.IsOnLayer(cu):
            pads.append(('%s.%s' % (fp.GetReference(), p.GetNumber()), p.GetBoundingBox()))


def box(bb):
    return '%.2f,%.2f..%.2f,%.2f' % (mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()))


for who, t, bb in texts:
    hits = [n for n, pb in pads if pb.Intersects(bb)]
    oth = [t2 for w2, t2, b2 in texts if w2 != who and b2.Intersects(bb)]
    print('%-14s %-22r %s pads:%s silk:%s' % (who, t.replace('\n', '|'), box(bb), ' '.join(hits), ' '.join(o.replace('\n', '|') for o in oth)))
