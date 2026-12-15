# RF layout: lines, ground, bias, shielding

**Not verified on a real board yet** (the other parts of the skill are). Tell the owner so when using these rules, and plan a
test board or a measurement before relying on them.

Read in Phase 2 (stackup, parts, shield), Phase 6 (placement) and Phase 8 (stage B) for any board with lines above about
500 MHz. Measure with `scripts/rf_layout_check.py` and show the table; "0 DRC errors" and a good matching calculation say
nothing about corners, via rows or stubs. The part's own datasheet and evaluation-board layout win over this file.

Numbers marked **own** are calculations or working limits of this skill, not published rules. λ is the wavelength in the
substrate at the highest frequency that matters (count the harmonics and the pump): λ = 300 / (f_GHz · √εr) mm.

The rules are meant for boards up to about 10 GHz. Own calculation for a 50 Ω grounded coplanar line, 0.35 mm gap:

| Top frequency | RO4350B 0.254 mm: λ/20 | λ/4 | Line loss per 100 mm | FR-4 0.21 mm: line loss per 100 mm |
|---|---|---|---|---|
| 3 GHz | 2.6 mm | 13 mm | 1.1 dB | 2.1 dB |
| 6 GHz | 1.3 mm | 6.5 mm | 1.6 dB | 3.5 dB |
| 10 GHz | 0.78 mm | 3.9 mm | 2.1 dB | 5.2 dB |

Above about 6 GHz: no FR-4 under the lines, 0.5 mm vias at 0.8 mm pitch beside them, necks and stubs below 0.8 mm (an 0402
pad is already about that long), and a field simulation of the connector launch, the bends and the part pads before ordering.

## Rules

| # | Rule | Limit | Basis |
|---|---|---|---|
| R0 | Every RF net is drawn as an RF line | count from the schematic (`--expect`) | own |
| R1 | No square corners | arc, or a calculated miter | [1], [2] |
| R2 | Bend radius | ≥ 3 line widths | [1], [2] |
| R3 | Line keeps its 50 Ω width; a neck at a small pad is short | neck ≤ λ/20 | own |
| R4 | Stubs: test points, shunt parts, unused branches | ≤ λ/20; put the pad on the line where possible | own |
| R5 | Coplanar gap constant on both sides | as calculated for the stackup, ± 0.06 mm | own |
| R6 | Solid ground on the next layer under line and gaps, never shared with signals or supplies | no break except listed launch cut-outs | [1], [3] |
| R7 | Row of ground vias on both sides of each line | pitch ≤ λ/20; above λ/10 is an error | [4]; λ/10 own |
| R8 | The two via rows stand close together | < λ/4 between them, below half a wavelength in any case | [5] for the effect; limits own |
| R9 | Ground vias at each grounded RF or bias part, not shared with another part | ≥ 2 at the pad | [1], [3]; 0.75 mm own |
| R10 | Ground paddle of RF chips: as many vias as fit | ≤ 0.5 mm² of paddle per via | [1]; number own |
| R11 | Lines of different stages apart, no long parallel run | none longer than λ/20 within 4 W + 2 gaps | [1]; limits own |
| R12 | Neighbouring inductors at right angles | within 10 mm | [3]; distance own |
| R13 | No floating copper near RF, no copper thieving by the fab | every piece has a via; write it in the fab notes | [3] |
| R14 | Gain between two points of one board below the isolation, with margin | about 45 dB is the practical isolation of a small open board; from about 30 dB cascaded gain plan walls and shielded supplies | [1], [6]; 10 dB margin own |
| R17 | Ground gap beside wide RF pads (connector launch) | not narrower than the line gap − 0.06 mm, unless calculated | own, found in review |
| R15, R16 | Shield box or lid: first resonance above the band | f = 150 · √(1/a² + 1/b²) GHz, a and b in mm, ≥ 1.2 f_max | own (empty low box) |

Not checked by the script, look at them:

- **Layer change of an RF line:** avoid it; otherwise ≥ 2 vias in parallel, diameter about the line width [1], and ground
  vias beside them.
- **Crossing lines:** only with a ground layer between them [1]. Digital lines not on the RF layer; supplies on their own.
- **Supply:** star from one large capacitor, small ones at each stage [1]. Every value works only below its self-resonance
  (0402 from [1]: 20 pF to 2.5 GHz, 100 pF to 800 MHz, 1 nF to 250 MHz, 1 µF to 60 MHz): smallest one nearest the choke.
- **Via inductance:** about 1.3 nH for a 0.25 mm via through 1.6 mm [3], 25 Ω at 3 GHz. Thin top dielectric and two vias.
- **Connector launch:** the wide centre pad over a close ground is far below 50 Ω (about 14 Ω in [7]). Cut away the inner
  grounds below it, keep a lower one, ground vias beside it. Calculate it for the stackup.
- **Opening in a shield wall for a line:** width a lets waves above 150 / a GHz through (a in mm, **own**); keep it ≤ 4 mm.
- **Solder mask** over or off the line: decide once, the 50 Ω calculation has to match.

