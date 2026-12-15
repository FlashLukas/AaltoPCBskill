"""design.py -> KiCad 10 schematic with real wires. Usage: python make_sch.py <kicad_dir>"""
import os, re, sys, uuid, math, json
from design import *
SYM = r"C:\Program Files\KiCad\10.0\share\kicad\symbols"
OUT = sys.argv[1]
NS = uuid.UUID("6f1d2c1e-0000-4000-8000-000000000001")
uid = lambda s: str(uuid.uuid5(NS, s))
FX = "(effects (font (size 1.27 1.27)))"
FXH = "(effects (font (size 1.27 1.27)) (hide yes))"

# ------------------------------------------------------------------ custom symbols (pin numbers from the datasheets)
def pin(t, x, y, a, name, num, ln=2.54, hide=False):
    return f'(pin {t} line (at {x} {y} {a}) (length {ln}){" (hide yes)" if hide else ""} (name "{name}" {FX}) (number "{num}" {FX}))'
def rect(x, y): return f'(rectangle (start {-x} {y}) (end {x} {-y}) (stroke (width 0.254) (type default)) (fill (type background)))'
def pl(pts, w=0.254, fill="none"): return f'(polyline (pts {" ".join(f"(xy {a} {b})" for a,b in pts)}) (stroke (width {w}) (type default)) (fill (type {fill})))'
def txt(s, x, y, sz=1.27): return f'(text "{s}" (at {x} {y} 0) (effects (font (size {sz} {sz}))))'
def stack(x, y, a, first, rest, name="GND", ln=2.54, t="power_in"):
    return [pin(t, x, y, a, name, first, ln)] + [pin("passive", x, y, a, name, n, ln, True) for n in rest]
def ncs(nums): return [pin("no_connect", -1.27+2.54*(i%2), 1.27-0.127*i, 0, "NC", n, 0, True) for i, n in enumerate(nums)]
def sym(name, ds, desc, body, pins, hidenames=False, hidenums=False):
    pn = "(pin_names (offset 0.5)" + (" (hide yes)" if hidenames else "") + ")"
    return (f'(symbol "{name}" {pn} (exclude_from_sim no) (in_bom yes) (on_board yes)\n'
      f'(property "Reference" "U" (at 0 12.7 0) {FX})\n(property "Value" "{name}" (at 0 10.16 0) {FX})\n'
      f'(property "Footprint" "" (at 0 0 0) {FXH})\n(property "Datasheet" "{ds}" (at 0 0 0) {FXH})\n(property "Description" "{desc}" (at 0 0 0) {FXH})\n'
      f'(symbol "{name}_0_1"\n' + "\n".join(body) + f')\n(symbol "{name}_1_1"\n' + "\n".join(pins) + "))")
