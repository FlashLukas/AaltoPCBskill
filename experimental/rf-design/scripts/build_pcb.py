"""design.py + place.py -> KiCad board: rough placement, RF lines drawn, other nets as ratsnest. Run with KiCad's python."""
import os, sys, math, uuid, re
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pcbnew as pn
from design import PARTS, PROJECT, NC, NC_INTERNAL, nets
from place import *
KF = r"C:\Program Files\KiCad\10.0\share\kicad\footprints"; KD = os.path.join(HERE, "..", "kicad"); OUT = os.path.join(KD, PROJECT + ".kicad_pcb")
NS = uuid.UUID("6f1d2c1e-0000-4000-8000-000000000001"); uid = lambda s: str(uuid.uuid5(NS, s))
mm = pn.FromMM; V = lambda x, y: pn.VECTOR2I(mm(x), mm(y)); KEEP = []
b = pn.BOARD(); b.SetCopperLayerCount(4); b.GetDesignSettings().SetBoardThickness(mm(1.6))
net, by = {}, {}                                 # net names as KiCad's schematic netlist has them
t = open(os.path.join(HERE, "..", "net.net"), encoding="utf8").read(); t = t[t.index("(nets"):]
for blk in re.split(r'\(net\s+\(code', t)[1:]:
    nm = re.search(r'\(name "([^"]*)"', blk).group(1); N = pn.NETINFO_ITEM(b, nm); b.Add(N); KEEP.append(N)
    for r, p in re.findall(r'\(node\s+\(ref "([^"]+)"\)\s+\(pin "([^"]+)"', blk): by[(r, p)] = N
for n, m in nets().items(): net[n] = by[next(iter(m))]
fps = {}
for r, p in PARTS.items():
    lib, name = p["fp"].split(":"); path = os.path.join(KD, "YIG_Ising_RingRF.pretty") if lib == PROJECT else os.path.join(KF, lib + ".pretty")
    f = pn.FootprintLoad(path, name); assert f, p["fp"]
    b.Add(f); f.SetFPID(pn.LIB_ID(lib, name)); f.SetReference(r); f.SetValue(p["value"]); f.SetPath(pn.KIID_PATH("/" + uid(r)))
    x, y, a = P[r]; f.SetPosition(V(x, y)); f.SetOrientationDegrees(a)
    for pad in f.Pads():
        N = by.get((r, pad.GetNumber()))
        if N: pad.SetNet(N)
    for k, v in (("MPN", p["mpn"]), ("Distributor", p["dist"]), ("Order no.", p["order"]), ("Land pattern", p["land"])):
        if v: f.SetField(k, v); f.GetField(k).SetVisible(False)
    f.Value().SetVisible(False); t = f.Reference(); t.SetTextSize(V(.7, .7)); t.SetTextThickness(mm(.11)); fps[r] = f
    if r in TEXT: t.SetPosition(V(x+TEXT[r][0], y+TEXT[r][1])); t.SetTextAngleDegrees(TEXT[r][2]); t.SetKeepUpright(False); KEEP.append(f)
def padxy(r, n):
    c = [q for q in fps[r].Pads() if q.GetNumber() == n]; c = max(c, key=lambda q: q.GetSize().x*q.GetSize().y if q.GetAttribute() == pn.PAD_ATTRIB_SMD else 0)
    q = c.GetPosition(); return pn.ToMM(q.x), pn.ToMM(q.y), c
def track(p, q, w, n, layer=pn.F_Cu):
    if math.dist(p, q) < 1e-4: return
    t = pn.PCB_TRACK(b); t.SetStart(V(*p)); t.SetEnd(V(*q)); t.SetWidth(mm(w)); t.SetLayer(layer); t.SetNet(net[n]); b.Add(t); KEEP.append(t)
