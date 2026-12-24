#!/usr/bin/env python3
import sys, math, heapq, array, importlib
import pcbnew

G = 0.1
NX, NY = 301, 501
CLR = 0.2
EDGE = 0.5
M = 0.075
HS = (0.1, 0.15, 0.3)
LAYERS = (pcbnew.F_Cu, pcbnew.B_Cu)
HOLE_KEEP = 3.05
BAT_C, BAT_R = (15.0, 25.0), 10.7

mm = pcbnew.ToMM


def hidx(hw):
    for i, h in enumerate(HS):
        if hw <= h + 1e-9:
            return i
    raise ValueError(hw)


class Shape:
    def __init__(self, kind, **kw):
        self.kind = kind
        self.__dict__.update(kw)

    def dist(self, x, y):
        k = self.kind
        if k == 'circle':
            return math.hypot(x - self.cx, y - self.cy) - self.r
        if k == 'rect':
            dx, dy = x - self.cx, y - self.cy
            lx = dx * self.ca + dy * self.sa
            ly = -dx * self.sa + dy * self.ca
            qx, qy = abs(lx) - self.hx, abs(ly) - self.hy
            if qx <= 0 and qy <= 0:
                return max(qx, qy)
            return math.hypot(max(qx, 0), max(qy, 0))
        if k == 'seg':
            ax, ay, bx, by = self.ax, self.ay, self.bx, self.by
            vx, vy = bx - ax, by - ay
            L = vx * vx + vy * vy
            t = 0 if L == 0 else max(0, min(1, ((x - ax) * vx + (y - ay) * vy) / L))
            return math.hypot(x - ax - t * vx, y - ay - t * vy) - self.hw
        raise ValueError(k)

    def bbox(self):
        if self.kind == 'circle':
            return self.cx - self.r, self.cy - self.r, self.cx + self.r, self.cy + self.r
        if self.kind == 'rect':
            ex = abs(self.hx * self.ca) + abs(self.hy * self.sa)
            ey = abs(self.hx * self.sa) + abs(self.hy * self.ca)
            return self.cx - ex, self.cy - ey, self.cx + ex, self.cy + ey
        return (min(self.ax, self.bx) - self.hw, min(self.ay, self.by) - self.hw,
                max(self.ax, self.bx) + self.hw, max(self.ay, self.by) + self.hw)


def rect(cx, cy, w, h, deg):
    a = math.radians(deg)
    return Shape('rect', cx=cx, cy=cy, hx=w / 2, hy=h / 2, ca=math.cos(a), sa=-math.sin(a))


