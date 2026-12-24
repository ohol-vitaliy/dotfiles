#!/usr/bin/env python3
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
from route import Router, outline_points

R = 0.05
W, H = 601, 1001
mm = pcbnew.ToMM
TARGETS = ['C11', 'C13', 'R22', 'C12', 'R15', 'R5', 'R21', 'R23', 'R25', 'C10', 'R18', 'U5',
           'R24', 'R26', 'R27', 'R1', 'D1', 'U2', 'D4']
FIX = {}

src, dst = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(src)
occ = bytearray(W * H)
rt = Router.__new__(Router)
rt.outline = outline_points(b)
for j in range(H):
    for i in range(W):
        x, y = i * R, j * R
        if 1 < x < 29 and 1 < y < 49 and x + y > 6.5 and not (11 < x < 19 and y < 8):
            continue
        if not Router.inside(rt, x, y) or Router.edge_dist(rt, x, y) < 0.35:
            occ[j * W + i] = 1


def fill_box(x0, y0, x1, y1):
    for j in range(max(0, int(y0 / R)), min(H - 1, int(math.ceil(y1 / R))) + 1):
        for i in range(max(0, int(x0 / R)), min(W - 1, int(math.ceil(x1 / R))) + 1):
            occ[j * W + i] = 1


def fill_seg(ax, ay, bx, by, r):
    L = math.hypot(bx - ax, by - ay)
    n = max(1, int(L / R))
    for t in range(n + 1):
        x, y = ax + (bx - ax) * t / n, ay + (by - ay) * t / n
        fill_box(x - r, y - r, x + r, y + r)


def bb(item):
    r = item.GetBoundingBox()
    return mm(r.GetLeft()), mm(r.GetTop()), mm(r.GetRight()), mm(r.GetBottom())


fps = {fp.GetReference(): fp for fp in b.GetFootprints()}
for ref, fp in fps.items():
    if not fp.IsFlipped():
        for p in fp.Pads():
            if p.IsOnLayer(pcbnew.F_Cu):
                x0, y0, x1, y1 = bb(p)
                fill_box(x0 - 0.1, y0 - 0.1, x1 + 0.1, y1 + 0.1)
        fab = [bb(g) for g in fp.GraphicalItems() if g.GetLayer() == pcbnew.F_Fab and g.GetClass() == 'PCB_SHAPE']
        if fab and not ref.startswith('H'):
            fill_box(min(f[0] for f in fab), min(f[1] for f in fab), max(f[2] for f in fab), max(f[3] for f in fab))
    for g in fp.GraphicalItems():
        if g.GetLayer() != pcbnew.F_SilkS:
            continue
        if g.GetClass() == 'PCB_SHAPE' and g.GetShape() == pcbnew.SHAPE_T_SEGMENT:
            s, e = g.GetStart(), g.GetEnd()
            fill_seg(mm(s.x), mm(s.y), mm(e.x), mm(e.y), mm(g.GetWidth()) / 2 + 0.15)
        else:
            x0, y0, x1, y1 = bb(g)
            fill_box(x0 - 0.15, y0 - 0.15, x1 + 0.15, y1 + 0.15)
    if ref not in TARGETS and ref not in FIX:
        t = fp.Reference()
        if t.IsVisible() and t.GetLayer() == pcbnew.F_SilkS:
            x0, y0, x1, y1 = bb(t)
            fill_box(x0 - 0.15, y0 - 0.15, x1 + 0.15, y1 + 0.15)


def integral():
    S = [0] * ((W + 1) * (H + 1))
    for j in range(H):
        row = 0
        base = (j + 1) * (W + 1)
        prev = j * (W + 1)
        o = j * W
        for i in range(W):
            row += occ[o + i]
            S[base + i + 1] = S[prev + i + 1] + row
    return S


def boxsum(S, x0, y0, x1, y1):
    i0, j0 = int(x0 / R), int(y0 / R)
    i1, j1 = int(math.ceil(x1 / R)), int(math.ceil(y1 / R))
    if i0 < 0 or j0 < 0 or i1 >= W or j1 >= H:
        return 1
    return S[(j1 + 1) * (W + 1) + i1 + 1] - S[j0 * (W + 1) + i1 + 1] - S[(j1 + 1) * (W + 1) + i0] + S[j0 * (W + 1) + i0]


for ref, (px, py, ang) in FIX.items():
    t = fps[ref].Reference()
    t.SetTextAngleDegrees(ang)
    t.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(px), pcbnew.FromMM(py)))
    x0, y0, x1, y1 = bb(t)
    fill_box(x0 - 0.15, y0 - 0.15, x1 + 0.15, y1 + 0.15)
    print(ref, 'fixed at (%.2f,%.2f) ang %d' % (px, py, ang))

for ref in TARGETS:
    if ref in FIX:
        continue
    fp = fps[ref]
    t = fp.Reference()
    c = fp.GetPosition()
    cx, cy = mm(c.x), mm(c.y)
    S = integral()
    found = None
    orig = (t.GetTextSize(), t.GetTextThickness(), t.GetTextAngleDegrees(), t.GetPosition())
    for size in ((None, 0.8) if ref == 'U2' else (0.8,)):
        if size:
            t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(size), pcbnew.FromMM(size)))
            t.SetTextThickness(pcbnew.FromMM(size * 0.15))
        cands = []
        for dj in range(-120, 121):
            for di in range(-120, 121):
                d = math.hypot(di, dj) * R
                if d <= (5.5 if ref == 'U2' else 3.0):
                    cands.append((d, di * R, dj * R))
        cands.sort()
        for ang in (0, 90):
            t.SetTextAngleDegrees(ang)
            t.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(cx), pcbnew.FromMM(cy)))
            x0, y0, x1, y1 = bb(t)
            hx, hy = (x1 - x0) / 2, (y1 - y0) / 2
            for d, dx, dy in cands:
                px, py = cx + dx, cy + dy
                if boxsum(S, px - hx - 0.1, py - hy - 0.1, px + hx + 0.1, py + hy + 0.1) == 0:
                    if found is None or d + (0.3 if ang else 0) + (1.0 if size else 0) < found[0]:
                        found = (d + (0.3 if ang else 0) + (1.0 if size else 0), px, py, ang, size)
                    break
        if found:
            break
    if not found:
        t.SetTextSize(orig[0]); t.SetTextThickness(orig[1]); t.SetTextAngleDegrees(orig[2]); t.SetPosition(orig[3])
        print(ref, 'no spot')
        continue
    _, px, py, ang, size = found
    if size:
        t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(size), pcbnew.FromMM(size)))
        t.SetTextThickness(pcbnew.FromMM(size * 0.15))
    t.SetTextAngleDegrees(ang)
    t.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(px), pcbnew.FromMM(py)))
    x0, y0, x1, y1 = bb(t)
    fill_box(x0 - 0.15, y0 - 0.15, x1 + 0.15, y1 + 0.15)
    print(ref, 'at (%.2f,%.2f) ang %d size %s' % (px, py, ang, size or 'orig'))
b.Save(dst)
