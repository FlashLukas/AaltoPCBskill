"""YIG Ising-machine ring electronics, 3.125 GHz. Single source for parts, nets and drawing.
Schematic study only: no layout, not for ordering. Notes and limits are in README.md."""
PROJECT = "YIG_Ising_RingRF"
MC = "YIG_Ising_RingRF:"
G = "GND"

def gnd(*p): return {str(n): G for n in p}

# value, MPN, distributor, order no., status on 15 Dec 2026
M, F = "Mouser", "Farnell"
C47p = ("47p", "GRM1555C1H470JA01D", M, "81-GRM1555C1H470JA1D", "in stock 978k")
C100p = ("100p", "GRM1555C1H101JA01D", M, "81-GRM1555C1H101JA1D", "in stock 612k")
C10p = ("10p", "GJM1555C1H100JB01D", M, "81-GJM1555C1H100JB01", "in stock 107k")
C10n = ("10n", "GRM155R71E103KA01D", F, "4326795", "in stock 305k")
C100n = ("100n", "C0603C104K5RACTU", F, "1288255", "in stock 5.6M")
C4u7 = ("4u7", "GRM21BR61E475KA12L", F, "", "in stock 870")
C10u = ("10u", "GRM21BR61E106KA73L", M, "81-GRM21BR61E106KA3L", "in stock 7.6M")
L18 = ("18nH", "LQG15HS18NJ02D", M, "81-LQG15HS18NJ02D", "in stock 1.0M")
L39 = ("39nH", "LQW15AN39NJ00D", F, "2840162", "in stock 8.5k; replaces 0402CS-39NXGLW (obsolete at Mouser)")
BEAD = ("120R", "BLM18PG121SN1D", F, "", "in stock 106k")
R50 = ("49R9", "CRCW040249R9FKED", M, "71-CRCW0402-49.9-E3", "in stock 2.9M")
R10k = ("10k", "RC0603FR-0710KL", M, "603-RC0603FR-0710KL", "in stock 4.5M")
R1k = ("1k", "RC0603FR-071KL", M, "603-RC0603FR-071KL", "in stock 3.4M")
SMA = ("", "132289", M, "523-132289", "in stock 10.6k")
AMP = ("PMA3-83LN+", "PMA3-83LN+", M, "139-PMA3-83LN", "in stock 6.6k")
YAT2 = ("2 dB", "YAT-2A+", "Mini-Circuits", "YAT-2A+", "maker >20k (min. 20 pcs); its page also shows 1178 at distributors")
YAT12 = ("12 dB", "YAT-12A+", "Mini-Circuits", "YAT-12A+", "maker >20k (min. 20 pcs); its page also shows 5.1k at distributors")
YAT0 = ("0 dB", "YAT-0A+", "Mini-Circuits", "YAT-0A+", "maker >20k (min. 20 pcs); its page also shows 15.3k at distributors")
CPL = ("BDCA1-10-40+", "BDCA1-10-40+", M, "139-BDCA1-10-40+", "in stock 1184")

fC4, fC6, fC8 = ("Capacitor_SMD:C_0402_1005Metric", "Capacitor_SMD:C_0603_1608Metric", "Capacitor_SMD:C_0805_2012Metric")
fR4, fR6, fL4 = ("Resistor_SMD:R_0402_1005Metric", "Resistor_SMD:R_0603_1608Metric", "Inductor_SMD:L_0402_1005Metric")
fFB, fSMA = "Inductor_SMD:L_0603_1608Metric", "Connector_Coaxial:SMA_Amphenol_132289_EdgeMount"

PARTS = {}   # ref: dict(lib, part, fp, nets, at=(x, y, angle, mirror), land, dnp)

def add(ref, lib, part, fp, nets, x, y, a=0, mir=False, land="", dnp=False, value=None):
    v = value if value is not None else part[0]
    PARTS[ref] = dict(lib=lib, value=v, mpn=part[1], dist=part[2], order=part[3], status=part[4], fp=fp,
                      nets={str(k): n for k, n in nets.items()}, at=(x, y, a, mir), land=land, dnp=dnp)

