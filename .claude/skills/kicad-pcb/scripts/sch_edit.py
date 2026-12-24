#!/usr/bin/env python3
import sys, uuid, re
src, dst = sys.argv[1], sys.argv[2]
t = open(src).read()
ROOT = "8721844d-4a53-408e-ae16-c677f12d4b04"

def blocks(text):
    """top-level child spans of (kicad_sch ...): list of (start, end)"""
    out, depth, i, start, ins = [], 0, 0, None, False
    while i < len(text):
        c = text[i]
        if ins:
            if c == '\\': i += 1
            elif c == '"': ins = False
        elif c == '"': ins = True
        elif c == '(':
            depth += 1
            if depth == 2: start = i
        elif c == ')':
            if depth == 2:
                j = i + 1
                ls = text.rfind('\n', 0, start) + 1
                out.append((ls, j))
            depth -= 1
        i += 1
    return out

def u(): return str(uuid.uuid4())

def keep(b):
    if b.startswith('\t(symbol\n'):
        ref = re.search(r'\(property "Reference" "([^"]+)"', b).group(1)
        if ref in ('D9', 'D10', 'D11', 'D12'): return False
    if b.startswith('\t(global_label "RA3"'):
        at = re.search(r'\n\t\t\(at ([\d.]+) ([\d.]+)', b).groups()
        if at[0] == '271.78': return False
    if b.startswith('\t(wire'):
        if '(xy 252.73 106.68) (xy 252.73 91.44)' in b or '(xy 266.7 106.68) (xy 252.73 106.68)' in b: return False
    if b.startswith('\t(junction') and '(at 252.73 91.44)' in b: return False
    return True

spans = blocks(t)
pieces, last = [], 0
removed = 0
for s, e in spans:
    b = t[s:e]
    pieces.append(t[last:s])
    if keep(b): pieces.append(b)
    else: removed += 1
    last = e
    if not keep(b) and t[last:last+1] == '\n': last += 1
pieces.append(t[last:])
t = ''.join(pieces)
print('removed blocks', removed)

def drop_lib(text, name):
    i = text.index('\t\t(symbol "%s"\n' % name)
    depth, j, ins = 0, i, False
    while True:
        c = text[j]
        if ins:
            if c == '\\': j += 1
            elif c == '"': ins = False
        elif c == '"': ins = True
        elif c == '(': depth += 1
        elif c == ')':
            depth -= 1
            if depth == 0: break
        j += 1
    return text[:i] + text[j+2:]
t = drop_lib(t, 'Diode:BAT54C')
t = drop_lib(t, 'power:+3V3')

n = t.count('(global_label "IR_RA3"'); assert n == 1
t = t.replace('(global_label "IR_RA3"', '(global_label "RA3"')

n = t.count('(lib_id "power:+3V3")'); assert n == 2
t = t.replace('(lib_id "power:+3V3")', '(lib_id "power:+BATT")')
t = t.replace('(property "Value" "+3V3"', '(property "Value" "2032"')
t = t.replace('global label with name \\"+3V3\\"', 'global label with name \\"+BATT\\"')
assert '+3V3' not in t, 'leftover +3V3'

def prop(name, val, x, y, ang, hide=False, justify=None):
    h = '\t\t\t(hide yes)\n' if hide else ''
    j = '\t\t\t\t(justify %s)\n' % justify if justify else ''
    return ('\t\t(property "%s" "%s"\n\t\t\t(at %s %s %s)\n%s\t\t\t(show_name no)\n\t\t\t(do_not_autoplace no)\n'
            '\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n%s\t\t\t)\n\t\t)\n') % (name, val, x, y, ang, h, j)

