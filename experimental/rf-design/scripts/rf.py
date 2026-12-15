"""RF line and matching model: grounded coplanar line (conformal mapping), cascade of measured S-parameters."""
import cmath, math
def ellk(k):                                     # complete elliptic integral K(k), by AGM
    a, b = 1.0, math.sqrt(1-k*k)
    while abs(a-b) > 1e-12: a, b = (a+b)/2, math.sqrt(a*b)
    return math.pi/2/a
def cpwg(w, g, h, er, t=0.035):                  # mm; returns Z0, eps_eff (finite ground ignored, thickness as a width correction)
    d = 1.25*t/math.pi*(1+math.log(4*math.pi*w/t)); w2 = w + d*0.5; g2 = max(g - d*0.5, 0.02)
    k = w2/(w2+2*g2); k3 = math.tanh(math.pi*w2/4/h)/math.tanh(math.pi*(w2+2*g2)/4/h)
    q = lambda k: ellk(k)/ellk(math.sqrt(1-k*k))
    a, b = q(k), q(k3); ee = (a + er*b)/(a + b)
    return 60*math.pi/math.sqrt(ee)/(a+b), ee
def loss(w, h, er, ee, z, tand, f):              # dB/mm, dielectric + conductor (skin effect, roughness factor 1.5)
    lam = 299.792/f; d = 27.3*er/math.sqrt(ee)*(ee-1)/(er-1)*tand/lam
    rs = math.sqrt(math.pi*f*1e9*4e-7*math.pi/5.8e7)*1.5; return d + 8.686*rs/(z*w*1e-3)/1e3*1.2
SUB = {"RO4350B 0.254": (0.254, 3.66, 0.0037), "FR-4 prepreg 0.21": (0.21, 4.3, 0.02)}
def solve(g, h, er, z=50):
    lo, hi = 0.05, 3.0
    for _ in range(60):
        m = (lo+hi)/2
        if cpwg(m, g, h, er)[0] > z: lo = m
        else: hi = m
    return m
if __name__ == "__main__":
    print("maker's line on 0.254 mm RO4350B, 0.533 wide, 0.381 gap: %.1f ohm, eps_eff %.2f" % cpwg(0.533, 0.381, 0.254, 3.66))
    for n, (h, er, td) in SUB.items():
        w = solve(0.35, h, er); z, ee = cpwg(w, 0.35, h, er)
        print(f"{n}: 50 ohm width {w:.3f} mm at 0.35 mm gap, eps_eff {ee:.2f}, loss {100*loss(w,h,er,ee,z,td,3.125):.2f} dB per 100 mm at 3.125 GHz, {100*loss(w,h,er,ee,z,td,6.25):.2f} at 6.25 GHz")
        print("   tolerance: width +/-0.03 ->", *(f"{cpwg(w+s, 0.35, h, er)[0]:.1f}" for s in (-.03, .03)), "ohm; eps +/-0.1 ->", *(f"{cpwg(w, 0.35, h, er+s)[0]:.1f}" for s in (-.1, .1)))
    print("SMA pad 1.5 mm wide over L2 at 0.254 mm: %.1f ohm" % cpwg(1.5, 0.5, 0.254, 3.66)[0])
    for g in (0.35, 0.5, 0.7, 1.0): print("SMA pad with L2 and L3 cut away, ground at 1.5 mm, gap %.2f: %.1f ohm" % (g, cpwg(1.5, g, 1.5, 4.1)[0]))
    print("0402 pad 0.62 wide: %.1f ohm; LFCN pad 1.8 wide: %.1f ohm; coupler pad 0.76: %.1f" % (cpwg(.62,.35,.254,3.66)[0], cpwg(1.8,.35,.254,3.66)[0], cpwg(.76,.35,.254,3.66)[0]))
