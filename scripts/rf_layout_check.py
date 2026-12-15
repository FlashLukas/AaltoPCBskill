"""RF layout rules checked on the board file (rules and sources: references/rf-layout.md). Only reads the board.

Run with KiCad's python, zones filled and saved:
  python rf_layout_check.py board.kicad_pcb --width 0.50 --gap 0.35 --er 3.66 --fmax 6.25 --expect 32 [--gain 49.6] [--box 24x26] [--out report.md]

RF nets are the nets with a track of --width on --layer, or those given with --nets (regular expression on the net name).
--dc names supply and control nets that happen to use the same width; --expect then still catches an RF net named there by mistake.
--er is the substrate permittivity (not the effective one), --fmax the highest frequency that matters (harmonics of a pump count).
FAIL breaks a rule, WARN needs a reason in the placement note, INFO is for the reader. Exit code 1 if any FAIL.
It does not replace a field simulation, and it cannot see the parts' own data (self-resonance, stability).
"""
import argparse, collections, math, re, sys
import pcbnew as pn

U = pn.ToMM
ap = argparse.ArgumentParser()
ap.add_argument('board'); ap.add_argument('--width', type=float, required=True); ap.add_argument('--gap', type=float, required=True)
ap.add_argument('--er', type=float, required=True); ap.add_argument('--fmax', type=float, required=True, help='GHz')
ap.add_argument('--expect', type=int, help='number of RF nets in the schematic; a line drawn at a wrong width is otherwise not recognised'); ap.add_argument('--nets'); ap.add_argument('--accept', action='append', default=[], help='X,Y,R:reason - R5 and R6 hits within R mm of X,Y become a WARN with that reason; repeat');  ap.add_argument('--dc', help='regular expression: supply and control nets, never RF even if a track has the RF width'); ap.add_argument('--layer', default='F.Cu'); ap.add_argument('--ref', default='In1.Cu'); ap.add_argument('--gnd', default='GND')
ap.add_argument('--gain', type=float, help='largest RF gain between an input and an output of the board, dB'); ap.add_argument('--isolation', type=float, default=45)
ap.add_argument('--box', action='append', default=[], help='inner size of a shield compartment, AxB mm; repeat'); ap.add_argument('--list', action='store_true', help='print every hit of R7'); ap.add_argument('--out')
a = ap.parse_args()
b = pn.LoadBoard(a.board); LAY, REF = b.GetLayerID(a.layer), b.GetLayerID(a.ref)
lam = 299.792/a.fmax/math.sqrt(a.er); W, G = a.width, a.gap
P = lambda v: (U(v.x), U(v.y)); dist = math.dist
trk = collections.defaultdict(list); gv = []; nogv = 0
for t in b.GetTracks():
    if t.Type() == pn.PCB_VIA_T:
        if t.GetNetname() == a.gnd: gv.append(P(t.GetPosition()))
    elif t.GetLayer() == LAY: trk[t.GetNetname()].append(t)
pads = [p for f in b.GetFootprints() for p in f.Pads()]
for p in pads:
    if p.GetNetname() == a.gnd and p.GetAttribute() == pn.PAD_ATTRIB_PTH: gv.append(P(p.GetPosition()))
DC = {n for n in trk if a.dc and re.search(a.dc, n)}
RF = [n for n, l in sorted(trk.items()) if n != a.gnd and n not in DC and (re.search(a.nets, n) if a.nets else any(abs(U(t.GetWidth())-W) < .01 for t in l))]
name = {n: ' / '.join(sorted({p.GetParentFootprint().GetReference()+'.'+p.GetNumber() for p in pads if p.GetNetname() == n})[:3]) for n in RF}
rows = []
def rule(k, title, limit, hits, worst, note=''): rows.append((k, title, limit, hits, worst, note))