U = "https://www.minicircuits.com/pdfs/"
CUSTOM = {
 "BDCA1-10-40": sym("BDCA1-10-40", U+"BDCA1-10-40+.pdf", "Bi-directional coupler 1.6-4.0 GHz, 10 dB",
    [rect(7.62,5.08), pl([(-7.62,0),(7.62,0)],0.4), pl([(-5.08,5.08),(-5.08,2.032),(5.08,2.032),(5.08,5.08)],0.4)],
    [pin("passive",-10.16,0,0,"IN",1), pin("passive",10.16,0,180,"OUT",6), pin("passive",-5.08,7.62,270,"FWD",10), pin("passive",5.08,7.62,270,"REV",5)]
    + stack(0,-7.62,90,2,(3,4,7,8,9)), True),
 "M3SWA-2-50DRA": sym("M3SWA-2-50DRA", U+"M3SWA-2-50DRA+.pdf", "Absorptive SPDT 10-4500 MHz, CMOS driver, 16 ns rise/fall; CTRL high = RFC-RF2",
    [rect(7.62,7.62)], [pin("passive",-10.16,0,0,"RFC",6), pin("passive",10.16,0,180,"RF2 (H)",4), pin("passive",10.16,-5.08,180,"RF1 (L)",1),
     pin("power_in",-2.54,10.16,270,"VDD",5), pin("input",2.54,10.16,270,"CTRL",2)] + stack(-2.54,-10.16,90,3,(8,9)) + [pin("no_connect",-5.08,-5.08,0,"NC",7,0,True)]),
 "PMA3-83LN": sym("PMA3-83LN", U+"PMA3-83LN+.pdf", "MMIC LNA 0.5-8 GHz, 21 dB, P1dB +18 dBm at 5 V, 3.1 GHz",
    [pl([(-5.08,5.08),(-5.08,-5.08),(5.08,0),(-5.08,5.08)],0.254,"background")],
    [pin("input",-7.62,0,0,"RF-IN",2), pin("passive",7.62,0,180,"RF-OUT/DC",8)] + stack(0,-7.62,90,13,(1,3,4,5,6,7,9,10),ln=5.08) +
    [pin("no_connect",-3.81,1.27,0,"NC",11,0,True), pin("no_connect",-3.81,-1.27,0,"NC",12,0,True)], True),
 "DAT-31R5A-PP": sym("DAT-31R5A-PP", U+"DAT-31R5A-PP+.pdf", "Digital step attenuator DC-4 GHz, 31.5 dB, 0.5 dB step, parallel, single supply",
    [rect(12.7,7.62)], [pin("passive",-15.24,0,0,"RFin",2), pin("passive",15.24,0,180,"RFout",14), pin("power_in",-2.54,10.16,270,"VDD",6),
     pin("passive",-2.54,10.16,270,"VDD",9,2.54,True), pin("input",2.54,10.16,270,"LE",5), pin("passive",-10.16,-10.16,90,"N/C",3)]
    + [pin("input",-7.62+2.54*i,-10.16,90,n,k) for i,(n,k) in enumerate((("16",1),("8",15),("4",16),("2",17),("1",19),("0.5",20)))]
    + stack(7.62,-10.16,90,7,(8,),"PUP",t="input") + stack(10.16,-10.16,90,10,(4,11,12,13,18,21))),
 "EP2C": sym("EP2C", U+"EP2C+.pdf", "2-way 0 deg splitter/combiner 1.8-12.5 GHz",
    [rect(7.62,5.08), pl([(-7.62,0),(7.62,0)],0.4), pl([(-2.54,-5.08),(-2.54,-2.54),(0,0)],0.4)],
    [pin("passive",-10.16,0,0,"2",12), pin("passive",10.16,0,180,"SUM",3), pin("passive",-2.54,-7.62,90,"1",19)]
    + stack(2.54,-7.62,90,1,(2,*range(4,12),*range(13,19),*range(20,26))), True),
 "YAT-A": sym("YAT-A", U+"YAT-2A+.pdf", "Fixed attenuator DC-18 GHz, 0 to 30 dB versions on one footprint",
    [rect(2.54,2.54), pl([(-1.778,0),(-1.27,1.016),(-0.508,-1.016),(0.254,1.016),(1.016,-1.016),(1.778,0)])],
    [pin("passive",-5.08,0,0,"IN",2), pin("passive",5.08,0,180,"OUT",5)] + stack(0,-5.08,90,1,(3,4,6,7)), True),
 "CY2-143": sym("CY2-143", U+"CY2-143+.pdf", "Passive frequency doubler, in 2-7 GHz, out 4-14 GHz, drive +12..+18 dBm",
    [rect(7.62,5.08), txt("x2",0,0,2.54)], [pin("passive",-10.16,0,0,"IN",3), pin("passive",10.16,0,180,"OUT",16)]
    + stack(0,-7.62,90,2,(4,15,17,25)) + ncs(NC_INTERNAL["U9"]), True),
}

# ------------------------------------------------------------------ stock symbols: text copied, 'extends' flattened
def block(t, i):
    d = 0; q = False; j = i
    while True:
        c = t[j]
        if q:
            if c == "\\": j += 1
            elif c == '"': q = False
        elif c == '"': q = True
        elif c == "(": d += 1
        elif c == ")":
            d -= 1
            if d == 0: return t[i:j+1]
        j += 1
