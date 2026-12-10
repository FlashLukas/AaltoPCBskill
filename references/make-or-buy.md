# Phase 1: mill or fab, solder or PCBA, which box

Decide with the owner; record each decision with its reason in `05-decisions.md` and `CLAUDE.md`. The PCB route
fixes the design rules for everything after it.

## Machine and supplier profile

Values marked (confirm) are not yet known from a project; ask once, then write the answer here.

| Resource | Known | Confirm |
|---|---|---|
| Wegstr CNC (PCB isolation milling) | Work area 140 × 200 × 40 mm (owner, 24 Nov 2026). Drills 0.2–1.1 mm; larger holes are milled as contours. aaltoCAM `wegstr` postprocessor: 170 mm/min ceiling incl. rapids, one G word per line, no S word, machine does its own levelling. Measured 45° V-bit, tip ≈ 0.11 mm: top gap 0.20–0.21 mm at −0.08 mm; w_floor ≈ 0.11 + 0.83·(depth − 0.035) | clamping margin (usable board size) |
| aaltoCAM (owner's CAM, github FlashLukas/aaltoCAM) | Python ≥ 3.12, opens `.kicad_pcb` via kicad-cli plot; postprocessors grbl, linuxcnc, generic, wegstr; projects as TOML | installed version on this PC |
| ALLPCB / aivon.com (fab, stencil) | Owner's account has Order Center and EQ List; used for RFswitch and SmallDet | current capability page at order time (min track/space, drill, layers, PCBA offer) |
| Prusa MK4S (FDM) | build volume 250 × 210 × 220 mm; PrusaSlicer installed (`C:\Program Files\Prusa3D\PrusaSlicer\prusa-slicer-console.exe`). Filaments in stock: PLA, PETG, ESD ABS. Threaded heat-set inserts M2–M6 in stock | nozzle (0.4 mm assumed) |
| Prusa SL1S (resin) | build volume 127 × 80 × 150 mm. Resins: Loctite ESD resins, the full Prusa resin range incl. flexible | |
| Prover 3030 CNC router, 2 kW spindle | Defaults from the Genmitsu 3030-PROVer MAX (not confirmed by the owner): work area 300 × 300 × 78 mm (one user measured 313 × 306 × 78 mm), GRBL 1.1h on a 32-bit board, max feed 2000 mm/min; the stock 300 W ER11 spindle is replaced by the owner's 2 kW spindle, so check usable Z under the larger spindle and collet. CAM: Fusion with its GRBL post (default) | actual Z clearance with the 2 kW spindle; collet type; materials cut so far |
| Distributors | Mouser FI, Farnell FI, RS (UK/FI), DigiKey as fallback; deliverable within a month | |
| CAD | KiCad 10 (local), Autodesk Fusion (connector or local MCP 127.0.0.1:27182), Inventor 2026/2027 (inventor MCP) | |

## PCB route

| Criterion | Wegstr milling (in-house) | aivon fab |
|---|---|---|
| Layers | 1–2; vias are soldered wires (0.8 mm drill / 1.6 mm pad), keep them few | 2–6+ |
| Track / clearance | ≥ 0.4 / ≥ 0.3 mm; pour clearance 0.5; min pour width 0.4; thermal spokes 0.6 with 0.5 gap | fab capability (check on the day) |
| Finest package | 0805, SOT-23, TSOT-23 (0.35 mm pad gap OK), SOIC 1.27; no TSSOP/QFN/fine-pitch | anything the assembly route allows |
| Plated holes, mask, silk | none | yes |
| THT | soldered from the bottom; never rely on a top-side joint under a body | normal |
| RF | microstrip/CPW on FR4 or Rogers/Taconic is fine if gaps ≥ ~0.2 mm and the line tolerance (± a few 10 µm from the V-bit) is acceptable; ground via fences become rivets/wires, so dense fences → fab | controlled impedance, via fences, plated edges, silver/ENIG finish |
| Size | board plus clamping margin within 140 × 200 mm | fab limits |
| Holes | drilled 0.2–1.1 mm; larger holes milled as contours (slower, check the CAM supports it) | any |
| Turnaround / qty | hours, 1–2 boards | days to weeks incl. shipping, ≥ 3 boards or a release |

Decision rule:
- Any "fab only" item (≥ 3 layers, fine pitch, many vias, via fence, mask needed for paste work, qty ≥ 3, plated slots,
  controlled impedance with tight tolerance) → fab.
- Otherwise prototype on the Wegstr. If the board may later be fabbed, lay it out to the milling rules: it fabs
  unchanged (RFswitch: wire vias simply became plated vias, one bottom-only stencil). That keeps the decision open.

## Assembly route

| Route | When | Notes |
|---|---|---|
| Hand / stencil + paste by the owner | everything ≥ 0805, SOT-23/SOIC/TSOT, no leadless parts | aivon frameless stencil, smallest size, 0.12 mm (0.10 OK), apertures 1:1 from paste Gerber; SMD on one side preferred (one stencil, marked TOP/BOTTOM). Decide here: boards assembled in parallel, placement-guide page, PETG paste/placement jig (`references/hand-assembly.md`) |
| Desktop pick-and-place | being evaluated by the owner | keep a CPL (centroid) export ready from KiCad in case |
| Ordered PCBA (aivon) | leadless (QFN/DFN/LGA/BGA), 0402 or smaller, many placements × many boards, RF parts that need reflow profile control | needs BOM with MPN per line, CPL file, polarity marks; specials consigned; check the fab's parts library and lead time; owner hand-solders THT and specials afterwards |

Mixed is normal: fab places the fine parts, owner fits connectors, heatsink parts and anything in stock in the drawer.

## Box and mechanical parts route

| Route | When |
|---|---|
| Catalog box (Hammond, Bud, Takachi, Fischer heatsink profiles via RS/Farnell/Mouser) + panel openings machined on the Prover | metal, shielding, heat, a rack or a lab-standard look |
| FDM on MK4S (PETG default; ESD ABS around open boards and ESD-sensitive parts, and for more heat than PETG takes; PLA for jigs and fit tests) | small custom boxes fitted to the board, cable strain relief, light enclosures, mounting adapters |
| Resin on SL1S (Loctite ESD resin for parts touching sensitive devices; Prusa rigid resins for precision; flexible resins for gaskets, grommets, strain relief) | small precise parts: sample/chip holders, connector brackets, light-tight optics mounts, fine text; rigid resins are brittle, no heat; check outgassing before vacuum/cryo |
| Prover 3030 CNC | aluminium front/rear panels, heatsink angles and adapters, RF cavities and shield lids, PEEK/PTFE/G10/brass holders for cryo or magnet work; stock thickness limited by the ~78 mm Z |
| Storage box only | lab boards that live on the bench (RFswitch: Flambeau T5003 with dividers, ordered with the parts) |

Gate: route row per decision in `05-decisions.md`, and the rule set (milling or fab) written into the KiCad project
rules before placement.