LENGTH, SEG, BENDS = {}, [], []
def route(s, n):
    """Polyline with every corner as a true arc; returns its length."""
    s = [p for i, p in enumerate(s) if i == 0 or math.dist(p, s[i-1]) > 1e-3]
    L, cur = 0, s[0]
    cut = []                                      # arc tangent length at each corner, limited by the neighbouring segments
    for i in range(1, len(s)-1):
        a, p, c = s[i-1], s[i], s[i+1]; u = ((p[0]-a[0])/math.dist(a, p), (p[1]-a[1])/math.dist(a, p)); w = ((c[0]-p[0])/math.dist(p, c), (c[1]-p[1])/math.dist(p, c))
        t = math.atan2(u[0]*w[1]-u[1]*w[0], u[0]*w[0]+u[1]*w[1])
        room = min(math.dist(a, p)*(1 if i == 1 else .5), math.dist(p, c)*(1 if i == len(s)-2 else .5))*.999
        cut.append((u, w, t, min(RBEND*abs(math.tan(t/2)), room)))
    for (u, w, t, k), p in zip(cut, s[1:-1]):
        if abs(t) < 1e-3: continue
        R = k/abs(math.tan(t/2)); BENDS.append((round(math.degrees(abs(t))), round(R, 2), n))
        p0, p1 = (p[0]-u[0]*k, p[1]-u[1]*k), (p[0]+w[0]*k, p[1]+w[1]*k); sg = math.copysign(1, t)
        cx, cy = p0[0]-u[1]*R*sg, p0[1]+u[0]*R*sg
        at = lambda f: (cx+(p0[0]-cx)*math.cos(t*f)-(p0[1]-cy)*math.sin(t*f), cy+(p0[0]-cx)*math.sin(t*f)+(p0[1]-cy)*math.cos(t*f))
        if math.dist(cur, p0) < .01: p0 = cur
        track(cur, p0, LW, n); SEG.append((cur, p0, n)); L += math.dist(cur, p0)
        A = pn.PCB_ARC(b); A.SetStart(V(*p0)); A.SetMid(V(*at(.5))); A.SetEnd(V(*p1)); A.SetWidth(mm(LW)); A.SetLayer(pn.F_Cu); A.SetNet(net[n]); b.Add(A); KEEP.append(A)
        q = [at(i/6) for i in range(7)]; SEG.extend((x, y, n) for x, y in zip(q, q[1:])); L += R*abs(t); cur = p1
    track(cur, s[-1], LW, n); SEG.append((cur, s[-1], n)); return L + math.dist(cur, s[-1])
for n, pts in RF:
    q = []
    for p in pts: q.append(padxy(p[1], p[2])[:2] if p[0] == "pad" else p)
    # short vertical offsets between two pads become 45 degree bends in the middle
    s = [q[0]]
    for p in q[1:]:
        o = s[-1]; dx, dy = p[0]-o[0], p[1]-o[1]
        if abs(dx) > 1e-3 and abs(dy) > 1e-3 and abs(abs(dx)-abs(dy)) > 1e-3:
            m, g = min(abs(dx), abs(dy)), math.copysign
            R, L = 1.55, abs(dx); th = math.acos(max(-1, 1-abs(dy)/(2*R))); Ls = 2*R*math.sin(th)
            if L > abs(dy) and Ls+.05 < L:        # S curve of two arcs, away from a fine-pitch pad
                e0, e1 = (w[0] == "pad" and w[1] in NECK for w in (pts[0], pts[-1])); x0 = L-Ls-.03 if e0 and not e1 else .03 if e1 and not e0 else (L-Ls)/2; t = R*math.tan(th/2)
                s += [(o[0]+g(x0+t, dx), o[1]), (o[0]+g(x0+Ls-t, dx), p[1])]
            elif abs(dx) > abs(dy): k = (abs(dx)-m)/2; s += [(o[0]+g(k,dx), o[1]), (o[0]+g(k+m,dx), p[1])]
            else: k = (abs(dy)-m)/2; s += [(o[0], o[1]+g(k,dy)), (p[0], o[1]+g(k+m,dy))]
        s.append(p)
    def neck(pt, nxt):                           # fine-pitch pads: line narrows to the pad width for 0.75 mm
        if pt[0] != "pad" or pt[1] not in NECK: return None
        x, y, c = padxy(pt[1], pt[2]); w = min(pn.ToMM(c.GetSize().x), pn.ToMM(c.GetSize().y)); d = math.dist((x, y), nxt); L = min(0.8, d*.6)
        return (x+(nxt[0]-x)*L/d, y+(nxt[1]-y)*L/d), min(w, LW)
    k0, k1 = neck(pts[0], s[1]), neck(pts[-1], s[-2])
    if k0: track(s[0], k0[0], k0[1], n); s[0] = k0[0]
    if k1: track(k1[0], s[-1], k1[1], n); s[-1] = k1[0]
    LENGTH[n] = route(s, n) + sum(math.dist(*k) for k in ((q[0], s[0]), (s[-1], q[-1])))
