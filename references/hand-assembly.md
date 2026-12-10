# Hand assembly: placement-guide page and placement jig

For the assembly route "hand / stencil + paste" (`references/make-or-buy.md`). Built in Phase 10 from the routed board,
with the release pack, so the jig is printed and the page is ready before the boards arrive. Used in Phase 11.
Origin: SmallDet Rev 3g handout (owner, Dec 2026): 4 layers, 59 × 58 mm, 18 top and 55 bottom SMD parts, three boards
assembled in parallel. Stencil and paste, top side reflowed on the hotplate, bottom side with hot air, hand soldering as
the fallback.

## Decide in Phase 1 (with the assembly route)

Ask the owner, and record the answers in `05-decisions.md`:
- **Boards in parallel** (N, 1–8): the page tracks every board, and the jig needs one set of plates and a cam per board.
- **Guide page**: default yes for any stencil board with more than ~15 SMD parts or with parts on both sides.
- **Jig**: default yes when the board is stencilled. On depth level Light, the default is the page only, unless the
  board has SMD parts on both sides.

## Layout hints (Phase 6)

- **Cam corner:** leave one board corner or rounded ear free for the cam. The cam's recess reaches about 1 mm into the
  corner, so no part body should sit there on either side.
- **Polarity on pad 1:** diodes and TVS have K on pad 1, tantalums have + on pad 1, ICs have pin 1 on pad 1. KiCad's
  stock footprints follow this; check custom footprints, because the page draws its marks on pad "1".
- **3D models:** keep a 3D model on every footprint that has a body. Without one there is no height measurement, and
  the part needs a manual height from its datasheet.

## Pipeline (Phase 10, hand route)

Everything is derived from the routed `.kicad_pcb`, never retyped. Outputs go to `<project>/assembly/`. Close KiCad
first. Scripts are in `<skill>/scripts/assembly/`. `KPY` = `"C:\Program Files\KiCad\10.0\bin\python.exe"`, and `python` =
the system Python.

| # | Command | Result |
|---|---|---|
| 1 | `KPY extract_board.py pcb/<b>.kicad_pcb assembly/board.json` | outline, holes, parts, pads, thickness, model paths |
| 2 | `python part_heights.py pcb/<b>.kicad_pcb assembly/board.json assembly/heights.json [--manual assembly/heights-manual.csv]` | height of each part above the top and below the bottom, from kicad-cli STL per part (about 1 s per part, serial) |
| 3 | `python draft_steps.py assembly/board.json assembly/heights.json assembly/steps.json --boards N [--bom <b>-bom.csv] [--labels assembly/labels.csv] [--rev X]` | draft step list |
| 4 | edit `steps.json` (below), then `python build_steps.py assembly/board.json assembly/steps.json assembly/data.json [--labels assembly/labels.csv]` | must print "not in any step: none" and exit 0 |
| 5 | `python build_page.py assembly/data.json <skill>/scripts/assembly/page_template.html assembly/index.html` | self-contained page (~25–60 kB) |
| 6 | publish `assembly/index.html` as a claude.ai artifact (`publishing-pages.md`) | private to the owner; put the link in `CLAUDE.md` and the release record |
| 7 | `python jig_gen.py assembly/board.json assembly/heights.json assembly/jig [--config assembly/jig.json]` | `jig_A.scad` / `jig_B.scad` for each pasted side, `cam.scad`, `.svg` previews, `jig_report.txt` |
| 8 | `openscad -o jig_A.stl jig_A.scad`, same for B and the cam | STL for PrusaSlicer. OpenSCAD 2021.01 is installed (`C:\Program Files\OpenSCAD\openscad.com`, winget `OpenSCAD.OpenSCAD`): SmallDet plate A 41 s, B 20 s, cam 2 s |