class Seg:
    """Track or arc as a polyline with its width."""
    def __init__(s, t):
        s.w = U(t.GetWidth()); p, q = P(t.GetStart()), P(t.GetEnd()); s.R = None; s.pts = [p, q]
        if t.Type() == pn.PCB_ARC_T:
            c = P(t.GetCenter()); s.R = dist(c, p); ang = t.GetAngle().AsRadians(); n = max(4, int(abs(ang)*s.R/.1)); a0 = math.atan2(p[1]-c[1], p[0]-c[0])
            s.pts = [(c[0]+s.R*math.cos(a0+ang*i/n), c[1]+s.R*math.sin(a0+ang*i/n)) for i in range(n+1)]; s.pts[0], s.pts[-1] = p, q; s.ang = abs(math.degrees(ang))
        s.L = sum(dist(x, y) for x, y in zip(s.pts, s.pts[1:]))
    def rev(s): s.pts = s.pts[::-1]; return s
def split(segs):                                  # cut straight tracks where another one ends on them (T junctions)
    ends = [e for s in segs for e in (s.pts[0], s.pts[-1])]; out = []
    for s in segs:
        if s.R: out.append(s); continue
        p, q = s.pts; c = [(dist(p, e), e) for e in ends if dist(p, e) > .02 and dist(q, e) > .02 and abs(dist(p, e)+dist(e, q)-s.L) < .003]
        for e in [x[1] for x in sorted(set(c))]+[q]:
            k = Seg.__new__(Seg); k.w, k.R, k.pts, k.L = s.w, None, [p, e], dist(p, e); out.append(k); p = e
    return out
def chains(segs):
    """Longest path through the net's copper (thin tracks count less), and the stubs left over."""
    nodes = []                                    # end points closer than 10 um are one node; slivers are dropped
    def key(p):
        for i, q in enumerate(nodes):
            if dist(p, q) < .01: return i
        nodes.append(p); return len(nodes)-1
    segs = [s for s in segs if s.L > .008]; adj = collections.defaultdict(list)
    for s in segs: adj[key(s.pts[0])].append((key(s.pts[-1]), s)); adj[key(s.pts[-1])].append((key(s.pts[0]), s))
    best = (0, [])
    def walk(n, seen, L, path):
        nonlocal best
        if L > best[0]: best = (L, list(path))
        for m, s in adj[n]:
            if id(s) not in seen: walk(m, seen | {id(s)}, L+s.L*min(s.w, W), path+[(n, s)])
    for n in [n for n in adj if len(adj[n]) == 1] or list(adj): walk(n, frozenset(), 0, [])
    main = [s if key(s.pts[0]) == n else s.rev() for n, s in best[1]]
    if main and main[0].pts[0] > main[-1].pts[-1]: main = [s.rev() for s in main[::-1]]   # same direction on every run
    return main, [s for s in segs if id(s) not in {id(x) for x in main}]
NET = {n: chains(split([Seg(t) for t in trk[n]])) for n in RF}
def walkpts(main, step=.1):                       # (s, point, unit tangent, width)
    o, s0 = [], 0
    for s in main:
        for p, q in zip(s.pts, s.pts[1:]):
            L = dist(p, q)
            if L < 1e-6: continue
            for i in range(max(1, int(L/step))): k = i*L/max(1, int(L/step)); o.append((s0+k, (p[0]+(q[0]-p[0])*k/L, p[1]+(q[1]-p[1])*k/L), ((q[0]-p[0])/L, (q[1]-p[1])/L), s.w))
            s0 += L
    return o
WP = {n: walkpts(m) for n, (m, _) in NET.items()}
at = lambda p: '(%.1f, %.1f)' % p

