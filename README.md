# AaltoPCBskill (Claude Code skill `aalto-pcb-skill`)

This skill is a distillation of my electronic design knowledge, gained over 20 years of hobby electronics. It lets Claude
Code take a lab electronics board from "what should it do" to a reviewed, built, boxed and commissioned board. Every trap
found in a project is written back into it.

It covers the questions at the start, the choice between milling and a fab and between hand and machine assembly, the
circuit as code in KiCad, independent schematic and PCB reviews, routing, release files, the enclosure (3D print or CNC)
and a commissioning manual. It includes RF board design up to 10 GHz, with its own layout rules and checker.

The skill has been tested on more than 10 hybrid digital/analog projects in the NanoSpin laboratory. They range from
laboratory cooling control and precision power amplifiers to low-noise op-amp designs and RF interfaces.

> **Disclaimer:** the RF board design part (up to 10 GHz) has not been verified on a real board yet. All other parts of the
> skill have been.

- [The process at a glance](#the-process-at-a-glance)
- [Worked example: one board from placement guide to commissioning](#worked-example-smalldet-rev-3g-three-boards-at-once)
- [RF board design up to 10 GHz](#rf-board-design-up-to-10-ghz)
- [Install and contents](#install-and-contents)

## The process at a glance

```mermaid
flowchart TD
  classDef owner fill:#fff3bf,stroke:#b08800,color:#222
  classDef work fill:#e7f5ff,stroke:#1c7ed6,color:#222
  classDef review fill:#e5dbff,stroke:#6741d9,color:#222
  classDef out fill:#d3f9d8,stroke:#2b8a3e,color:#222

  P0["<b>0 · Intake</b><br/>depth level + AI spend cap<br/>function, limits, interfaces, states"]:::owner
  P1{"<b>1 · Route decision</b><br/>mill or fab · hand or PCBA<br/>box: print or CNC"}:::owner
  P2["<b>2 · Architecture and parts</b><br/>dissipation, part choice,<br/>stock, pinout checks"]:::work
  P3["<b>3 · Circuit as code</b><br/>design.py → netlist, BOM,<br/>schematic, parity"]:::work
  P4["<b>4 · Schematic review</b><br/>stage A (fable), deltas (opus)"]:::review
  P5["<b>5 · Mechanics first pass</b><br/>outline, holes, heights,<br/>box envelope"]:::work
  P6["<b>6 · Placement</b><br/>amplifier-centred, measured,<br/>shown to the owner"]:::work
  P7["<b>7 · Routing</b><br/>staged Freerouting,<br/>escalation ladder"]:::work
  P8["<b>8 · Board checks + PCB review</b><br/>DRC with parity, stage B"]:::review
  P9["<b>9 · Box and parts</b><br/>enclosure, panels, holders,<br/>STEP fit check"]:::work
  P10["<b>10 · Release</b><br/>fable sign-off, release_gate.py"]:::review
  M["Milling pack<br/>Wegstr"]:::out
  F["Fab pack<br/>aivon / ALLPCB, stencil, PCBA"]:::out
  H["Hand-assembly pack<br/>guide page + placement jig"]:::out
  O["BOM + order CSVs<br/>Mouser, Farnell, RS"]:::out
  OWN(["Owner uploads, orders,<br/>mills and prints"]):::owner
  P11["<b>11 · Assembly and bring-up</b><br/>jig fit, guide page,<br/>board A first power"]:::work
  P12["<b>12 · Commissioning manual</b><br/>every board measured and recorded,<br/>ledger review"]:::out

  P0 --> P1 --> P2 --> P3 --> P4
  P4 -->|"Blocker / Major"| P3
  P4 -->|clean| P5 --> P6 --> P7 --> P8
  P8 -->|"fix round +<br/>targeted re-review"| P7
  P8 -->|clean| P9 --> P10
  P10 --> M & F & H & O
  M & F & H & O --> OWN --> P11
  P11 -->|"board A values"| P12
  P1 -.->|"milling or fab rules"| P6
  P1 -.->|"hand route"| H
  P5 -.->|envelope| P9
```

Yellow: the owner decides or acts. Blue: the designer (main session) with worker subagents. Purple: independent
reviews on higher-tier models. Green: release outputs, prepared by Claude, never uploaded or ordered by it. Small boards
collapse phases (one small board went 0→1→2→3→6/7→4/8 in a day), but every gate stays.

### The phases

| # | Phase | What happens | Agents | Gate to leave |
|---|---|---|---|---|
| 0 | Intake | Round 0 asks the depth level (Light / Standard / Full) and the AI spend cap; then rounds on function, limits, interfaces, operating states and environment. The project folder gets `CLAUDE.md`, `brief.md`, `01-limits-and-interfaces.md`, `05-decisions.md`, `agent-ledger.md`. | designer + owner | Owner confirms the brief and the limits; every open question has an owner |
| 1 | Route decision | Mill on the Wegstr or fab at aivon / ALLPCB; hand-solder (stencil, hotplate, hot air) or PCBA; box by 3D print or CNC. Hand route: boards in parallel, guide page, jig. | designer proposes from the machine profile, owner decides | A decision row per route, with the rule set (milling or fab) |
| 2 | Architecture and parts | Blocks, worst-case dissipation, energy paths, part choice (hand-solderable, stocked in Finland), pinouts against the exact orderable package, decoupling and filtering per block. | haiku stock scout, sonnet pinout extractor (two runs for ICs > 8 pins), sonnet calc / SPICE writer | Thermal budget closes at the worst corner; every pinout and stock checked |
| 3 | Circuit as code | `design.py` generates netlist, BOM and KiCad schematic; never hand-edit generated files. | designer, sonnet script runner | Generator clean; schematic netlist = generator netlist |
| 4 | Schematic review | Stage A: a full review against the checklists with quoted evidence. Every later revision gets a delta review. Blocker / Major go back to Phase 3. Boards driven by code: the firmware handout is written here, so another session can start on the firmware. | fable / high (stage A), opus / high (deltas) | No open Blocker / Major; Minors fixed, documented or accepted |
| 5 | Mechanics first pass | Board outline, mounting holes, part heights, heatsink and box envelope, measured in Fusion / Inventor before anything is placed. | designer | Envelope numbers in the brief |
| 6 | Placement | Amplifier-centred placement: feedback network at the op-amp pins, 100 nF at each supply pin, readable signal flow. `amp_layout_check.py` measures it. From here each phase starts in a fresh designer session. | designer, sonnet script runner | Placement plot and numbers shown to the owner; every flag fixed or reasoned |
| 7 | Routing | Staged Freerouting runs and link fixing; heavy-current copper by rule. When the progress metric stops falling, the job climbs the ladder, then goes to the owner. | sonnet routing worker → opus → fable | 0 unconnected; power-path and sensitive-net checks clean |
| 8 | Board checks + PCB review | DRC with schematic parity, `via_in_pad.py`, stage B review. Each fix round gets a targeted re-review; after a clean review, Minors are fixed in one batch with one re-review. | opus / high (fable for ≥ 5 A, HV, RF > 3 GHz), opus / medium re-reviews | DRC with parity 0 / 0; no open Blocker / Major |
| 9 | Box and parts | Enclosure, front panels, brackets and holders; STEP interference check with every part model. | sonnet CAD builder, opus fit judgement | Interference clean except listed, accepted items |
| 10 | Release | Sign-off review, then `release_gate.py` (DRC parity, net classes, stale outputs, BOM MPNs, Gerbers), milling or fab pack, stencil, BOM, order CSVs, release zip. Draft commissioning manual. Hand route: placement-guide page and 3D-printed jig. | fable / medium sign-off, sonnet release packer | No open Blocker / Major, no gate FAIL, owner approves |
| 11 | Assembly and bring-up | Hand route: print the jig, fit-test it, assemble with the guide page. Board A goes through the first three sections of the draft commissioning manual (before power, current-limited first power, rails). | owner, designer | Jig fit recorded; board A powered, values noted |
| 12 | Commissioning manual (last step) | The manual is finished with board A's measured values and used on every board: one record column per board, values out of limits marked, CSV record exported. README, `token_audit.py` and the ledger review feed the tuning log. | designer, owner | Manual built and published; every board recorded; ledger reviewed |

Throughout: `CLAUDE.md` in the project holds the state and the open gate, so any session can resume; every subagent and
the designer go in `agent-ledger.md` with billed tokens, and the roster changes only with the owner's OK.

### Hand-assembly pack and commissioning (Phases 10–12)

```mermaid
flowchart LR
  classDef s fill:#e7f5ff,stroke:#1c7ed6,color:#222
  classDef h fill:#fff3bf,stroke:#b08800,color:#222
  classDef o fill:#d3f9d8,stroke:#2b8a3e,color:#222
  B[".kicad_pcb"] --> E["extract_board.py<br/>board.json"]:::s
  E --> PH["part_heights.py<br/>kicad-cli STL per part"]:::s
  PH --> D["draft_steps.py<br/>steps.json"]:::s
  D --> ED["designer edits<br/>order, trays, polarity"]:::h
  ED --> BS["build_steps.py<br/>refuses gaps"]:::s
  BS --> BP["build_page.py"]:::s --> PG["Placement-guide page<br/>private artifact"]:::o
  PH --> J["jig_gen.py<br/>reliefs, cam, notches"]:::s
  J --> SC["OpenSCAD → STL"]:::s --> PR["PrusaSlicer, PETG<br/>owner prints"]:::h
  B --> DC["draft_commissioning.py<br/>commissioning.json"]:::s
  DC --> CE["designer edits<br/>expected values, limits"]:::h
  CE --> BC["build_commissioning.py<br/>refuses gaps"]:::s --> CP["Commissioning page<br/>record per board"]:::o
  CP -.->|"link in the last step"| PG
```

#### Worked example: SmallDet Rev 3g, three boards at once

The images below come from a run of the scripts on a scratch copy of SmallDet Rev3 (4 layers, 59 × 58 mm, 18 parts on
the top, 55 on the bottom). The trays in the page are placeholders, as the designer fills those in. The owner's own SmallDet assembly guide is the reference for what the finished page looks like.

**1. Read the board** (`extract_board.py`, KiCad's python): outline, holes, every part with its pads, side, THT flag
and whether it has paste. Wire pads and SMD test points have no paste, so they get a hand-soldering step instead of a
placement step.

| Top | Bottom |
|---|---|
| ![SmallDet top](docs/img/sd_board_top.jpg) | ![SmallDet bottom](docs/img/sd_board_bottom.jpg) |

**2. Measure part heights** (`part_heights.py`): kicad-cli exports each part's 3D model as an STL, and the script reads
its height above or below the board. SmallDet: 73 parts measured, tallest on top 7.0 mm (the JST header J2), on the
bottom 1.83 mm (U1, SOIC-8). Parts without a model are listed so the designer can give a manual height. The exports run
one at a time, because parallel kicad-cli runs swap results.

**3. Draft the step list** (`draft_steps.py` → `steps.json`): 47 steps. The side with the tallest SMD part goes first
(top side, hotplate), the other side second (bottom side, hot air). Parts are grouped by value and footprint, passives
before diodes before ICs, and each step gets a polarity class. One drafted step:

```json
{ "kind": "part", "phase": "Bottom side · paste + hot air", "title": "MBR0540", "pkg": "D_SOD-123",
  "refs": ["D1", "D2", "D9", "D10"], "pol": "cathode", "mpn": "onsemi MBR0540T1G", "tray": "" }
```

**4. Designer edits, then the check** (`build_steps.py`): fill in the trays, check every polarity mark against the
silkscreen, merge or split steps, link the last step to the commissioning page. The builder refuses the page while a part is in no step, a
step has no tray, or a "FILL IN" text is left:

```
47 steps, 74 refs placed per board, 3 boards
wrote data.json - not in any step: none
```

**5. The placement-guide page** (`build_page.py` → one self-contained HTML file, published as a private claude.ai
artifact that the owner shares). The board drawing lights up the parts of the current step, with a pin-1 circle or a band mark. The bottom
side is drawn mirrored, as the board looks after flipping. Each board (A, B, C) gets its own tick, keys step through
the list, and progress is kept in the browser.

![Guide page, top side, pin-1 mark on U2](docs/img/sd_guide_top.png)

![Guide page, bottom side mirrored, cathode bands on D1 D2 D9 D10](docs/img/sd_guide_bot.png)

The hand-soldering steps light the pads they work on (wire pads have no paste, so they get no placement step). The last step links to the commissioning manual (step 8). The ticks on the right show boards A, B and C:

| Wires and flat pads, top side | Last step: commissioning |
|---|---|
| ![Guide page, wire pads J1 J3 J4 J5 J6 lit](docs/img/sd_guide_wires.png) | ![Guide page, last step with the link to the commissioning manual](docs/img/sd_guide_comm.png) |

**6. The paste and placement jig** (`jig_gen.py` → `jig_A.scad`, `jig_B.scad`, `cam.scad`, SVG previews and a report).
One plate per side that gets paste. The board sits in a pocket 1.4 mm deep, so it stands 0.2 mm proud; the parts
already on the underside sit in reliefs of their own height + 0.8 mm. A cam at the corner with the fewest relief hits
locks the board, and two finger notches lift it out.

```
cam corner BR, ear r 3.36, pivot to board edge 5.97 mm (target 6.0); recess hits reliefs: none
jig A (top side up): plate 81.5 x 93.4 x 8.0 mm, 63 reliefs, deepest 2.63 below the floor; floor under the board 57 %
jig B (bottom side up): plate 81.5 x 93.4 x 11.8 mm, 24 reliefs, deepest 7.80 below the floor; floor under the board 58 %
checks: no warnings
```

| Preview: jig A (`jig_A.svg`) | Plate A as rendered |
|---|---|
| ![Jig A preview: reliefs, notches, cam](docs/img/sd_jig_A.svg) | ![Jig A render](docs/img/sd_jig_A.jpg) |

| Board in jig A (top side up), cam locked | Board flipped in jig B (bottom side up) |
|---|---|
| ![Board in jig A](docs/img/sd_jig_Aboard.jpg) | ![Board in jig B](docs/img/sd_jig_Bboard.jpg) |

The cam is printed pin-up with a coin slot, then fitted pin-down and turned clockwise to lock:
![Cam](docs/img/sd_jig_cam.png)

**7. Print and assemble** (owner): `openscad -o jig_A.stl jig_A.scad` (OpenSCAD 2021.01: 41 s for plate A, 20 s for
B), PrusaSlicer PETG at 0.2 mm with ironing, then a fit test with a bare board and the cam lock before any paste. Paste
and place in the jig; the board always leaves the jig for reflow (hotplate or hot air), because PETG softens at reflow
temperature.

**8. Commission each board** (`scripts/commissioning/`, `references/commissioning.md`; Phase 12, the last step). The
drafter reads the board and its schematic text and writes the manual's skeleton:

```
KPY draft_commissioning.py SmallDetRev3.kicad_pcb commissioning/commissioning.json --boards 3 --rev 3g
24 checks in 6 sections; 6 connectors, 7 test points (GND: TP6), 6 rails, 2 trimmers; 38 schematic notes as hints
rails: +12V @ TP1, -12V @ TP2, +6V @ TP3, +6V_DET @ -, -6V @ TP4, -6V_DET @ -
to fill: 22 FILL IN, 6 guesses
```

The designer fills it from the design notes: the LT3045 / LT3094 set point (100 µA × 60.4 k = 6.04 V), the Schottky
drop on the ±12 V inputs, the trimmer ranges (RV1 ±0.55 V on the sum, RV2 ±2.7 V on the x10 output), the gains
(sum = A + B, x10 = 10.03 × sum), and the safety line that the detector goes on J2 only after the rails passed. The
builder refuses the manual while a FILL IN or an unconfirmed guess is left:

```
python build_commissioning.py commissioning/commissioning.json commissioning/
31 checks in 6 sections, 3 boards; wrote commissioning.md and index.html (20 kB)
```

The filled example is [`docs/examples/smalldet-commissioning.json`](docs/examples/smalldet-commissioning.json); the
page is published as a private claude.ai artifact, as in step 5. Each board has a column; a
value outside the limits turns red and is counted on the board's chip at the top. The record is exported as CSV and
kept with the project. In the pictures, the values were typed in to show the colours; they are not measurements.

![Commissioning page: purpose, equipment, safety, checks before power](docs/img/sd_comm_top.png)

![Commissioning page: rails with board B's +6 V out of limits, trimmer offsets](docs/img/sd_comm_rails.png)

## RF board design up to 10 GHz

> **Not verified on a real board yet.** The rules come from published guidance and calculations. Simulate and measure
> before you rely on them.

The skill also covers RF boards up to 10 GHz:

- **Material and lines:** 50 Ω grounded coplanar lines calculated for the layer stack, with their loss.
- **Level plan and matching:** gain, noise and compression along the chain; S-parameters chained with the drawn line lengths.
- **Layout rules:** bends, ground vias, launches, bias, shielding, each with its limit and source
  ([`references/rf-layout.md`](references/rf-layout.md)).
- **Checker:** [`scripts/rf_layout_check.py`](scripts/rf_layout_check.py) measures those rules on the KiCad board file.
- **Firmware handout:** a folder that another Claude session can use to write the firmware without seeing the hardware session: pin map
  from the netlist, polarity, timing, states, limits, RF levels, test plan, unknowns
  ([example](experimental/rf-design/firmware-handout/HANDOUT.md), [guide](references/firmware-handout.md)). It works for any board
  driven by code. New: tested on two netlists and with a cold read by a separate agent, not yet used for real firmware.

The example has a signal path at 3.1 GHz and a pump at 6.3 GHz. The board is fully routed and was
reviewed by a separate agent. It is not yet built or measured:
[`experimental/rf-design`](experimental/rf-design/README.md).

![RF example board, 3D view](experimental/rf-design/img/rf_board_routed_3d.jpg)

## Install and contents

Install: put this folder at `~/.claude/skills/aalto-pcb-skill/`. Entry point: `SKILL.md`.

| Path | Content |
|---|---|
| `SKILL.md` | Phases 0–12 with gates, subagent roster, hard rules |
| `references/` | Intake, make-or-buy (machine profile), circuit as code, KiCad flow, analog layout, RF layout, firmware handout, review, enclosure, manufacturing, hand assembly (guide page, jig), commissioning manual, publishing the pages as claude.ai artifacts (a handout another session can follow), agents (roster, ledger, tuning log), lessons |
| `checklists.md` | Schematic, fault logic, RF, PCB (B1–B11), scenarios, release |
| `templates/` | Project `CLAUDE.md`, brief, limits, decisions, findings, agent ledger, firmware handout |
| `scripts/run_watched.py` | Watchdog for long jobs (Freerouting, DRC, sims): status file, timeouts, tree kill, locks |
| `scripts/release_gate.py` | DRC with parity on a copy, pads the schematic does not know, net classes vs build script, stale outputs, BOM MPNs, Gerber completeness |
| `scripts/amp_layout_check.py` | Decoupling gaps per supply pin, sensitive-net length / vias / spread |
| `scripts/rf_layout_check.py` | RF boards: bends, stubs, ground gap and reference plane, via rows, ground vias per part, connector launch, shield resonance |
| `scripts/firmware/` | Firmware handout: drafted from the KiCad netlist, updated and checked against it |
| `scripts/via_in_pad.py` | Checklist B8: via drills touching SMD pads (FAIL), own-net rings near pads (Note) |
| `scripts/token_audit.py` | Billed tokens and ~$ per subagent and per owner request from the session transcript, for the agent ledger |
| `scripts/assembly/` | Hand assembly: board extract, part heights (kicad-cli STL), drafted step list, placement-guide page (artifact template), 3D-printed paste/placement jig with cam clamp (OpenSCAD); see `references/hand-assembly.md` |
| `scripts/commissioning/` | Commissioning manual: drafted from the board (connectors, test points, rails, trimmers, schematic notes), checked and built as `commissioning.md` and a record page with one column per board; see `references/commissioning.md` |
| `docs/` | README images and the filled SmallDet commissioning example |
| `experimental/rf-design/` | RF example in progress: schematic, routed board, matching, review findings, fab notes, with its scripts and KiCad files |
| `evals/` | Test cases (prompt, expected outcome, graders) for the skill-creator eval loop |

The scripts are stdlib Python; `amp_layout_check.py`, `via_in_pad.py` and `assembly/extract_board.py` and `commissioning/draft_commissioning.py` need KiCad's python (pcbnew); `assembly/part_heights.py` calls kicad-cli; jig STLs need OpenSCAD (`C:\Program Files\OpenSCAD\openscad.com`, 2021.01 via winget). Machine paths in the references
are the owner's Windows setup.

## Acknowledgments

This work was supported by the Research Council of Finland (formerly the Academy
of Finland), fellowship project no. 376211.

## License

MIT, see [LICENSE](LICENSE). The boards shown are worked examples from the owner's
lab; the AI costs quoted in the references are what those projects were billed.
