#!/usr/bin/env python3
import sys
p = sys.argv[1]
lines = open(p).read().split('\n')
ref = None
n = 0
for i, l in enumerate(lines):
    s = l.strip()
    if s.startswith('(property "Reference" "'):
        ref = s.split('"')[3]
    if s.startswith('(property "Description" ""') and not ref.startswith('H'):
        d = 'Light emitting diode' if ref.startswith('D') else 'Resistor'
        lines[i] = l.replace('(property "Description" ""', '(property "Description" "%s"' % d, 1)
        print(ref, '->', d)
        n += 1
open(p, 'w').write('\n'.join(lines))
print(n)
