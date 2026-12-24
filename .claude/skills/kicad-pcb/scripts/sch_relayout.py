#!/usr/bin/env python3
import math
import re
import sys
import uuid

TEXT_AT = (38.1, 30.48)

Y_IN, Y_G = 50.8, 71.12
XFB, XF, XOB = 154.94, 163.83, 172.72
ROWS = (50.8, 58.42, 66.04, 73.66)
Y_LED = 81.28
X_D5 = 190.5

R_TXT = ((4.08, -1.27, 0), (5.32, 1.27, 0))
L_TXT = ((-3.81, -1.27, 0), (-3.81, 1.27, 0))
H_TXT = ((0, -2.54, 90), (0, 2.54, 90))

PLACE = {
    'R8': (60.96, 62.23, 0, None, L_TXT),
    'R10': (60.96, 82.55, 0, None, ((3.81, -1.27, 0), (3.81, 1.27, 0))),
    'R9': (50.8, 77.47, 90, None, H_TXT),
    'U4': (78.74, 74.93, 90, None, ((3.05, -3.81, 90), (4.32, -1.27, 90))),
    'R27': (78.74, 66.04, 0, None, L_TXT),
    'D4': (85.09, 60.96, 0, None, ((0, -2.54, 0), (0, 2.54, 0))),
    'R7': (93.98, 55.88, 180, None, R_TXT),
    'Q8': (104.14, 60.96, 0, 'x', ((5.35, -1.27, 0), (7.21, 1.27, 0))),
    'R6': (119.38, 60.96, 180, None, R_TXT),
    'R5': (129.54, 76.2, 0, None, ((4.08, -1.27, 0), (4.7, 1.27, 0))),
    'Q7': (144.78, 53.34, 90, 'y', ((0, -6.35, 90), (0, -8.89, 90))),
    'F1': (XF, ROWS[0], 90, None, H_TXT),
    'F2': (XF, ROWS[1], 90, None, H_TXT),
    'F3': (XF, ROWS[2], 90, None, H_TXT),
    'F4': (XF, ROWS[3], 90, None, H_TXT),
    'R11': (160.02, Y_LED, 90, None, H_TXT),
    'D7': (168.91, Y_LED, 180, None, ((0, -2.54, 0), (0, 2.54, 0))),
    'R4': (X_D5, 57.15, 0, None, ((4.08, -1.27, 0), (4.7, 1.27, 0))),
    'D5': (X_D5, 67.31, 90, None, ((3.81, -1.27, 90), (5.08, 1.27, 90))),
    'J3': (38.1, 101.6, 0, 'y', ((-1.27, -6.35, 0), (-1.27, 6.35, 0))),
}


def match_close(s, i):
    d = 0
    k = i
    while True:
        c = s[k]
        if c == '(':
            d += 1
        elif c == ')':
            d -= 1
            if d == 0:
                return k + 1
        elif c == '"':
            k = s.index('"', k + 1)
            while s[k - 1] == '\\':
                k = s.index('"', k + 1)
        k += 1


def split_top(s):
    i = s.index('\n\t(lib_symbols') + 2
    head = s[:i - 1]
    items = []
    while True:
        k = match_close(s, i)
        items.append(s[i:k])
        j = k
        while s[j] in ' \t\n':
            j += 1
        if s[j] == ')':
            return head, items
        i = j


def kind(b):
    return re.match(r'\((\w+)', b).group(1)


def fmt(v):
    return ('%.4f' % v).rstrip('0').rstrip('.')


def ref_of(b):
    m = re.search(r'\(property "Reference" "([^"]+)"', b)
    return m.group(1) if m else None


def same(p, q):
    return abs(p[0] - q[0]) < 1e-3 and abs(p[1] - q[1]) < 1e-3


def U():
    return str(uuid.uuid4())


def wire(a, b):
    return ('(wire\n\t\t(pts\n\t\t\t(xy %s %s) (xy %s %s)\n\t\t)\n\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type default)\n'
            '\t\t)\n\t\t(uuid "%s")\n\t)') % (fmt(a[0]), fmt(a[1]), fmt(b[0]), fmt(b[1]), U())


