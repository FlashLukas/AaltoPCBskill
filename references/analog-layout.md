# Low-noise analog placement: op-amps, in-amps, decoupling, supply lines

Read in Phase 2 (decoupling and filter parts go into `design.py`), Phase 6 (placement) and Phase 8 (stage B). The owner
checks layouts against these rules; show the measured numbers, not "placed per guidelines".

Sources: ADI MT-031 (grounding), MT-101 (decoupling), MT-070 (in-amp RFI), Kitchin & Counts "A Designer's Guide to
Instrumentation Amplifiers" (ADI, 3rd ed.), TI "Op Amps for Everyone" ch. 17 (board layout), the part's own datasheet
layout section (it wins over this file), and the owner's projects (CD-PWR rev D→E, SmallDet, RFswitch). Numbers below are
starting targets; deviate with a reason written in the placement note.

## Placement order

1. Floorplan by signal flow: inputs at one edge, outputs at another, power entry and power stages away from the
   sensitive inputs; logic and relays in their own area. Mechanics first (`references/enclosure.md`).
2. Per amplifier cluster: amplifier, then its feedback network, then input network, then decoupling, then output
   network. Place the cluster by script (`placement.py` pattern), then the clusters relative to each other.
3. Measure and show (below, `scripts/amp_layout_check.py`). Fix before routing; routing never repairs placement.

## Op-amp cluster

- **Inverting input / summing node is the most sensitive net.** Rf (and Cf) sit at the −IN and OUT pins, same side as
  the amplifier, shortest possible -IN copper, no via on -IN. Target: all parts on the summing node within ~5 mm of the
  pin; total -IN copper ≲ 5 mm (CD-PWR rev E: SUM farthest part 24 mm, was 90 mm in rev D — still long, accepted with
  reason).
- Parasitic capacitance on −IN lowers phase margin and adds noise gain (e_n × (1 + Z_f/Z_in) rises with C_in). For
  TIAs, high-gain and high-speed stages remove plane copper under the −IN pad, Rf/Cf pads and the −IN trace on the
  adjacent layer (cut-out ≈ pads + 0.5 mm); keep the plane everywhere else.
- **TIA / high-impedance (≲ 1 nA, ≥ 1 MΩ):** Cf directly across Rf (or a T-network) at the pins; Rf a thin-film or
  high-ohm part with low parallel capacitance (0805/1206, or two in series to halve C_par); guard ring around −IN on both
  outer layers, driven at the +IN potential (ground for a grounded-+IN TIA), mask opened on the guard; no other net
  between guard and node; input connector (BNC/triax) shield/guard straight to that guard. Below ~10 pA: no mask over the
  node, PTFE standoff or air-wired input, flux cleaned (state "board must be cleaned" in the bring-up notes).
- **+IN network** (bias R, filter) at the +IN pin; for low-drift DC match the source impedances seen by both inputs.
- **Output:** isolation resistor (Riso, 20–100 Ω) at the output pin when driving a cable, a capacitive load or an ADC
  input; feedback taken from before or after Riso as the datasheet's capacitive-load section shows.
- Inputs and outputs not parallel or adjacent over long runs (output → −IN coupling = unplanned feedback; 1 fF from a 1 V
  output into a 1 nA TIA input is already −64 dB at 100 kHz).
- **Thermal EMF (µV-level DC):** input resistor pairs symmetric, same orientation and size, at the same distance from heat
  sources (power op-amps, regulators, shunts, relay coils); no heat source within ~10 mm of a precision input pair;
  avoid air flow across one input only.
- Multi-channel: one cluster per channel, identical geometry (copy the cluster), channels not interleaved; crosstalk
  path = shared supply impedance → decouple per channel.

## Instrumentation amplifier (INA821/INA826/AD8421 class)

- **RG** directly at the RG pins, traces short and symmetric; no plane cut needed but no other net between them.
  Parasitic C on RG pins degrades AC CMRR and can peak the response (datasheet layout section).
- **Inputs as a pair**: equal length, side by side, same layers, same via count, from the sensor (Kelvin pads on a shunt)
  to the pins; route away from heavy current and switching nodes; no plane split under them.