class Router:
    def __init__(self, board, widths, outline_pts):
        self.b = board
        self.widths = widths
        self.netid = {}
        self.netname = {}
        self.ras = [[array.array('h', [0]) * (NX * NY) for _ in HS] for _ in LAYERS]
        self.novia = bytearray(NX * NY)
        self.outline = outline_pts
        self.tracks = []
        self.vias = []
        self.pads = {}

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

    def mark(self, li, shape, net, extra=CLR):
        x0, y0, x1, y1 = shape.bbox()
        for hi, h in enumerate(HS):
            infl = extra + h + M
            r = self.ras[li][hi]
            for i, j in self.cells(x0 - infl, y0 - infl, x1 + infl, y1 + infl):
                if shape.dist(i * G, j * G) < infl:
                    k = j * NX + i
                    v = r[k]
                    if v == 0:
                        r[k] = net
                    elif v != net:
                        r[k] = -1

    def block(self, li, shape, extra):
        x0, y0, x1, y1 = shape.bbox()
        for hi, h in enumerate(HS):
            infl = extra + h
            r = self.ras[li][hi]
            for i, j in self.cells(x0 - infl, y0 - infl, x1 + infl, y1 + infl):
                if shape.dist(i * G, j * G) < infl:
                    r[j * NX + i] = -1

    def inside(self, x, y):
        c = False
        pts = self.outline
        n = len(pts)
        for a in range(n):
            x1, y1 = pts[a]; x2, y2 = pts[(a + 1) % n]
            if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
                c = not c
        return c

    def edge_dist(self, x, y):
        pts = self.outline
        best = 1e9
        n = len(pts)
        for a in range(n):
            ax, ay = pts[a]; bx, by = pts[(a + 1) % n]
            vx, vy = bx - ax, by - ay
            L = vx * vx + vy * vy
            t = 0 if L == 0 else max(0, min(1, ((x - ax) * vx + (y - ay) * vy) / L))
            d = math.hypot(x - ax - t * vx, y - ay - t * vy)
            if d < best:
                best = d
        return best

    def setup(self):
        for j in range(NY):
            for i in range(NX):
                x, y = i * G, j * G
                if 2 < x < 28 and 2 < y < 48 and not ((x < 7 or x > 23) and (y < 7 or y > 43)):
                    continue
                ins = self.inside(x, y)
                d = self.edge_dist(x, y) if ins else 0
                for hi, h in enumerate(HS):
                    if not ins or d < EDGE + h + M:
                        for li in range(2):
                            self.ras[li][hi][j * NX + i] = -1
        gnd = self.nid('GND')
        for fp in self.b.GetFootprints():
            ref = fp.GetReference()
            p0 = fp.GetPosition()
            if ref.startswith('H'):
                cx, cy = mm(p0.x), mm(p0.y)
                if 0 < cx < 30 and 0 < cy < 50:
                    for li in range(2):
                        self.block(li, Shape('circle', cx=cx, cy=cy, r=HOLE_KEEP), 0)
                continue
            for p in fp.Pads():
                name = p.GetNetname()
                if not name:
                    continue
                n = self.nid(name)
                pos = p.GetPosition()
                cx, cy = mm(pos.x), mm(pos.y)
                lay = pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
                sz = p.GetSize(lay)
                w, h = mm(sz.x), mm(sz.y)
                deg = p.GetOrientation().AsDegrees()
                shp = p.GetShape(lay)
                if shp == pcbnew.PAD_SHAPE_CIRCLE:
                    s = Shape('circle', cx=cx, cy=cy, r=w / 2)
                else:
                    s = rect(cx, cy, w, h, deg)
                lis = [li for li, L in enumerate(LAYERS) if p.IsOnLayer(L)]
                for li in lis:
                    self.mark(li, s, n)
                if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
                    x0, y0, x1, y1 = s.bbox()
                    for i, j in self.cells(x0 - 0.4, y0 - 0.4, x1 + 0.4, y1 + 0.4):
                        if s.dist(i * G, j * G) < 0.4:
                            self.novia[j * NX + i] = 1
                key = (ref, p.GetNumber()) if fp.GetDuplicatePadNumbersAreJumpers() else (ref, p.GetNumber(), cx, cy)
                self.pads.setdefault(name, {}).setdefault(key, []).append((cx, cy, lis, s))
        r = self.ras[1]
        cx, cy = BAT_C
        for hi, h in enumerate(HS):
            R = BAT_R + h
            for i, j in self.cells(cx - R, cy - R, cx + R, cy + R):
                if math.hypot(i * G - cx, j * G - cy) < R:
                    k = j * NX + i
                    v = r[hi][k]
                    if v == 0:
                        r[hi][k] = gnd
                    elif v != gnd:
                        r[hi][k] = -1
                    self.novia[k] = 1

    def free(self, li, hi, k, n):
        v = self.ras[li][hi][k]
        return v == 0 or v == n

    def astar(self, n, hi, srcs, tgts, via_cost=25.0, bcost=1.15):
        tset = set(tgts)
        tx0 = min(t[1] for t in tgts); tx1 = max(t[1] for t in tgts)
        ty0 = min(t[2] for t in tgts); ty1 = max(t[2] for t in tgts)

        def hfun(i, j):
            dx = max(tx0 - i, 0, i - tx1); dy = max(ty0 - j, 0, j - ty1)
            return max(dx, dy) + 0.4142 * min(dx, dy)

        N = NX * NY
        gs = array.array('d', [1e18]) * (2 * N)
        par = array.array('i', [-1]) * (2 * N)
        dr = array.array('b', [-1]) * (2 * N)
        pq = []
        for (li, i, j) in srcs:
            s = li * N + j * NX + i
            gs[s] = 0
            heapq.heappush(pq, (hfun(i, j), 0.0, s))
        DIRS = ((1, 0, 1.0), (1, 1, 1.4142), (0, 1, 1.0), (-1, 1, 1.4142), (-1, 0, 1.0), (-1, -1, 1.4142), (0, -1, 1.0), (1, -1, 1.4142))
        vh = hidx(0.3)
        rasF, rasB = self.ras[0][hi], self.ras[1][hi]
        while pq:
            f, g, s = heapq.heappop(pq)
            if g > gs[s]:
                continue
            li, k = divmod(s, N)
            j, i = divmod(k, NX)
            if (li, i, j) in tset:
                path = []
                while s != -1:
                    l2, k2 = divmod(s, N)
                    j2, i2 = divmod(k2, NX)
                    path.append((l2, i2, j2))
                    s = par[s]
                return path[::-1]
            d0 = dr[s]
            ras = rasF if li == 0 else rasB
            lc = 1.0 if li == 0 else bcost
            for d, (di, dj, c) in enumerate(DIRS):
                i2, j2 = i + di, j + dj
                if i2 < 0 or j2 < 0 or i2 >= NX or j2 >= NY:
                    continue
                k2 = j2 * NX + i2
                v = ras[k2]
                if v != 0 and v != n:
                    continue
                cost = c * lc
                if d0 >= 0 and d0 != d:
                    t = abs(d - d0) % 8
                    t = min(t, 8 - t)
                    cost += (0.5, 1.2, 4.0, 8.0)[t - 1]
                s2 = li * N + k2
                g2 = g + cost
                if g2 < gs[s2]:
                    gs[s2] = g2; par[s2] = s; dr[s2] = d
                    heapq.heappush(pq, (g2 + hfun(i2, j2), g2, s2))
            if not self.novia[k] and self.free(0, vh, k, n) and self.free(1, vh, k, n):
                s2 = (1 - li) * N + k
                g2 = g + via_cost
                if g2 < gs[s2]:
                    gs[s2] = g2; par[s2] = s; dr[s2] = -1
                    heapq.heappush(pq, (g2 + hfun(i, j), g2, s2))
        return None

    def commit(self, n, path, hw, start_xy=None, end_xy=None):
        runs = []
        cur = [path[0]]
        for p in path[1:]:
            if p[0] != cur[-1][0]:
                runs.append(cur); cur = [p]
            else:
                cur.append(p)
        runs.append(cur)
        segs = []
        for ri, run in enumerate(runs):
            pts = [(i * G, j * G) for (_, i, j) in run]
            if ri == 0 and start_xy:
                pts.insert(0, start_xy)
            if ri == len(runs) - 1 and end_xy:
                pts.append(end_xy)
            out = [pts[0]]
            for q in pts[1:]:
                if len(out) >= 2:
                    a, b = out[-2], out[-1]
                    if abs((b[0] - a[0]) * (q[1] - b[1]) - (b[1] - a[1]) * (q[0] - b[0])) < 1e-9 and \
                       (b[0] - a[0]) * (q[0] - b[0]) + (b[1] - a[1]) * (q[1] - b[1]) > 0:
                        out[-1] = q
                        continue
                if q != out[-1]:
                    out.append(q)
            li = run[0][0]
            for a, b in zip(out, out[1:]):
                segs.append((li, a, b))
            if ri < len(runs) - 1:
                vx, vy = run[-1][1] * G, run[-1][2] * G
                self.vias.append((n, vx, vy))
                for l2 in range(2):
                    self.mark(l2, Shape('circle', cx=vx, cy=vy, r=0.3), n)
                for i, j in self.cells(vx - 0.9, vy - 0.9, vx + 0.9, vy + 0.9):
                    if math.hypot(i * G - vx, j * G - vy) < 0.85:
                        self.novia[j * NX + i] = 1
        for li, a, b in segs:
            self.tracks.append((n, li, a, b, hw * 2))
            self.mark(li, Shape('seg', ax=a[0], ay=a[1], bx=b[0], by=b[1], hw=hw), n)

    def route_net(self, name, log):
        n = self.netid[name]
        hw = self.widths.get(name, 0.2) / 2
        hi = hidx(hw)
        groups = list(self.pads[name].values())
        def gcells(gr):
            cs = []
            for (cx, cy, lis, s) in gr:
                i, j = int(round(cx / G)), int(round(cy / G))
                for li in lis:
                    cs.append((li, i, j))
            return cs
        tree = list(gcells(groups[0]))
        treexy = [(cx, cy) for (cx, cy, _, _) in groups[0]]
        left = groups[1:]
        ok = True
        while left:
            def dmin(gr):
                return min(math.hypot(cx - tx, cy - ty) for (cx, cy, _, _) in gr for (tx, ty) in treexy)
            left.sort(key=dmin)
            gr = left.pop(0)
            srcs = gcells(gr)
            path = self.astar(n, hi, srcs, tree)
            if path is None:
                log.append('FAIL %s from %s' % (name, [(round(c[0], 2), round(c[1], 2)) for c in gr]))
                ok = False
                continue
            s = path[0]; e = path[-1]
            sxy = next(((cx, cy) for (cx, cy, lis, _) in gr if int(round(cx / G)) == s[1] and int(round(cy / G)) == s[2]), None)
            exy = None
            for g2 in groups:
                for (cx, cy, lis, _) in g2:
                    if int(round(cx / G)) == e[1] and int(round(cy / G)) == e[2] and e[0] in lis:
                        exy = (cx, cy)
            self.commit(n, path, hw, sxy, exy)
            tree += path
            tree += gcells(gr)
            treexy += [(cx, cy) for (cx, cy, _, _) in gr] + [(i * G, j * G) for (_, i, j) in path[::5]]
        return ok

    def save(self, dst):
        b = self.b
        mmf = pcbnew.FromMM
        for (n, li, a, c, w) in self.tracks:
            t = pcbnew.PCB_TRACK(b)
            t.SetStart(pcbnew.VECTOR2I(mmf(a[0]), mmf(a[1])))
            t.SetEnd(pcbnew.VECTOR2I(mmf(c[0]), mmf(c[1])))
            t.SetWidth(mmf(w)); t.SetLayer(LAYERS[li])
            t.SetNet(b.FindNet(self.netname[n]))
            b.Add(t)
        for (n, x, y) in self.vias:
            v = pcbnew.PCB_VIA(b)
            v.SetPosition(pcbnew.VECTOR2I(mmf(x), mmf(y)))
            v.SetWidth(mmf(0.6)); v.SetDrill(mmf(0.3))
            v.SetNet(b.FindNet(self.netname[n]))
            b.Add(v)
        b.Save(dst)


