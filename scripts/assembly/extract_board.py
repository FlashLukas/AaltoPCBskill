#!/usr/bin/env python3
"""Board outline, holes, parts and pads from a routed .kicad_pcb -> board.json (hand-assembly guide and jig).
Run with KiCad's python (it has pcbnew), KiCad 7-10:
  "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" extract_board.py board.kicad_pcb board.json
Coordinates are KiCad mm (y down). Pad x,y = min corner of the axis-aligned pad bbox. Reads the board only.
From the SmallDet Rev 3g handout (pcb-assembly-guide-and-jig-handout.md); KiCad 10 API and thickness added."""
import sys, os, json, pcbnew
for _s in (sys.stdout, sys.stderr): _s.reconfigure(errors='replace')   # Windows console (cp1252)
src, dst = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(src); mm = pcbnew.ToMM
poly = pcbnew.SHAPE_POLY_SET()
try: b.GetBoardPolygonOutlines(poly, True)          # KiCad 10: aInferOutlineIfNecessary
except TypeError: b.GetBoardPolygonOutlines(poly)   # KiCad 7-9
if poly.OutlineCount() < 1: raise SystemExit('no closed board outline on Edge.Cuts')
if poly.OutlineCount() > 1: print('WARNING: %d outlines, using the largest' % poly.OutlineCount())
k = max(range(poly.OutlineCount()), key=lambda i: poly.Outline(i).Area())
o = poly.Outline(k)
outline = [[round(mm(o.CPoint(i).x), 3), round(mm(o.CPoint(i).y), 3)] for i in range(o.PointCount())]
holes = []
for h in range(poly.HoleCount(k)):
    bb = poly.Hole(k, h).BBox()
    holes.append([round(mm(bb.Centre().x), 3), round(mm(bb.Centre().y), 3), round(mm(bb.GetWidth()) / 2, 3)])
PTH, NPTH = pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH
parts = []
for f in b.GetFootprints():
    bb = f.GetBoundingBox(False, False)
    pads = []
    for p in f.Pads():
        pb = p.GetBoundingBox(); at = p.GetAttribute()
        side = 'A' if at == PTH else ('B' if p.IsOnLayer(pcbnew.B_Cu) and not p.IsOnLayer(pcbnew.F_Cu) else 'F')
        pads.append(dict(n=p.GetNumber(), x=round(mm(pb.GetX()), 3), y=round(mm(pb.GetY()), 3),
                         w=round(mm(pb.GetWidth()), 3), h=round(mm(pb.GetHeight()), 3),
                         sh=int(p.GetShape()), th=at == PTH, side=side))
        if at == NPTH or (f.GetReference().startswith('H') and p.HasHole()):   # mounting holes become board holes
            c = [round(mm(p.GetPosition().x), 3), round(mm(p.GetPosition().y), 3), round(mm(p.GetDrillSize().x) / 2, 3)]
            if c not in holes: holes.append(c)
    attrs = f.GetAttributes()
    models = [m.m_Filename for m in f.Models() if getattr(m, 'm_Show', True)]
    # THT = footprint attribute; without one, PTH pads whose number no SMD pad shares (EP thermal vias share the EP number)
    if attrs & getattr(pcbnew, 'FP_THROUGH_HOLE', 0): tht = True
    elif attrs & getattr(pcbnew, 'FP_SMD', 0): tht = False
    else:
        smdn = {q['n'] for q in pads if not q['th']}
        tht = any(q['th'] and q['n'] and q['n'] not in smdn for q in pads)
    paste = any(p.IsOnLayer(pcbnew.F_Paste) or p.IsOnLayer(pcbnew.B_Paste) for p in f.Pads())
    parts.append(dict(ref=f.GetReference(), val=f.GetValue(), side='B' if f.IsFlipped() else 'F',
                      x=round(mm(f.GetPosition().x), 3), y=round(mm(f.GetPosition().y), 3),
                      rot=round(f.GetOrientationDegrees(), 1), fp=f.GetFPIDAsString().split(':')[-1],
                      bb=[round(mm(bb.GetX()), 2), round(mm(bb.GetY()), 2), round(mm(bb.GetWidth()), 2), round(mm(bb.GetHeight()), 2)],
                      dnp=bool(attrs & getattr(pcbnew, 'FP_DNP', 0)),
                      nobom=bool(attrs & getattr(pcbnew, 'FP_EXCLUDE_FROM_BOM', 0)), models=models,
                      tht=tht, paste=paste,
                      pads=pads))
t = round(mm(b.GetDesignSettings().GetBoardThickness()), 3)
name = os.path.splitext(os.path.basename(src))[0]
json.dump(dict(name=name, thickness=t, outline=outline, holes=holes, parts=parts), open(dst, 'w'), indent=0)
print('%s: %d outline pts, %d holes, %d parts, thickness %.2f mm -> %s' % (name, len(outline), len(holes), len(parts), t, dst))