- **RFI / input filter** (if any): R matched (≤ 1 %), C_cm matched C0G (≤ 5 %), C_diff ≥ 10 × C_cm so C_cm mismatch is
  swamped; f_diff = 1 / (2π R (2 C_diff + C_cm)), f_cm = 1 / (2π R C_cm) (Kitchin & Counts). Place the filter
  symmetric next to the pins.
- **REF pin** from a low-impedance source (buffer output or the ground point of the load); any series R at REF unbalances
  the internal divider and costs CMRR and gain accuracy. Take REF and the output to the next stage as a pair; REF ground at
  the ADC/next stage's ground point, not at a random plane via near the power stage.
- **Bias return**: floating sources (transformer, thermocouple, AC-coupled input) need a DC path for the input bias
  currents (10 kΩ–1 MΩ to REF/GND per input, or one to ground), else the output rails.
- **Kelvin sensing** (shunts): sense traces start on the inside of the shunt's sense pads, no load current in them, run as
  a pair to the in-amp; CD-PWR rev E routed them by rule (`sense_lines()`), never the autorouter.

## Supply-pin decoupling

- **100 nF X7R (0805 for hand assembly) at every supply pin**, pad-to-pad ≤ 2 mm target, ≤ 3 mm maximum, on the
  amplifier's side of the board. Current path: supply via → cap pad → pin, or cap between via and pin; never the via
  between cap and pin.
- **Ground of the cap**: its own via to the GND plane within ~0.5–1 mm of its GND pad (two vias for fast parts); not a
  shared long trace to a distant via.
- **Dual supplies**: each rail decoupled to GND at its pin; a rail-to-rail cap in addition only where the datasheet asks
  (some high-speed parts).
- **Local bulk**: 1–10 µF per amplifier pair or per cluster within ~10–20 mm, X7R/X5R (DC bias derated) or tantalum/polymer.
- Power op-amps (OPA549 class): datasheet-sized electrolytic + ceramic at each rail pin pair, ≤ 5–10 mm, short wide
  copper; their return current kept out of the small-signal ground area.
- References and ADCs: NR/filter cap on the reference's NR pin per datasheet, output cap at the pin; reference ground at
  the consumer's ground point.

## Supply lines and line filtering

- **At the board entry**: reverse-polarity protection, bulk (10–100 µF per rail), TVS if the supply cable is long or shared.
- **Per analog section**: RC (10–47 Ω + 10 µF: f_c 0.3–1.6 kHz) or ferrite + C to decouple sections and channels from each
  other and from the power stage. Ferrite + low-ESR ceramic resonates: damp with a series R (≈ √(L/C)), a lossy bead, or an
  electrolytic in parallel; check the RC drop at the stage's maximum current.
- **Low-noise rails**: post-regulate (low-noise LDO, NR cap) for precision references, TIAs and in-amps; keep the
  switching/fan/relay supplies on separate traces from the regulator out.
- **Signal lines entering from cables**: series R + C to GND (or ferrite) at the connector, ESD/TVS at the connector with
  its return to chassis/GND at the connector, then the trace to the amplifier; never route an unfiltered cable line
  across the board past sensitive nodes.

## Ground

- One continuous GND plane under the analog area (no slots under signal or return paths). Split grounds only for a
  stated reason (isolation barrier, power-stage return); then join at one defined point and route nothing across the gap.
- Large return currents (power stage, relays, fans, LEDs) return on their own copper to the supply entry, not through the
  analog area. Know where each heavy return flows (stage B B4).
- Two-layer milled boards: bottom = parts and routing, top = ground where needed, stitched; each ground island ≥ 2 vias
  or a local cap return (`references/kicad-flow.md`).

## Measure and show (Phase 6 gate, stage B B6/B10)

`python <skill>/scripts/amp_layout_check.py <board> --rails +15V,-15V,+5V --gnd GND --sensitive SUM,A_FB,INA_P,INA_N`
(KiCad's python) reports per IC supply pin the nearest decoupling cap on that rail (pad-to-pad mm) and its GND via
distance, and per sensitive net: parts, copper length, vias, layers, and the farthest pad from the net's first IC pin.
Write the table into the placement note; flag every value over the targets above with its reason or fix.