for n, ch, c1, c2, c3, fb in RAILS:              # choke, 10 pF, 10 nF, 4.7 uF, bead on one short rail
    q = {r: next((pn.ToMM(p.GetPosition().x), pn.ToMM(p.GetPosition().y)) for p in fps[r].Pads() if p.GetNetCode() == net[n].GetNetCode()) for r in (ch, c1, c2, c3, fb)}
    x = q[ch][0]; track(q[ch], (x, q[c3][1]), .4, n)
    for r in (c1, c2, c3, fb): track((x, q[r][1]), q[r], .4, n)
for n, l, y in STUBS: q = padxy(l, "1"); track((q[0], y), q[:2], .3, n)
# supply, gain-switch and clock lines
import routes
LAY = {"F": pn.F_Cu, "I": pn.In2_Cu, "B": pn.B_Cu}; DC, DCV = [], []
for n, l, w, pts in routes.TR:
    q = [padxy(p[0], str(p[1]))[:2] if isinstance(p[0], str) else p for p in pts]
    for p0, p1 in zip(q, q[1:]): track(p0, p1, w, n, LAY[l]); DC.append((p0, p1, w))
for n, x, y, dia, dr in routes.VI:
    v = pn.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetDrill(mm(dr)); v.SetWidth(mm(dia)); v.SetNet(net[n]); b.Add(v); KEEP.append(v); DCV.append((x, y, dia/2))
# every ground pin of a chip with a paddle goes straight to the paddle
for r in ("U2","U3","U4","U5","U6","U7","U9","U13","AT1","AT2","AT3","AT4"):
    box = lambda p: [pn.ToMM(v) for v in (lambda q: (q.GetLeft(), q.GetTop(), q.GetRight(), q.GetBottom()))(p.GetBoundingBox())]
    g = [p for p in fps[r].Pads() if p.GetNetname() == "GND"]; area = lambda p: p.GetSize().x*p.GetSize().y; ep = max(g, key=area); e = box(ep)
    for p in g:
        if p.GetNumber() == ep.GetNumber() or area(p) > .6*area(ep): continue
        x0, y0, x1, y1 = box(p); cx, cy = (x0+x1)/2, (y0+y1)/2; wd = round(min(x1-x0, y1-y0)-.03, 2)
        if x1-x0 > y1-y0 and e[1]+wd/2 <= cy <= e[3]-wd/2: track((cx, cy), (e[0]+.15 if cx < e[0] else e[2]-.15, cy), wd, "GND")
        elif y1-y0 > x1-x0 and e[0]+wd/2 <= cx <= e[2]-wd/2: track((cx, cy), (cx, e[1]+.15 if cy < e[1] else e[3]-.15), wd, "GND")
# outline, holes
r = pn.PCB_SHAPE(b, pn.SHAPE_T_RECT); r.SetStart(V(0, 0)); r.SetEnd(V(W, H)); r.SetLayer(pn.Edge_Cuts); r.SetWidth(mm(.1)); b.Add(r); KEEP.append(r)
for i, (x, y) in enumerate(HOLES):
    f = pn.FootprintLoad(os.path.join(KF, "MountingHole.pretty"), "MountingHole_3.2mm_M3_Pad_Via"); b.Add(f); f.SetFPID(pn.LIB_ID("MountingHole", "MountingHole_3.2mm_M3_Pad_Via"))
    f.SetReference(f"H{i+1}"); f.SetPosition(V(x, y)); f.Value().SetVisible(False); f.Reference().SetVisible(False); f.SetBoardOnly(True) if hasattr(f, "SetBoardOnly") else None
    for pad in f.Pads(): pad.SetNet(net["GND"])
    KEEP.append(f)
# ground vias: fences along the RF lines and between stages
obst = []                                        # (x1,y1,x2,y2, net) boxes of pads
for f in b.GetFootprints():
    for pad in f.Pads():
        bb = pad.GetBoundingBox(); obst.append((pn.ToMM(bb.GetLeft()), pn.ToMM(bb.GetTop()), pn.ToMM(bb.GetRight()), pn.ToMM(bb.GetBottom()), pad.GetNetname()))
