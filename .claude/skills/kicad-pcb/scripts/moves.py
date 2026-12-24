#!/usr/bin/env python3
import sys
import pcbnew
XMAX = 30.5
MOVES = {
    'Q9': (8.9, 4.077, 90),
    'R1': (6.74, 1.2, 180),
    'R20': (8.8, 6.6, 0),
    'R21': (18.6, 38.85, 0),
    'R25': (18.1, 31.5, 0),
    'R24': (20.9, 31.5, 180),
    'R23': (18.1, 24.5, 0),
    'R22': (20.9, 17.9, 180),
    'R27': (9.6, 17.9, 0),
    'R26': (6.11, 31.45, 180),
    'R18': (15.0, 24.5, 180),
    'U5': (23.6, 38.0, 90),
    'C10': (23.6, 34.9, 90),
    'C11': (20.75, 38.85, 180),
    'J4': (21.495, 48.215, 270),
    'C13': (19.6, 41.79, 270),
    'R5': (22.14, 41.25, 180),
    'C12': (20.62, 42.75, 90),
    'R15': (22.14, 43.23, 180),
}
b = pcbnew.LoadBoard(sys.argv[1])
f = pcbnew.FromMM
for fp in b.GetFootprints():
    m = MOVES.get(fp.GetReference())
    if m:
        fp.SetOrientationDegrees(m[2])
        fp.SetPosition(pcbnew.VECTOR2I(f(m[0]), f(m[1])))
dead = [t for t in b.GetTracks() if pcbnew.ToMM(t.GetPosition().x) < XMAX]
for t in dead:
    b.Remove(t)
b.Save(sys.argv[2])