# 0 were all RF nets found
RFREF = {p.GetParentFootprint().GetReference() for p in pads if p.GetNetname() in RF}
bias = {p.GetNetname() for p in pads if p.GetParentFootprint().GetReference() in RFREF and re.match(r'L\d|FB', p.GetParentFootprint().GetReference())} - set(RF) - {a.gnd, ''}
miss = sorted({p.GetNetname() for p in pads if p.GetParentFootprint().GetReference() in RFREF and p.GetNetname() in trk} - set(RF) - DC - bias - {a.gnd, ''})
hit = ['FAIL'] if a.expect and a.expect != len(RF) else ['WARN']*len(miss) if not a.expect else []
rule('R0', 'All RF nets recognised', '%s RF nets' % (a.expect or 'give --expect:'), hit, '%d found%s' % (len(RF), '; tracks of another width at RF parts: '+', '.join(miss[:5]) if miss else ''))
# 1 bends
sharp, small, nb = [], [], 0
for n, (m, _) in NET.items():
    for x, y in zip(m, m[1:]):
        u, v = [(q[0]-p[0], q[1]-p[1]) for p, q in ((x.pts[-2], x.pts[-1]), (y.pts[0], y.pts[1]))]
        t = abs(math.degrees(math.atan2(u[0]*v[1]-u[1]*v[0], u[0]*v[0]+u[1]*v[1])))
        if t > 12: sharp.append((t, '%.0f deg at %s, %s' % (t, at(y.pts[0]), name[n])))
    for s in m:
        if s.R: nb += 1
        if s.R and s.ang > 12 and s.R < 3*W-.02: small.append((s.R, 'R %.2f mm (%.1f W) at %s, %s' % (s.R, s.R/W, at(s.pts[0]), name[n])))
rule('R1', 'No square corners in RF lines', 'arcs, or a miter that was calculated', ['FAIL']*len(sharp), max(sharp)[1] if sharp else '%d arcs' % nb)
rule('R2', 'Bend radius', '>= 3 line widths = %.2f mm' % (3*W), ['FAIL' if r < 2*W else 'WARN' for r, _ in small], min(small)[1] if small else 'all larger')
# 2 width away from pads
bad = []
for n, (m, _) in NET.items():
    for s in m:
        if abs(s.w-W) > .03 and s.L > lam/20: bad.append((s.L, '%.2f mm wide for %.2f mm at %s, %s' % (s.w, s.L, at(s.pts[0]), name[n])))
rule('R3', 'Line keeps its width; necks at pads are short', 'neck <= lambda/20 = %.2f mm' % (lam/20), ['FAIL']*len(bad), max(bad)[1] if bad else 'ok')
# 3 stubs
st = sorted(((s.L, '%.2f mm at %s, %s' % (s.L, at(s.pts[0]), name[n])) for n, (_, r) in NET.items() for s in r if s.L > .05), reverse=True)
rule('R4', 'Stubs on RF lines', '<= lambda/20 = %.2f mm' % (lam/20), ['FAIL' for L, _ in st if L > lam/20], st[0][1] if st else 'none')
# 4 coplanar gap and 5 reference plane
def fill(layer):
    o = pn.SHAPE_POLY_SET()
    for z in b.Zones():
        if not z.GetIsRuleArea() and z.IsOnLayer(layer) and z.GetNetname() == a.gnd: o.Append(z.GetFilledPolysList(layer))
    return o
F, R0 = fill(LAY), fill(REF); hasp = lambda poly, x, y: poly.Contains(pn.VECTOR2I_MM(x, y))
padbox = [(p, p.GetBoundingBox()) for p in pads if p.IsOnLayer(LAY)]
def nearpad(x, y, d):
    v = pn.VECTOR2I_MM(x, y)
    for p, bb in padbox:
        if U(bb.GetLeft())-d < x < U(bb.GetRight())+d and U(bb.GetTop())-d < y < U(bb.GetBottom())+d: return p
    return None
cut = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowZoneFills() and z.IsOnLayer(REF)]
gapbad, refbad, refcut = [], [], collections.Counter()
ACC = [(*map(float, x.split(':', 1)[0].split(',')), x.split(':', 1)[1]) for x in a.accept]; okd = collections.defaultdict(set); okn = collections.Counter()
def accepted(k, x, y):
    for ax, ay, r, why in ACC:
        if dist((x, y), (ax, ay)) <= r: okd[k].add(why); okn[k] += 1; return True
    return False
