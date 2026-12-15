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
LENGTH, SEG = {}, []
for n, pts in RF:
    q = []
    for p in pts: q.append(padxy(p[1], p[2])[:2] if p[0] == "pad" else p)
    # short vertical offsets between two pads become 45 degree bends in the middle
    s = [q[0]]
    for p in q[1:]:
        o = s[-1]; dx, dy = p[0]-o[0], p[1]-o[1]
        if abs(dx) > 1e-3 and abs(dy) > 1e-3 and abs(abs(dx)-abs(dy)) > 1e-3:
            m, g = min(abs(dx), abs(dy)), math.copysign
            if abs(dx) > abs(dy): k = (abs(dx)-m)/2; s += [(o[0]+g(k,dx), o[1]), (o[0]+g(k+m,dx), p[1])]
            else: k = (abs(dy)-m)/2; s += [(o[0], o[1]+g(k,dy)), (p[0], o[1]+g(k+m,dy))]
        s.append(p)
    LENGTH[n] = sum(math.dist(u, v) for u, v in zip(s, s[1:]))
    def neck(pt, nxt):                           # fine-pitch pads: line narrows to the pad width for 0.75 mm
        if pt[0] != "pad" or pt[1] not in NECK: return None
        x, y, c = padxy(pt[1], pt[2]); w = min(pn.ToMM(c.GetSize().x), pn.ToMM(c.GetSize().y)); d = math.dist((x, y), nxt); L = min(0.8, d*.6)
        return (x+(nxt[0]-x)*L/d, y+(nxt[1]-y)*L/d), min(w, LW)
    k0, k1 = neck(pts[0], s[1]), neck(pts[-1], s[-2])
    if k0: track(s[0], k0[0], k0[1], n); s[0] = k0[0]
    if k1: track(k1[0], s[-1], k1[1], n); s[-1] = k1[0]
    for u, v in zip(s, s[1:]): track(u, v, LW, n); SEG.append((u, v, n))
for n, ch, c1, c2, c3, fb in RAILS:              # choke, 10 pF, 10 nF, 4.7 uF, bead on one short rail
    q = {r: next((pn.ToMM(p.GetPosition().x), pn.ToMM(p.GetPosition().y)) for p in fps[r].Pads() if p.GetNetCode() == net[n].GetNetCode()) for r in (ch, c1, c2, c3, fb)}
    x = q[ch][0]; track(q[ch], (x, q[c3][1]), .4, n)
    for r in (c1, c2, c3, fb): track((x, q[r][1]), q[r], .4, n)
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
    if isinstance(t0, pn.PCB_TRACK) and abs(t0.GetWidth()-mm(.4)) < 2:
        p0, p1 = t0.GetStart(), t0.GetEnd(); xs, ys = sorted((pn.ToMM(p0.x), pn.ToMM(p1.x))), sorted((pn.ToMM(p0.y), pn.ToMM(p1.y)))
        obst.append((xs[0]-.2, ys[0]-.2, xs[1]+.2, ys[1]+.2, "rail"))
def segd(p, u, v):
    L2 = (v[0]-u[0])**2+(v[1]-u[1])**2; t = max(0, min(1, ((p[0]-u[0])*(v[0]-u[0])+(p[1]-u[1])*(v[1]-u[1]))/L2)) if L2 else 0
    return math.dist(p, (u[0]+t*(v[0]-u[0]), u[1]+t*(v[1]-u[1])))
VIAS = []
def via(x, y):
    if not (1.0 < x < W-1.0 and 1.0 < y < H-1.0): return
    if any(math.dist((x, y), v) < 0.95 for v in VIAS): return
    for a0, b0, a1, b1, n in obst:
        m = .25 + (.22 if n != "GND" else .12)
        if a0-m < x < a1+m and b0-m < y < b1+m: return
    if any(segd((x, y), u, v) < LW/2+GAP+.25 for u, v, _ in SEG): return
    if any(math.dist((x, y), h) < 3.6 for h in HOLES): return
    v = pn.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetDrill(mm(.25)); v.SetWidth(mm(.5)); v.SetNet(net["GND"]); b.Add(v); KEEP.append(v); VIAS.append((x, y))
for u, v, n in SEG:
    L = math.dist(u, v)
    if L < .3: continue
    k = max(1, int(L/1.3)); d = LW/2+GAP+.45; ux, uy = (v[0]-u[0])/L, (v[1]-u[1])/L
    for i in range(k+1):
        for s in (d, -d): via(u[0]+ux*L*i/k-uy*s, u[1]+uy*L*i/k+ux*s)
for r in ("J1","J2","J3","J4","J5","J6"):           # ground beside the launch pads
    x, y, _ = padxy(r, "1")
    for dx in (-1.4, -.4, .6, 1.6, 2.6): via(x+(dx if x < W/2 else -dx), y-1.55); via(x+(dx if x < W/2 else -dx), y+1.55)
for x1, y1, x2, y2 in FENCES:
    L = math.dist((x1, y1), (x2, y2)); k = int(L/1.5)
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
    z = pn.ZONE(b); z.SetLayer(lay); z.SetNet(net[nm]); z.SetLocalClearance(mm(GAP if lay == pn.F_Cu else .25)); z.SetMinThickness(mm(.2)); z.SetThermalReliefGap(mm(.25)); z.SetThermalReliefSpokeWidth(mm(.3))
    z.SetPadConnection(pn.ZONE_CONNECTION_FULL if lay == pn.F_Cu else pn.ZONE_CONNECTION_THERMAL); z.SetIslandRemovalMode(pn.ISLAND_REMOVAL_MODE_ALWAYS)
    o = z.Outline(); o.NewOutline()
    for x, y in ((.3, .3), (W-.3, .3), (W-.3, H-.3), (.3, H-.3)): o.Append(mm(x), mm(y))
    b.Add(z); KEEP.append(z)
def text(s, x, y, sz=1.0, l=pn.F_SilkS):
    t = pn.PCB_TEXT(b); t.SetText(s); t.SetPosition(V(x, y)); t.SetTextSize(V(sz, sz)); t.SetTextThickness(mm(sz*.15)); t.SetLayer(l); b.Add(t); KEEP.append(t)
for s, r in (("RF IN","J1"),("COUPLING IN","J2"),("SPIN CLK","J4"),("RF OUT","J5"),("TAP OUT","J6"),("REF IN","J3")):
    x, y, _ = P[r]; text(s, 7.2 if x < 10 else W-7.2, y-6.4 if r != "J1" else y-6.4)
text("Polare  YIG Ising ring 3.125 GHz  A3 study", 92, 74, 1.1); text("6.5-9 V", 26.5, 63.5)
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
import json; json.dump({"length": {k: round(v, 2) for k, v in LENGTH.items()}, "vias": len(VIAS)}, open(os.path.join(HERE, "rf_lengths.json"), "w"), indent=1)
print(len(fps), "footprints,", len(VIAS), "ground vias, RF nets", len(RF))