## If code controls the board

Switches, attenuators, synthesisers, pulse clocks: write the firmware handout for the session that programs them
(`references/firmware-handout.md`, section "RF boards"). Filled example: `experimental/rf-design/firmware-handout/HANDOUT.md`.

## Order of work

1. Stackup and line calculated, λ/20 written down, and the fab asked to confirm the impedance.
2. Floorplan as one straight chain, largest gain steps far apart, output away from the input. Turn a chip, or shift the
   whole row, so that the line enters its pin straight. Never bring a line back on itself to reach a pin.
3. Per stage: chip, DC blocks in the line, shunt parts touching the line, choke at the output pin, smallest capacitor at
   the choke, then the larger ones.
4. Lines with arcs, then via rows along them by script, then two vias per grounded part, then the general ground grid.
5. Run the checker. FAIL gets fixed, WARN gets a reason in the placement note. Usual reasons: a choke or capacitor stands
   where the next via belongs; two throws of one switch run side by side to their own parts.
6. Look at the picture at high zoom. Then matching over the drawn lengths; corners and launches need a field simulation if
   the return loss has to be better than about 20 dB.

## Running the check

```
"C:/Program Files/KiCad/10.0/bin/python.exe" scripts/rf_layout_check.py board.kicad_pcb \
  --width 0.50 --gap 0.35 --er 3.66 --fmax 6.25 --expect 32 --gain 49.6 --box 21x26 --out rf_check.md
```

Fill the zones first. It knows grounded coplanar lines on one outer layer; for microstrip ignore R5 and R7. Always give
`--expect`: a line drawn at another width is not recognised as RF and would leave the check silently (found with a planted
fault). Tested on 15 December 2026 with four planted faults (vias removed, wrong width, hole in the reference ground, stub) and on
a layout with square corners, all reported. The result is geometry, not a simulation.

## Traps

- **Checks that cannot see bends.** DRC, schematic parity and the matching calculation do not look at corners: a line that folds
  back on itself with a square corner passes all three. Run the checker, then look at the zoomed picture.
- **Supply tracks as wide as the RF line** are taken for RF lines by the checker and give dozens of false FAILs. Name them with
  `--dc`; `--expect` still catches an RF net named there by mistake.
- **A control pin between the two RF outputs of a switch** (M3SWA-2-50DRA+, pin 2): its track cuts the ground strip between the lines
  off from the ground pin, and the strip disappears or floats. Put the control via right at the pin and ground vias into the rest of
  the strip. The remaining 1 mm goes into the report with `--accept 'x,y,r:reason'`.
- **RF lines drawn first, supplies later:** the ground-via rows are already closed then. Place all lines, then generate the vias.
- **Supply into a shield compartment:** bury it on a layer between two grounds, one branch per amplifier, and cross below the RF line
  only under unbroken ground.
- **Clearance rule for fine-pitch pads that also catches the ground pour.** A KiCad rule such as "any pad, 0.15 mm" lets the pour
  close in on the connector pads: 0.155 instead of 0.35 mm, 40 Ω instead of 48 Ω at the launch (2D calculation). Limit the rule to
  pad against pad and track, not zones. The checker measures it as R17.
- **With the wider gap the pour no longer reaches ground pins between RF pins.** Join every ground pin of a chip to its paddle with a
  short track. That is also the shortest RF ground.
- **Open vias in the paddles.** One amplifier paddle gets 0.085 mm³ of solder from the stencil, its six holes hold 0.29 mm³. Order
  them filled and capped (IPC-4761 type VII), or keep the paste windows off the holes.
- **Live parts beside a shield wall.** A wall 0.2 mm off its place, or its solder, shorts parts that sit 0.2 mm from the strip. Keep
  0.5 mm between the bare strip and every pad or via that is not ground.

## Sources

1. Analog Devices / Maxim, [PCBs Layout Guidelines for RF & Mixed-Signal](https://www.analog.com/en/resources/technical-articles/pcbs-layout-guidelines-for-rf--mixedsignal.html)
2. Microwaves101, [Mitered bends](https://www.microwaves101.com/encyclopedias/mitered-bends) (miter formula for W/H 0.25 to 2.75)
3. Analog Devices / Maxim, [Avoid PC-layout "gotchas" in ISM-RF products](https://www.analog.com/en/resources/technical-articles/avoid-pclayout-gotchas-in-ismrf-products.html)
4. Wikipedia, [Via fence](https://en.wikipedia.org/wiki/Via_fence)
5. Flexcompute, [Grounded CPW with via fence](https://docs.flexcompute.com/rf/latest/examples/grounded-cpw-via-fence/) (side grounds without vias resonate)
6. Analog Devices / Maxim, [MAX2242 application issues](https://www.analog.com/en/resources/technical-articles/the-max2242-power-amplifier-crucial-application-issues.html)
7. Altium, [SMA edge connector transitions](https://resources.altium.com/p/sma-edge-connector-transitions-rf-pcb)