def label(text, p, ang):
    just = {0: 'left bottom', 90: 'left bottom', 180: 'right bottom', 270: 'right bottom'}[ang]
    return ('(label "%s"\n\t\t(at %s %s %d)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n'
            '\t\t\t(justify %s)\n\t\t)\n\t\t(uuid "%s")\n\t)') % (text, fmt(p[0]), fmt(p[1]), ang, just, U())


def junction(p):
    return ('(junction\n\t\t(at %s %s)\n\t\t(diameter 0)\n\t\t(color 0 0 0 0)\n\t\t(uuid "%s")\n\t)') % (
        fmt(p[0]), fmt(p[1]), U())


LIB_PINS = {}
SYMS = {}


def lib_pins(items):
    lib = [b for b in items if kind(b) == 'lib_symbols'][0]
    for m in re.finditer(r'\n\t\t\(symbol "([^"]+)"', lib):
        i = m.start() + 3
        blk = lib[i:match_close(lib, i)]
        LIB_PINS[m.group(1)] = {n: (float(x), float(y)) for x, y, n in re.findall(
            r'\(pin \w+ \w+\s*\(at ([-\d.]+) ([-\d.]+) \d+\)[\s\S]*?\(number "([^"]*)"', blk)}


def pin(ref, n):
    lib, (x, y, rot, mir) = SYMS[ref]
    px, py = LIB_PINS[lib][n]
    sx, sy = px, -py
    c, s = round(math.cos(math.radians(rot))), round(math.sin(math.radians(rot)))
    rx, ry = sx * c + sy * s, -sx * s + sy * c
    if mir == 'x':
        ry = -ry
    elif mir == 'y':
        rx = -rx
    return (round(x + rx, 2), round(y + ry, 2))


def place(b):
    ref = ref_of(b)
    x, y, rot, mir, txt = PLACE[ref]
    b = re.sub(r'\n\t\t\(mirror \w\)', '', b, count=1)
    b = re.sub(r'\n\t\t\(at [-\d.]+ [-\d.]+ \d+\)', '\n\t\t(at %s %s %d)%s' % (
        fmt(x), fmt(y), rot, '\n\t\t(mirror %s)' % mir if mir else ''), b, count=1)
    for name, (dx, dy, a) in zip(('Reference', 'Value'), txt):
        b = re.sub(r'(\(property "%s" "[^"]*"\s*)\(at [-\d.]+ [-\d.]+ \d+\)' % name,
                   lambda m: m.group(1) + '(at %s %s %d)' % (fmt(x + dx), fmt(y + dy), a), b, count=1)
    for name in ('Footprint', 'Datasheet', 'Description'):
        b = re.sub(r'(\(property "%s" "[^"]*"\s*)\(at [-\d.]+ [-\d.]+ \d+\)' % name,
                   lambda m: m.group(1) + '(at %s %s 0)' % (fmt(x), fmt(y)), b, count=1)
    SYMS[ref] = (re.search(r'\(lib_id "([^"]+)"', b).group(1), (x, y, rot, mir))
    return b


def poly(*pts):
    return [wire(a, c) for a, c in zip(pts, pts[1:]) if not same(a, c)]