_f = {}
def stock(lib, name):
    t = _f.setdefault(lib, open(os.path.join(SYM, lib + ".kicad_sym"), encoding="utf8").read())
    b = block(t, t.index(f'(symbol "{name}"\n'))
    m = re.search(r'\(extends "([^"]+)"\)', b)
    if m:
        base = stock(lib, m.group(1)).replace(f'(symbol "{m.group(1)}', f'(symbol "{name}')
        for k in re.findall(r'\(property "([^"]+)"', b):          # the derived symbol's own fields win
            n = block(b, b.index(f'(property "{k}"'))
            if f'(property "{k}"' in base: base = base.replace(block(base, base.index(f'(property "{k}"')), n, 1)
            else: base = base.replace("(property ", n + "\n(property ", 1)
        return base
    return b
def symtext(lid):
    lib, name = lid.split(":")
    return CUSTOM[name] if lid.startswith(MC) else stock(lib, name)
_p = {}
def pins(lid):
    if lid not in _p:
        t = symtext(lid); r = {}
        for m in re.finditer(r'\(pin (\w+) \w+\s', t):
            b = block(t, m.start())
            a = re.search(r'\(at ([-\d.]+) ([-\d.]+)', b); n = re.search(r'\(number "([^"]*)"', b).group(1)
            r[n] = (m.group(1), float(a[1]), float(a[2]))
        _p[lid] = r
    return _p[lid]
def P(ref, n):
    p = PARTS[ref]; x, y, a, mir = p["at"]; _, px, py = pins(p["lib"])[str(n)]
    sx, sy = px, -py
    c, s = {0:(1,0), 90:(0,1), 180:(-1,0), 270:(0,-1)}[a]
    sx, sy = sx*c + sy*s, -sx*s + sy*c            # KiCad: counter-clockwise on screen
    if mir: sx = -sx
    return (round(x+sx, 3), round(y+sy, 3))

# ------------------------------------------------------------------ drawing
wires, pw, labels, body = [], [], [], []
def W(*pts):
    q = []
    for p in pts:
        p = (round(p[0],3), round(p[1],3))
        if q and q[-1][0] != p[0] and q[-1][1] != p[1]: raise SystemExit(f"diagonal wire {q[-1]} {p}")
        if not q or q[-1] != p: q.append(p)
    wires.extend(zip(q, q[1:]))
def PWR(name, x, y): pw.append((name, round(x,3), round(y,3)))
def gndpin(ref, n, dy=0):
    x, y = P(ref, n)
    if dy: W((x,y),(x,y+dy))
    PWR("GND", x, y+dy)
def L(name, x, y, a=0): labels.append((name, round(x,3), round(y,3), a))
Pin = P
def link(a, b): W(Pin(*a), Pin(*b))

# signal line
for a, b in ((("J1",1),("U1",1)), (("U1",6),("C1",1)), (("C1",2),("U2",6)), (("U2",4),("C2",1)), (("C2",2),("U3",2)), (("U3",8),("C4",1)),
             (("C4",2),("AT1",2)), (("AT1",5),("U4",2)), (("U4",14),("U5",2)), (("U5",8),("C10",1)), (("C10",2),("AT2",2)), (("AT2",5),("U6",12)), (("U6",3),("U7",2)), (("U7",8),("C14",1)),
             (("C14",2),("AT3",2)), (("AT3",5),("FL2",1)), (("FL2",3),("U8",1)), (("U8",6),("J5",1))): link(a, b)
