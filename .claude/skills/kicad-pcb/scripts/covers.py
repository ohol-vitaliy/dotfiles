#!/usr/bin/env python3
import os
import sys
import pcbnew

src, dst = sys.argv[1], sys.argv[2]
PITCH = 32.0
W = 30.0
J0, J1 = 5.0, 47.0
SLOT_Y = (J0 + J1) / 2
SLOT_L = (J1 - J0) - 5.0
BTN_D = 3.0
LBL_DY = -3.0
LBL_H = 1.5
LABELS = {'SW7': 'on/off', 'SW2': 'back', 'SW3': 'ch+', 'SW1': 'ch-', 'SW4': 'vol+', 'SW6': 'vol-', 'SW5': 'ok'}

b = pcbnew.LoadBoard(src)
F = pcbnew.FromMM
mm = pcbnew.ToMM
V = lambda x, y: pcbnew.VECTOR2I(F(x), F(y))
lib = os.environ['APPDIR'] + '/share/kicad/footprints/'
io = pcbnew.PCB_IO_KICAD_SEXPR()


def p2(v):
    return (round(mm(v.x), 4), round(mm(v.y), 4))


edges = []
width = None
for d in b.GetDrawings():
    if d.GetLayer() != pcbnew.Edge_Cuts:
        continue
    width = d.GetWidth()
    if d.GetShape() == pcbnew.SHAPE_T_ARC:
        edges.append(('arc', p2(d.GetStart()), p2(d.GetArcMid()), p2(d.GetEnd()), d))
    else:
        edges.append(('line', p2(d.GetStart()), p2(d.GetEnd()), None, d))


def add_line(a, c):
    s = pcbnew.PCB_SHAPE(b)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(width)
    s.SetStart(V(*a))
    s.SetEnd(V(*c))
    b.Add(s)


def add_arc(a, m, c):
    s = pcbnew.PCB_SHAPE(b)
    s.SetShape(pcbnew.SHAPE_T_ARC)
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(width)
    s.SetArcGeometry(V(*a), V(*m), V(*c))
    b.Add(s)


def add_circle(c, r):
    s = pcbnew.PCB_SHAPE(b)
    s.SetShape(pcbnew.SHAPE_T_CIRCLE)
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(width)
    s.SetStart(V(*c))
    s.SetEnd(V(c[0] + r, c[1]))
    b.Add(s)


def is_line(e, a, c):
    return e[0] == 'line' and {e[1], e[2]} == {a, c}


right = [e for e in edges if is_line(e, (W, 3.0), (W, J1))]
left = [e for e in edges if is_line(e, (0.0, J1), (0.0, J0))]
assert len(right) == 1 and len(left) == 1, (right, left)

fps = {fp.GetReference(): fp for fp in b.GetFootprints()}


def sh(p, dx):
    return (p[0] + dx, p[1])


for k, dx in ((1, PITCH), (2, 2 * PITCH)):
    last = k == 2
    for e in edges:
        if e is left[0]:
            continue
        if e is right[0] and not last:
            add_line(sh((W, 3.0), dx), sh((W, J0), dx))
            continue
        if e[0] == 'arc':
            add_arc(sh(e[1], dx), sh(e[2], dx), sh(e[3], dx))
        else:
            add_line(sh(e[1], dx), sh(e[2], dx))
    gx = dx - (PITCH - W)
    add_line((gx, J0), (dx, J0))
    add_line((gx, J1), (dx, J1))

r0 = right[0][4]
r0.SetStart(V(W, 3.0))
r0.SetEnd(V(W, J0))

for name, f in fps.items():
    if name in LABELS:
        p = f.GetPosition()
        x, y = mm(p.x) + PITCH, mm(p.y)
        add_circle((x, y), BTN_D / 2)
        t = pcbnew.PCB_TEXT(b)
        t.SetText(LABELS[name])
        t.SetLayer(pcbnew.F_SilkS)
        t.SetTextSize(V(LBL_H, LBL_H))
        t.SetTextThickness(F(0.2))
        t.SetPosition(V(x, y + LBL_DY))
        b.Add(t)

ref = 5
holes = sorted(((mm(fps[h].GetPosition().x), mm(fps[h].GetPosition().y)) for h in ('H1', 'H2', 'H3', 'H4')), key=lambda p: (p[1], p[0]))
for dx in (PITCH, 2 * PITCH):
    for x, y in holes:
        fp = io.FootprintLoad(lib + 'MountingHole.pretty', 'MountingHole_3.2mm_M3_DIN965')
        fp.SetReference('H%d' % ref)
        ref += 1
        fp.Reference().SetVisible(False)
        fp.SetBoardOnly(True)
        fp.SetPosition(V(x + dx, y))
        b.Add(fp)
for x in (W + (PITCH - W) / 2, W + PITCH + (PITCH - W) / 2):
    fp = io.FootprintLoad(lib + 'MountingHole.pretty', 'MountingHole_2.1mm')
    fp.SetReference('H%d' % ref)
    ref += 1
    fp.Reference().SetVisible(False)
    fp.SetBoardOnly(True)
    for p in fp.Pads():
        p.SetDrillShape(pcbnew.PAD_DRILL_SHAPE_OBLONG)
        p.SetDrillSize(V(PITCH - W, SLOT_L))
        p.SetSize(pcbnew.F_Cu, V(1, 1))
    fp.SetPosition(V(x, SLOT_Y))
    b.Add(fp)

print('slots at x %.1f / %.1f, y %.2f..%.2f' % (W + 1, W + PITCH + 1, SLOT_Y - SLOT_L / 2, SLOT_Y + SLOT_L / 2))
b.Remove(fps['H5'])
b.Save(dst)