Y = 91.44   # the ring runs left to right along this line
# ---- connectors
add("J1", "Connector:Conn_Coaxial", SMA, fSMA, {1: "RF_IN", 2: G}, 25.4, Y, mir=True, value="RF IN (from YIG)")
add("J2", "Connector:Conn_Coaxial", SMA, fSMA, {1: "CPL_IN", 2: G}, 25.4, 71.12, mir=True, value="COUPLING IN")
add("J3", "Connector:Conn_Coaxial", SMA, fSMA, {1: "REF_IN", 2: G}, 391.16, 147.32, value="REF IN +14..+16 dBm")
add("J4", "Connector:Conn_Coaxial", SMA, fSMA, {1: "CLK_IN", 2: G}, 25.4, 50.8, mir=True, value="SPIN CLK 3V3 HIGH-Z")
add("J5", "Connector:Conn_Coaxial", SMA, fSMA, {1: "RF_OUT", 2: G}, 391.16, Y, value="RF OUT (to YIG)")
add("J6", "Connector:Conn_Coaxial", SMA, fSMA, {1: "TAP_OUT", 2: G}, 391.16, 60.96, value="TAP OUT")
# ---- injection coupler
add("U1", MC+"BDCA1-10-40", CPL, "YIG_Ising_RingRF:DZ944", {1: "RF_IN", 6: "SW_IN", 10: "CPL1_TERM", 5: "CPL_IN", **gnd(2,3,4,7,8,9)}, 50.8, Y, land="DZ944 / PL-004")
add("R1", "Device:R", R50, fR4, {1: "CPL1_TERM", 2: G}, 38.1, 82.55)
# ---- spin switch (HIGH = loop closed)
add("C1", "Device:C", C47p, fC4, {1: "SW_IN", 2: "SW_COM"}, 68.58, Y, 90)
add("U2", MC+"M3SWA-2-50DRA", ("M3SWA-2-50DRA+", "M3SWA-2-50DRA+", M, "139-M3SWA-2-50DRA+", "in stock 423"), "YIG_Ising_RingRF:DL805",
    {6: "SW_COM", 4: "SW_ON", 1: "SW_OFF", 2: "SW_CTRL", 5: "+3.3V", **gnd(3,8,9)}, 88.9, Y, land="DL805 / PL-120A")
add("C18", "Device:C", C100n, fC6, {1: "+3.3V", 2: G}, 78.74, 78.74)
add("C3", "Device:C", C47p, fC4, {1: "SW_OFF", 2: "SW_TERM"}, 102.87, 104.14)
add("R2", "Device:R", R50, fR4, {1: "SW_TERM", 2: G}, 102.87, 114.3)
add("C2", "Device:C", C47p, fC4, {1: "SW_ON", 2: "LA1_IN"}, 109.22, Y, 90)
# ---- clock buffer
add("R6", "Device:R", R10k, fR6, {1: "CLK_IN", 2: G}, 35.56, 57.15)
add("R8", "Device:R", R1k, fR6, {1: "CLK_IN", 2: "CLK_A"}, 52.07, 50.8, 90)
add("U10", "74xGxx:74LVC1G17", ("SN74LVC1G17DBVR", "SN74LVC1G17DBVR", M, "595-SN74LVC1G17DBVR", "in stock 2041"),
    "Package_TO_SOT_SMD:SOT-23-5", {2: "CLK_A", 3: G, 4: "CLK_Y", 5: "+3.3V"}, 73.66, 50.8)
add("C19", "Device:C", C100n, fC6, {1: "+3.3V", 2: G}, 58.42, 39.37)
add("R9", "Device:R", R50, fR4, {1: "CLK_Y", 2: "SW_CTRL"}, 91.44, 62.23)