for r in ("J1","J2","J3","J4","J5","J6"): gndpin(r, 2)
for r, n in (("U1",2),("U2",3),("U3",13),("U5",13),("U7",13),("U6",1),("U8",2),("U9",2),("FL1",2),("FL2",2),("U10",3),("U13",13),("FL3",2),("AT1",1),("AT2",1),("AT3",1),("AT4",1)): gndpin(r, n)
# couplers
a = P("U1",10); b = P("R1",1); W(a,(a[0],b[1]),b); gndpin("R1",2)
a = P("U1",5);  b = P("J2",1); W(a,(a[0],b[1]),b)
a = P("U8",10); b = P("J6",1); W(a,(a[0],b[1]),b)
a = P("U8",5);  b = P("R3",1); W(a,(a[0],b[1]),b); gndpin("R3",2)
# switch
a = P("U2",1); b = P("C3",1); W(a,(b[0],a[1]),b); link(("C3",2),("R2",1)); gndpin("R2",2)
a = P("U2",5); b = P("C18",1); W(a,(a[0],b[1]),b); PWR("+3.3V",a[0],b[1]); gndpin("C18",2)
a = P("U10",4); b = P("R9",1); W(a,(b[0],a[1]),b); link(("R9",2),("U2",2))
a = P("J4",1); b = P("R8",1); W(a,b)
for r in ("R6",): t = P(r,1); W(t,(t[0],a[1])); gndpin(r,2)
link(("R8",2),("U10",2))
a = P("U10",5); b = P("C19",1); W(a,(a[0],b[1]),b); PWR("+3.3V",a[0],b[1]); gndpin("C19",2)
# amplifier bias
for ls, lb, fb, c1, c2, c3 in (("L1","L2","FB1","C5","C6","C7"),("L3","L4","FB2","C11","C12","C13"),("L5","L6","FB3","C15","C16","C17"),("L7","L8","FB4","C29","C30","C31")):
    yl = YQ if ls == "L7" else Y; t = P(ls,1); W(t,(t[0],yl)); gndpin(ls,2)
    t = P(lb,2); W(t,(t[0],yl))
    e = P(c3,1); W(P(fb,2),(P(fb,2)[0],e[1]),P(lb,1)); W((P(lb,1)[0],e[1]),P(c1,1),P(c2,1),e)
    for c in (c1,c2,c3): gndpin(c,2)
    PWR("+5V",*P(fb,1))
# attenuator
a, b = P("U4",6), P("U4",5); yr = P("C8",1)[1]
W(a,(a[0],yr)); W(b,(b[0],yr)); W((a[0],yr),(b[0],yr),P("C8",1),P("C9",1)); PWR("+3.3V",a[0],yr); gndpin("C8",2); gndpin("C9",2)
a = P("U4",3); b = P("R4",1); W(a,(a[0],b[1]),b); gndpin("R4",2)
link(("U4",1),("R5",1)); link(("R5",2),("SW1",12))
for n, m in ((15,11),(16,10),(17,9),(19,8),(20,7)): link(("U4",n),("SW1",m))
a, b = P("U4",7), P("U4",10); W(a,(a[0],a[1]+2.54),(b[0],a[1]+2.54),b); PWR("GND",b[0],a[1]+2.54)
for n, net in ((12,"ATT16"),(11,"ATT8"),(10,"ATT4"),(9,"ATT2"),(8,"ATT1"),(7,"ATT0.5")): x,y = P("SW1",n); L(net,x,y-1.27,90)
yb = P("SW1",1)[1]+2.54
for n in range(1,7): x,y = P("SW1",n); W((x,y),(x,yb))
W((P("SW1",1)[0],yb),(P("SW1",6)[0],yb)); PWR("GND",P("SW1",6)[0],yb)
PWR("+3.3V",*P("RN1",1))
for i, net in enumerate(("ATT16","ATT8","ATT4","ATT2","ATT1","ATT0.5")): x,y = P("RN1",i+2); W((x,y),(x,y+2.54)); L(net,x,y+2.54,270)
# pump
link(("J3",1),("U9",3)); link(("U9",16),("C27",2)); link(("C27",1),("FL1",1)); link(("FL1",3),("U13",2)); link(("U13",8),("C28",2)); link(("C28",1),("FL3",1))
a = P("FL3",3); b = P("AT4",2); W(a,(b[0],a[1]),b); link(("AT4",5),("U6",19))
# power
xr = P("U11",1)[0]; v = P("J7",1)
W(v,(36.83,v[1]),P("C20",1),P("C32",1),P("U11",1)); gndpin("C32",2); gndpin("C20",2); a = P("J7",2); W(a,(a[0],a[1]+2.54)); PWR("GND",a[0],a[1]+2.54)
x = xr-2.54; e = P("U11",4); W(e,(x,e[1]),(x,v[1])); d = P("D1",2); W(d,(x,d[1]),(x,v[1]))
i = P("U11",6); W(i,(x-5.08,i[1])); PWR("GND",x-5.08,i[1])
s = P("U11",8); r = P("R10",1); W(s,(r[0],s[1]),r); W((r[0],r[1]-2.54),(P("C24",1)[0],r[1]-2.54),P("C24",1)); gndpin("R10",2); gndpin("C24",2); gndpin("U11",9)
o = P("U11",11); q = P("U11",10); W(o,(q[0]+2.54,o[1]),P("C21",1),P("C22",1),P("C23",1),(133.35,o[1]),P("C25",1),P("U12",3)); W(q,(q[0]+2.54,q[1]),(q[0]+2.54,o[1]))
PWR("+5V",133.35,o[1])
g = P("U11",7); k = P("D1",1); W(g,(g[0]+7.62,g[1]),(g[0]+7.62,k[1]),k)
for c in ("C21","C22","C23","C25","C26"): gndpin(c,2)
gndpin("U12",1); W(P("U12",2),P("C26",1),(181.61,o[1])); PWR("+3.3V",181.61,o[1]); PWR("+5V",*P("R11",1)); link(("R11",2),("D2",2)); gndpin("D2",1)
PWR("PWR_FLAG",36.83,v[1]); PWR("PWR_FLAG",36.83,YP+13.97); PWR("GND",36.83,YP+13.97)

