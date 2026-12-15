"""Land patterns of the Mini-Circuits parts (case-style sheets read 15 Dec 2026, dimensions in mm). Top view, pin 1 as in the datasheet."""
import os, uuid, sys
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kicad", "YIG_Ising_RingRF.pretty"); os.makedirs(OUT, exist_ok=True)
u = lambda s: uuid.uuid5(uuid.UUID("6f1d2c1e-0000-4000-8000-000000000002"), s)
def pad(n, x, y, w, h, kind="rect"): return (n, x, y, w, h)
def quad(per, pitch, c, w, l):                   # QFN pads, counter-clockwise from top left; w across, l along
    o = [(i-(per-1)/2)*pitch for i in range(per)]; P = []
    P += [(-c, v, l, w) for v in o] + [(v, c, w, l) for v in o] + [(c, -v, l, w) for v in o] + [(-v, -c, w, l) for v in o]
    return [(i+1, *p) for i, p in enumerate(P)]
def viagrid(n, nx, ny, px, py): return [(n, (i-(nx-1)/2)*px, (j-(ny-1)/2)*py) for i in range(nx) for j in range(ny)]
FP = {}
FP["DQ1225"] = dict(body=(3, 3), desc="PMA3, 12-pad 3x3 mm, PL-456", pads=quad(3, 0.51, 1.36, 0.25, 0.51) + [(13, 0, 0, 1.52, 1.52)], vias=viagrid(13, 2, 3, 0.75, 0.5))
FP["DG1847"] = dict(body=(4, 4), desc="24-pad 4x4 mm, PL-442 / PL-476", pads=quad(6, 0.5, 1.855, 0.31, 0.51) + [(25, 0, 0, 2.59, 2.59)], vias=viagrid(25, 4, 4, 0.65, 0.65))
FP["DG983-2"] = dict(body=(4, 4), desc="DAT-31R5A, 20-pad 4x4 mm, PL-180", pads=quad(5, 0.5, 1.845, 0.25, 0.81) + [(21, 0, 0, 2.06, 2.06)], vias=viagrid(21, 3, 3, 0.65, 0.65))
row = [-0.975, -0.325, 0.325, 0.975]
FP["DL805"] = dict(body=(3.25, 3.25), desc="M3SWA, 8-pad 3.25 mm, PL-120A", pads=[(i+1, x, 1.625, 0.33, 0.76) for i, x in enumerate(row)] + [(5+i, -x, -1.625, 0.33, 0.76) for i, x in enumerate(row)]
    + [(9, 0, 0, 2.13, 1.22), (9, -1.535, 0, 0.94, 0.51), (9, 1.535, 0, 0.94, 0.51)], vias=viagrid(9, 3, 2, 0.75, 0.6))
FP["MC1630"] = dict(body=(2, 2), desc="YAT-A, 6-pad 2x2 mm, PL-586", pads=[(i+1, x, 0.95, 0.30, 0.80) for i, x in enumerate((-.65, 0, .65))] + [(4+i, x, -0.95, 0.30, 0.80) for i, x in enumerate((.65, 0, -.65))]
    + [(7, 0, 0, 1.25, 0.65)], vias=viagrid(7, 2, 1, 0.6, 0))
r5 = [-2.54, -1.27, 0, 1.27, 2.54]
FP["DZ944"] = dict(body=(7.62, 6.35), desc="BDCA1, 10-pad ceramic, PL-004", pads=[(i+1, x, 2.68, 0.76, 2.16) for i, x in enumerate(r5)] + [(6+i, -x, -2.68, 0.76, 2.16) for i, x in enumerate(r5)], vias=[])
for n, f in FP.items():
    bx, by = f["body"][0]/2, f["body"][1]/2; o = [f'(footprint "{n}" (version 20241229) (generator "make_fp") (layer "F.Cu") (descr "{f["desc"]}") (attr smd)']
    mx = max(abs(p[1])+p[3]/2 for p in f["pads"]); my = max(abs(p[2])+p[4]/2 for p in f["pads"]); cx, cy = max(mx, bx)+.25, max(my, by)+.25
    for k, v, y, l in (("Reference", "REF**", -cy-.8, "F.SilkS"), ("Value", n, cy+.8, "F.Fab")):
        o.append(f'(property "{k}" "{v}" (at 0 {y:.2f} 0) (layer "{l}") (uuid "{u(n+k)}") (effects (font (size 0.8 0.8) (thickness 0.12))))')
    def rect(x, y, l, w): o.append(f'(fp_rect (start {-x:.3f} {-y:.3f}) (end {x:.3f} {y:.3f}) (stroke (width {w}) (type solid)) (fill no) (layer "{l}") (uuid "{u(n+l)}"))')
    rect(cx, cy, "F.CrtYd", 0.05); rect(bx, by, "F.Fab", 0.1)
    p1 = f["pads"][0]; dx, dy = (-mx-.45, p1[2]) if abs(p1[1]) > abs(p1[2]) else (p1[1]-.45-p1[3]/2 if n != "DZ944" else p1[1]-.9, my+.1)
    o.append(f'(fp_circle (center {dx:.3f} {dy:.3f}) (end {dx+.12:.3f} {dy:.3f}) (stroke (width 0.12) (type solid)) (fill yes) (layer "F.SilkS") (uuid "{u(n+"dot")}"))')
    for i, (k, x, y, w, h) in enumerate(f["pads"]):
        big = w*h > 1.6 and n != "DZ944"
        o.append(f'(pad "{k}" smd {"rect" if big else "roundrect"} (at {x:.3f} {y:.3f}) (size {w} {h}) (layers "F.Cu" "F.Mask"{"" if big else " \"F.Paste\""}){"" if big else " (roundrect_rratio 0.1)"} (uuid "{u(n+"p"+str(i))}"))')
        if big:                                  # paste in windows, about 60 % of the paddle
            s = 2; pw, ph = w/s*.78, h/s*.78
            for a in range(s):
                for b in range(s): o.append(f'(pad "" smd rect (at {x+(a-.5)*w/s:.3f} {y+(b-.5)*h/s:.3f}) (size {pw:.3f} {ph:.3f}) (layers "F.Paste") (uuid "{u(n+f"q{i}{a}{b}")}"))')
    for i, (k, x, y) in enumerate(f["vias"]):
        o.append(f'(pad "{k}" thru_hole circle (at {x:.3f} {y:.3f}) (size 0.45 0.45) (drill 0.25) (layers "*.Cu") (zone_connect 2) (uuid "{u(n+"v"+str(i))}"))')
    o.append("(embedded_fonts no))"); open(os.path.join(OUT, n + ".kicad_mod"), "w", encoding="utf8", newline="\n").write("\n".join(o))
print(len(FP), "footprints:", ", ".join(f"{k} {len(v['pads'])} pads" for k, v in FP.items()))
