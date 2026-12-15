"""Distances on the finished board file (KiCad's python)."""
import sys, os, math, re, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pcbnew as pn
from place import RF, RAILS, LW, GAP
from design import PARTS
b = pn.LoadBoard(sys.argv[1]); mm = pn.ToMM; F = {f.GetReference(): f for f in b.GetFootprints()}
def pads(r, n=None, net=None): return [p for p in F[r].Pads() if (n is None or p.GetNumber() == str(n)) and (net is None or p.GetNetname() == net)]
def gap(p, q):
    A, B = p.GetBoundingBox(), q.GetBoundingBox()
    dx = max(A.GetLeft()-B.GetRight(), B.GetLeft()-A.GetRight(), 0); dy = max(A.GetTop()-B.GetBottom(), B.GetTop()-A.GetBottom(), 0); return math.hypot(mm(dx), mm(dy))
def rp(r1, r2): return min((gap(p, q) for p in F[r1].Pads() for q in F[r2].Pads() if p.GetNetname() == q.GetNetname() and p.GetNetname() not in ("", "GND")), default=None)
print("Amplifier supply: pad to pad, mm (same net)")
for u, (n, ch, c1, c2, c3, fb) in zip(("U3", "U5", "U7", "U13"), RAILS):
    print(f"  {u}: output to choke {ch} {rp(u, ch):.2f}; choke to {c1} {rp(ch, c1):.2f}, {c2} {rp(ch, c2):.2f}, {c3} {rp(ch, c3):.2f}")
print("Input shunt inductor to amplifier pin: " + ", ".join(f"{l} {rp(l, u):.2f}" for l, u in (("L1","U3"),("L3","U5"),("L5","U7"),("L7","U13"))))
print("Decoupling of the other chips, nearest same-net pad:")
for u, cs in (("U2", ("C18",)), ("U4", ("C8","C9")), ("U10", ("C19",)), ("U11", ("C20","C32","C21","C22","C23","C24")), ("U12", ("C25","C26"))):
    print(f"  {u}: " + ", ".join(f"{c} {rp(u, c) if rp(u, c) is None else round(rp(u, c), 2)}" for c in cs))
# RF nets complete?
con = b.GetConnectivity(); con.Build(b); bad = []; rfn = set()
for n, pts in RF:
    N = [p.GetNetname() for p in pads(pts[0][1], pts[0][2])][0]; rfn.add(N)
t = open(os.path.join(HERE, "..", "drc.rpt"), encoding="utf8").read(); op = t.split("[unconnected_items]")[1:]; nets = collections.Counter(re.search(r"\[([^\]]+)\] of|\[([^\]]+)\]", x).group(0) for x in op)
left = [m for x in op for m in re.findall(r"\[([^\]]+)\] of", x)[:1]]; c = collections.Counter(left)
print("RF nets with an open connection:", sorted(set(left) & rfn) or "none"); print("open DC connections per net:", dict(c.most_common()))
# actual ground gap beside the RF lines
z = [z for z in b.Zones() if z.GetLayer() == pn.F_Cu and not z.GetIsRuleArea()][0].GetFilledPolysList(pn.F_Cu); g = collections.Counter()
for t in b.GetTracks():
    if t.GetClass() == "PCB_TRACK" and t.GetNetname() in rfn and mm(t.GetWidth()) > .45 and mm(t.GetLength()) > 1.5:
        s = pn.SEG(t.GetStart(), t.GetEnd()); m = t.GetStart()+(t.GetEnd()-t.GetStart())/2 if False else pn.VECTOR2I((t.GetStart().x+t.GetEnd().x)//2, (t.GetStart().y+t.GetEnd().y)//2)
        g[round(mm(int(math.sqrt(z.SquaredDistance(m, False))))-LW/2, 2)] += 1
print("gap from line edge to ground at line centres, mm: count", dict(sorted(g.items())))
V = [v for v in b.GetTracks() if v.GetClass() == "PCB_VIA"]; w = []
for t in b.GetTracks():
    if t.GetClass() == "PCB_TRACK" and t.GetNetname() in rfn and mm(t.GetLength()) > 3:
        k = int(mm(t.GetLength())); a0, a1 = t.GetStart(), t.GetEnd()
        for i in range(k+1):
            x, y = mm(a0.x)+(mm(a1.x)-mm(a0.x))*i/k, mm(a0.y)+(mm(a1.y)-mm(a0.y))*i/k
            w.append((min(math.hypot(mm(v.GetPosition().x)-x, mm(v.GetPosition().y)-y) for v in V), t.GetNetname(), round(x,1), round(y,1)))
w.sort(reverse=True); print("farthest ground via from a line, mm:", w[:4])
