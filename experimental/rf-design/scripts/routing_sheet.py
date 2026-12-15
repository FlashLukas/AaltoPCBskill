"""Routing sheet: supply, control and clock lines by layer, drawn from the board file. KiCad's python -> routing.json, then plain python -> PNG/PDF."""
import sys, os, json
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); J = os.path.join(R, "scripts", "routing.json")
if "pymupdf" not in sys.argv:
    import pcbnew as pn
    b = pn.LoadBoard(os.path.join(R, "kicad", "YIG_Ising_RingRF.kicad_pcb")); m = pn.ToMM; P = lambda v: (round(m(v.x), 3), round(m(v.y), 3)); T, V, A = [], [], []
    for t in b.GetTracks():
        n = t.GetNetname()
        if t.GetClass() == "PCB_VIA": V.append((n, *P(t.GetPosition()), m(t.GetWidth(pn.F_Cu)))); continue
        pts = [P(t.GetStart()), P(t.GetEnd())] if t.GetClass() != "PCB_ARC" else [P(t.GetStart()), P(t.GetMid()), P(t.GetEnd())]
        T.append((n, b.GetLayerName(t.GetLayer()), m(t.GetWidth()), pts))
    for f in b.GetFootprints():
        for p in f.Pads():
            bb = p.GetBoundingBox(); A.append((p.GetNetname(), m(bb.GetLeft()), m(bb.GetTop()), m(bb.GetRight()), m(bb.GetBottom()), p.GetAttribute() == pn.PAD_ATTRIB_PTH))
    L = [(f.GetReference(), *P(f.GetPosition())) for f in b.GetFootprints()]
    json.dump(dict(T=T, V=V, A=A, L=L), open(J, "w")); sys.exit()
import pymupdf
D = json.load(open(J)); k = 72/25.4; d = pymupdf.open(); W, H, M = 124, 78, 8; G = 15
pg = d.new_page(width=(W+2*M)*k, height=(3*(H+G)+20)*k); COL = {"+5V": (.85, .1, .1), "+3.3V": (.1, .35, .85), "Net-(D1-A)": (.6, .3, .05)}
def col(n): return COL.get(n, (.5, .1, .6) if "ATT" in n or "U4-" in n else (.05, .5, .25))
pg.insert_text((M*k, 8*k), "YIG Ising ring, RF board: supply and control lines by layer", fontsize=11, fontname="hebo")
for i, (lay, ttl) in enumerate((("F.Cu", "Layer 1, top: local connections. RF lines in grey"), ("In2.Cu", "Layer 3: one 5 V branch per amplifier, gain switch, switch clock"), ("B.Cu", "Layer 4, bottom (seen from the top): 3.3 V and gain switch"))):
    oy = 14+G*.6+i*(H+G); q = lambda x, y: pymupdf.Point((M+x)*k, (oy+y)*k)
    pg.insert_text((M*k, (oy-2)*k), ttl, fontsize=7.5, fontname="hebo"); pg.draw_rect(pymupdf.Rect(q(0, 0), q(W, H)), color=(.4, .4, .4), width=.6, fill=(.985, .985, .97))
    for n, x0, y0, x1, y1, th in D["A"]:
        if th or lay == "F.Cu": pg.draw_rect(pymupdf.Rect(q(max(x0, 0), y0), q(min(x1, W), y1)), color=None, fill=(.84, .84, .84))
        elif n and n != "GND": pg.draw_rect(pymupdf.Rect(q(max(x0, 0), y0), q(min(x1, W), y1)), color=None, fill=(.93, .93, .93))
    dc = {t[0] for t in D["T"] if t[0] in COL} | {t[0] for t in D["T"] if "ATT" in t[0] or any(s in t[0] for s in ("D1-K", "D2-A", "J4-In", "R8-", "R9-", "U2-CTRL", "U4-16", "U4-N", "U11-SET"))}
    for n, l, w, pts in sorted(D["T"], key=lambda t: t[0] in dc):
        if l != lay: continue
        c = col(n) if n in dc else (.6, .6, .6); s = pg.new_shape(); s.draw_bezier(q(*pts[0]), q(*pts[1]), q(*pts[1]), q(*pts[2])) if len(pts) == 3 else s.draw_line(q(*pts[0]), q(*pts[1])); s.finish(color=c, width=w*k, lineCap=1, closePath=False); s.commit()
    for n, x, y, w in D["V"]:
        if n in dc: pg.draw_circle(q(x, y), w/2*k, color=None, fill=(0, 0, 0)); pg.draw_circle(q(x, y), w/4*k, color=None, fill=(1, 1, 1))
    for r, x, y in D["L"]:
        if r[0] in "UJ" or r[:2] in ("FB", "SW", "RN"): pg.insert_text(q(min(max(x, 1), W-5)+.9, y-1.2), r, fontsize=5, fontname="hebo", color=(.15, .15, .15))
y = 3*(H+G)+15; x = M
for c, s in ((COL["+5V"], "5 V"), (COL["+3.3V"], "3.3 V"), (COL["Net-(D1-A)"], "input 6.5 to 9 V"), ((.5, .1, .6), "gain switch"), ((.05, .5, .25), "clock and other")):
    pg.draw_line((x*k, y*k), ((x+6)*k, y*k), color=c, width=3); pg.insert_text(((x+7.5)*k, (y+1)*k), s, fontsize=7); x += 11+len(s)*1.25+2
d.save(os.path.join(R, "YIG_Ising_RingRF_routing.pdf")); pg.get_pixmap(dpi=170).save(os.path.join(R, "YIG_Ising_RingRF_routing.png"))
