#!/usr/bin/env python3
import sys
import pcbnew

SLOT = {
    'A': ((15.0, 21.0), (18.1, 24.5, 0)),
    'B': ((15.0, 28.0), (18.1, 31.5, 0)),
    'C': ((15.0, 35.0), (20.3, 36.85, 0)),
    'D': ((6.0, 28.0), (8.9, 31.6, 0)),
    'E': ((24.0, 28.0), (20.6, 31.6, 180)),
    'F': ((24.0, 14.0), (20.6, 17.6, 180)),
    'G': ((6.0, 14.0), (8.9, 17.6, 0)),
}
src, dst, perm = sys.argv[1], sys.argv[2], sys.argv[3]
b = pcbnew.LoadBoard(src)
V = lambda x, y: pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))
fps = {fp.GetReference(): fp for fp in b.GetFootprints()}
for n in range(1, 8):
    (sx, sy), (rx, ry, ra) = SLOT[perm[n - 1]]
    fps['SW%d' % n].SetPosition(V(sx, sy))
    r = fps['R%d' % (20 + n)]
    r.SetPosition(V(rx, ry))
    r.SetOrientationDegrees(ra)
b.Save(dst)
print('saved', dst, perm)