for n, w in WP.items():
    for s, (x, y), (ux, uy), wd in w:
        if not nearpad(x, y, .9) and abs(wd-W) < .03:
            for sd in (1, -1):
                g = next((k*.02 for k in range(0, 101) if hasp(F, x-sd*uy*(W/2+k*.02), y+sd*ux*(W/2+k*.02))), 9)
                if abs(g-G) > .06 and not accepted('R5', x, y): gapbad.append((abs(g-G), '%s at %s, %s' % ('%.2f mm' % g if g < 9 else 'no ground within 2 mm', at((x, y)), name[n])))
        for k in (-W/2-G, 0, W/2+G):
            X, Y = x-uy*k, y+ux*k
            if not hasp(R0, X, Y):
                c = next((z.GetZoneName() for z in cut if z.Outline().Contains(pn.VECTOR2I_MM(X, Y), -1, pn.FromMM(.3))), None)
                if c is not None: refcut[c or 'unnamed'] += 1
                elif not any(dist((X, Y), v) < .55 for v in gv) and not accepted('R6', X, Y): refbad.append((0, '%s, %s' % (at((X, Y)), name[n])))
rule('R5', 'Ground gap beside the line', '%.2f +- 0.06 mm, away from pads' % G, ['FAIL']*len(gapbad)+['WARN']*okn['R5'], (max(gapbad)[1] if gapbad else 'ok')+''.join('; accepted: '+w for w in sorted(okd['R5'])), 'count = points every 0.1 mm')
wide = []                                         # R17: wide pads on RF nets (connector launches) need the calculated gap too
for p, bb in padbox:
    if p.GetNetname() not in RF or min(bb.GetWidth(), bb.GetHeight()) < pn.FromMM(2*W): continue
    (x0, x1, y0, y1), (cx, cy) = (U(bb.GetLeft()), U(bb.GetRight()), U(bb.GetTop()), U(bb.GetBottom())), P(p.GetPosition())
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        h = (x1-x0)/2 if dx else (y1-y0)/2; g = next((k*.02 for k in range(0, 101) if hasp(F, cx+dx*(h+k*.02), cy+dy*(h+k*.02))), 9)
        if g < G-.06: wide.append((G-g, '%.2f mm at %s' % (g, p.GetParentFootprint().GetReference()+'.'+p.GetNumber())))
rule('R17', 'Ground gap beside wide RF pads (connector launch)', '>= %.2f mm' % (G-.06), ['FAIL']*len(wide), max(wide)[1] if wide else 'ok')
rule('R6', 'Unbroken ground on the next layer', 'no gap under the line or its ground slots', ['FAIL']*len(refbad)+['WARN']*okn['R6'], (refbad[0][1] if refbad else 'ok' + (', cut on purpose: ' + ', '.join(sorted(refcut)) if refcut else ''))+''.join('; accepted: '+w for w in sorted(okd['R6'])))
# 6 ground via rows
pitch, wide = [], []
for n, w in WP.items():
    own = [p.GetBoundingBox() for p in pads if p.GetNetname() == n and p.IsOnLayer(LAY)]; w = [x for x in w if not any(o.Contains(pn.VECTOR2I_MM(*x[1])) for o in own)]
    if not w or w[-1][0]-w[0][0] < lam/40: continue
    w = [(x[0]-w[0][0],)+x[1:] for x in w]; L = w[-1][0]; e0, e1 = w[0], w[-1]; ext = [(-k*.1, (e0[1][0]-e0[2][0]*k*.1, e0[1][1]-e0[2][1]*k*.1), e0[2]) for k in range(25, 0, -1)] + [x[:3] for x in w] + [(L+k*.1, (e1[1][0]+e1[2][0]*k*.1, e1[1][1]+e1[2][1]*k*.1), e1[2]) for k in range(1, 26)]
    near = {}
    for sd in (1, -1):
        pr = []
        for v in gv:
            d, s, p, t = min((dist(v, p), s, p, t) for s, p, t in ext)
            side = t[0]*(v[1]-p[1])-t[1]*(v[0]-p[0])
            if d < lam/8 and side*sd > .2: pr.append((s, d))
        pr.sort(); s = [x[0] for x in pr]; near[sd] = min((x[1] for x in pr), default=99)
        lo = [x for x in s if x <= 0]; hi = [x for x in s if x >= L]; seq = [0] + [x for x in s if 0 < x < L] + [L]   # the pad edge counts as grounded: the part has its own ground there
        for x, y in zip(seq, seq[1:]):
            if y-x > lam/20+.05:
                p = min(ext, key=lambda q: abs(q[0]-(x+y)/2))[1]; pitch.append((y-x, '%.2f mm near %s, %s' % (y-x, at(p), name[n])))
    if near[1]+near[-1] > lam/4: wide.append((near[1]+near[-1], name[n]))
