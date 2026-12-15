"""Mismatch and gain of the RF path on the real placement: measured S-parameters (Mini-Circuits, 25 C, read 15 Dec 2026) + the drawn lines."""
import cmath, json, math, os, random
from rf import cpwg, loss
HERE = os.path.dirname(os.path.abspath(__file__)); LEN = json.load(open(os.path.join(HERE, "rf_lengths.json")))["length"]
W, G, H, ER, TD = 0.50, 0.35, 0.254, 3.66, 0.0037; Z0, EE = cpwg(W, G, H, ER)
c = lambda db, ph: 10**(db/20)*cmath.exp(1j*math.radians(ph))
F = (3.095, 3.125, 3.155)
# S11 dB deg, S21 dB deg, S12 dB deg, S22 dB deg; nearest measured points
D = {
 "BDCA": [(-25.9,-15.1,-1.07,-468.2,-1.07,-468.2,-25.65,-16.4), (-26.1,-19.6,-1.08,-473.3,-1.08,-473.3,-25.9,-21), (-26.4,-23.6,-1.08,-478.4,-1.08,-478.4,-26.2,-26.5)],
 "SW": [(-21.4,10.3,-.744,-54.07,-.745,-54.07,-17.67,12.3), (-21.5,9.3,-.743,-54.4,-.743,-54.4,-17.8,12.3), (-22,6.1,-.74,-54.9,-.741,-54.9,-18.2,12.3)],
 "AMP": [(-15.30,58.25,21.148,-75.98,-26.1,158.6,-18.72,-67.1), (-15.22,57.1,21.146,-78.2,-26.1,156.8,-18.9,-68.8), (-15.13,55.5,21.143,-80.8,-26.1,154.7,-19.15,-70.8)],
 "DSA8": [(-22.45,47.4,-10.957,-167,-10.95,-167,-23.6,44.9), (-22.06,45.4,-10.987,-172,-10.98,-172,-23.3,44.1), (-21.76,43.9,-11.013,-177,-11,-177,-23.3,43.6)],
 "YAT0": [(-28.39,41.2,-.075,140.2,-.067,140.2,-28.4,49.9)]*3, "YAT2": [(-26.56,29.6,-1.844,141.6,-1.849,141.6,-27,20.5), (-26.48,28.1,-1.844,139.8,-1.848,139.8,-26.9,18.8), (-26.57,26.1,-1.843,137.7,-1.848,137.7,-26.8,16)],
 "EP2C": [(-22.91,-48.3,-3.52,-122.9,-3.521,-122.9,-16.08,44.1)]*3,
 "LPF": [(-34.35,138.2,-.257,-108.3,-.249,-108.7,-28.8,-159), (-36,138.9,-.261,-109.5,-.253,-109.9,-28.9,-164), (-37.9,141.2,-.265,-111.1,-.258,-111.5,-32.2,-161.6)],
 # 6.2 to 6.25 GHz
 "HPF": [(-16.09,-154.2,-.795,141.4,-.81,141.4,-16.62,-102)], "AMP2": [(-12.82,168.7,20.776,4.7,-26.87,-65.3,-21.14,166.1)], "YAT12": [(-25.32,57.1,-12.089,-79.6,-12.084,-79.4,-28.3,69.6)], "EP2C2": [(-16.78,46.4,-3.687,108.3,-3.686,108.3,-16.81,26.7)],
}
def T(s11, s21, s12, s22): return ((-(s11*s22-s12*s21)/s21, s11/s21), (-s22/s21, 1/s21))
def mul(a, b): return tuple(tuple(sum(a[i][k]*b[k][j] for k in (0, 1)) for j in (0, 1)) for i in (0, 1))
def S(t): return t[0][1]/t[1][1], 1/t[1][1], t[0][0]-t[0][1]*t[1][0]/t[1][1], -t[1][0]/t[1][1]      # s11 s21 s12 s22
def dev(n, i): r = D[n][min(i, len(D[n])-1)]; return T(c(*r[0:2]), c(*r[2:4]), c(*r[4:6]), c(*r[6:8]))
def line(L, f, z=None, ee=None):
    z = z or Z0; ee = ee or EE; a = loss(W, H, ER, EE, Z0, TD, f)*L/8.686; g = complex(a, 2*math.pi*f*math.sqrt(ee)*L/299.792)
    r = (z-50)/(z+50); e = cmath.exp(-g); d = 1-r*r*e*e; return T(r*(1-e*e)/d, e*(1-r*r)/d, e*(1-r*r)/d, r*(1-e*e)/d)
