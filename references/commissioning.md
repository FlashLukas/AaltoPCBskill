# Commissioning manual (Phase 12, the last step)

Every board the skill takes to release ends with a commissioning manual: the procedure that turns an assembled board
into a working one, and the record that it did, one column per board. It applies to every route (milled, fab + hand
assembly, PCBA). The manual is drafted with the release pack in Phase 10, so it is ready when the boards arrive. It is
used on board A in Phase 11 and finished in Phase 12 with board A's measured values, then used on every other board.

Example: SmallDet Rev 3g (README, worked example step 8).
(private to the owner).

## What a manual holds

1. **Purpose** in two or three sentences: what the board does and what it feeds. Equipment needed (supply with current
   limit, DMM resolution, sources, screwdriver for the trimmers), and the safety lines: which load must not see an
   untested rail, the supply order.
2. **Connections:** every connector with what it is and its pins; every test point with its net.
3. **Sections, in this order**, each check with what to do, where to measure, the expected value with its reason (the
   set resistor, the gain, the datasheet typical) and limits:
   1. Before power: visual (bridges, polarity as on the guide page, cleaned), build options (0R links), ohms of every rail
      at its test point to GND.
   2. First power, current-limited: load unplugged, which connector and pins, the limit, the current on each supply.
   3. Rails: every rail at its test point, also where it reaches a connector (after a ferrite or a fuse).
   4. Adjustments: one check per trimmer: what it sets, the condition (inputs held, load off), the target, in the order
      they interact.
   5. Function: a known input and the expected output at each output, from the gains in the design notes; then the real
      load or sensor, with the values recorded as the reference for later.
   6. Close: label the board, export the record.
4. **Per board:** an input for each check, and notes (rework, deviations).

Expected values come from `01-limits-and-interfaces.md`, the design notes and the schematic text, never from the net
name alone. Say when a value is an estimate (currents from datasheet typicals) and replace it with board A's value.

## Pipeline

Scripts in `<skill>/scripts/commissioning/`. `KPY` = KiCad's python (`"C:\Program Files\KiCad\10.0\bin\python.exe"`),
KiCad closed. Outputs go to `<project>/commissioning/`.

| # | Command | Result |
|---|---|---|
| 1 | `KPY draft_commissioning.py pcb/<b>.kicad_pcb commissioning/commissioning.json --boards N [--rev X] [--sch <b>.kicad_sch]` | draft: connectors with pin → net, test points, rails (supply-looking net names, upstream first), trimmers, fuses, the six sections; schematic text notes copied as `hints` |
| 2 | designer edits `commissioning.json` (below) | every FILL IN filled, every `"guess": true` confirmed and deleted |
| 3 | `python build_commissioning.py commissioning/commissioning.json commissioning/` | exit 1 while anything is open (`--draft` builds anyway, marked); writes `commissioning.md` and `index.html` |
| 4 | publish `index.html` as a claude.ai artifact (`publishing-pages.md`), then declare the `downloads` capability (`{downloads: true}`) and republish, so "Export record (CSV)" works | private to the owner; link it in the guide page's last step (`link` field), `CLAUDE.md` and the release record |

The drafter's output for SmallDet: 24 checks, 6 rails (+12V, −12V, +6V, +6V_DET, −6V, −6V_DET), 2 trimmers, 38
schematic notes as hints, 22 FILL IN and 6 guesses. The filled manual has 31 checks.

## Designer edits (step 2)

- **Rails:** the drafter guesses ±5 % around the number in the net name. Replace it with the real value and tolerance:
  regulator set point (LT3045: 100 µA × R_SET), drop of series diodes and fuses on input rails, the rail at each
  connector it reaches. A rail without a test point gets a connector pin or a part pad to measure on.
- **Ohm checks:** the default (> 100 Ω, a short reads < 10 Ω) is fine for most rails; a rail with a low-value load to
  GND needs its own value.
- **First power:** which connector, the order, the current limit, and the expected current per supply with its sum
  (regulator quiescent + op-amps + LEDs + dividers). Say "estimate" until board A is measured.
- **Adjustments:** what each trimmer moves (from the schematic notes: offset ranges, gains), the condition, the target
  and its limits, and the order (the one upstream first).
- **Function:** a test that needs only bench gear (a DC source on an input, an expected output from the gain), then
  the real load. Delete connector rows the drafter added that are not outputs.
- **Safety:** a line for anything an untested board can damage (a sensor on the supply, a load), and for the supply
  order.
- Checks without min/max are fine for "record" values; the page cannot mark them pass or fail.

## The page

One column per board, an input per check: numbers accept `1.8k`, `4u7`, `−6.05` and a decimal comma. A value outside
min..max turns red, and the board chip in the header counts the values that are out. Tick checks are checkboxes. The
record is kept in the browser (per artifact), exported as CSV (`<key>-record.csv`) and printable. Export the CSV and
keep it with the project: the browser copy is not a record.

## Gate (Phase 12)

- Manual built without `--draft`; expected values of board A measured and written back as the reference; the page
  republished.
- Every board commissioned: no value out, or each one explained in the board's notes and in `CLAUDE.md`.
- Record CSV in `<project>/commissioning/`, link in the release record and the project README.