def pad(ref, part, nin, nout, x, y, a=0):     # fixed attenuator; 0 to 30 dB versions share the footprint
    add(ref, MC+"YAT-A", part, "YIG_Ising_RingRF:MC1630", {2: nin, 5: nout, **gnd(1,3,4,6,7)}, x, y, a, land="MC1630 / PL-586")

def amp(u, nin, nout, rail, xs, xu, xb, refs, xc, nnext):
    ls, lb, fb, co, c1, c2, c3 = refs
    add(u, MC+"PMA3-83LN", AMP, "YIG_Ising_RingRF:DQ1225", {2: nin, 8: nout, **gnd(1,3,4,5,6,7,9,10,13)}, xu, Y, land="DQ1225 / PL-456")
    add(ls, "Device:L", L18, fL4, {1: nin, 2: G}, xs, 100.33)
    add(lb, "Device:L", L39, fL4, {1: rail, 2: nout}, xb, 77.47)
    add(fb, "Device:FerriteBead", BEAD, fFB, {1: "+5V", 2: rail}, xb, 55.88)
    add(c1, "Device:C", C10p, fC4, {1: rail, 2: G}, xb+8.89, 69.85)
    add(c2, "Device:C", C10n, fC4, {1: rail, 2: G}, xb+17.78, 69.85)
    add(c3, "Device:C", C4u7, fC8, {1: rail, 2: G}, xb+26.67, 69.85)
    add(co, "Device:C", C100p, fC4, {1: nout, 2: nnext}, xc, Y, 90)
amp("U3", "LA1_IN", "LA1_OUT", "V_LA1", 118.11, 129.54, 142.24, ("L1","L2","FB1","C4","C5","C6","C7"), 152.4, "AT1_IN")
pad("AT1", YAT0, "AT1_IN", "DSA_IN", 161.29, Y)
# ---- loop gain
add("U4", MC+"DAT-31R5A-PP", ("DAT-31R5A-PP+", "DAT-31R5A-PP+", M, "139-DAT-31R5A-PP+", "in stock 215"), "YIG_Ising_RingRF:DG983-2",
    {2: "DSA_IN", 14: "LA2_IN", 1: "ATT16_R", 15: "ATT8", 16: "ATT4", 17: "ATT2", 19: "ATT1", 20: "ATT0.5", 3: "DSA_NC3",
     5: "+3.3V", 6: "+3.3V", 9: "+3.3V", **gnd(4,7,8,10,11,12,13,18,21)}, 182.88, Y, land="DG983-2 / PL-180")
add("C8", "Device:C", C100n, fC6, {1: "+3.3V", 2: G}, 193.04, 69.85)
add("C9", "Device:C", C100n, fC6, {1: "+3.3V", 2: G}, 201.93, 69.85)
add("R4", "Device:R", R10k, fR6, {1: "DSA_NC3", 2: G}, 161.29, 109.22)
add("R5", "Device:R", R10k, fR6, {1: "ATT16_R", 2: "ATT16"}, 175.26, 110.49)
add("SW1", "Switch:SW_DIP_x06", ("loop gain", "A6S-6104-H", M, "653-A6S-6104-H", "in stock 108"),
    "Button_Switch_SMD:SW_DIP_SPSTx06_Slide_Omron_A6S-610x_W8.9mm_P2.54mm",
    {12: "ATT16", 11: "ATT8", 10: "ATT4", 9: "ATT2", 8: "ATT1", 7: "ATT0.5", **gnd(1,2,3,4,5,6)}, 182.88, 140.97, 90)
add("RN1", "Device:R_Network06", ("6x10k", "4607X-101-103LF", M, "652-4607X-1LF-10K", "in stock 735"),
    "Resistor_THT:R_Array_SIP7", {1: "+3.3V", 2: "ATT16", 3: "ATT8", 4: "ATT4", 5: "ATT2", 6: "ATT1", 7: "ATT0.5"}, 140.97, 132.08)