Notes on the steps:
- **Step 2:** every part listed as MISSING (no model file) needs a row `ref,above_top,below_bottom` from its datasheet
  in `heights-manual.csv`; rerun with `--manual`. A missing tall part makes the jig too shallow. Never run kicad-cli
  exports in parallel: the instances share a temp file and swap results (seen on RFswitch: C4 got U1's height).
- **Step 4, the designer edits `steps.json`** (it is a draft; the drafter guesses):
  - **Order:** check it against the rules below. Merge or split steps.
  - **Unplaced items:** SMD footprints without paste (wire pads, test pads) are already in `exclude`, with a "wires and
    flat pads" process step per side; say which wire goes where. THT comes from the footprint attribute, so the thermal
    vias of an exposed pad don't make an IC THT.
  - **Trays:** `tray` text, or `label: [value, pkg]` that matches the printed organiser `labels.csv`
    (`tray,front_value,front_pkg,back_value,back_pkg`).
  - **Notes for known traps:** look-alike parts (LT3045 / LT3094), the wrong bag (22 µF 1210, not the 10 µF bag),
    plastic bodies to keep hot air off.
  - **Polarity:** every `pin1` / `plus` / `cathode` guess, checked against the part's marking and the footprint's pad 1.
    The drafter calls LEDs `cathode`, SOT-23 diodes `pin1`, and a diode `bidir` when "bi" or "bidir" appears in its
    value or BOM MPN text.
  - **The last step, "Commissioning":** set its `link` to the published commissioning page
    (`references/commissioning.md`); the values live in the manual, not in the guide. The builder refuses any
    "FILL IN" text left in, the link included.
- **Steps 6 and 7, checks before the pack is called done:**
  - Open the page once and step through every polarity step, comparing the marks with the silkscreen or the 3D view.
  - Read `jig_report.txt`: no warnings, or each one answered in `jig.json`. Look at the `.svg` previews.

## Step-list rules

1. **Side order:** the side with the tall, heavy and heat-sensitive SMD parts goes first, on the hotplate. The other
   side goes second, with hot air. The first side never reflows again, except for heat that conducts through.
2. **Within a side:** passives, then diodes, transistors and ICs; trimmers, connectors and tall parts last. Low before
   tall. EP and fine-pitch ICs come late, so nobody reaches over them with tweezers.
3. **One step per value + footprint.** Place it on all N boards before the next step; that cuts tray opening and
   mix-ups by N.
4. **Hand work at the end:** THT and wire pads (the wire step lights its pads through `show`), then clean and inspect,
   and the last step points to the commissioning manual.
5. **Every part step carries:** value, package, refs (count per board and for all boards), tray or label, MPN,
   polarity class, and a one-line warning for known traps.

| Polarity class | Meaning | Mark on the page |
|---|---|---|
| `pin1` | ICs, trimmers, connectors, 3-pin diodes | magenta circle on pad 1 |
| `plus` | tantalum and electrolytic: the band is + | bar at the pad-1 end, "+ band" |
| `cathode` | diodes, TVS, LEDs: the band is K | bar at the pad-1 end, "K band" |
| `bidir` | bidirectional TVS, either way round | grey box |
| `none` | no polarity | grey box |

## The page (`page_template.html`)

- **Board view:** the real outline, holes and pads. The current step's parts pulse in safety yellow (#ffe600), parts
  already placed on the selected board are grey, and polarity marks are drawn on the copper.
  - Bottom-side steps draw the board mirrored, as it looks after flipping.
  - "Zoom to parts" frames the current refs plus 7 mm.
- **Step card:** value, package, refs, a red polarity box for `pin1` / `plus` / `cathode`, tray, MPN, and one toggle
  per board.
- **Step list:** grouped by phase, one progress dot per board. Click a row to jump to that step.
- **Keys:** ← → change step, Space marks done on all boards and moves on, 1..N tick one board.
- **Progress** is kept in `localStorage`, per guide key, on that device only. Reset has an inline confirmation.
- **Design:** light and dark themes with fixed board colours, IBM Plex Sans, touch targets of at least 48 px, respects
  reduced motion.
- **Title, subtitle, board count and storage key** come from `steps.json`. Change `key` when the step list of a new
  revision changes, so old ticks don't carry over.

## The jig (`jig_gen.py`)

One plate per pasted side, plus a cam clamp. Print one set per board assembled in parallel.

- **Pocket:** board outline + `cl` (0.2 mm), depth = board thickness − 0.2, rounded down to a 0.2 mm layer (1.4 mm for
  a 1.6 mm board).
  - The board stands 0.2 mm proud, so the stencil rests on the board, not on the plastic.
  - An irregular outline gives one-way-only insertion for free; no pegs are needed.
- **Plate A** (top side up) and **plate B** (bottom side up, mirrored pocket):
  - **Reliefs** under the other side's parts: each part's own height + 0.8 mm (the per-side maximum when the height is
    missing).
  - **THT leads** of parts on the up side: lead length + 0.6 mm under the lead area only.
  - **Flat SMD or wire pads** (`flat` in `jig.json`, default `TP*`): 1.0 mm.
  - **Through-cut:** a relief deeper than the plate allows (thickness is 8–16 mm, with 2.6 mm of floor under the deepest
    relief) becomes a through-cut.
- **Finger notches:** Ø14 mm, 4 mm deep, on two opposite edges away from the cam. Auto-placed at the left and right
  edge midpoints, or top and bottom when the cam is too close.
- **Labels:** engraved 0.6 mm in a strip off the pocket, on the edge opposite the cam: "A TOP SIDE UP", the board name,
  "cam: turn CW to lock". Font: Liberation Sans (bundled with OpenSCAD).
- **Cam:**
  - **Placement:** lateral and flush, nothing above the board surface. It pushes on a convex corner or rounded ear. The
    pivot sits 6.0 mm from the board edge at 45° outward, so one cam seats the board into the opposite walls in X
    and Y.
  - **Corner choice:** `cam: "auto"` picks the corner whose recess hits no relief. A rounded ear's centre and radius are
    fitted from the outline, or set `{"c":[x,y],"ear":r,"dir":"BR"}`.
  - **Profile:** spiral r = 5.0 → 6.6 mm over 120°, a 30° dwell, then a slow return. The lead angle is about 7.5°,
    below the friction angle of PETG on FR4 (about 17°), so the cam holds itself. Contact is at r ≈ 6.0–6.3 mm,
    leaving 0.3–0.6 mm of squeeze in reserve.
  - **Dimensions:** cam 2.8 mm thick in a 3.0 mm recess (radius 7.1 mm), so its top sits 0.2 mm below the surface.
    Integral Ø5 × 4 mm pin in a Ø5.25 mm blind hole. Slot 9 × 1.2 mm for a screwdriver or coin, and a triangle
    pointing at the lobe.
  - **Flip:** the cam is printed pin up and installed pin down, so the profile is drawn at −θ and clockwise locks as
    seen from above. One cam fits both plates.
- **Checks in `jig_report.txt`:**
  - pivot-to-edge distance (target 6.0 mm);
  - cam recess against reliefs;
  - floor left under the board (warns below 25 %) and edge support (warns below 35 %);
  - plate size against the MK4S bed (250 × 210 mm, `bed` in `jig.json`).
- **Printing:**
  - PETG, 0.2 mm layers, ironing on the top surface so the stencil lies flat.
  - Plates print pocket up and the cam pin up. No supports.
  - Fit-test with a bare board first. If it is tight, set `cl` to 0.25 and regenerate.
- **Limits:**
  - **Never reflow in the jig:** PETG softens around 80 °C, and in jig B the board's top face touches the plastic. Lift
    the board out with the notches onto the hotplate, or onto standoffs at the mounting holes for hot air.
  - **Moving boards:** move freshly placed boards gently; the paste's tack holds 0805 parts.
  - **New revisions:** a changed outline or part layout needs a regenerated jig, which takes about a minute.

## Who does what

- **Script runner (sonnet, low effort):** runs steps 1–3 and 5–8 and returns the script outputs and `jig_report.txt`.
- **Designer:** edits `steps.json` (order, trays, traps, polarity, the power-up values), publishes the page, and checks
  the polarity marks.
- **Owner:** slices and prints. The script runner makes the STLs with OpenSCAD and, for the record, renders
  (`openscad -o view.png --imgsize=1400,1000 --viewall --autocenter --colorscheme=Tomorrow` on a small .scad that imports
  the plate STL and the board from `kicad-cli pcb export stl --user-origin 0x0mm`; jig B needs the board rotated 180° about y).
- **No review stage** applies to the page or the jig. The fit test with a bare board is the check.

## Status of the scripts (9 Dec 2026)

Ported from the Linux handout to Windows and KiCad 10, and generalized:
- per-part heights via kicad-cli STL, so OCP is no longer needed;
- a drafted step list from JSON instead of a hand-written STEP LIST;
- 1–8 boards on the page;
- jig configuration from `jig.json` instead of SmallDet constants;
- automatic choice of cam corner and notches;
- checks and SVG previews.

Tested on scratch copies of three boards:
- **RFswitch_Supply** (one-sided, 2 boards): page and jig B.
- **CD-PWR** (396 parts): steps and jig A.
- **SmallDet Rev3** (`Inventor\SmallTRMOKEdetector\PCB_Rev3`; images in the README worked example; the generated page with
  placeholder trays is shown in the README, step 5):
  - the drafted list has the handout's structure (top side on the hotplate with tantalums, TVS, the LT3045 / LT3094,
    OPA2277 and trimmers; bottom side passives, TVS, MBR0540 and U1; J2 and wires by hand);
  - the auto cam found the H3 ear (r 3.36 mm against the handout's 3.25 mm; pivot 5.97 mm from the edge, handout 6.09);
  - plates A 8.0 mm and B 11.8 mm thick (handout 8 / 12).

The generalized jig has not been printed yet. The first print of a new board is the test: check the fit, the cam lock
and the floor support, and write the result back here.