def symbol(lib, x, y, rot, ref, val, fp, desc, pins, props_at, ds=''):
    s = '\t(symbol\n\t\t(lib_id "%s")\n\t\t(at %s %s %s)\n\t\t(unit 1)\n\t\t(body_style 1)\n\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n\t\t(on_board yes)\n\t\t(in_pos_files yes)\n\t\t(dnp no)\n\t\t(uuid "%s")\n' % (lib, x, y, rot, u())
    (rx, ry, ra, rj), (vx, vy, va, vj) = props_at
    s += prop('Reference', ref, rx, ry, ra, justify=rj)
    s += prop('Value', val, vx, vy, va, justify=vj)
    s += prop('Footprint', fp, x, y, 0, hide=True)
    s += prop('Datasheet', ds, x, y, 0, hide=True)
    s += prop('Description', desc, x, y, 0, hide=True)
    for p in pins:
        s += '\t\t(pin "%s"\n\t\t\t(uuid "%s")\n\t\t)\n' % (p, u())
    s += '\t\t(instances\n\t\t\t(project "picremote"\n\t\t\t\t(path "/%s"\n\t\t\t\t\t(reference "%s")\n\t\t\t\t\t(unit 1)\n\t\t\t\t)\n\t\t\t)\n\t\t)\n\t)\n' % (ROOT, ref)
    return s

def glabel(name, x, y, ang):
    just = 'left' if ang == 0 else 'right'
    ix = x + (6.5 if ang == 0 else -6.5)
    return ('\t(global_label "%s"\n\t\t(shape input)\n\t\t(at %s %s %s)\n\t\t(fields_autoplaced yes)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify %s)\n\t\t)\n\t\t(uuid "%s")\n'
            '\t\t(property "Intersheetrefs" "${INTERSHEET_REFS}"\n\t\t\t(at %.4f %s 0)\n\t\t\t(hide yes)\n\t\t\t(show_name no)\n\t\t\t(do_not_autoplace no)\n\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n\t\t\t\t(justify %s)\n\t\t\t)\n\t\t)\n\t)\n') % (name, x, y, ang, just, u(), ix, y, just)

def wire(x1, y1, x2, y2):
    return '\t(wire\n\t\t(pts\n\t\t\t(xy %s %s) (xy %s %s)\n\t\t)\n\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n\t\t(uuid "%s")\n\t)\n' % (x1, y1, x2, y2, u())

R0402 = 'Resistor_SMD:R_0402_1005Metric'
new = ''
for i, y in enumerate((17.78, 33.02, 45.72, 60.96, 67.31, 82.55, 91.44)):
    ref = 'R%d' % (21 + i)
    new += symbol('Device:R', 270.51, y, 90, ref, '10k', R0402, 'Resistor', ('1', '2'),
                  ((270.51, round(y - 2.032, 3), 90, None), (270.51, y, 90, None)))
    new += glabel('RA3', 274.32, y, 0)
new += glabel('RA2', 93.98, 64.77, 180)
new += wire(93.98, 64.77, 97.79, 64.77)
new += symbol('Device:R', 101.6, 64.77, 90, 'R1', '1k', R0402, 'Resistor', ('1', '2'),
              ((101.6, 62.738, 90, None), (101.6, 64.77, 90, None)))
new += wire(105.41, 64.77, 109.22, 64.77)
new += symbol('Device:LED', 113.03, 64.77, 180, 'D1', 'LED', 'LED_SMD:LED_0402_1005Metric',
              'Light emitting diode', ('1', '2'), ((113.03, 60.96, 0, None), (113.03, 68.58, 0, None)))
new += wire(116.84, 64.77, 120.65, 64.77)
gnd = symbol('power:GND', 120.65, 64.77, 0, '#PWR066', 'GND', '', 'Power symbol creates a global label with name \\"GND\\" , ground', ('1',),
             ((120.65, 71.12, 0, None), (120.65, 68.834, 0, None)))
gnd = gnd.replace('(property "Reference" "#PWR066"\n\t\t\t(at 120.65 71.12 0)\n', '(property "Reference" "#PWR066"\n\t\t\t(at 120.65 71.12 0)\n\t\t\t(hide yes)\n')
new += gnd

i = t.index('\t(sheet_instances')
t = t[:i] + new + t[i:]
open(dst, 'w').write(t)
