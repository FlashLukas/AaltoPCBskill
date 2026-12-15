# Checklists

Give the relevant section to each reviewer. Adapt, don't pad: skip sections that don't apply and say so.

## Schematic (stage A)

A1 Pinouts, per part type
- [ ] Datasheet of the exact orderable part and package; pin function matches net function.
- [ ] Pin number = footprint pad number; pin 1 location; top vs bottom view; parts flipped, lying flat or with bent legs:
      physical leg length.
- [ ] Multi-contact parts (fuse holders, relays, FFC, SMA launch): contact grouping and cable map confirmed on hardware
      if the drawing is ambiguous.

A2 Connectivity
- [ ] Every IC supply pin on the right rail with its 100 nF; unused inputs tied; no single-node nets except NC.
- [ ] Isolated islands connect to board GND only where intended.

A3 Ratings, every part, in every scenario: voltage, continuous and pulse power at real temperature, temperature at its
location; capacitors with DC bias; fuses DC voltage, interrupting rating, I²t; connector current per contact.
- [ ] Derating: class-II ceramics (X7R/X5R) rated ≥ 2× the highest voltage they see incl. clamp peaks (on ±24 V rails
      with a 53.6 V clamp: 100 V parts), and their capacitance taken at that DC bias; electrolytics ≤ 80 % of rating;
      resistors ≤ 50 % of rated power and below their limiting element voltage (pulse rating for snubbers, dividers on
      HV); semiconductors against abs-max at the hottest corner. Each limit derived from the design values, not a typical.

A4 Signal levels per block at the supply extremes: input common-mode, output swing, logic thresholds, comparator ranges,
references and their loads.

A5 Node table: per net normal and fault voltage, continuous and peak current with duration, role (aggressor / victim /
power). It is the input to stage B.

A6 Scenarios (below) with corner sets and case counts.

## Fault logic (any board with latches, enables, supervisors or sequencing)

- [ ] Each logic block: which rail, from which voltage it works, what its outputs do below that.
- [ ] Default state of every disable path with no supplies, each single supply, the logic supply missing: must be "off".
- [ ] Power-up: ramps 5 ms to 3 s, each rail first by 0.1 and 1 s, one rail only; enable low, high, high before power.
- [ ] Power-down and sags at 1–10 000 V/s, just above and below each threshold; does a fault latch and stay?
- [ ] Back-feed: every input a powered external device can drive while this board is off (logic input clamps, ESD
      diodes, op-amp inputs, FET body diodes); the resulting rail voltage with real loads.
- [ ] Each latch: what sets it, what resets it, reset time with real rail discharge, can it set at power-up, collapse
      or a supply fault?
- [ ] Masks and delays: do they also act in a state they were not meant for?
- [ ] Two transistors on one node: who releases first; "band" states between thresholds.
- [ ] Leakage on high-impedance logic nodes at 85–125 °C; how much flips the state.
- [ ] V_th sets per transistor (early, late, cold, mixed); zener and reference limits.
- [ ] Single points: which single failure silently removes a protection; add a periodic test.
- [ ] Model includes input clamps, sub-threshold FETs, one-way regulators with loads, comparator minimum supply.

## Firmware handout (boards driven by code)

- [ ] `scripts/firmware/firmware_handout.py --check` without FAIL; every floating pin explained or given a resistor.
- [ ] Polarity, reset level, limits and who enforces each, every output in every state, unknowns listed; cold read done.

## RF additions

- [ ] `scripts/rf_layout_check.py` run with `--expect`, no FAIL, each WARN reasoned; rules and limits in
      `references/rf-layout.md`. Then every corner and launch looked at in a zoomed picture.
- [ ] Line impedance from the actual stack-up (substrate, thickness, copper, finish, mask over line or not); width and
      gap within the chosen process tolerance (milling: measured V-bit gap).
- [ ] Connector footprint from the connector datasheet (launch, ground pads, back-drill / keep-out), not a generic one.
- [ ] Ground continuity under every line; via rows on both sides, pitch ≤ λ/20 at the top
      frequency in the substrate; stubs ≤ λ/20; ≥ 2 ground vias per grounded RF or bias part.
- [ ] Bias tees, DC blocks, decoupling self-resonance in band.
- [ ] Coupling between lines and to digital/control nets; shield/cavity resonances.
- [ ] Non-magnetic parts and finish where the board sits in a magnet; cryo ratings.
- [ ] Calibration / de-embedding structures on the panel.

## PCB (stage B)

- [ ] B1 Current: every net above 0.3 A: narrowest copper, vias (count, drill, plating), thermal spokes; continuous
      and peak incl. fault pulses; IPC-2152; copper thickness written into the fab notes.
- [ ] B2 Clearance and creepage against working voltage incl. clamp peaks; isolated islands; keep-outs around screws
      and standoffs at another potential.