for t0 in KEEP:
    if isinstance(t0, pn.PCB_TRACK) and not isinstance(t0, pn.PCB_VIA) and t0.GetLayer() == pn.F_Cu and abs(t0.GetWidth()-mm(.4)) < 2:
        p0, p1 = t0.GetStart(), t0.GetEnd(); xs, ys = sorted((pn.ToMM(p0.x), pn.ToMM(p1.x))), sorted((pn.ToMM(p0.y), pn.ToMM(p1.y)))
        obst.append((xs[0]-.2, ys[0]-.2, xs[1]+.2, ys[1]+.2, "rail"))
def segd(p, u, v):
    L2 = (v[0]-u[0])**2+(v[1]-u[1])**2; t = max(0, min(1, ((p[0]-u[0])*(v[0]-u[0])+(p[1]-u[1])*(v[1]-u[1]))/L2)) if L2 else 0
    return math.dist(p, (u[0]+t*(v[0]-u[0]), u[1]+t*(v[1]-u[1])))
VIAS = []
def via(x, y, apart=0.95):
    if not (1.0 < x < W-1.0 and 1.0 < y < H-1.0): return
    if any(math.dist((x, y), v) < apart for v in VIAS): return
    for a0, b0, a1, b1, n in obst:
        m = .25 + (.22 if n != "GND" else .12)
        if a0-m < x < a1+m and b0-m < y < b1+m: return
    if any(segd((x, y), u, v) < LW/2+GAP+.25 for u, v, _ in SEG): return
    if any(math.dist((x, y), h) < 3.6 for h in HOLES): return
    if any(segd((x, y), u, v) < w/2+.2+.25+.001 for u, v, w in DC if u != v): return
    if any(math.dist((x, y), q[:2]) < q[2]+.2+.25+.005 for q in DCV): return
    v = pn.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetDrill(mm(.25)); v.SetWidth(mm(.5)); v.SetNet(net["GND"]); b.Add(v); KEEP.append(v); VIAS.append((x, y)); return True
x0, x1, y0, y1 = routes.STRIP; got = [(x0+i*.05, y0+j*.05) for i in range(int((x1-x0)/.05)+1) for j in range(int((y1-y0)/.05)+1) if via(x0+i*.05, y0+j*.05, apart=.9)]
print("vias between the switch outputs:", [tuple(round(c, 2) for c in q) for q in got]); assert got
for x, y in routes.EXTRA: assert next((True for dx, dy in sorted(((i*.06, j*.06) for i in range(-9, 10) for j in range(-9, 10)), key=lambda q: math.hypot(*q)) if via(x+dx, y+dy, apart=.6)), 0), (x, y)
for x, y in routes.CROSS:                          # ground vias tight beside lines that pass below an RF line
    for dx in (-.61, .61):
        for dy in (-.9, .9): via(x+dx, y+dy, apart=.5)
for f in b.GetFootprints():                       # two ground vias at every grounded two-pin part
    ps = [p for p in f.Pads() if p.GetNetname()]
    if len(ps) != 2 or f.GetReference()[0] not in "CLR": continue
    for p in ps:
        if p.GetNetname() != "GND": continue
        bb = p.GetBoundingBox(); x0, x1, y0, y1 = (pn.ToMM(v) for v in (bb.GetLeft(), bb.GetRight(), bb.GetTop(), bb.GetBottom())); m = .39; got = 0
        o = next(q for q in ps if q is not p).GetPosition(); ox, oy = pn.ToMM(o.x), pn.ToMM(o.y); cx, cy = (x0+x1)/2, (y0+y1)/2
        c = [(x, y) for x in (x0-m, x0+.1, cx, x1-.1, x1+m) for y in (y0-m, y0+.1, cy, y1-.1, y1+m) if not (x0 < x < x1 and y0 < y < y1)]
        for q in sorted(c, key=lambda q: -math.dist(q, (ox, oy))):
            if got < 2 and via(*q, apart=.62): got += 1
NETSEG = {}
for u, v, n in SEG:
    if math.dist(u, v) > 1e-4: NETSEG.setdefault(n, []).append((u, v))
