# Phases 5 and 9: mechanics, box, CNC and printed parts

Route choice (catalog box, FDM, resin, Prover CNC): `references/make-or-buy.md`. Agents: enclosure CAD builder
(sonnet) and fit judge (opus) in `references/agents.md`.

## Phase 5: measure before placing

Before placement, capture in `brief.md` "Mechanics", measured in Fusion or Inventor (not estimated):
outline and holes; height available above and below the board over each region; wall distances; heatsink face and
screw positions; cable entries and partition holes; spacer sizes; connector faces that must line up with panel
openings. SmallDet rev 3 was re-laid out because a module body left only 0.5–4 mm above part of the board.

## Box design parameters

Write this table in the project (`mech/box.md`) before modelling; the CAD builder works from it.

| Parameter | Example / default |
|---|---|
| Board outline, thickness, mounting holes | from KiCad (Edge.Cuts, hole centres) |
| Tallest part above / below, keep-out zones | from STEP |
| Connector cut-outs: position, size, clearance | +0.3 mm FDM, +0.1 mm resin, +0.1 mm CNC per side; panel-mount nut clearance |
| Cooling: vents, fan, heatsink contact | |
| Mounting: standoffs, heat-set inserts, rails, feet, DIN rail | |
| Labels: embossed/engraved text, polarity, pinout | 0.6 mm emboss FDM, 0.3 mm resin, 0.2 mm engrave CNC |
| Shielding / grounding | metal box or conductive coating; panel bonded to GND or chassis as decided in Phase 0 |
| Material and process | PETG / ASA / resin / Al 6082 / PEEK … |

## FDM on Prusa MK4S (0.4 mm nozzle assumed; confirm)

- Split base and lid along the print plane so neither needs supports; put the board in the base on standoffs.
- Walls ≥ 1.6 mm (4 perimeters), floor/lid 1.6–2.0 mm; ribs instead of thick walls.
- Clearance board-to-wall ≥ 0.5 mm; holes +0.2 mm on diameter; sliding fits 0.3 mm per side.
- Threads in prints: use heat-set inserts, M2 to M6 are in stock (owner, 24 Nov 2026). Hole diameter and depth from the
  insert's datasheet; bosses ≥ 2× insert OD; walls around an insert ≥ 1.5 mm. No printed threads, and self-tapping into
  plastic only for lids opened rarely. Resin parts take inserts too, but press them in gently (resin cracks).
- Materials in stock: PLA, PETG, ESD ABS. PETG by default. ESD ABS for boxes, trays and holders around open boards or
  ESD-sensitive parts (RF front ends, photodiodes, MOSFET gates), and where PETG would run too warm (near power
  resistors or heatsinks); print it enclosed and expect some warping on large flat parts. PLA for jigs and fit tests.
  If a job needs ASA, PC or a high-temperature material, say so; it has to be ordered.
- Orientation: load along layers, not across; text on vertical faces reads better.
- Export 3MF (with the intended orientation) and STEP. Slicing is the owner's (his profiles); if asked,
  `prusa-slicer-console.exe --export-gcode --load <owner profile.ini> part.3mf`.

## Resin on Prusa SL1S

- For small precise parts: chip and sample holders, SMA brackets, light-tight optics mounts, fine text, alignment jigs.
- Resins in stock: Loctite ESD resins (parts that touch or hold sensitive devices: chip carriers, probe holders, test
  sockets), the full Prusa range (rigid/tough for precision parts), and flexible resins (gaskets, grommets, cable strain
  relief, vibration pads, soft clamps on boards). Name the resin in the part's drawing or file name.
- Walls ≥ 1 mm; holes and fits +0.1 mm; hollow large parts with drain holes; orient to minimise cross-section per layer
  and keep critical faces support-free.
- Brittle under screw clamping: use inserts or through bolts; no heat; check outgassing and cryo behaviour before use
  in vacuum or a cryostat (prefer PEEK/PTFE/G10 machined parts there).

## Prover 3030 CNC (machine profile in `references/make-or-buy.md`)

- Assumed limits: 300 × 300 mm, ~78 mm Z minus the 2 kW spindle and collet length, GRBL 1.1h, 2000 mm/min max feed.
  The 2000 mm/min ceiling limits aluminium removal rates; plan light cuts and say so on the CAM sheet.
- Typical jobs: aluminium front/rear panels with connector and display openings, heatsink angles and adapters (the
  CD-PWR shunt angle), RF cavity lids and shields, PEEK/PTFE/G10/brass holders for magnet or cryo work, FR4/G10 plates.
- Model in Fusion or Inventor; CAM in Fusion with its GRBL post by default. Claude may generate simple 2D GRBL G-code
  (drill, pocket, contour) itself only with a dry run in air at Z+ first; say so on the file.
- Provide a drawing (PDF) with stock size, zero point, tool list and depths for anything Claude did not CAM.
- RF shields: cavity dimensions below the first cavity resonance of the band, or add absorber; lid screws every
  ≤ λ/20 at the highest frequency along the seam.

## Fit check (Phase 9)

1. Export the board STEP with all models (home-made boxes with datasheet max height for parts without one).
2. Assemble board, box/heatsink, standoffs, fans, brackets, cables-as-cylinders in Fusion or Inventor.
3. Run the interference check; list every hit with its clearance; decide fix or accept (e.g. TO-220 leads trimmed by the
   owner). Measure panel openings against connector positions.
4. Save STEP and native files in `mech/`. Gate: no hits except listed, accepted ones; open mechanical points for the owner.
