---
name: aalto-pcb-skill
description: End-to-end flow for the owner's electronics projects (RF up to 10 GHz, analog, power, mixed-signal, digital) from the first question about what the board must do, through the decision to mill it on the Wegstr or order it from aivon/ALLPCB, hand-solder or order assembly, circuit-as-code in KiCad, independent schematic and PCB reviews, routing, fab/milling packs and distributor orders (Mouser, Farnell, RS), to an enclosure or CNC/3D-printed parts (Prusa MK4S, SL1S, Prover 3030). Use it whenever the user starts or continues a board or electronics fixture, asks whether to mill or order, wants a schematic/PCB review, routing, a BOM or order CSV, a stencil or fab order text, a hand-assembly placement guide, a firmware handout for another session, or a 3D-printed placement / paste jig, or a box, front panel, bracket or holder for a board, even if only one phase is named. Also use it to run or tune the subagent roster (which model reviews, routes, checks stock).
---

# Board to box (AaltoPCBskill)

A distillation of the owner's electronic design knowledge from 20 years of hobby electronics, extended by every project
done with it. Takes a board from "what should it do" to a reviewed, built, boxed board, with the circuit kept as code and every
number traceable to a datasheet, a calculation, a simulation or a measurement. It is built from two real projects:
RFswitch_Supply (2-layer, milled then fabbed with a stencil) and CD-PWR (6-layer linear coil driver, revisions G0–G6,
five review rounds). Their full handouts are the long-form reference:

- `RFswitch\pcb-design-workflow-handout.md` (in the owner's "Flash - eagle folder")
- `KepcoFlash\KepcoFlashClaudeV1\cd-pwr\handout\design-process-handout.md`

## The owner

Experimental physicist (Aalto). Builds RF, precision analog, power and logic boards for lab use (magnets, PPMS
inserts, cryostats, VNA fixtures). Wants short, direct, technically precise English, verified numbers with their source,
tables for numbers, no padding. Don't explain basic electronics. Once he says "don't ask, deliver", decide, state the
decision and carry on; before anything irreversible (order, upload, release) list the open decisions in one place.

Equipment and suppliers: see `references/make-or-buy.md` (machine profile at the top; confirm unknown values with the
owner and write them back there).

## Start or resume

1. Find the project folder (default: a new folder under `...\Projects\Flash - eagle folder\<Project>\`). If it has a
   `CLAUDE.md`, read it: it holds the state, the open gate and the decisions already made. Resume at the first open gate.
2. New project: copy the templates into the project folder, then start Phase 0:
   `templates/CLAUDE.md` → `CLAUDE.md`, `brief.md` → `brief.md`, `limits.md` → `01-limits-and-interfaces.md`,
   `decisions.md` → `05-decisions.md`, `agent-ledger.md` → `agent-ledger.md`; `findings.md` is for reviewers.
   The first intake question is the depth level (Light / Standard / Full) and the AI spend cap
   (`references/intake.md`, Round 0); they set the review tiers for the whole project.
3. Read only the reference files the current phase needs (column "Read" below).

## Phases and gates

Do not start a phase while the previous gate is open unless the owner agrees and the open item is written in `CLAUDE.md`.

| # | Phase | Exit gate | Read |
|---|---|---|---|
| 0 | Intake: depth level and spend cap first, then functionality, limits, interfaces, states, environment | Owner confirms `brief.md` and `01-limits-and-interfaces.md`; open questions have an owner | `references/intake.md` |
| 1 | Route decision: mill or fab, solder or PCBA, box route; hand route: boards in parallel, guide page, jig | Decision row per route in `05-decisions.md` with the rule set chosen (milling or fab rules) | `references/make-or-buy.md`, `references/hand-assembly.md` (hand route) |
| 2 | Architecture and parts: blocks, worst-case dissipation, energy paths, part choice, stock, pinouts, decoupling and supply filtering per block | Thermal budget closes at the worst corner; every part type pinout-checked against the exact orderable package; stock checked; 100 nF per supply pin, bulk and RC/ferrite filters per analog section in the generator | `references/circuit-as-code.md`, `references/agents.md`, `references/analog-layout.md`, RF: `references/rf-layout.md` |
| 3 | Circuit as code: `design.py` → netlist, BOM, schematic, parity | Generator clean (no single-node nets except `NC_*`), schematic netlist = generator netlist | `references/circuit-as-code.md`, `references/kicad-flow.md` |
| 4 | Schematic review (stage A, then a delta review per revision) | No open Blocker/Major; Minors fixed, documented as limits, or accepted; boards driven by code: firmware handout drafted (`scripts/firmware/firmware_handout.py`), every flag answered, cold-read by a fresh agent | `references/review.md`, `checklists.md`, `references/firmware-handout.md` |
| 5 | Mechanics first pass: outline, holes, heights, heatsink, box envelope | Envelope measured (Fusion/Inventor), numbers in the brief | `references/enclosure.md` |
| 6 | Placement | Placement plot plus measured numbers shown to the owner (`scripts/amp_layout_check.py`: decoupling gaps, sensitive-node spread; every flag fixed or reasoned; RF boards: `scripts/rf_layout_check.py`, no FAIL) | `references/kicad-flow.md`, `references/analog-layout.md`, RF: `references/rf-layout.md` |
| 7 | Routing | 0 unconnected; power-path and sensitive-net checks clean | `references/kicad-flow.md`, `references/agents.md` (routing ladder) |
| 8 | Board checks and PCB review (stage B) | DRC with parity 0/0, listed leftovers only; no open Blocker/Major | `references/review.md`, `checklists.md`, RF: `references/rf-layout.md` |
| 9 | Box and parts: enclosure, panels, brackets, holders; STEP fit check | Interference check clean except listed, accepted items | `references/enclosure.md` |
| 10 | Release: fable sign-off review, then milling pack or fab pack, stencil, BOM, order CSVs, release zip, draft commissioning manual (`scripts/commissioning/`); hand route: placement-guide page (artifact) and placement jig (`scripts/assembly/`) | Sign-off has no open Blocker/Major; `scripts/release_gate.py` has no FAIL; hand route: `build_steps.py` "not in any step: none", polarity marks checked on the page, `jig_report.txt` without open warnings; commissioning draft built (`--draft`) with rails, test points and supply filled in; owner approves; nothing uploaded or ordered by Claude; firmware handout `--update`, `--check` clean | `references/manufacturing.md`, `checklists.md` (release), `references/hand-assembly.md`, `references/commissioning.md`, `references/publishing-pages.md` |
| 11 | Assembly and bring-up: hand route: print the jig, fit-test it with a bare board, assemble with the guide page; first power of board A with the draft commissioning manual | Jig fit and cam lock recorded; board A through sections 1–3 of the manual, measured values noted; measured values that the firmware uses entered in its handout | `references/hand-assembly.md`, `references/commissioning.md` |
| 12 | Commissioning manual and records (last step): manual finished with board A's values, every board commissioned and recorded, README, ledger review | Manual built without `--draft` and published; every board's record exported, each out-of-limit value explained; ledger reviewed (below) | `references/commissioning.md`, `references/publishing-pages.md`, `templates/` |

Small boards collapse phases (RFswitch went 0→1→2→3→6/7→4/8 in a day), but keep every gate: it is cheap on a small
board and it is where the defects were caught.

## Subagents: who does what, on which model

The main session is the designer and the only one that edits design files or talks to the owner. Work goes out to
subagents by role. Default tiers for depth level Full (Light and Standard step reviews down as the intake Round 0
table says; full briefs, effort levels and the reasoning in `references/agents.md`):

| Role | Model | Why this tier |
|---|---|---|
| Stock / lifecycle / price scout, doc-drift grep, file inventory | haiku | lookups with a clear right answer; cheap enough to run on order day |
| Datasheet pinout extraction, script runner (regenerate, DRC, renders), silk clean, order CSVs, CAD builder for boxes | sonnet | mechanical work with checkable output |
| Hand-calc scripts and SPICE decks for the designer, routing worker (Freerouting passes, link fixing) | sonnet | the designer judges the result |
| Delta schematic review, PCB review (stage B), routing escalation 1, fit/interference judgement | opus | needs judgement, cheaper than fable |
| Targeted re-review after **every** designer-only fix round (effort medium, scope = the changes) | opus | ~$3–5 a round; caught a false fix claim and a missed via on CD-PWR G7/G7.1 |
| Master: first full schematic review (stage A), fault-logic review, any review after a repeat Major, arbiter when reviewers or the designer disagree, release sign-off, routing escalation 2, architecture rethink | fable | the owner's choice; the CD-PWR reviews found every Major the designer missed, so this is where tokens pay |

Rules that make the tiers work:
- **Independence.** A reviewer gets the hand-out folder and the files, never the designer's conclusions or scripts as
  evidence. It builds its own model. Say in the brief what was ruled out, not what you believe.
- **Escalate on measured lack of progress, not on mood.** Each loop has a metric (open findings, unconnected count,
  narrow-copper count, interference hits). Two rounds at one tier without the metric improving → next tier. A round at
  the top tier without progress → stop and ask the owner; the cause is usually placement, outline or architecture.
- **Repeat-Major rule.** If two consecutive delta reviews each find a new Major in the same block, stop patching. Run a
  fable architecture pass on that block over the full state list, then decide the redesign with the owner. (CD-PWR G1–G5:
  every Major from G1 on was the previous fix acting in a mode it was not designed for.)
- **Long jobs never block an agent.** Freerouting, zone fills, DRC and renders run detached under
  `scripts/run_watched.py`, which always leaves `status.json` (progress, silence, final state) and kills hung jobs.
  Routing is a launcher agent, a watched run, then an evaluator agent; the main session waits on the status file. A
  crashed agent loses nothing (procedure in `references/agents.md` "Long jobs and crashed agents").
- **Reviews carry their evidence.** Blocker/Major need a quoted datasheet page, a simulation file or a measurement;
  every review lists what it did not do ("Not performed / limits"). Details in `references/review.md`.
- **Keep the designer context small (rule since 1 Dec 2026).** Every designer tool call re-reads the whole session
  from cache, so a long fix/regenerate loop in a 300k-token session is the most expensive work in the project (RACKs
  Phases 6-11: designer $160 vs subagents $77). Hand loops of more than ~10 tool calls and every routing fix round to a
  sonnet script runner or routing worker that returns a short result; start each phase from Phase 6 on in a fresh
  session that reads `CLAUDE.md` (`references/agents.md`).
- **Minor-only loops are batched.** After a review with 0 Blocker / 0 Major: one batch of fixes, one re-review, ask the
  owner before a third round (`references/agents.md`, targeted re-review).
- **Log every subagent and the designer** in `agent-ledger.md` from the first subagent of the project: role, model,
  effort, task, metric before → after, billed tokens (in + cache write, cache read, out, ~$) from
  `scripts/token_audit.py`, minutes, verdict. The Agent tool's token figure is the end context, not the cost. At the end
  of each phase, run the audit, compare the ledger with the tier table; propose changes to `references/agents.md`
  ("Tuning log") with the evidence. This is how the roster gets optimised; change it only with the owner's OK.

## Hard rules

- **Found a trap? Write it into this skill in the same session**, without being asked (owner's standing rule, 15 Dec 2026). A trap
  is anything that cost a round, hid a fault, or gave a wrong "pass": tool behaviour, a misread datasheet, a layout or assembly
  mistake, a check that cannot see something. Symptom, cause, and how to avoid it, in two or three lines, where the next reader
  will look: KiCad and routing in `references/kicad-flow.md`, RF in `rf-layout.md`, analog in `analog-layout.md`, everything else
  in `lessons.md`. If a script can catch it, add the check and test it with a planted fault. Say in the closing message what was
  added. Nothing private goes in: this repo is public.
- Circuit lives in `design.py` (or the project's generator). Regenerate, never hand-edit generated files; carry any GUI
  change back into the code.
- No fabrication outputs before both review stages and the owner's own checks. No uploads, orders, cloud saves
  (Autodesk) or messages to vendors by Claude; prepare them for the owner.
- Close KiCad before a script writes a board; never let a GUI and a script share a board file.
- Back up every revision before changing it (`design.revN.py`, board snapshot, netlist, docs). Archive frozen revisions
  read-only.
- Respect "decisions already made" in `CLAUDE.md`; reopen only with the owner.
- Firmware is written in another session. This one gives it a self-contained `firmware-handout/` folder (RF boards: levels,
  switch truth tables, settling times too) and takes hardware changes back through its `hardware-requests.md`, via the owner.
- A stale figure in a document is a defect: when a value changes, grep every document for the old one.
- Parts: hand-solderable unless the PCBA route was chosen (nothing below 0805 / SOT-23, no leadless), stocked at Mouser
  FI, Farnell FI or RS within a month, pin-compatible fallback noted, parts the owner already has preferred. Check stock
  on the day of ordering.
- Placement: amplifier-centred (feedback network at the op-amp pins, 100 nF at each supply pin, signal flow readable),
  measured and shown. Low-noise rules for op-amps, TIAs, in-amps, decoupling and supply-line filtering:
  `references/analog-layout.md`. Heavy-current copper by rule, never by the autorouter alone. "0 unconnected" is not "sound".

## Top lessons (detail in `references/lessons.md`)

1. Inputs not pinned down at the start (supply behaviour, cold-load corner, E-stop meaning, power-up order) caused most
   late changes. Phase 0 is worth the questions.
2. Every protective addition creates states. Run each fix through power-up, running, sag, disabled, power-down, partial
   supply, unpowered with a live interface, after a latch, repeated events.
3. Models hide faults by omission: ideal switches, no input-clamp diodes, two-way regulators, supplies that can sink.
4. Measure the enclosure before placing anything; ship a STEP with every part model.
5. Lay a borderline board out to milling rules: it fabs unchanged (RFswitch did), so the mill-or-fab call can wait.