# ------------------------------------------------------------------ text
TXT = [
 (17.78,22.86,2.5,"SPIN CLOCK"),(17.78,27.0,1.4,"HIGH = pulse passes, LOW or no clock = loop open."),(17.78,30.0,1.4,"4 spins at most: the switch edges take 16 ns."),
 (110.0,22.86,2.5,"LINEAR GAIN, SET BY SW1"),(110.0,27.0,1.4,"Start at 31.5 dB, pump on, then reduce until the loop runs"),
 (256.0,22.86,2.5,"PHASE-SENSITIVE AMPLIFIER"),(256.0,27.0,1.4,"U7 is overdriven by the 2f pump:"),(256.0,30.0,1.4,"its gain then depends on the pulse phase"),
 (270.0,167.5,2.0,"PUMP, RIGHT TO LEFT: f0 = 3.125 GHz in, 2f = 6.25 GHz out"),(270.0,171.5,1.4,"U13 runs saturated, so AT4 sets the pump level. FL1 + FL3 stop f0 leakage, which would bias the spins."),
 (112.0,158.0,1.4,"SW1 position ON removes that step (16, 8, 4, 2, 1, 0.5 dB)."),(112.0,161.5,1.4,"All OFF = 31.5 dB: no oscillation with a 39 dB line."),
 (17.78,121.0,1.4,"RF IN: 0 dBm max from any outside source."),(17.78,124.0,1.4,"RF OUT cabled to RF IN only with SW1 at 4 dB or more."),(17.78,190.5,2.5,"POWER"),(17.78,194.6,1.4,"about 0.25 A idle, 0.35 A at full drive"),
 (212.0,179.5,2.0,"LEVELS AT 3.125 GHz (datasheet typicals, calculated)"),
]
lv = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "level_table.txt"), encoding="utf8").read().splitlines() if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "level_table.txt")) else []
for i, l in enumerate(lv):
    m = re.match(r"(.+?)\s{2,}(.+)", l)
    for xx, t in ((212.0, m[1]), (262.0, m[2])) if m else ((212.0, l),): TXT.append((xx,184.0+i*3.6,1.5,t))

# ------------------------------------------------------------------ emit
ROOT = uid("root"); used = sorted({p["lib"] for p in PARTS.values()} | {"power:" + n for n, _, _ in pw})
def q(s): return str(s).replace("\\","\\\\").replace('"','\\"')
out = [f'(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid "{ROOT}") (paper "A3")',
 '(title_block (title "YIG Ising machine: ring RF electronics, 3.125 GHz") (date "2026-12-15") (rev "A3 study") (company "Polare")',
 '(comment 1 "Study with a rough placement, not for ordering") (comment 2 "Ring after Litvinenko et al., Commun. Phys. 2023, s42005-023-01348-0")',
 '(comment 3 "Generated by scripts/make_sch.py from scripts/design.py: edit the code, not this file"))', "(lib_symbols"]
for lid in used:
    t = symtext(lid); n = lid.split(":")[1]
    out.append(t.replace(f'(symbol "{n}"', f'(symbol "{lid}"', 1))
