#!/usr/bin/env python3
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
from sexp import parse, find, one
src, dst, LIB, NETLIST, SCH = sys.argv[1:6]
from placement import PLACE, OUTLINE

IO = pcbnew.PCB_IO_KICAD_SEXPR()
PROTO = {n: IO.FootprintLoad(LIB + '/' + l + '.pretty', n) for l, n in (('Resistor_SMD', 'R_0402_1005Metric'), ('LED_SMD', 'LED_0402_1005Metric'))}
b = pcbnew.LoadBoard(src)
mm = pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))

nl = parse(open(NETLIST).read())
pinnet = {}
for net in find(one(nl, 'nets'), 'net'):
    name = one(net, 'name')[1]
    for nd in find(net, 'node'):
        pinnet[(one(nd, 'ref')[1], one(nd, 'pin')[1])] = name


uu = {}
for sym in find(parse(open(SCH).read()), 'symbol'):
    r = [p[2] for p in find(sym, 'property') if p[1] == 'Reference']
    if r and one(sym, 'uuid'):
        uu[r[0]] = one(sym, 'uuid')[1]
def add(ref, val, lib, name):
    fp = pcbnew.FOOTPRINT(PROTO[name])
    fp.SetReference(ref); fp.SetValue(val)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    fp.SetPath(pcbnew.KIID_PATH('/' + uu[ref]))
    fp.SetSheetname('/'); fp.SetSheetfile(os.path.basename(SCH))
    b.Add(fp)
for i in range(21, 28):
    add('R%d' % i, '10k', 'Resistor_SMD', 'R_0402_1005Metric')
add('R1', '1k', 'Resistor_SMD', 'R_0402_1005Metric')
add('D1', 'LED', 'LED_SMD', 'LED_0402_1005Metric')

nets = {}
def net(name):
    if name not in nets:
        n = b.FindNet(name)
        if n is None:
            n = pcbnew.NETINFO_ITEM(b, name); b.Add(n)
        nets[name] = n
    return nets[name]

for fp in b.GetFootprints():
    ref = fp.GetReference()
    for p in fp.Pads():
        key = (ref, p.GetNumber())
        if key in pinnet:
            p.SetNet(net(pinnet[key]))
        elif p.GetNumber():
            print('no net for', key)
    if ref.startswith('SW') or ref == 'BT1':
        fp.SetDuplicatePadNumbersAreJumpers(True)
    if ref in PLACE:
        x, y, a = PLACE[ref][:3]
        fp.SetPosition(V(x, y)); fp.SetOrientationDegrees(a)

old_edges = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
for item in OUTLINE:
    sh = pcbnew.PCB_SHAPE(b)
    sh.SetLayer(pcbnew.Edge_Cuts); sh.SetWidth(mm(0.05))
    if item[0] == 'line':
        sh.SetShape(pcbnew.SHAPE_T_SEGMENT); sh.SetStart(V(*item[1])); sh.SetEnd(V(*item[2]))
    else:
        sh.SetShape(pcbnew.SHAPE_T_ARC); sh.SetArcGeometry(V(*item[1]), V(*item[2]), V(*item[3]))
    b.Add(sh)

dead = [fp for fp in b.GetFootprints() if fp.GetReference() in ('D9', 'D10', 'D11', 'D12')]
used = set(p.GetNetname() for fp in b.GetFootprints() if fp.GetReference() not in ('D9', 'D10', 'D11', 'D12') for p in fp.Pads())
dead_nets = [n for name, n in b.GetNetsByName().items() if str(name) and str(name) not in used]
print('drop nets', [n.GetNetname() for n in dead_nets])
for x in dead + old_edges + dead_nets:
    b.Remove(x)
b.Save(dst)
print('saved', dst)
