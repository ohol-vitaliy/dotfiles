#!/usr/bin/env python3
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sexp import parse, find, one
b = parse(open(sys.argv[1]).read())
for fp in find(b, 'footprint'):
    ref = [p[2] for p in find(fp, 'property') if p[1] == 'Reference'][0]
    at = [float(v) for v in one(fp, 'at')[1:]]
    x0, y0 = at[0], at[1]; r = at[2] if len(at) > 2 else 0
    xs, ys = [], []
    for k in ('fp_line', 'fp_rect', 'fp_circle', 'fp_poly', 'fp_arc'):
        for g in find(fp, k):
            if one(g, 'layer')[1] not in ('F.CrtYd', 'B.CrtYd'): continue
            pts = []
            for kk in ('start', 'end', 'center', 'mid'):
                e = one(g, kk)
                if e: pts.append((float(e[1]), float(e[2])))
            if k == 'fp_circle':
                c = one(g, 'center'); e = one(g, 'end')
                rr = math.hypot(float(e[1])-float(c[1]), float(e[2])-float(c[2]))
                pts += [(float(c[1])+rr, float(c[2])+rr), (float(c[1])-rr, float(c[2])-rr)]
            if k == 'fp_poly':
                for p in find(one(g, 'pts'), 'xy'): pts.append((float(p[1]), float(p[2])))
            a = math.radians(-r)
            for px, py in pts:
                xs.append(x0 + px*math.cos(a) - py*math.sin(a)); ys.append(y0 + px*math.sin(a) + py*math.cos(a))
    if xs:
        print(f"{ref:5s} {one(fp,'layer')[1]} crtyd x {min(xs):7.2f}..{max(xs):7.2f}  y {min(ys):7.2f}..{max(ys):7.2f}")
