#!/usr/bin/env python3
import re, sys
toks = re.findall(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+', open(sys.argv[1]).read())
def parse(i):
    out = []
    while i < len(toks):
        t = toks[i]
        if t == '(':
            sub, i = parse(i + 1)
            out.append(sub)
        elif t == ')':
            return out, i + 1
        else:
            out.append(t.strip('"'))
            i += 1
    return out, i
root = parse(0)[0][0]
def find(n, key):
    return [c for c in n if isinstance(c, list) and c and c[0] == key]
def val(n, key):
    f = find(n, key)
    return f[0][1] if f and len(f[0]) > 1 else ''
nat = lambda r: (re.sub(r'\d', '', r), int(re.sub(r'\D', '', r) or 0))
comps = find(find(root, 'components')[0], 'comp')
for c in sorted(comps, key=lambda c: nat(val(c, 'ref'))):
    print('%-5s %-18s %s' % (val(c, 'ref'), val(c, 'value'), val(c, 'footprint')))
print()
for n in find(find(root, 'nets')[0], 'net'):
    nodes = find(n, 'node')
    print('%-22s %s' % (val(n, 'name'), ' '.join('%s.%s%s' % (val(x, 'ref'), val(x, 'pin'), '(' + val(x, 'pinfunction') + ')' if val(x, 'pinfunction') else '') for x in nodes)))