pitch.sort(reverse=True)
rule('R7', 'Ground via row on both sides of the line', 'pitch <= lambda/20 = %.2f mm' % (lam/20), ['FAIL' if x > lam/10 else 'WARN' for x, _ in pitch], pitch[0][1] if pitch else 'ok')
rule('R8', 'Width between the two via rows', '< lambda/4 = %.1f mm' % (lam/4), ['FAIL']*len(wide), '%.1f mm, %s' % max(wide) if wide else 'ok')
# 7 ground vias of shunt parts and paddles
sh = []
for f in b.GetFootprints():
    ps = [p for p in f.Pads() if p.GetNetname()]; nn = {p.GetNetname() for p in ps}
    if len(ps) == 2 and a.gnd in nn and (nn & (set(RF) | bias)):
        g = next(p for p in ps if p.GetNetname() == a.gnd); bb = g.GetBoundingBox()
        k = sum(1 for v in gv if math.hypot(max(U(bb.GetLeft())-v[0], v[0]-U(bb.GetRight()), 0), max(U(bb.GetTop())-v[1], v[1]-U(bb.GetBottom()), 0)) < .75)
        if k < 2: sh.append((k, '%s has %d' % (f.GetReference(), k)))
sh.sort()
rule('R9', 'Ground vias at every grounded RF or bias part', '>= 2 within 0.75 mm of its pad', ['FAIL']*len(sh), ', '.join(x[1] for x in sh[:6]) if sh else 'ok')
pd = []
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetNetname() == a.gnd and p.GetAttribute() == pn.PAD_ATTRIB_SMD and f.GetReference() in RFREF and len({q.GetNumber() for q in f.Pads()}) > 4:
            A = U(p.GetSize().x)*U(p.GetSize().y); bb = p.GetBoundingBox(); k = sum(1 for v in gv if bb.Contains(pn.VECTOR2I_MM(*v)))
            if A > .7 and f.GetReference()[0] != 'J' and p.GetNumber() == max((q.GetNumber() for q in f.Pads()), key=lambda z: int(z) if z.isdigit() else 0): pd.append((A/k if k else 99, '%s %d vias, %.2f mm2 each' % (f.GetReference(), k, A/k if k else 99)))
pd.sort(reverse=True)
rule('R10', 'Vias in the ground paddle of RF chips', '<= 0.5 mm2 per via', ['FAIL' if x > 1 else 'WARN' for x, _ in pd if x > .5], pd[0][1] if pd else 'none')
# 8 lines next to each other
cp = []
for i, n in enumerate(RF):
    for m in RF[i+1:]:
        A, B = [x[1] for x in WP[n]], [x[1] for x in WP[m]]; lim = 4*W+2*G
        if not any(dist(p, q) < lim+.5 for p in A[::4] for q in B[::4]): continue
        close = [(dist(p, q), p, q) for p in A for q in B if dist(p, q) < lim]
        if not close: continue
        run = max(len({c[k] for c in close}) for k in (1, 2))*.1; d, p, q = min(close); mid = ((p[0]+q[0])/2, (p[1]+q[1])/2)
        shared = {x.GetParentFootprint().GetReference() for x in pads if x.GetNetname() == n} & {x.GetParentFootprint().GetReference() for x in pads if x.GetNetname() == m}
        if run > lam/20 and not shared: cp.append((run, '%s beside %s, %.1f mm apart for %.1f mm' % (name[n], name[m], d, run)))
