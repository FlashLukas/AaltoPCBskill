"""Level plan of the ring at 3.125 GHz, datasheet typicals (5 V amplifier supply). Writes level_table.txt."""
import math
def interp(x, t):
    for (a, p), (b, q) in zip(t, t[1:]):
        if a <= x <= b: return p + (q-p)*(x-a)/(b-a)
f = 3.125
G1 = interp(f, [(2.0,21.3),(4.0,20.8)]); G2 = interp(2*f, [(5.0,20.5),(8.0,18.7)])
P1 = interp(f, [(2.0,19.1),(4.0,17.6)]); P2 = interp(2*f, [(5.0,18.9),(8.0,17.3)])
CPL = interp(f, [(2.9,1.09),(3.2,1.08)]); C10 = interp(f, [(2.9,9.17),(3.2,9.53)]); F10 = interp(f, [(2.9,9.23),(3.2,9.47)])
SW = interp(f, [(2.0,1.0),(4.5,1.2)]); DSA = 2.1; CMB = 3.8; CMB2 = 4.1
LPF = interp(f, [(3.06,0.48),(3.9,0.66)]); LPF2 = interp(2*f, [(6.0,33.71),(8.3,29.24)])
HPF2 = interp(2*f, [(6.0,1.39),(6.6,1.05)]); HPF1 = interp(f, [(1.0,36.12),(3.25,44.07)])
YIG, OVER, PSAT = 39.0, 2.0, 10.0           # line loss, wanted small-signal excess, f0 level after U7 as reported in the paper (assumption, not a result)
PAD, PAD0, PAD12 = 1.85, 0.07, 12.12       # YAT-2A+ (AT2, AT3), YAT-0A+ (AT1), YAT-12A+ (AT4)
fixed = G1*3 - (CPL*2 + SW + DSA + CMB + LPF + 2*PAD + PAD0 + YIG)
ATT = round((fixed - OVER)*2)/2
def ring(psat):
    out = psat - PAD - LPF - CPL; rin = out - YIG; a = rin - CPL; b = a - SW; d = b + G1 - PAD0 - DSA - ATT; g = d + G1 - PAD - CMB
    return [rin, a, b, d, g, psat, out, psat - PAD - LPF - F10]
names = ["RF IN, from the delay line", "after U1 coupler", "U3 input", "U5 input", "U7 input", "U7 output (paper's level, assumed)", "RF OUT, to the delay line", "TAP OUT"]
A = ring(PSAT); L = [f"{n:<38s}{v:+6.1f} dBm" for n, v in zip(names, A)]
L.append(f"Loop gain with pump off: {fixed:+.1f} dB at SW1 = 0 dB, {fixed-ATT:+.1f} dB at {ATT:.1f} dB")
L.append("The pump lowers the gain by an unmeasured amount (estimate 3 to 10 dB)")
L.append(f"COUPLING IN for 8 dB below the pulse: {A[1]-8+C10:+.1f} dBm, so {A[7]-(A[1]-8+C10):.0f} dB outside from TAP OUT; start with 40 dB")
SATO = 1.0                                  # assumed soft limit of PMA3 at 2f: P1dB + 1 dB
def pump(ref, cl, hp, cm):
    i = ref - cl - hp; o = min(i + G2, P2 + SATO); return i, o, o - hp - PAD12 - cm
cl0 = interp(f, [(3.0,11.08),(3.5,12.38)])
lo, hi, worst = pump(14, cl0, HPF2, CMB2), pump(16, cl0, HPF2, CMB2), pump(14, 14.5, 2.0, 4.4)
L.append(f"Pump at U7 input: {lo[2]:+.1f} dBm (REF +14 and +16); U7 input P1dB at 2f {P2-G2+1:+.1f} dBm")
B = ring(P1 + 1)
L.append(f"Pump off, 2 dB excess: loop limits itself, RF OUT about {B[6]:+.0f} dBm")
open("level_table.txt","w",encoding="utf8").write("\n".join(L)); print("\n".join(L))
print(f"\nPump detail: U13 in/out, U7 in: REF +14 {lo}; REF +16 {hi}; REF +14 with datasheet worst losses {worst}")
leak = 16 - 11.4 - 25.0 - 2*HPF1 + G1 - PAD12 - CMB
print(f"f0 leakage of the doubler at U7 input, REF +16, filters only: {leak:.0f} dBm; signal there {A[4]:.1f} dBm. Board isolation will dominate.")
print(f"2f at RF OUT about {P2+SATO-PAD-LPF2-CPL:.0f} dBm")
F1 = 10**(1.4/10); F2 = 10**((1.4+PAD0+DSA+ATT)/10); NF = CPL + SW + 10*math.log10(F1 + (F2-1)/10**(G1/10)); kTB = -174 + 10*math.log10(60e6)
print(f"Noise figure from RF IN {NF:.1f} dB, noise {kTB+NF:.1f} dBm in 60 MHz, SNR {A[0]-kTB-NF:.0f} dB")
S = P1 + 1.5
tot = lambda *p: 10*math.log10(sum(10**(q/10) for q in p))
print(f"Misuse, RF OUT cabled to RF IN, SW1 at 0 dB, amplifiers at P1dB+1.5 = {S:.1f} dBm: U3 in {S-PAD-LPF-2*CPL-SW:+.1f}, U5 in {S-PAD0-DSA:+.1f} ({S-PAD0-DSA-4:+.1f} at 4 dB), U7 in {tot(S-PAD-CMB, hi[2]):+.1f} dBm incl. pump (limit +16 continuous)")
for v in (6.5, 9.0):
    for i in (0.25, 0.36): print(f"U11 at {v} V in, {i*1000:.0f} mA: {(v-5)*i:.2f} W, about +{(v-5)*i*33:.0f} C (33 C/W)")
print("Slots: 271 ns loop /4 = 68 ns, on 34 ns; /8 = 34 ns, on 17 ns; switch edge 16 ns")
worst = 3*19.2 - (59.2 - 2.3 + 0.2)          # datasheet min gain (from the 5 GHz limit) and max losses as the reviewer summed them, AT1 now 0 dB
print(f"Loop gain, pump off, SW1 = 0 dB, every part at its datasheet limit: {worst:+.1f} dB")
print(f"Board gain COUPLING IN to TAP OUT: {3*G1-C10-SW-DSA-CMB-LPF-2*PAD-PAD0-F10:+.1f} dB at SW1 = 0 dB, pump off (the outside path must lose more than this)")
