"""Annotated placement picture: board plot + block labels. overview.py -> placement.png / placement.pdf"""
import subprocess, os, tempfile, pymupdf
H = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(H, "../kicad/YIG_Ising_RingRF.kicad_pcb"); R = os.path.join(H, ".."); T = os.path.join(tempfile.mkdtemp(), "plot.pdf")
K = r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe"
subprocess.run([K, "pcb", "export", "pdf", "--mode-single", "-l", "F.Cu,F.Mask,F.Silkscreen,Edge.Cuts", "--drill-shape-opt", "2", "-o", T, B], check=True, capture_output=True)
k = 72/25.4; src = pymupdf.open(T); M, TOP, BOT = 8, 18, 18; W, Hh = 124, 78
d = pymupdf.open(); p = d.new_page(width=(W+2*M)*k, height=(Hh+TOP+BOT)*k)
p.show_pdf_page(pymupdf.Rect(M*k, TOP*k, (M+W)*k, (TOP+Hh)*k), src, 0, clip=pymupdf.Rect(0, 0, W*k, Hh*k))
def txt(x, y, s, size=8, bold=False, col=(0, 0, 0)): p.insert_text((x*k, y*k), s, fontsize=size, fontname="hebo" if bold else "helv", color=col)
def tag(x1, x2, y, s, up=True, c=(.05, .25, .55)):      # bracket in board coordinates
    X1, X2, Y = (M+x1)*k, (M+x2)*k, (TOP+y)*k; h = 1.2*k*(1 if up else -1)
    w = pymupdf.get_text_length(s, "hebo", 5.2); cx = (X1+X2)/2
    p.draw_line((X1, Y), (X2, Y), color=(1, 1, 1), width=3); p.draw_line((X1, Y), (X2, Y), color=c, width=1.6)
    r = pymupdf.Rect(cx-w/2-3, Y-(9.5 if up else -2), cx+w/2+3, Y-(2 if up else -9.5)); p.draw_rect(r, color=c, fill=(1, 1, 1), width=.7); p.insert_text((r.x0+3, r.y1-2), s, fontsize=5.2, fontname="hebo", color=c)
txt(M, 8, "YIG Ising ring, RF board: rough placement, study A3", 11, True); txt(M, 14, "124 x 78 mm, top side. RF lines and amplifier supply stubs are drawn; supplies, gain switch lines and clock are not routed.", 5.6)
tag(8, 17, 20.2, "coupler in"); tag(20, 28.5, 23.6, "switch"); tag(31, 41, 36, "amplifier 1", False); tag(42, 52.5, 38.4, "gain setting", False); tag(54.5, 65, 35, "amplifier 2", False); tag(68.2, 74, 19, "pump combiner"); tag(75, 89, 40, "phase-sensitive amp", False); tag(91.5, 98, 30.8, "low-pass"); tag(98.8, 108.5, 27.4, "coupler out")
c = (.55, .2, 0); tag(74.5, 86, 50.5, "pump filter", c=c); tag(88, 97, 63.6, "pump amplifier", False, c); tag(98.5, 108, 50.5, "pump filter", c=c); tag(108.6, 115.5, 60, "doubler", False, c)
tag(7, 22, 63, "clock buffer", False, (.3, .3, .3)); tag(34, 56, 74.2, "supplies 5 V / 3.3 V", False, (.3, .3, .3))
y = TOP+Hh+5
for s in ("RF line: 0.50 mm wide, 0.35 mm to ground, on 0.254 mm RO4350B = 50 ohm (calculated). Inner ground cut away under the six SMA centre pads.",
          "Blue: 3.125 GHz ring. Brown: 6.25 GHz pump, then up into the combiner. Small dots: ground vias. Wide pale lines: landing strips for shield walls.",
          "Checks: 0 rule errors, board matches schematic, 53 supply and control connections still open. Not built, not measured."): txt(M, y, s, 5.6); y += 4
d.save(os.path.join(R, "YIG_Ising_RingRF_placement.pdf")); p.get_pixmap(dpi=230).save(os.path.join(R, "YIG_Ising_RingRF_placement.png")); src.close()
