#!/usr/bin/env python3
import sys, zlib, struct, math
import pcbnew
mm = pcbnew.ToMM
b = pcbnew.LoadBoard(sys.argv[1])
out = sys.argv[2]
x0, y0, x1, y1 = map(float, sys.argv[3:7])
P = float(sys.argv[7]) if len(sys.argv) > 7 else 40
W, H = int((x1 - x0) * P), int((y1 - y0) * P)
img = [bytearray(b'\xff\xff\xff' * W) for _ in range(H)]
def blend(i, j, c, a):
    r = img[j]
    k = i * 3
    for q in range(3):
        r[k + q] = int(r[k + q] * (1 - a) + c[q] * a)
def disc_or_cap(dist, shape_bbox, c, a):
    bx0, by0, bx1, by1 = shape_bbox
    i0 = max(0, int((bx0 - x0) * P)); i1 = min(W - 1, int((bx1 - x0) * P) + 1)
    j0 = max(0, int((by0 - y0) * P)); j1 = min(H - 1, int((by1 - y0) * P) + 1)
    for j in range(j0, j1 + 1):
        y = y0 + (j + 0.5) / P
        for i in range(i0, i1 + 1):
            x = x0 + (i + 0.5) / P
            if dist(x, y) <= 0:
                blend(i, j, c, a)
def seg(ax, ay, bx, by, hw, c, a):
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy or 1e-9
    def d(x, y):
        t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / L2))
        return math.hypot(x - ax - t * dx, y - ay - t * dy) - hw
    disc_or_cap(d, (min(ax, bx) - hw, min(ay, by) - hw, max(ax, bx) + hw, max(ay, by) + hw), c, a)
def circ(cx, cy, r, c, a):
    disc_or_cap(lambda x, y: math.hypot(x - cx, y - cy) - r, (cx - r, cy - r, cx + r, cy + r), c, a)
def rect(cx, cy, w, h, deg, c, a):
    ca, sa = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    def d(x, y):
        u = (x - cx) * ca - (y - cy) * sa
        v = (x - cx) * sa + (y - cy) * ca
        return max(abs(u) - w / 2, abs(v) - h / 2)
    R = math.hypot(w, h) / 2
    disc_or_cap(d, (cx - R, cy - R, cx + R, cy + R), c, a)
RED, BLUE, GRN, GRY, BLK = (220, 40, 40), (40, 90, 230), (0, 150, 0), (150, 150, 150), (0, 0, 0)
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T:
        continue
    s, e = t.GetStart(), t.GetEnd()
    seg(mm(s.x), mm(s.y), mm(e.x), mm(e.y), mm(t.GetWidth()) / 2, BLUE if t.GetLayer() == pcbnew.B_Cu else RED, 0.55 if t.GetLayer() == pcbnew.B_Cu else 0.75)
for fp in b.GetFootprints():
    for p in fp.Pads():
        pos = p.GetPosition()
        cx, cy = mm(pos.x), mm(pos.y)
        lay = pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
        sz = p.GetSize(lay)
        col = GRN if lay == pcbnew.F_Cu else (100, 160, 255)
        if p.GetShape(lay) == pcbnew.PAD_SHAPE_CIRCLE:
            circ(cx, cy, mm(sz.x) / 2, col, 0.5)
        else:
            rect(cx, cy, mm(sz.x), mm(sz.y), -p.GetOrientation().AsDegrees(), col, 0.5)
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T:
        p = t.GetPosition()
        circ(mm(p.x), mm(p.y), 0.3, BLK, 0.8)
        circ(mm(p.x), mm(p.y), 0.15, (255, 255, 255), 1)
for d in b.GetDrawings():
    if d.GetLayer() == pcbnew.Edge_Cuts:
        s, e = d.GetStart(), d.GetEnd()
        if d.GetShape() == pcbnew.SHAPE_T_SEGMENT:
            seg(mm(s.x), mm(s.y), mm(e.x), mm(e.y), 0.05, BLK, 1)
for fp in b.GetFootprints():
    for p in fp.Pads():
        dr = p.GetDrillSize()
        if dr.x > 0:
            q = p.GetPosition()
            circ(mm(q.x), mm(q.y), mm(min(dr.x, dr.y)) / 2, GRY, 0.6)
raw = b''.join(b'\x00' + bytes(r) for r in img)
def chunk(t, d):
    return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
open(out, 'wb').write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b''))