out.append(")")
pts = {}
for s, e in wires:
    for p in (s, e): pts[p] = pts.get(p, 0) + 1
pinpts = {}
for r in PARTS:
    for xy in {P(r, n) for n in PARTS[r]["nets"]}: pinpts[xy] = pinpts.get(xy, 0) + 1
def mid(p): return sum(1 for (a, b) in wires if p not in (a, b) and min(a[0],b[0]) <= p[0] <= max(a[0],b[0]) and min(a[1],b[1]) <= p[1] <= max(a[1],b[1]))
wires = list(dict.fromkeys(wires))
for p in set(pts) | set(pinpts):
    if pts.get(p,0) + pinpts.get(p,0) + 2*mid(p) >= 3: out.append(f'(junction (at {p[0]} {p[1]}) (diameter 0) (color 0 0 0 0) (uuid "{uid("j"+str(p))}"))')
for r, ns in NC.items():
    for n in ns: x, y = P(r, n); out.append(f'(no_connect (at {x} {y}) (uuid "{uid("nc"+r+n)}"))')
for i, (a, b) in enumerate(wires): out.append(f'(wire (pts (xy {a[0]} {a[1]}) (xy {b[0]} {b[1]})) (stroke (width 0) (type default)) (uuid "{uid("w"+str((a,b)))}"))')
for i, (x, y, sz, s) in enumerate(TXT): out.append(f'(text "{q(s)}" (exclude_from_sim no) (at {x} {y} 0) (effects (font (size {sz} {sz})) (justify left bottom)) (uuid "{uid("t"+str(i))}"))')
for n, x, y, a in labels: out.append(f'(label "{n}" (at {x} {y} {a}) (effects (font (size 1.0 1.0)) (justify {"left" if a in (0,90) else "right"} bottom)) (uuid "{uid("l"+n+str((x,y)))}"))')
def prop(k, v, x, y, a=0, hide=True, j="", sz=1.27):
    return f'(property "{k}" "{q(v)}" (at {round(x,3)} {round(y,3)} {a}) (effects (font (size {sz} {sz})){" (justify "+j+")" if j else ""}{" (hide yes)" if hide else ""}))'
def inst(ref, lid, val, x, y, a, mir, extra, rp, vp, pinsn, fp="", dnp=False):
    s = [f'(symbol (lib_id "{lid}") (at {x} {y} {a}){" (mirror y)" if mir else ""} (unit 1) (exclude_from_sim no) (in_bom {"no" if ref[0]=="#" else "yes"}) (on_board yes) (dnp {"yes" if dnp else "no"}) (uuid "{uid(ref)}")']
    s += [prop("Reference", ref, *rp), prop("Value", val, *vp), prop("Footprint", fp, x, y), prop("Datasheet", "", x, y), prop("Description", "", x, y)]
    s += [prop(k, v, x, y) for k, v in extra if v]
    s += [f'(pin "{n}" (uuid "{uid(ref+"p"+n)}"))' for n in pinsn]
    s.append(f'(instances (project "{PROJECT}" (path "/{ROOT}" (reference "{ref}") (unit 1)))))')
    out.append("\n".join(s))