- [ ] B3 Kelvin: sense lines only from sense pads, as a pair, no load current.
- [ ] B4 Ground: where large return currents flow; loops through inter-board cables; plane integrity under analog parts.
- [ ] B5 Coupling: each victim net, nearest aggressor on the same and adjacent layer, parallel length, loop area.
- [ ] B6 Decoupling: `scripts/amp_layout_check.py` table reproduced; 100 nF pad-to-pad ≤ 3 mm on the IC's side, its GND
      via ≤ 1 mm, current path via → cap → pin; bulk per cluster; RC/ferrite filters per analog section (ferrite + ceramic
      damped); dual rails each to GND.
- [ ] B10 Low-noise analog (`references/analog-layout.md`): summing/−IN nodes short, no via, plane cut under TIA/high-gain
      −IN; guard rings on pA nodes driven at the right potential; in-amp RG at the pins, inputs as a symmetric pair, REF
      from a low impedance at the load's ground point, RFI filter matched (C_diff ≥ 10 C_cm); bias return for floating
      inputs; Riso at outputs driving cables; precision input pairs symmetric and away from heat; cable lines filtered at
      the connector.
- [ ] B7 Thermal and mechanical: lead lengths below the board, keep-outs, live tabs apart, bracket fit (STEP).
- [ ] B8 Manufacturability: chosen rule set (milling or fab), hand-assembly pad sizes, polarity marks, test points,
      connector orientation and heights. Vias inside or touching SMD paste pads (stencil reflow wicks paste down open
      holes: move off the pad or plug), whole board, by `scripts/via_in_pad.py`: FAIL when the via **drill circle**
      intersects an SMD pad (a "centre in pad" test misses drills partly in the pad); an own-net ring within 0.2 mm of a
      pad is a Note. Bodies and courtyards against the outline and the enclosure.
- [ ] B11 Every numbered pad has a net or a no-connect pin (`scripts/release_gate.py`, line `pads`): a pin missing in the symbol
      leaves a floating pad that ERC, DRC and parity do not report.
- [ ] B9 Reproduce the designer's DRC, power-path and analog reports.

## Scenarios (adapt; S-list from CD-PWR)

S1 cold load / thermal worst case; S2 hot load, saturation, wind-up; S3 load disconnected abruptly; S4 sense reference
missing; S5 output shorts (GND, each rail, chassis, output to output); S6 one supply lost; S7 all supplies lost under
load; S8 power-up and power-down sequencing; S9 disable at full output; S10 supply set wrong (high, low, asymmetric);
S11 overtemperature, fan stall, sensor open/short; S12 relay or controller events while enabled; S13 overdriven inputs,
ESD; S14 monitor outputs abused; S15 load range and loop stability; S16 regulator / reference / relay failed; S17 wiring
errors at the input; S18 grounding across boards; S19 long-term limits; S20 fuse coordination; plus brown-out at
1–10 000 V/s, partial supplies, back-feed into an unpowered board, repeated events, reset after a latch.

Report per scenario: what each relevant node does, any rating exceeded, whether the output stays controlled, what the
operator or controller sees.

Corner axes that mattered: ramp speed and order; enable state before power-up; V_th, zener and comparator V_IO/I_B
spread; capacitor tolerance and DC bias; temperature (leakage at 85/125 °C); load range.

## Verification methods

- Hand calculations as scripts, one per stage: each line = quantity, formula with values, result, limit, margin.
- ngspice without ngspice.exe: load KiCad's `ngspice.dll` from `C:\Program Files\KiCad\10.0\bin` with ctypes
  (example: `cd-pwr\review\stageA\sim\ngrun.py`). Behavioural models are fine if they model the real nodes; say when a
  vendor model was unavailable.
- Model rules: comparators as open-collector switches with the real hysteresis network and minimum supply (try both
  dead and alive near it); MOSFETs with sub-threshold conduction (EKV-like) where they set a threshold; logic input
  clamp diodes; regulators one-way with explicit loads; supplies that cannot sink when they can't; bulk capacitance per
  rail; leakage sources on high-impedance nodes.
- Run scenario × corner products and give counts.

## Release

- [ ] Stage A and every delta: no open Blocker/Major; Minors fixed or accepted in writing.
- [ ] Stage B done; DRC with parity 0 errors, 0 unconnected, listed leftovers only.
- [ ] Owner's checks done and recorded (mechanics, leg lengths, connector sides, cable buzz-out).
- [ ] Stack-up, copper weights, thickness, finish in the fab notes.
- [ ] BOM regenerated from `design.py`, every line with MPN, stock checked within the month, fallback listed.
- [ ] Assembly drawing (F.Fab refs incl. hidden silk refs), polarity marks.
- [ ] Hand route: guide page built (`build_steps.py`: not in any step: none; no FILL IN), every pin1 / plus / cathode
      step compared with the silkscreen on the page; heights MISSING filled from datasheets; `jig_report.txt` warnings
      answered; jig files in the release snapshot.
- [ ] Commissioning manual drafted (`scripts/commissioning/`, `references/commissioning.md`): rails with expected values
      and limits, supply and current limit, test points; finished with board A's values in Phase 12.
- [ ] Snapshot of every source and output under the release rev; nothing generated by hand.
- [ ] `scripts/release_gate.py` table in the release record: no FAIL; every SKIP explained.
- [ ] Owner approves before anything is uploaded or ordered.
