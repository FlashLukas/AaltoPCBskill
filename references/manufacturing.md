# Phase 10: release packs and orders

Nothing here is uploaded or ordered by Claude. Prepare the files and the text; the owner submits.

## Release gate (before any pack is called ready)

Run after the outputs are generated, and again after any late change:

`python <skill>/scripts/release_gate.py --board pcb/<b>.kicad_pcb --generator pcb/build_pcb.py --gerbers <gerber dir>
 --bom <b>-bom.csv --sources design.py --allow-parity H1,H2,H3,H4 --out release/gate.md`

It runs DRC with parity on a temporary copy (rule file beside it), checks that every net class and pattern on the board
also exists in the build script, that no source is newer than the outputs, that every BOM line has an MPN, and that
every copper layer, Edge.Cuts and the drill file are present and complete. Any FAIL → no release; SKIP lines go into
the release record as "not performed". Never call a pack ready on an exit code or "0 errors" alone: the gate table goes
into the release record and the owner sees it. While the gate has a FAIL or the owner's checks are open, do not
write "ready" or "ready to upload" anywhere in the reply; say "pack built, not released" and list why.

If the owner skips stage B, still run the cheap measurements that catch costly faults before the pack: B1 heavy-path
widths (`check_power_paths.py`) and B2 copper on the outer layers inside the footprint of every screw head, washer,
standoff and heatsink face at another potential (iteration-2 test on CD-PWR G6: VP, REF5P and logic tracks 2.1–2.7 mm
from M3 holes over a VN heatsink, where the README asks 3.7 mm). First run on CD-PWR G6 (25 Nov 2026): DRC 0/0 passed, net classes
failed (11 HV patterns, among them EN_VPL and QA_G, exist only on the board).

## Milling pack (Wegstr + aaltoCAM)

- Gerbers: F.Cu, B.Cu, Edge.Cuts (+ masks, silk for reference). Excellon in mm, absolute origin, PTH/NPTH split.
- The Wegstr drills 0.2–1.1 mm; holes above 1.1 mm (terminal pins 1.2, USB shell 2.3, M3 3.2 NPTH) are milled as
  contours. Report the drill table split into drilled and milled holes. Board plus clamping margin within 140 × 200 mm.
- aaltoCAM project (TOML) with the `wegstr` postprocessor; isolation depth from the measured V-bit model in
  `references/make-or-buy.md`. If aaltoCAM is not checked out: `gh repo clone FlashLukas/aaltoCAM`.
- Bring-up note: which vias are wires, which THT pads carry top-side connections (should be none under bodies).

## Fab pack (aivon / ALLPCB)

- `<board>_rev<X>_fab_gerbers.zip`: all copper layers, masks, silk (`--subtract-soldermask`), paste, Edge.Cuts, drill
  (merged PTH+NPTH or split), drill map, job file.
- Ready-to-paste "Design requirements" text: layers and stack-up, size, quantity, thickness, copper weight (outer/inner),
  mask/silk colour, finish (HASL-LF; ENIG for fine pitch and hand-soldered wire pads; immersion silver or OSP for
  magnet/PPMS work because ENIG nickel is magnetic), min track/space, min drill, via size and tenting, NPTH holes,
  "no castellation / impedance / blind vias" (or the impedance spec), SMD side, connector overhang.
- Stencil text: frameless, smallest size, 0.12 mm (0.10 OK), apertures 1:1 from paste; say which paste layer is empty
  and mark the stencil TOP or BOTTOM.
- PCBA (if chosen): BOM with MPN per line, CPL from KiCad, polarity/pin-1 marks on F.Fab and silk, consigned parts list,
  DNP list.

## Hand-assembly pack (hand / stencil route)

- Placement-guide page from the routed board (`scripts/assembly/`, pipeline in `references/hand-assembly.md`),
  published as a private artifact; link in `CLAUDE.md` and the release record.
- Jig: `jig_A` / `jig_B` / `cam` `.scad` (+ `.stl` when OpenSCAD is installed), `jig_report.txt`, `jig.json` kept with
  the release snapshot; one set per board assembled in parallel. Printed in Phase 11 (PETG, ironing on top).
- Rebuild both on any outline, placement or BOM change; change the guide `key` when the step list changes.

## Parts orders

- BOM CSV from `design.py`: refs, qty, value, MPN, distributor no., footprint, checked flag.
- Distributor import CSV (Mouser BOM import: part no., qty, customer ref; Farnell/RS equivalents), sized for
  board qty + spares: ≥ 10 of cheap passives, spare ICs where lifecycle is at risk, one extra of anything low in stock.
- Stock scout re-check on order day; swap backordered parts for same-footprint equivalents and regenerate.
- Non-electrical items in the same order: storage box with dividers, eval boards, adapters, heat-set inserts, screws,
  standoffs, fans. Unconfirmed data stated plainly (e.g. an eval-board connector type not on the distributor page).

## Release record

- Snapshot all sources and outputs under the release rev; zip `<Board>Rev<X>_release_<date>.zip`; keep older zips.
- Project README: what the board does, files, rules, drill set, DRC result, circuit notes, a link to the commissioning
  manual (`references/commissioning.md`), open items.
- `CLAUDE.md` state updated; list the open decisions before the owner orders.