for ref, p in PARTS.items():
    x, y, a, mir = p["at"]; t = ref.rstrip("0123456789"); ra = 90 if a in (90, 270) else 0
    if t in ("R","C","L","FB") and a == 0:  rp, vp = (x+2.2,y-0.9,0,False,"left"), (x+2.2,y+1.3,0,False,"left",1.0)
    elif t in ("R","C","L"):                rp, vp = (x,y-5.1,ra,False), (x,y-3.1,ra,False,"",1.0)
    elif ref == "D2":                        rp, vp = (x-5,y-0.9,90,False), (x-5,y+1.3,90,False,"",1.0)
    elif t == "D":                           rp, vp = (x,y-4.2,0,False), (x,y-2.2,0,False,"",1.0)
    elif t == "J":
        rp, vp = (x,y-5.8,0,False), (x-7.6 if mir else x+7.6,y-3.4,0,False,"right",1.0)
        if ref == "J7": vp = (x-5,y-3.4,0,False,"right",1.0)
    elif ref in ("U3","U5","U7"):            rp, vp = (x+1.5,y-6.6,0,False,"left"), (x+1.5,y-4.6,0,False,"left",1.0)
    elif ref == "U13":                       rp, vp = (x+1.5,y-9.2,0,False,"left"), (x+1.5,y-7.2,0,False,"left",1.0)
    elif ref in ("U1","U8"):                 rp, vp = (x+2,y+7.2,0,False,"left"), (x+2,y+9.2,0,False,"left",1.0)
    elif ref == "U6":                        rp, vp = (x-7.6,y-8.0,0,False,"left"), (x-7.6,y-6.0,0,False,"left",1.0)
    elif ref == "U9":                        rp, vp = (x-7.6,y-8.0,0,False,"left"), (x-7.6,y-6.0,0,False,"left",1.0)
    elif ref == "U2":                        rp, vp = (x-7.6,y+14.6,0,False,"left"), (x-7.6,y+16.6,0,False,"left",1.0)
    elif ref == "U4":                        rp, vp = (x+4.2,y-10.6,0,False,"left"), (x+4.2,y-8.6,0,False,"left",1.0)
    elif t == "FL":                          rp, vp = (x,y-8.4,0,False), (x,y-6.4,0,False,"",1.0)
    elif ref == "U10":                       rp, vp = (x+2,y-6.6,0,False,"left"), (x+2,y-4.6,0,False,"left",1.0)
    elif ref == "U11":                       rp, vp = (x+1.5,y+12.0,0,False,"left"), (x+1.5,y+14.0,0,False,"left",1.0)
    elif ref == "U12":                       rp, vp = (x,y-7.4,0,False), (x,y-5.4,0,False,"",1.0)
    elif ref == "SW1":                       rp, vp = (x+12,y-1,90,False), (x+12,y+1.2,90,False,"",1.0)
    elif ref == "RN1":                       rp, vp = (x+8.5,y-1,0,False,"left"), (x+8.5,y+1.2,0,False,"left",1.0)
    elif t == "AT" and a == 0:               rp, vp = (x,y-5.6,0,False), (x,y-3.6,0,False,"",1.0)
    elif t == "AT":                          rp, vp = (x-6.5,y-0.9,90,False), (x-6.5,y+1.3,90,False,"",1.0)
    if mir and t not in ("J","D"):           # KiCad flips the justification of mirrored symbols
        rp, vp = [tuple({"left":"right","right":"left"}.get(v, v) for v in q_) for q_ in (rp, vp)]
    val = p["value"] + (" DNP" if p["dnp"] else "")
    inst(ref, p["lib"], val, x, y, a, mir, [("MPN",p["mpn"]),("Distributor",p["dist"]),("Order no.",p["order"]),("Land pattern",p["land"])], rp, vp, pins(p["lib"]), p["fp"], p["dnp"])
k = 0
for n, x, y in pw:
    k += 1; ref = f"#{'FLG' if n=='PWR_FLAG' else 'PWR'}{k:03d}"
    inst(ref, "power:"+n, n, x, y, 0, False, [], (x,y,0,True), (x, y+3.6 if n=="GND" else y-3.4,0,n in ("GND","PWR_FLAG"),"",1.0), ["1"])
out.append(f'(sheet_instances (path "/" (page "1"))) (embedded_fonts no))')
os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, PROJECT + ".kicad_sch"), "w", encoding="utf8", newline="\n").write("\n".join(out))
open(os.path.join(OUT, PROJECT + ".kicad_sym"), "w", encoding="utf8", newline="\n").write('(kicad_symbol_lib (version 20241209) (generator "make_sch") (generator_version "9.0")\n' + "\n".join(CUSTOM.values()) + ")\n")
open(os.path.join(OUT, "sym-lib-table"), "w").write(f'(sym_lib_table (version 7)\n (lib (name "{PROJECT}")(type "KiCad")(uri "${{KIPRJMOD}}/{PROJECT}.kicad_sym")(options "")(descr "")))\n')
pro = os.path.join(OUT, PROJECT + ".kicad_pro")
if not os.path.exists(pro): json.dump({"meta": {"filename": PROJECT + ".kicad_pro", "version": 3}}, open(pro, "w"))
print("wrote", len(PARTS), "parts", len(wires), "wires")
