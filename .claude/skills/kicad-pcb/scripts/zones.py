#!/usr/bin/env python3
import sys
import pcbnew

if len(sys.argv) not in (3, 4):
    sys.exit('usage: zones.py in.kicad_pcb out.kicad_pcb [net=GND]')
b = pcbnew.LoadBoard(sys.argv[1])
M = pcbnew.FromMM
net = b.FindNet(sys.argv[3] if len(sys.argv) > 3 else 'GND')
bb = b.GetBoardEdgesBoundingBox()
x0, y0, x1, y1 = bb.GetLeft() + M(0.3), bb.GetTop() + M(0.3), bb.GetRight() - M(0.3), bb.GetBottom() - M(0.3)
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(b)
    z.SetLayer(layer)
    z.SetNet(net)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        ol.Append(x, y)
    z.SetLocalClearance(M(0.25))
    z.SetMinThickness(M(0.2))
    z.SetThermalReliefGap(M(0.25))
    z.SetThermalReliefSpokeWidth(M(0.3))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL)
    b.Add(z)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(sys.argv[2])