def series(C, f, esl=.4): z = 1j*(2*math.pi*f*esl) - 1j/(2*math.pi*f*1e9*C); return T(z/(z+100), 100/(z+100), 100/(z+100), z/(z+100))
LAUNCH = [("launch 5 mm", lambda i, f: line(5.08, f, 52.1, 3.0))]
d = lambda n: (n, lambda i, f: dev(n, i)); l = lambda n: (n, lambda i, f: line(LEN[n]*SC.get(n, 1), f)); cap = lambda n, C: (n, lambda i, f: series(C, f))
SC = {}
RING = LAUNCH + [l("RF_IN"), d("BDCA"), l("SW_IN"), cap("C1", 47e-12), l("SW_COM"), d("SW"), l("SW_ON"), cap("C2", 47e-12), l("LA1_IN"), d("AMP"), l("LA1_OUT"), cap("C4", 100e-12), l("AT1_IN"), d("YAT0"), l("DSA_IN"),
 d("DSA8"), l("LA2_IN"), d("AMP"), l("LA2_OUT"), cap("C10", 100e-12), l("AT2_IN"), d("YAT2"), l("PSA_SIG"), d("EP2C"), l("PSA_IN"), d("AMP"), l("PSA_OUT"), cap("C14", 100e-12), l("AT3_IN"), d("YAT2"), l("LPF_IN"), d("LPF"), l("LPF_OUT"), d("BDCA"), l("RF_OUT")] + LAUNCH
PUMP = [d("HPF"), l("PA_IN"), d("AMP2"), l("PA_OUT"), cap("C28", 100e-12), l("PA_AC"), d("HPF"), l("PUMP_HP"), d("YAT12"), l("PUMP_2F"), d("EP2C2"), l("PSA_IN")]
db = lambda x: 20*math.log10(abs(x))
def chain(ch, i, f):
    t = ((1, 0), (0, 1)); s = 0
    for n, fn in ch: m = fn(i, f); t = mul(t, m); s += db(S(m)[1])
    return S(t), s
if __name__ == "__main__":
    print(f"50 ohm line {W} mm wide, {G} mm gap on {H} mm RO4350B: {Z0:.1f} ohm, eps_eff {EE:.2f}\n")
    print("Ring, RF IN to RF OUT, attenuator at 8 dB, amplifiers small signal, pump off")
    g = []
    for i, f in enumerate(F):
        s, tot = chain(RING, i, f); g.append(db(s[1])); print(f"  {f:.3f} GHz: gain {db(s[1]):+.2f} dB (parts and lines added up {tot:+.2f}, mismatch {db(s[1])-tot:+.2f}); return loss in {-db(s[0]):.1f} dB, out {-db(s[3]):.1f} dB")
    print(f"  slope over the 60 MHz band: {max(g)-min(g):.2f} dB; loop gain with a 39 dB line: {g[1]-39:+.2f} dB at 8 dB, {g[1]-39+8+.08:+.1f} dB with the attenuator at 0 dB")
    ll = sum(LEN[n] for n, _ in RING if n in LEN); print(f"  drawn line length {ll:.0f} mm, line loss {-sum(db(S(fn(1, 3.125))[1]) for n, fn in RING if n in LEN):.2f} dB")
    random.seed(1); r = []
    for _ in range(400):
        SC.update({n: 1 for n in LEN}); ch = []
        for n, fn in RING:
            if n in D or n.startswith("C") or n.startswith("launch"): ch.append((n, fn)); ch.append(("x", (lambda e: lambda i, f: line(e, f))(random.uniform(0, 30))))
            else: ch.append((n, fn))
        s, tot = chain(ch, 1, 3.125); r.append(db(s[1])-tot)
    print(f"  if the phases between parts fell differently (400 random line lengths): mismatch {min(r):+.2f} to {max(r):+.2f} dB")
    print("\nReturn loss of the parts at 3.125 GHz, input / output (dB): " + ", ".join(f"{n} {-D[n][1][0]:.0f}/{-D[n][1][6]:.0f}" for n in ("BDCA","SW","AMP","DSA8","YAT0","YAT2","EP2C","LPF")))
    s, tot = chain(PUMP, 0, 6.25); print(f"\nPump path at 6.25 GHz, FL1 to U7, small signal: {db(s[1]):+.2f} dB (added up {tot:+.2f}, mismatch {db(s[1])-tot:+.2f})")
    for z, n in ((24.3, "launch over the full ground plane"), (52.1, "launch with L2 and L3 cut away")):
        for f in (3.125, 6.25): print(f"  {n}, {f} GHz: return loss {-db(S(line(5.08, f, z, 3.0))[0]):.1f} dB")
