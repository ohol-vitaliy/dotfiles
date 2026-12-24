#!/usr/bin/env python3
import os, sys, math, heapq, array, importlib, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
from route import Shape, rect, outline_points, hidx, HS, LAYERS, G, NX, NY, CLR, EDGE, M, HOLE_KEEP, BAT_C, BAT_R

mm = pcbnew.ToMM
N = NX * NY
VH = hidx(0.3)
DIRS = ((1, 0, 1.0), (1, 1, 1.4142), (0, 1, 1.0), (-1, 1, 1.4142), (-1, 0, 1.0), (-1, -1, 1.4142), (0, -1, 1.0), (1, -1, 1.4142))
TURN = (0.0, 3.0, 10.0, 40.0, 1e9)


class PF:
    def __init__(self, board, widths, outline, bcost, via_cost):
        self.b = board
        self.widths = widths
        self.outline = outline
        self.bcost = bcost
        self.via_cost = via_cost
        self.netid, self.netname = {}, {}
        self.fixed = [[array.array('h', [0]) * N for _ in HS] for _ in LAYERS]
        self.occ = [[array.array('h', [0]) * N for _ in HS] for _ in LAYERS]
        self.hist = [array.array('f', [0.0]) * N for _ in LAYERS]
        self.novia = bytearray(N)
        self.pads = {}
        self.route = {}
        self.marks = {}
        self.resv = [bytearray(N), bytearray(N)]
        self.resv_nets = set()
        self.block = {}

    def reserve(self, regions, nets):
        for li, x0, y0, x1, y1 in regions:
            for i, j in self.cells(x0, y0, x1, y1):
                self.resv[li][j * NX + i] = 1
        self.resv_nets = set(self.netid[n] for n in nets)

    def nid(self, name):
        if name not in self.netid:
            self.netid[name] = len(self.netid) + 1
            self.netname[self.netid[name]] = name
        return self.netid[name]

    def cells(self, x0, y0, x1, y1):
        i0 = max(0, int(math.floor(x0 / G))); i1 = min(NX - 1, int(math.ceil(x1 / G)))
        j0 = max(0, int(math.floor(y0 / G))); j1 = min(NY - 1, int(math.ceil(y1 / G)))
        for j in range(j0, j1 + 1):
            for i in range(i0, i1 + 1):
                yield i, j

    def fix(self, li, shape, net, extra):
        x0, y0, x1, y1 = shape.bbox()
        for hi, h in enumerate(HS):
            infl = extra + h
            r = self.fixed[li][hi]
            for i, j in self.cells(x0 - infl, y0 - infl, x1 + infl, y1 + infl):
                if shape.dist(i * G, j * G) < infl:
                    k = j * NX + i
                    v = r[k]
                    if net < 0:
                        r[k] = -1
                    elif v == 0:
                        r[k] = net
                    elif v != net:
                        r[k] = -1

    def setup(self):
        from route import Router
        tmp = Router.__new__(Router)
        tmp.outline = self.outline
        for j in range(NY):
            for i in range(NX):
                x, y = i * G, j * G
                if 2 < x < 28 and 2 < y < 48 and not ((x < 7 or x > 23) and (y < 7 or y > 43)) and not (x + y < 9) and not (10 < x < 20 and y < 9):
                    continue
                ins = Router.inside(tmp, x, y)
                d = Router.edge_dist(tmp, x, y) if ins else 0
                for hi, h in enumerate(HS):
                    e = EDGE + h + M
                    if not ins or d < e or x < e or y < e or x > (NX - 1) * G - e or y > (NY - 1) * G - e:
                        for li in range(2):
                            self.fixed[li][hi][j * NX + i] = -1
        gnd = self.nid('GND')
        zones = list(self.b.Zones())
        for fp in self.b.GetFootprints():
            zones += list(fp.Zones())
        for z in zones:
            if not z.GetIsRuleArea():
                continue
            bb = z.GetBoundingBox()
            x0, y0, x1, y1 = mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())
            s = rect((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, 0)
            for li, L in enumerate(LAYERS):
                if not z.IsOnLayer(L):
                    continue
                if z.GetDoNotAllowTracks():
                    self.fix(li, s, -1, 0.05)
                if z.GetDoNotAllowVias():
                    for i, j in self.cells(x0 - 0.4, y0 - 0.4, x1 + 0.4, y1 + 0.4):
                        if s.dist(i * G, j * G) < 0.4:
                            self.novia[j * NX + i] = 1
        for fp in self.b.GetFootprints():
            ref = fp.GetReference()
            p0 = fp.GetPosition()
            if ref.startswith('H'):
                cx, cy = mm(p0.x), mm(p0.y)
                if 0 < cx < 30 and 0 < cy < 50:
                    for li in range(2):
                        self.fix(li, Shape('circle', cx=cx, cy=cy, r=HOLE_KEEP), -1, 0)
                continue
            for p in fp.Pads():
                name = p.GetNetname()
                pos = p.GetPosition()
                cx, cy = mm(pos.x), mm(pos.y)
                lay = pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
                sz = p.GetSize(lay)
                w, h = mm(sz.x), mm(sz.y)
                deg = p.GetOrientation().AsDegrees()
                if p.GetShape(lay) == pcbnew.PAD_SHAPE_CIRCLE:
                    s = Shape('circle', cx=cx, cy=cy, r=w / 2)
                else:
                    s = rect(cx, cy, w, h, deg)
                lis = [li for li, L in enumerate(LAYERS) if p.IsOnLayer(L)]
                n = self.nid(name) if name and not name.startswith('unconnected') else -1
                for li in lis:
                    self.fix(li, s, n, CLR + M)
                if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD or n < 0:
                    x0, y0, x1, y1 = s.bbox()
                    for i, j in self.cells(x0 - 0.45, y0 - 0.45, x1 + 0.45, y1 + 0.45):
                        if s.dist(i * G, j * G) < 0.45:
                            self.novia[j * NX + i] = 1
                if n < 0:
                    continue
                inner = []
                x0, y0, x1, y1 = s.bbox()
                for i, j in self.cells(x0, y0, x1, y1):
                    if s.dist(i * G, j * G) <= -0.05:
                        for li in lis:
                            inner.append((li, i, j))
                if not inner:
                    inner = [(li, int(round(cx / G)), int(round(cy / G))) for li in lis]
                key = (ref, p.GetNumber()) if fp.GetDuplicatePadNumbersAreJumpers() else (ref, p.GetNumber(), cx, cy)
                self.pads.setdefault(name, {}).setdefault(key, []).extend(inner)
        for tr in self.b.GetTracks():
            a, c = tr.GetStart(), tr.GetEnd()
            if max(mm(a.x), mm(c.x)) > (NX - 1) * G + 0.5 or max(mm(a.y), mm(c.y)) > (NY - 1) * G + 0.5:
                continue
            name = tr.GetNetname()
            n = self.nid(name)
            if tr.Type() == pcbnew.PCB_VIA_T:
                s = Shape('circle', cx=mm(a.x), cy=mm(a.y), r=mm(tr.GetWidth(pcbnew.F_Cu)) / 2)
                lis = [0, 1]
                for i, j in self.cells(mm(a.x) - 0.9, mm(a.y) - 0.9, mm(a.x) + 0.9, mm(a.y) + 0.9):
                    if s.dist(i * G, j * G) < 0.6:
                        self.novia[j * NX + i] = 1
            else:
                s = Shape('seg', ax=mm(a.x), ay=mm(a.y), bx=mm(c.x), by=mm(c.y), hw=mm(tr.GetWidth()) / 2)
                lis = [LAYERS.index(tr.GetLayer())]
            inner = []
            x0, y0, x1, y1 = s.bbox()
            for li in lis:
                self.fix(li, s, n, CLR + M)
                for i, j in self.cells(x0, y0, x1, y1):
                    if s.dist(i * G, j * G) <= 0:
                        inner.append((li, i, j))
            self.pads.setdefault(name, {})[('T', len(self.pads.get(name, {})))] = inner
        cx, cy = BAT_C
        for hi, h in enumerate(HS):
            R = BAT_R + h
            r = self.fixed[1][hi]
            for i, j in self.cells(cx - R, cy - R, cx + R, cy + R):
                if math.hypot(i * G - cx, j * G - cy) < R:
                    k = j * NX + i
                    v = r[k]
                    if v == 0:
                        r[k] = gnd
                    elif v != gnd:
                        r[k] = -1
                    self.novia[k] = 1

    def astar(self, n, hi, srcs, tgts, pres, vblock):
        tset = tgts
        xs = [t % NX for t in (k % N for k in tgts)]
        ys = [(t % N) // NX for t in tgts]
        tx0, tx1, ty0, ty1 = min(xs), max(xs), min(ys), max(ys)
        gs = {}
        par = {}
        pq = []
        for s in srcs:
            gs[s] = 0.0
            par[s] = (-1, -1)
            k = s % N
            j, i = divmod(k, NX)
            dx = max(tx0 - i, 0, i - tx1); dy = max(ty0 - j, 0, j - ty1)
            heapq.heappush(pq, (max(dx, dy) + 0.4142 * min(dx, dy), 0.0, s, -1))
        fx = (self.fixed[0][hi], self.fixed[1][hi])
        oc = (self.occ[0][hi], self.occ[1][hi])
        hs = self.hist
        fv0, fv1 = self.fixed[0][VH], self.fixed[1][VH]
        ov0, ov1 = self.occ[0][VH], self.occ[1][VH]
        novia = self.novia
        lcs = (1.0, self.bcost)
        vc = self.via_cost
        rv = None if n in self.resv_nets else self.resv
        blk = self.block.get(n, ())
        done = set()
        while pq:
            f, g, s, d0 = heapq.heappop(pq)
            if s in done:
                continue
            done.add(s)
            if s in tset:
                path = []
                while s != -1:
                    path.append(s)
                    s = par[s][0]
                return path[::-1]
            li = 1 if s >= N else 0
            k = s - li * N
            j, i = divmod(k, NX)
            F = fx[li]; O = oc[li]; H = hs[li]; lc = lcs[li]
            for d in range(8):
                di, dj, c = DIRS[d]
                i2 = i + di; j2 = j + dj
                if i2 < 0 or j2 < 0 or i2 >= NX or j2 >= NY:
                    continue
                k2 = k + dj * NX + di
                v = F[k2]
                if v != 0 and v != n:
                    continue
                if rv is not None and rv[li][k2]:
                    continue
                if k2 in blk:
                    continue
                if d0 >= 0:
                    t = d - d0
                    if t < 0:
                        t = -t
                    if t > 4:
                        t = 8 - t
                    tp = TURN[t]
                else:
                    tp = 0.0
                cost = c * lc * (1.0 + H[k2]) * (1.0 + pres * O[k2]) + tp
                s2 = s + dj * NX + di
                g2 = g + cost
                if g2 < gs.get(s2, 1e18):
                    gs[s2] = g2; par[s2] = (s, d)
                    dx = max(tx0 - i2, 0, i2 - tx1); dy = max(ty0 - j2, 0, j2 - ty1)
                    heapq.heappush(pq, (g2 + max(dx, dy) + 0.4142 * min(dx, dy), g2, s2, d))
            if not novia[k] and k not in vblock and (rv is None or not (rv[0][k] or rv[1][k])):
                a, b2 = fv0[k], fv1[k]
                if (a == 0 or a == n) and (b2 == 0 or b2 == n):
                    s2 = (1 - li) * N + k
                    g2 = g + vc * (1.0 + pres * (ov0[k] + ov1[k])) + (hs[0][k] + hs[1][k]) * 5
                    if g2 < gs.get(s2, 1e18):
                        gs[s2] = g2; par[s2] = (s, -1)
                        dx = max(tx0 - i, 0, i - tx1); dy = max(ty0 - j, 0, j - ty1)
                        heapq.heappush(pq, (g2 + max(dx, dy) + 0.4142 * min(dx, dy), g2, s2, -1))
        return None

    def geometry(self, paths, hw):
        segs, vias = [], []
        for path in paths:
            pts = [((1 if s >= N else 0), (s % N) % NX, (s % N) // NX) for s in path]
            runs = []
            cur = [pts[0]]
            for p in pts[1:]:
                if p[0] != cur[-1][0]:
                    runs.append(cur); cur = [p]
                else:
                    cur.append(p)
            runs.append(cur)
            for ri, run in enumerate(runs):
                out = [run[0][1:]]
                for q in [r[1:] for r in run[1:]]:
                    if len(out) >= 2:
                        a, b = out[-2], out[-1]
                        if (b[0] - a[0]) * (q[1] - b[1]) == (b[1] - a[1]) * (q[0] - b[0]) and \
                           (b[0] - a[0]) * (q[0] - b[0]) + (b[1] - a[1]) * (q[1] - b[1]) > 0:
                            out[-1] = q
                            continue
                    out.append(q)
                li = run[0][0]
                for a, b in zip(out, out[1:]):
                    segs.append((li, (a[0] * G, a[1] * G), (b[0] * G, b[1] * G)))
                if ri < len(runs) - 1:
                    vias.append((run[-1][1] * G, run[-1][2] * G))
        return segs, vias

    def mark(self, n, sign):
        segs, vias, hw = self.route[n]
        if sign > 0:
            idx = [set() for _ in range(6)]
            shapes = [(li, Shape('seg', ax=a[0], ay=a[1], bx=b[0], by=b[1], hw=hw)) for li, a, b in segs]
            for x, y in vias:
                for li in range(2):
                    shapes.append((li, Shape('circle', cx=x, cy=y, r=0.3)))
            for li, s in shapes:
                x0, y0, x1, y1 = s.bbox()
                for hi, h in enumerate(HS):
                    infl = CLR + h + M
                    S = idx[li * 3 + hi]
                    for i, j in self.cells(x0 - infl, y0 - infl, x1 + infl, y1 + infl):
                        if s.dist(i * G, j * G) < infl:
                            S.add(j * NX + i)
            self.marks[n] = [array.array('i', sorted(S)) for S in idx]
        for li in range(2):
            for hi in range(3):
                o = self.occ[li][hi]
                for k in self.marks[n][li * 3 + hi]:
                    o[k] += sign

    def route_net(self, name, pres):
        n = self.netid[name]
        hw = self.widths.get(name, 0.2) / 2
        hi = hidx(hw)
        groups = [set(li * N + j * NX + i for (li, i, j) in g) for g in self.pads[name].values() if g]
        merged = True
        while merged:
            merged = False
            for a in range(len(groups)):
                for c in range(a + 1, len(groups)):
                    if not groups[a].isdisjoint(groups[c]):
                        groups[a] |= groups.pop(c)
                        merged = True
                        break
                if merged:
                    break
        cent = [(sum((s % N) % NX for s in g) / len(g), sum((s % N) // NX for s in g) / len(g)) for g in groups]
        r0 = next((g for g in range(len(groups)) if any(self.fixed[s // N][hi][s % N] == n for s in groups[g])), 0)
        left = [g for g in range(len(groups)) if g != r0]
        tree = set(groups[r0])
        treexy = [cent[r0]]
        paths = []
        vblock = set()
        failed = []
        while left:
            left.sort(key=lambda g: min(math.hypot(cent[g][0] - x, cent[g][1] - y) for x, y in treexy))
            g = left.pop(0)
            path = self.astar(n, hi, groups[g], tree, pres, vblock)
            if path is None:
                failed.append(g)
                continue
            left += failed
            failed = []
            paths.append(path)
            tree |= set(path) | groups[g]
            treexy.append(cent[g])
            for s in path[::8]:
                k = s % N
                treexy.append((k % NX, k // NX))
            for a, b in zip(path, path[1:]):
                if abs(a - b) == N:
                    k = a % N
                    j, i = divmod(k, NX)
                    for jj in range(j - 9, j + 10):
                        for ii in range(i - 9, i + 10):
                            if 0 <= ii < NX and 0 <= jj < NY and (ii - i) ** 2 + (jj - j) ** 2 < 81:
                                vblock.add(jj * NX + ii)
        ok = not failed
        segs, vias = self.geometry(paths, hw)
        self.route[n] = (segs, vias, hw)
        self.paths = getattr(self, 'paths', {})
        self.paths[n] = paths
        return ok

    def overflow(self, n):
        hw = self.route[n][2]
        hi = hidx(hw)
        bad = []
        for path in self.paths[n]:
            for a, b in zip(path, path[1:]):
                if abs(a - b) == N:
                    k = a % N
                    if self.occ[0][VH][k] > 1 or self.occ[1][VH][k] > 1:
                        bad.append((0, k)); bad.append((1, k))
            for s in path:
                li = 1 if s >= N else 0
                k = s - li * N
                if self.occ[li][hi][k] > 1:
                    bad.append((li, k))
        return bad

    def save(self, dst):
        b = self.b
        f = pcbnew.FromMM
        for n, (segs, vias, hw) in self.route.items():
            net = b.FindNet(self.netname[n])
            for li, a, c in segs:
                t = pcbnew.PCB_TRACK(b)
                t.SetStart(pcbnew.VECTOR2I(f(a[0]), f(a[1])))
                t.SetEnd(pcbnew.VECTOR2I(f(c[0]), f(c[1])))
                t.SetWidth(f(hw * 2)); t.SetLayer(LAYERS[li]); t.SetNet(net)
                b.Add(t)
            for x, y in vias:
                v = pcbnew.PCB_VIA(b)
                v.SetPosition(pcbnew.VECTOR2I(f(x), f(y)))
                v.SetWidth(f(0.6)); v.SetDrill(f(0.3)); v.SetNet(net)
                b.Add(v)
        b.Save(dst)


if __name__ == '__main__':
    src, dst, plan = sys.argv[1], sys.argv[2], sys.argv[3]
    iters = int(sys.argv[4]) if len(sys.argv) > 4 else 30
    pdir, pfile = os.path.split(os.path.abspath(plan))
    sys.path.insert(0, pdir)
    P = importlib.import_module(pfile[:-3] if pfile.endswith('.py') else pfile)
    b = pcbnew.LoadBoard(src)
    r = PF(b, P.WIDTHS, outline_points(b), getattr(P, 'BCOST', 1.6), getattr(P, 'VIA', 30.0))
    t0 = time.time()
    r.setup()
    r.reserve(getattr(P, 'RESERVE', []), getattr(P, 'RESERVE_NETS', []))
    for name, rects in getattr(P, 'BLOCK', {}).items():
        s = set()
        for x0, y0, x1, y1 in rects:
            s.update(j * NX + i for i, j in r.cells(x0, y0, x1, y1))
        r.block[r.nid(name)] = s
    print('setup %.1fs' % (time.time() - t0), flush=True)
    nets = list(P.ORDER) + [nm for nm in r.pads if nm not in P.ORDER and len(r.pads[nm]) > 1]
    pres = 0.5
    best = None
    for it in range(iters):
        fails = []
        for name in nets:
            n = r.netid[name]
            if n in r.route:
                r.mark(n, -1)
            if not r.route_net(name, pres):
                fails.append(name)
            r.mark(n, +1)
        over = {}
        for name in nets:
            bad = r.overflow(r.netid[name])
            if bad:
                over[name] = len(bad)
                for li, k in bad:
                    r.hist[li][k] += 0.3
        print('iter %d %.0fs pres %.2f fails %s overflow %s' % (it, time.time() - t0, pres, fails, over), flush=True)
        score = len(fails) * 1000 + sum(over.values())
        if best is None or score < best:
            best = score
        if not fails and not over:
            break
        pres *= 1.5
    r.save(dst)
    print('saved', dst, 'clean' if not fails and not over else 'NOT CLEAN')
