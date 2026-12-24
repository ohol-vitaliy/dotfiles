#!/usr/bin/env python3
import sys, re
if len(sys.argv) != 4:
    sys.exit('usage: make2l.py board.kicad_pcb template_2layer.kicad_pcb out.kicad_pcb')
src, tmpl, dst = sys.argv[1:4]
t = open(src).read()
m = open(tmpl).read()


def blocks(s):
    out, depth, start, i, n, instr = [], 0, None, 0, len(s), False
    while i < n:
        c = s[i]
        if instr:
            if c == '\\':
                i += 1
            elif c == '"':
                instr = False
        elif c == '"':
            instr = True
        elif c == '(':
            depth += 1
            if depth == 2:
                start = i
        elif c == ')':
            if depth == 2:
                out.append((start, i + 1))
            depth -= 1
        i += 1
    return out


def head(s, a, b):
    return re.match(r'\((\w+)', s[a:b]).group(1)


def find(s, name):
    for a, b in blocks(s):
        if head(s, a, b) == name:
            return a, b


def sub_block(s, outer, name):
    a0, b0 = find(s, outer)
    inner = s[a0:b0]
    k = inner.index('(' + name)
    depth, i, instr = 0, k, False
    while True:
        c = inner[i]
        if instr:
            if c == '"':
                instr = False
        elif c == '"':
            instr = True
        elif c == '(':
            depth += 1
        elif c == ')':
            depth -= 1
            if depth == 0:
                break
        i += 1
    return a0 + k, a0 + i + 1


out = t
a, b = find(out, 'layers'); ma, mb = find(m, 'layers')
out = out[:a] + m[ma:mb] + out[b:]
if '(stackup' in out:
    a, b = sub_block(out, 'setup', 'stackup')
    while out[a - 1] == '\t':
        a -= 1
    out = out[:a] + out[b + 1:]
out = re.sub(r'\(thickness [\d.]+\)', '(thickness 1.6)', out, count=1)
drop = [(a, b) for a, b in blocks(out) if head(out, a, b) in ('segment', 'via', 'arc', 'zone')]
for a, b in reversed(drop):
    e = b
    while e < len(out) and out[e] in '\n':
        e += 1
    s0 = a
    while s0 > 0 and out[s0 - 1] == '\t':
        s0 -= 1
    out = out[:s0] + out[e:]
open(dst, 'w').write(out)
print('dropped', len(drop))