def build():
    w, lab, jn = [], [], []
    p = pin
    taps = [p('R8', '1')[0], p('R7', '2')[0], p('Q8', '2')[0], p('R6', '2')[0]]
    xs = [50.8] + taps + [p('Q7', '3')[0]]
    for a, c in zip(xs, xs[1:]):
        w += poly((a, Y_IN), (c, Y_IN))
    jn += [(x, Y_IN) for x in taps]
    lab.append(('IN', (50.8, Y_IN), 180))
    w += poly((taps[0], Y_IN), p('R8', '1'))
    w += poly((taps[1], Y_IN), p('R7', '2'))
    w += poly((taps[2], Y_IN), p('Q8', '2'))
    w += poly((taps[3], Y_IN), p('R6', '2'))

    xr = p('R8', '2')[0]
    y_ref = p('U4', '2')[1]
    y_r9 = p('R9', '2')[1]
    w += poly(p('R8', '2'), (xr, y_ref), (xr, y_r9), p('R10', '1'))
    w += poly((xr, y_ref), p('U4', '2'))
    w += poly(p('R9', '2'), (xr, y_r9))
    jn += [(xr, y_ref), (xr, y_r9)]
    w += poly(p('R9', '1'), (44.45, y_r9))
    lab.append(('GATE', (44.45, y_r9), 180))
    w += poly(p('R10', '2'), (xr, 88.9))
    lab.append(('GND', (xr, 88.9), 270))
    w += poly(p('U4', '3'), (p('U4', '3')[0], 80.01))
    lab.append(('GND', (p('U4', '3')[0], 80.01), 270))
    w += poly(p('U4', '1'), p('R27', '2'))

    yd = p('D4', '1')[1]
    w += poly(p('R27', '1'), (p('R27', '1')[0], yd), p('D4', '1'))
    xb = p('R7', '1')[0]
    w += poly(p('D4', '2'), (xb, yd))
    w += poly((xb, yd), p('Q8', '1'))
    w += poly(p('R7', '1'), (xb, yd))
    jn.append((xb, yd))

    xc = p('Q8', '3')[0]
    gx = [xc, p('R6', '1')[0], p('R5', '1')[0], p('Q7', '1')[0]]
    w += poly((xc - 2.54, Y_G), (xc, Y_G))
    lab.append(('GATE', (xc - 2.54, Y_G), 180))
    for a, c in zip(gx, gx[1:]):
        w += poly((a, Y_G), (c, Y_G))
    jn += [(x, Y_G) for x in gx[:3]]
    w += poly(p('Q8', '3'), (xc, Y_G))
    w += poly(p('R6', '1'), (gx[1], Y_G))
    w += poly((gx[2], Y_G), p('R5', '1'))
    w += poly(p('R5', '2'), (gx[2], 82.55))
    lab.append(('GND', (gx[2], 82.55), 270))
    w += poly(p('Q7', '1'), (gx[3], Y_G))

    w += poly(p('Q7', '2'), (XFB, Y_IN))
    w += poly((XFB, Y_IN), p('F1', '1'))
    ys = list(ROWS) + [Y_LED]
    for a, c in zip(ys, ys[1:]):
        w += poly((XFB, a), (XFB, c))
        w += poly((XOB, a), (XOB, c))
    for n, y in enumerate(ROWS):
        if n:
            w += poly((XFB, y), p('F%d' % (n + 1), '1'))
        w += poly(p('F%d' % (n + 1), '2'), (XOB, y))
    jn += [(XFB, y) for y in ROWS] + [(XOB, y) for y in ROWS]
    lab.append(('FUSE', (XFB, (ROWS[-1] + Y_LED) / 2), 180))
    w += poly((XFB, Y_LED), p('R11', '1'))
    w += poly(p('R11', '2'), p('D7', '2'))
    w += poly(p('D7', '1'), (XOB, Y_LED))
    w += poly((XOB, Y_IN), (177.8, Y_IN))
    lab.append(('OUT', (177.8, Y_IN), 0))

    w += poly((X_D5, Y_IN), p('R4', '1'))
    lab.append(('OUT', (X_D5, Y_IN), 90))
    w += poly(p('R4', '2'), p('D5', '2'))
    w += poly(p('D5', '1'), (X_D5, 73.66))
    lab.append(('GND', (X_D5, 73.66), 270))

    for n, name in enumerate(('IN', 'GND', 'OUT')):
        a = p('J3', str(n + 1))
        w += poly(a, (45.72, a[1]))
        lab.append((name, (45.72, a[1]), 0))
    return w + [label(t, q, a) for t, q, a in lab] + [junction(q) for q in jn]


def main():
    src, dst = sys.argv[1:3]
    head, items = split_top(open(src).read())
    lib_pins(items)
    out = []
    for b in items:
        k = kind(b)
        if k in ('wire', 'junction', 'label'):
            continue
        if k == 'symbol':
            b = place(b)
        elif k == 'text':
            b = re.sub(r'\(at [-\d.]+ [-\d.]+ 0\)', '(at %s %s 0)' % (fmt(TEXT_AT[0]), fmt(TEXT_AT[1])), b, count=1)
        out.append(b)
    assert sorted(SYMS) == sorted(PLACE), sorted(set(PLACE) ^ set(SYMS))
    i = [kind(b) for b in out].index('embedded_fonts')
    out[i:i] = build()
    open(dst, 'w').write(head + ''.join('\t' + b + '\n' for b in out) + ')\n')
    for ref in sorted(SYMS):
        print(ref, [pin(ref, n) for n in sorted(LIB_PINS[SYMS[ref][0]])])


main()
