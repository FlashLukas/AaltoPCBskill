# Review loop (Phases 4 and 8)

Who runs which review on which model, and when to escalate: `references/agents.md`. This file is the procedure.

## Stages

| Stage | When | Input | Output |
|---|---|---|---|
| A, schematic (full) | after Phase 3, before the PCB is final | hand-out folder: `review/00-overview.md` (readable cold), `01` limits, `02` checklist, `02a` part list, `03` node table, `05` decisions + designer's open concerns, `design.py`, netlist, schematic PDF, design doc | `review/findings-schematic.md`; `02a` "Checked" column filled; `03` corrected (changed cells in `**`) |
| A′, A″, … (delta) | every revision after A | diff `design.revN-1.py` vs `design.py`, rows marked *N*, designer's change table, previous findings, previous reviewer model | `review/findings-schematic-N.md` with a status table of previous findings |
| B, PCB | once the netlist is stable and A is closed | board + rule file, node table confirmed by A, `04` checklist, mechanics, designer's reports | `review/findings-pcb.md` with a B1 table of every heavy path |
| Targeted | late changes verified only by the designer | changed items | short findings file |

Small boards: one hand-out file is enough, but keep the separate schematic and PCB reviewers, in parallel, in the
background (that was the owner's explicit request on RFswitch/SmallDet).

## Rules for reviewers (put them in every brief)

- Report; do not edit design files. Scratch in your own folder (`review/stageX/`).
- Evidence for every finding: datasheet (part number, document revision, page/figure), calculation shown, simulation
  (deck and result), or board measurement (tool and coordinates). Values from memory are marked as such.
- Where the hand-out and a design file disagree, the design file wins and the disagreement is itself a finding.
- Unverifiable items (datasheet unobtainable, model missing) are Notes with the assumption stated.
- Build your own model. Read the designer's scripts but don't use them as evidence. You may start from the previous
  reviewer's model; say what you add, and first reproduce the previous failure with it.
- State each model's pessimism ("Q19 as level-1 MOSFET, no sub-threshold conduction: pessimistic").
- Keep datasheet text extracts in `review/ds/` so later stages cite the same revision.
- **Blocker and Major need hard evidence**: a verbatim datasheet quote with part number, revision and page, or a
  simulation deck plus result file, or a board measurement with coordinates. Without it the finding is at most Minor,
  marked "unverified". The designer checks the quote against the PDF before acting on it (spot check at the top of the
  findings file); a quote that is not on the cited page voids the finding until re-cited.
- **Evidence basis per finding**, one of: *datasheet* (quoted), *simulation* (file), *calculation* (script or shown
  arithmetic), *raw file* (netlist, board, DRC report read directly), *inference*. The word "verified" is reserved for
  the first four.
- **Not performed / limits section is mandatory**: what your model leaves out (ideal switches, no input clamps,
  regulators as two-way sources, no leakage), which states or corners you did not run, which pinouts or values you took
  on trust, which checklist items you skipped and why. CD-PWR G1–G5 Majors lived exactly in such gaps (G5-001: the
  back-feed through U9's input clamp). An empty section is not credible; "none" needs a reason.
- **Pre-existing defects**: in a delta review, a defect older than the current revision is still reported, tagged
  `[PRE-EXISTING]` with the revision it dates from. Never drop it as out of scope.
- **False positives / overrides**: if you reject a designer's claim or a tool finding (DRC, power-path, analyzer),
  list it with the reason, so the next stage does not re-raise it blindly.

## Severity and format

- **Blocker**: damage, safety, or the board cannot work. **Major**: out of spec in a realistic case or a significant
  reliability risk. **Minor**: margin, accuracy, robustness, documentation. **Note**: observation.
- Row: `ID | Severity | Location (ref, pin, net, sheet, board mm) | Finding (bold one-line claim, then mechanism) |
  Evidence (basis + reference) | Proposed fix | Designer response`.
- File header (template `templates/findings.md`): counts per severity; what the revision achieves; what it introduces
  or leaves; previous-finding status (Resolved / Partly / Not resolved / Moot); scenario table with counts and files;
  "must change before the next stage"; "Not performed / limits"; "False positives / overrides".
- Designer's acceptance check of a returned review: every Blocker/Major has a datasheet/simulation/measurement basis
  and the quote spot-checked; the limits section is filled; a review missing either goes back to the same reviewer
  (not counted as a round for escalation).

## Designer's response to a finding

1. Verify before fixing: recompute the key number or locate the mechanism in the netlist; write the spot check at the
   top of the findings file.
2. Choose the fix with the owner where it changes function or cost.
3. Implement in `design.py` with a dated comment and the finding ID; regenerate everything.
4. Run the fix through the full state list (power-up each order and speed, running, sag, disabled, enabled at a corner,
   power-down, partial supply, unpowered with live interfaces, after a latch, repeated events). Re-run the reviewer's
   scenarios on the new circuit with the reviewer's model, extended; state case counts ("216 of 216 power-up cases
   without a FAULT").
5. Update `05-decisions.md` Part N (Finding | Change | What to verify); mark rows *N* in `02a`/`03`; update design doc,
   `01`, board README, `CLAUDE.md`; doc-drift check.
6. Hand the delta to a new reviewer (new agent, not a continued one).

## Convergence

- Loop ends when a review returns 0 Blocker and 0 Major and every Minor is fixed, documented as a limit, or accepted
  by the owner in writing.
- Repeat-Major rule: two consecutive deltas each with a new Major in the same block → stop patching, fable
  architecture pass over the state list, redesign with the owner.
- Write the designer's own open concerns (O1, O2, …) into `05` Part 2 while preparing the hand-out and give them to
  the reviewer unanalysed. It is cheap; on CD-PWR most of them became findings.
