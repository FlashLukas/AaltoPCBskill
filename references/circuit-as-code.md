# Phases 2–3: architecture, parts, circuit as code

## Architecture (Phase 2)

- Block diagram with letters (CD-PWR: A power entry … M fan control). Per block: function, key equation, chosen
  topology, rejected alternatives with the reason.
- Worst-case dissipation and the thermal path first: they set the mechanics and the outline. Check every load corner
  (CD-PWR's early table used the warm coil and missed the 186 W cold-coil case until rev G).
- Name the energy path for every stop: disable at full current, each supply lost, open load. A supply that cannot sink
  turns every disable into an energy-return problem (clamp, its supply, its energy limit, its reset).
- Gate: thermal budget closes at the worst corner with a stated air temperature; energy paths named.

## Part selection rules

- Pinout: datasheet of the exact orderable part and package, checked against the KiCad footprint pad numbering
  (`references/agents.md`, pinout extractor). Examples: NMA0505SC SIP 1 +VIN, 2 −VIN, 4 −VOUT, 5 0V, 6 +VOUT; ADP7182
  fixed TSOT-5 1 GND, 2 VIN, 3 EN, 4 NC, 5 VOUT.
- Ratings in every scenario, not only in normal use: regulator inputs during a lost supply, fuse DC voltage (ATO fuses
  are 32 V DC), fan voltage at maximum supply trim, MOSFET V_GS at the highest rail, PTC hold current at temperature
  (MF-USMF010 held only 0.08 A at 50 °C).
- MLCC DC bias: effective capacitance at the real bias vs the regulator minimum (2.2 µF 0805 at 10 V ≈ 1.2 µF; 10 µF
  1206 at 12 V ≈ 4–6 µF).
- Unregulated isolated DC-DC: output rises at light load (NMA up to ~2× below 5 % load): dummy load, check LDO abs max.
- Sequencing by RC on EN orders power-up only; say so and offer a supervisor (e.g. TPS3808) if power-down order matters.
- Cheap clamps (Schottky) where an abs max is a few hundred mV from ground.
- Decoupling and filtering are parts, so they live in the generator: one 100 nF per supply pin (named after the pin's IC,
  e.g. `C_U7_VP`), bulk per cluster, RC or damped ferrite filter per analog section, input RFI filters for in-amps
  (matched R, C0G C_cm, C_diff ≥ 10 C_cm). Rules and values: `references/analog-layout.md`.
- Give symbol pins their electrical type (power_in for supply pins): linked footprint pads then carry it, and
  `scripts/amp_layout_check.py` can tell a supply pin from an input tied to a rail (CD-PWR pads have no types: U16/U19
  pin 10, tied comparator inputs, need `--skip`).
- **Pin missing in a symbol = floating pad, and no KiCad check reports it.** ERC knows only the symbol, parity compares only what the
  netlist names, DRC accepts a pad without a net. On the YIG ring board ground pin 4 of the attenuator was lost this way and even
  the schematic review passed it. Compare every custom symbol with the datasheet's pin table (count and names). Then let the build
  script stop on numbered pads without a net; `scripts/release_gate.py` (line `pads`) checks the same. Give unused pins a
  no-connect pin in the symbol, so that they are known too.
- Stock, lead time, lifecycle on the day (stock scout). Same-footprint substitutes; buy spares where a distributor is
  dropping a part. Mark every unchecked distributor number; the BOM has a "checked" column.
- Milled boards: THT or large SMD; an SIP DC-DC beat an SMD one on both milling and stock (RFswitch).

## Circuit as code (Phase 3)

One generator file per board (`design.py`) plus a shared library (`netgen.py` on CD-PWR: `part()`, `R()`, `C()`,
netlist, BOM, pin tables, single-node check, shared connector pin map). Starting points to copy and adapt:

- Small board, KiCad-7 file format, kiutils: `RFswitch\RFswitch_Supply\scripts\` (`design.py`, `make_symlib.py`,
  `make_sch.py`, `make_fplib.py`, `make_pcb.py`, `routes.py`, `make_bom.py`, `check_net.py`, `drc.py`).
- Large board, KiCad 10, drawn schematic with a maze router, incremental board update:
  `KepcoFlash\KepcoFlashClaudeV1\cd-pwr\` (`netgen.py`, `design.py`, `sch_layout.py`, `schdraw.py`, `pcb\*.py`).
  These hard-code CD-PWR net names, coordinates and references: move those into a per-project config when reusing.

Each part carries: ref, value, description with orderable MPN and pinout in words, footprint, pin → net map, block,
distributor number, checked flag. Helpers add a part with its local decoupling (`opamp2()`, `relay()`).

Every decision goes into a comment next to the parts it touches, dated, with the finding ID:
`# 21 Nov 2026 (A-001): VCL is fed from VP ...`. These comments are the most reliable decision record.

Schematic: human-readable, with real wires, power symbols and functional blocks (net-label-per-pin only as a first
draft). Sheets that overflow continue on extra sheets. Title block with rev; branding "Polare" on silk, not Aalto.

Gates:
- Generator runs clean: no single-node nets except `NC_*`; `crosscheck.py` ALL OK between boards sharing a cable.
- Schematic netlist (kicad-cli export) = generator netlist, node set by node set; nets joined by label instead of wire
  are listed.
- ERC leftovers listed (e.g. `power_pin_not_driven` until PWR_FLAGs exist). PWR_FLAG is virtual: don't put one on a net
  already driven by a power_out pin.

## Per-revision regeneration

1. Back up `design.py` → `design.revN-1.py` (and schematic layout, netlist, docs, table generator).
2. Edit `design.py` with dated comments; run it; copy outputs; crosscheck.
3. Regenerate the schematic; parity 0 differences; export PDF.
4. Regenerate part list and node table for review (`make_tables.py`), mark new rows *N*.
5. Update the design doc (board changes, blocks, bring-up, limits), `01`, `05` Part N, `CLAUDE.md` state; run the
   doc-drift checker on changed figures.
