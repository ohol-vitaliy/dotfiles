#!/usr/bin/env python3
import os, sys
import pcbnew

LIB = 'LED_THT'
NAME = 'LED_D5.0mm_Horizontal_O1.27mm_Z3.0mm'
BEND = 2.0
SHIFT = BEND - 1.27
PAD_Y = 8.3
AXIS_X = 15.0
SLOT_W = 6.2
SLOT_END = PAD_Y - BEND + 0.3
HOLES = {'H3': (4.0, 8.0), 'H4': (26.0, 8.0)}

src, dst = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(src)
F = pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(F(x), F(y))

IO = pcbnew.PCB_IO_KICAD_SEXPR()
new = IO.FootprintLoad(os.environ['APPDIR'] + '/share/kicad/footprints/' + LIB + '.pretty', NAME)
old = [fp for fp in b.GetFootprints() if fp.GetReference() == 'D4'][0]
nets = {p.GetNumber(): p.GetNet() for p in old.Pads()}

new.SetFPID(pcbnew.LIB_ID(LIB, NAME))
new.SetReference('D4')
new.SetValue(old.GetValue())
new.SetPath(old.GetPath())
new.SetSheetname(old.GetSheetname())
new.SetSheetfile(old.GetSheetfile())
for p in new.Pads():
    p.SetNet(nets[p.GetNumber()])
silk = []
for g in new.GraphicalItems():
    if g.GetClass() != 'PCB_SHAPE':
        continue
    if g.GetLayer() == pcbnew.F_SilkS:
        silk.append(g)
        continue
    bb = g.GetBoundingBox()
    top, bot = pcbnew.ToMM(bb.GetTop()), pcbnew.ToMM(bb.GetBottom())
    if g.GetLayer() == pcbnew.F_CrtYd:
        g.SetEnd(pcbnew.VECTOR2I(g.GetEnd().x, g.GetEnd().y + F(SHIFT)))
    elif g.GetLayer() == pcbnew.F_Fab:
        if top >= 1.0:
            g.Move(pcbnew.VECTOR2I(0, F(SHIFT)))
        elif bot > 1.0:
            g.SetEnd(pcbnew.VECTOR2I(g.GetEnd().x, g.GetEnd().y + F(SHIFT)))
b.Add(new)
new.SetPosition(V(AXIS_X + 1.27, PAD_Y))
new.SetOrientationDegrees(180)

for fp in b.GetFootprints():
    if fp.GetReference() in HOLES:
        fp.SetPosition(V(*HOLES[fp.GetReference()]))

x0, x1 = AXIS_X - SLOT_W / 2, AXIS_X + SLOT_W / 2
top = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts and d.GetShape() == pcbnew.SHAPE_T_SEGMENT
       and d.GetStart().y == 0 and d.GetEnd().y == 0]
assert len(top) == 1
xa, xb = sorted((pcbnew.ToMM(top[0].GetStart().x), pcbnew.ToMM(top[0].GetEnd().x)))
for a, c in (((xa, 0), (x0, 0)), ((x0, 0), (x0, SLOT_END)), ((x0, SLOT_END), (x1, SLOT_END)), ((x1, SLOT_END), (x1, 0)), ((x1, 0), (xb, 0))):
    sh = pcbnew.PCB_SHAPE(b)
    sh.SetLayer(pcbnew.Edge_Cuts)
    sh.SetWidth(top[0].GetWidth())
    sh.SetShape(pcbnew.SHAPE_T_SEGMENT)
    sh.SetStart(V(*a))
    sh.SetEnd(V(*c))
    b.Add(sh)
print('slot x %.2f..%.2f y 0..%.2f, pads y %.2f, tip at y %.2f' % (x0, x1, SLOT_END, PAD_Y, PAD_Y - BEND - 8.65))
for g in silk:
    new.Remove(g)
b.Remove(top[0])
b.Remove(old)
b.Save(dst)
txt = open(dst).read()
key = NAME + '.step"'
i = txt.index(key)
j = txt.index('(xyz 0 0 0)', i)
assert j - i < 200
txt = txt[:j] + '(xyz 0 %.2f %.2f)' % (-SHIFT, -(3.0 - 0.25)) + txt[j + len('(xyz 0 0 0)'):]
open(dst, 'w').write(txt)