rule('R11', 'RF lines of different stages apart', 'no parallel run > lambda/20 within %.1f mm' % (4*W+2*G), ['WARN']*len(cp), max(cp)[1] if cp else 'ok')
# 9 inductors
ind = []
for f in b.GetFootprints():
    if re.match(r'L\d', f.GetReference()):
        q = [P(p.GetPosition()) for p in f.Pads() if p.GetNumber() in '12']; ind.append((f.GetReference(), P(f.GetPosition()), math.degrees(math.atan2(q[1][1]-q[0][1], q[1][0]-q[0][0])) % 180))
par = [(dist(x[1], y[1]), '%s and %s parallel, %.1f mm apart' % (x[0], y[0], dist(x[1], y[1]))) for i, x in enumerate(ind) for y in ind[i+1:] if dist(x[1], y[1]) < 10 and min(abs(x[2]-y[2]), 180-abs(x[2]-y[2])) < 30]
rule('R12', 'Neighbouring inductors at right angles', 'not parallel within 10 mm', ['WARN']*len(par), min(par)[1] if par else 'ok')
# 10 floating ground pieces
fl = []
for i in range(F.OutlineCount()):
    o = F.Outline(i); k = sum(1 for v in gv if o.PointInside(pn.VECTOR2I_MM(*v), pn.FromMM(.3)))
    if not k: bb = o.BBox(); fl.append((U(bb.GetWidth()), '%.1f x %.1f mm at %s' % (U(bb.GetWidth()), U(bb.GetHeight()), at(P(bb.GetCenter())))))
rule('R13', 'Every piece of top ground has a via', 'no floating copper', ['FAIL']*len(fl), max(fl)[1] if fl else '%d pieces, all tied' % F.OutlineCount())
# 11 gain against isolation, 12 shield resonance
if a.gain is not None:
    rule('R14', 'Gain on the board against isolation without a shield', '%.0f dB isolation, 10 dB margin' % a.isolation, ['FAIL'] if a.gain > a.isolation-10 and not a.box else ['WARN'] if a.gain > a.isolation-10 else [],
         '%.1f dB gain%s' % (a.gain, ', shield compartments planned' if a.box else ', no shield'), 'isolation figure: small boards, open')
bb = b.GetBoardEdgesBoundingBox(); f101 = lambda x, y: 149.896*math.hypot(1/x, 1/y)
rule('R15', 'Lid over the whole board without walls', 'first resonance > %.2f GHz' % a.fmax, [], '%.2f GHz: %s' % (f101(U(bb.GetWidth()), U(bb.GetHeight())), 'ok' if f101(U(bb.GetWidth()), U(bb.GetHeight())) > a.fmax else 'in band, so do not close the box without walls or absorber'))
for s in a.box:
    x, y = map(float, s.lower().split('x')); r = f101(x, y); rule('R16', 'Shield compartment %s mm' % s, 'first resonance > 1.2 fmax = %.1f GHz' % (1.2*a.fmax), ['FAIL'] if r < a.fmax else ['WARN'] if r < 1.2*a.fmax else [], '%.1f GHz' % r, 'empty box, low lid')
out = ['# RF layout check: %s' % a.board.replace('\\', '/').split('/')[-1], '', '%d RF nets, line %.2f / gap %.2f mm, er %.2f, %.2f GHz: wavelength in the substrate %.1f mm.' % (len(RF), W, G, a.er, a.fmax, lam), '', '| Rule | | Limit | Result | Worst place |', '|---|---|---|---|---|']
for k, t, l, h, w, nt in rows:
    c = collections.Counter(h); res = ', '.join('%s %d' % (x, c[x]) for x in ('FAIL', 'WARN') if c[x]) or ('INFO' if k == 'R15' else 'pass'); out.append('| %s | %s | %s | %s | %s%s |' % (k, t, l, res, w, ' (%s)' % nt if nt else ''))
txt = '\n'.join(out)+'\n'; sys.stdout.reconfigure(encoding='utf-8'); print(txt)
if a.list: print('\n'.join('R7 '+x for _, x in pitch))
if a.out: open(a.out, 'w', encoding='utf-8').write(txt)
sys.exit(any('FAIL' in r[3] for r in rows))