def outline_points(b):
    segs = []
    for d in b.GetDrawings():
        if d.GetLayer() != pcbnew.Edge_Cuts or d.GetShape() == pcbnew.SHAPE_T_CIRCLE:
            continue
        if d.GetShape() == pcbnew.SHAPE_T_ARC:
            s, m, e = d.GetStart(), d.GetArcMid(), d.GetEnd()
            c = d.GetCenter()
            cx, cy = mm(c.x), mm(c.y)
            r = math.hypot(mm(s.x) - cx, mm(s.y) - cy)
            a0 = math.atan2(mm(s.y) - cy, mm(s.x) - cx)
            a1 = math.atan2(mm(e.y) - cy, mm(e.x) - cx)
            am = math.atan2(mm(m.y) - cy, mm(m.x) - cx)
            da = (a1 - a0) % (2 * math.pi)
            if (am - a0) % (2 * math.pi) > da:
                da -= 2 * math.pi
            pts = [(cx + r * math.cos(a0 + da * t / 16), cy + r * math.sin(a0 + da * t / 16)) for t in range(17)]
        else:
            s, e = d.GetStart(), d.GetEnd()
            pts = [(mm(s.x), mm(s.y)), (mm(e.x), mm(e.y))]
        segs.append(pts)
    chain = segs.pop(0)
    while segs:
        last = chain[-1]
        for k, sg in enumerate(segs):
            if math.hypot(sg[0][0] - last[0], sg[0][1] - last[1]) < 1e-3:
                chain += sg[1:]; segs.pop(k); break
            if math.hypot(sg[-1][0] - last[0], sg[-1][1] - last[1]) < 1e-3:
                chain += sg[::-1][1:]; segs.pop(k); break
        else:
            raise RuntimeError('open outline')
    return chain[:-1]


if __name__ == '__main__':
    src, dst, plan = sys.argv[1], sys.argv[2], sys.argv[3]
    tries = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    P = importlib.import_module(plan)
    order = list(P.ORDER)
    best = None
    for attempt in range(tries):
        b = pcbnew.LoadBoard(src)
        r = Router(b, P.WIDTHS, outline_points(b))
        r.setup()
        log = []
        rest = [n for n in r.pads if n not in order and len(r.pads[n]) > 1]
        failed = []
        for name in order + rest:
            if not r.route_net(name, log):
                failed.append(name)
        print('attempt', attempt, 'failed', failed, 'tracks', len(r.tracks), 'vias', len(r.vias), flush=True)
        if best is None or len(failed) < best[0]:
            best = (len(failed), r, log)
        if not failed:
            break
        order = failed + [n for n in order + rest if n not in failed]
    n, r, log = best
    print('\n'.join(log))
    print('final order', order)
    r.save(dst)