for n, l in NETSEG.items():                       # via rows on both sides, as close to the target pitch as the parts allow
    e = [(l[0][0][0]-(l[0][1][0]-l[0][0][0])/math.dist(*l[0])*1.2, l[0][0][1]-(l[0][1][1]-l[0][0][1])/math.dist(*l[0])*1.2)], [(l[-1][1][0]+(l[-1][1][0]-l[-1][0][0])/math.dist(*l[-1])*1.2, l[-1][1][1]+(l[-1][1][1]-l[-1][0][1])/math.dist(*l[-1])*1.2)]
    l = [(e[0][0], l[0][0])]+l+[(l[-1][1], e[1][0])]
    for sd in (1, -1):
        s0, last = 0, -9
        for u, v in l:
            L = math.dist(u, v); ux, uy = (v[0]-u[0])/L, (v[1]-u[1])/L
            for i in range(int(L/.05)+1):
                s = s0+i*.05
                if s-last < 1.0: continue
                for d in (LW/2+GAP+.3, LW/2+GAP+.5, LW/2+GAP+.8, LW/2+GAP+1.1, LW/2+GAP+1.5):
                    q = (u[0]+ux*i*.05-uy*d*sd, u[1]+uy*i*.05+ux*d*sd)
                    if any(math.dist(q, w) < .62 for w in VIAS) and min(math.dist(q, w) for w in VIAS) < .3: last = s; break
                    if via(*q, apart=.62): last = s; break
            s0 += L
for r in ("J1","J2","J3","J4","J5","J6"):           # ground beside the launch pads
    x, y, _ = padxy(r, "1")
    for dx in (-1.4, -.4, .6, 1.6, 2.6): via(x+(dx if x < W/2 else -dx), y-1.55); via(x+(dx if x < W/2 else -dx), y+1.55)
for x1, y1, x2, y2 in FENCES:
    L = math.dist((x1, y1), (x2, y2)); k = max(1, round(L/1.2))
    for i in range(k+1): via(x1+(x2-x1)*i/k, y1+(y2-y1)*i/k)
for i in range(int(W/5)):
    for j in range(int(H/5)): via(2.5+i*5, 2.5+j*5)
# launch: L2 and L3 removed under the connector signal pads
for r in ("J1","J2","J3","J4","J5","J6"):
    x, y, c = padxy(r, "1"); z = pn.ZONE(b); z.SetIsRuleArea(True); z.SetDoNotAllowZoneFills(True); z.SetDoNotAllowTracks(False); z.SetDoNotAllowVias(False); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    ls = pn.LSET(); ls.AddLayer(pn.In1_Cu); ls.AddLayer(pn.In2_Cu); z.SetLayerSet(ls); z.SetZoneName("launch " + r)
    o = z.Outline(); o.NewOutline()
    for dx, dy in ((-2.54, -1.1), (2.54, -1.1), (2.54, 1.1), (-2.54, 1.1)): o.Append(mm(x+dx), mm(y+dy))
    b.Add(z); KEEP.append(z)
for lay, nm in ((pn.F_Cu, "GND"), (pn.In1_Cu, "GND"), (pn.In2_Cu, "GND"), (pn.B_Cu, "GND")):
    z = pn.ZONE(b); z.SetLayer(lay); z.SetNet(net[nm]); z.SetLocalClearance(mm({pn.F_Cu: GAP, pn.In1_Cu: .2}.get(lay, .25))); z.SetMinThickness(mm(.2)); z.SetThermalReliefGap(mm(.25)); z.SetThermalReliefSpokeWidth(mm(.3))
    z.SetPadConnection(pn.ZONE_CONNECTION_FULL if lay == pn.F_Cu else pn.ZONE_CONNECTION_THERMAL); z.SetIslandRemovalMode(pn.ISLAND_REMOVAL_MODE_ALWAYS)
    o = z.Outline(); o.NewOutline()
    for x, y in ((.3, .3), (W-.3, .3), (W-.3, H-.3), (.3, H-.3)): o.Append(mm(x), mm(y))
    b.Add(z); KEEP.append(z)
for r in ("J1","J2","J3","J4","J5","J6"):           # SMA grounds: solid contact on both sides
    for pad in fps[r].Pads(): pad.SetLocalZoneConnection(pn.ZONE_CONNECTION_FULL)