amp("U5", "LA2_IN", "LA2_OUT", "V_LA2", 205.74, 217.17, 228.6, ("L3","L4","FB2","C10","C11","C12","C13"), 240.03, "AT2_IN")
pad("AT2", YAT2, "AT2_IN", "PSA_SIG", 248.92, Y)
# ---- phase-sensitive amplifier: signal + 2f pump into an overdriven amplifier, then low-pass
add("U6", MC+"EP2C", ("EP2C+", "EP2C+", M, "139-EP2C", "in stock 7.7k"), "YIG_Ising_RingRF:DG1847",
    {12: "PSA_SIG", 19: "PUMP_2F", 3: "PSA_IN", **gnd(1,2,*range(4,12),*range(13,19),*range(20,26))}, 264.16, Y, land="DG1847 / PL-442")
amp("U7", "PSA_IN", "PSA_OUT", "V_PSA", 281.94, 293.37, 306.07, ("L5","L6","FB3","C14","C15","C16","C17"), 316.23, "AT3_IN")
pad("AT3", YAT2, "AT3_IN", "LPF_IN", 325.12, Y)
add("FL2", "RF_Filter:LFCN-3800", ("LFCN-3800+", "LFCN-3800+", M, "139-LFCN-3800", "in stock 7.1k"), "Filter:Filter_Mini-Circuits_FV1206",
    {1: "LPF_IN", 3: "LPF_OUT", **gnd(2,4)}, 340.36, Y)
# ---- pump, drawn right to left: doubler, high-pass, saturated amplifier, high-pass, level pad
YQ = 147.32
HPF = ("HFCN-5500+", "HFCN-5500+", M, "139-HFCN-5500", "in stock 2012")
add("U9", MC+"CY2-143", ("CY2-143+", "CY2-143+", M, "139-CY2-143+", "in stock 5140"), "YIG_Ising_RingRF:DG1847",
    {3: "REF_IN", 16: "DBL_OUT", **gnd(2,4,15,17,25)}, 370.84, YQ, mir=True, land="DG1847 / PL-476")
add("C27", "Device:C", C100p, fC4, {2: "DBL_OUT", 1: "DBL_AC"}, 353.06, YQ, 90)
add("FL1", "RF_Filter:HFCN-5500", HPF, "Filter:Filter_Mini-Circuits_FV1206-1", {1: "DBL_AC", 3: "PA_IN", **gnd(2,4,5,6)}, 335.28, YQ, mir=True)
add("L7", "Device:L", L18, fL4, {1: "PA_IN", 2: G}, 322.58, YQ+8.89)
add("U13", MC+"PMA3-83LN", AMP, "YIG_Ising_RingRF:DQ1225", {2: "PA_IN", 8: "PA_OUT", **gnd(1,3,4,5,6,7,9,10,13)}, 312.42, YQ, mir=True, land="DQ1225 / PL-456")
add("L8", "Device:L", L39, fL4, {1: "V_PA", 2: "PA_OUT"}, 299.72, YQ-13.97)
add("FB4", "Device:FerriteBead", BEAD, fFB, {1: "+5V", 2: "V_PA"}, 299.72, YQ-35.56)
for ref, part, fp, x in (("C29", C10p, fC4, 308.61), ("C30", C10n, fC4, 317.5), ("C31", C4u7, fC8, 326.39)):
    add(ref, "Device:C", part, fp, {1: "V_PA", 2: G}, x, YQ-21.59)