for r in ("FL1","FL2","FL3"):                      # filter grounds solid on every layer
    for pad in fps[r].Pads(): pad.SetLocalZoneConnection(pn.ZONE_CONNECTION_FULL)
for pad in fps["J7"].Pads(): pad.SetLocalZoneConnection(pn.ZONE_CONNECTION_THERMAL)   # soldered by hand
bare = [(f.GetReference(), p.GetNumber()) for f in fps.values() for p in f.Pads() if p.GetNumber() and not p.GetNetname()]
assert not bare, ("numbered pads that the schematic does not know (pin missing in the symbol?)", bare)
for x1, y1, x2, y2 in FENCES[4:-1]:                 # solder mask open along the shield walls, 1 mm wide
    m = pn.PCB_SHAPE(b, pn.SHAPE_T_SEGMENT); m.SetStart(V(x1, y1)); m.SetEnd(V(x2, y2)); m.SetWidth(mm(1.0)); m.SetLayer(pn.F_Mask); b.Add(m); KEEP.append(m)
def text(s, x, y, sz=1.0, l=pn.F_SilkS):
    t = pn.PCB_TEXT(b); t.SetText(s); t.SetPosition(V(x, y)); t.SetTextSize(V(sz, sz)); t.SetTextThickness(mm(sz*.15)); t.SetLayer(l); b.Add(t); KEEP.append(t)
for s, r in (("RF IN","J1"),("COUPLING IN","J2"),("SPIN CLK","J4"),("RF OUT","J5"),("TAP OUT","J6"),("REF IN","J3")):
    x, y, _ = P[r]; text(s, 7.2 if x < 10 else W-7.2, y-6.4) if r != "J2" else text(s, 5.2, y-6.4, .8)
text("Polare  YIG Ising ring 3.125 GHz  A3 study", 92, 74, 1.1); text("6.5-9 V", 26.5, 62.2); text("+", 24.0, 65.4, 1.5); text("-", 29.08, 65.4, 1.5)
for i, s in enumerate(("16", "8", "4", "2", "1", "0.5")): text(s, 41.65+2.54*i, 19.1, .8)
text("dB", 57.2, 19.1, .8); text("ON = step removed", 64.5, 12.0, .8); text("all OFF = 31.5 dB", 64.5, 13.6, .8)
b.SetFileName(OUT); pn.SaveBoard(OUT, b)
t = open(OUT, encoding="utf8").read()
st = '''(stackup (layer "F.SilkS" (type "Top Silk Screen")) (layer "F.Paste" (type "Top Solder Paste")) (layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))
 (layer "F.Cu" (type "copper") (thickness 0.035)) (layer "dielectric 1" (type "core") (thickness 0.254) (material "RO4350B") (epsilon_r 3.66) (loss_tangent 0.0037))
 (layer "In1.Cu" (type "copper") (thickness 0.035)) (layer "dielectric 2" (type "prepreg") (thickness 0.93) (material "FR4") (epsilon_r 4.3) (loss_tangent 0.02))
 (layer "In2.Cu" (type "copper") (thickness 0.035)) (layer "dielectric 3" (type "core") (thickness 0.25) (material "FR4") (epsilon_r 4.3) (loss_tangent 0.02))
 (layer "B.Cu" (type "copper") (thickness 0.035)) (layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01)) (layer "B.Paste" (type "Bottom Solder Paste")) (layer "B.SilkS" (type "Bottom Silk Screen"))
 (copper_finish "ENIG") (dielectric_constraints yes))'''
if "(stackup" not in t: t = t.replace("(setup", "(setup\n" + st, 1)
open(OUT, "w", encoding="utf8", newline="\n").write(t)
import json; json.dump({"length": {k: round(v, 2) for k, v in LENGTH.items()}, "vias": len(VIAS), "bends": sorted(BENDS, reverse=True)}, open(os.path.join(HERE, "rf_lengths.json"), "w"), indent=1)
print("sharpest corners (deg, radius mm, net):", sorted(BENDS, key=lambda x: (x[1], -x[0]))[:5], "largest turn:", max(BENDS))
print(len(fps), "footprints,", len(VIAS), "ground vias, RF nets", len(RF))