add("C28", "Device:C", C100p, fC4, {2: "PA_OUT", 1: "PA_AC"}, 292.1, YQ, 90)
add("FL3", "RF_Filter:HFCN-5500", HPF, "Filter:Filter_Mini-Circuits_FV1206-1", {1: "PA_AC", 3: "PUMP_HP", **gnd(2,4,5,6)}, 276.86, YQ, mir=True)
pad("AT4", YAT12, "PUMP_HP", "PUMP_2F", 261.62, 123.19, 90)
# ---- output coupler
add("U8", MC+"BDCA1-10-40", CPL, "YIG_Ising_RingRF:DZ944", {1: "LPF_OUT", 6: "RF_OUT", 10: "TAP_OUT", 5: "CPL2_TERM", **gnd(2,3,4,7,8,9)}, 363.22, Y, land="DZ944 / PL-004")
add("R3", "Device:R", R50, fR4, {1: "CPL2_TERM", 2: G}, 377.19, 81.28)
# ---- power
YP = 213.36
add("J7", "Connector:Screw_Terminal_01x02", ("6.5-9 V DC", "1715721", M, "651-1715721", "in stock 8.5k"),
    "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", {1: "VIN", 2: G}, 25.4, YP, mir=True)
add("C20", "Device:C", C10u, fC8, {1: "VIN", 2: G}, 43.18, YP+3.81)
add("C32", "Device:C", C10u, fC8, {1: "VIN", 2: G}, 52.07, YP+3.81)   # ceramic: an electrolytic here would not survive a reversed supply
add("U11", "Regulator_Linear:LT3045xMSE", ("LT3045EMSE", "LT3045EMSE#PBF", F, "4027547", "in stock 1311"),
    "Package_SO:MSOP-12-1EP_3x4.039mm_P0.65mm_EP1.651x2.845mm",
    {1: "VIN", 2: "VIN", 3: "VIN", 4: "VIN", 6: G, 7: "PGFB", 8: "VSET", 9: G, 13: G, 10: "+5V", 11: "+5V", 12: "+5V"}, 80.01, YP+2.54)
add("D1", "Device:D", ("1N4148W", "1N4148W-7-F", M, "621-1N4148W-F", "NOT in stock (on order); any SOD-123 1N4148W"),
    "Diode_SMD:D_SOD-123", {1: "PGFB", 2: "VIN"}, 80.01, YP-10.16, mir=True)
add("R10", "Device:R", ("49k9", "RC0603FR-0749K9L", F, "3495856", "in stock 527k"), fR6, {1: "VSET", 2: G}, 67.31, YP+26.67)
add("C24", "Device:C", C4u7, fC8, {1: "VSET", 2: G}, 76.2, YP+26.67)
for r, x in (("C21", 106.68), ("C22", 115.57), ("C23", 124.46)):
    add(r, "Device:C", C10u, fC8, {1: "+5V", 2: G}, x, YP+3.81)
add("C25", "Device:C", C4u7, fC8, {1: "+5V", 2: G}, 142.24, YP+3.81)
add("U12", "Regulator_Linear:MCP1700x-330xxTT", ("MCP1700T-3302E", "MCP1700T-3302E/TT", M, "579-MCP1700T3302E/TT", "in stock 102k"),
    "Package_TO_SOT_SMD:SOT-23", {1: G, 2: "+3.3V", 3: "+5V"}, 157.48, YP)
add("C26", "Device:C", C4u7, fC8, {1: "+3.3V", 2: G}, 172.72, YP+3.81)
add("R11", "Device:R", R1k, fR6, {1: "+5V", 2: "LED_A"}, 190.5, YP+3.81)
add("D2", "Device:LED", ("green", "150080GS75000", M, "710-150080GS75000", "in stock 173k"), "LED_SMD:LED_0805_2012Metric",
    {1: G, 2: "LED_A"}, 190.5, YP+13.97, 90)

NC = {"U11": ["5"]}                         # PG not used
NC_INTERNAL = {"U2": ["7"], "U3": ["11","12"], "U5": ["11","12"], "U7": ["11","12"], "U10": ["1"], "U13": ["11","12"],
               "U9": [str(n) for n in (1,*range(5,15),*range(18,25))]}

def nets():
    d = {}
    for r, p in PARTS.items():
        for n, net in p["nets"].items():
            d.setdefault(net, set()).add((r, n))
    return d

if __name__ == "__main__":
    n = nets()
    single = [k for k, v in n.items() if len(v) < 2]
    print(len(PARTS), "parts,", len(n), "nets; single-node nets:", single or "none")
