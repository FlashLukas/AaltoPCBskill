# Subagent roster, escalation ladders and the ledger

The main session (the designer) owns the design, edits design files, talks to the owner and decides. Subagents do
bounded jobs and report. This file says which job goes to which model, at what effort, with what brief, and when to move
a job up a tier. The table is a starting point: the ledger at the end of each phase is the evidence to tune it.

## Cost and capability ladder (Nov 2026 list prices, $ per million tokens in / out)

| Tier | Agent tool `model` | In / out | Use for |
|---|---|---|---|
| 1 | `haiku` (Haiku 5.5) | 0.10 / 0.50 | lookups, greps, inventories, stock pages |
| 2 | `sonnet` (Sonnet 5.5) | 2 / 10 | mechanical work with checkable output |
| 3 | `opus` (Opus 5.5) | 4 / 20 | judgement: delta reviews, PCB review, diagnosing a stuck route |
| 4 | `fable` (Fable 5.2) | 8 / 40 | first full reviews, fault logic, architecture, last-resort routing strategy |

The designer session itself normally runs on Opus 5.5. For Phase 2 (architecture) on a board with protection logic,
suggest the owner switches the session to Fable.

Pass `effort` on the Agent call as given below (this skill asks for it explicitly). Raise one level when a job comes
back thin; lower one level when the ledger shows the job always succeeds.

## Depth levels

The owner picks Light, Standard or Full in intake Round 0 (`references/intake.md`, with the table of what each level
changes and the spend cap). The roles below describe **Full**, the owner's standing roster. Light and Standard step
pinout runs and reviews down as that table says, only because the owner chose that level for the project. Escalation
rules, the repeat-Major rule and every gate apply at every level: a stuck loop still climbs the ladder, and the cap is
reported, never silently enforced.

## Roles

### Stock scout — haiku, effort low
- Job: for a list of MPNs, read the distributor product pages (mouser.fi `ProductDetail/<no>` first; mouser.com if it
  errors; Farnell FI, RS through the browser) and return stock, lead time, lifecycle ("not recommended for new designs",
  "will no longer carry", EOL), price at qty, and a same-footprint in-stock substitute if stock < 3 × board qty.
- Output: one table row per MPN with the URL read and the date. Mark anything not read as UNCHECKED.
- Run: Phase 2 (selection), Phase 10 (order day, again).
- Browsing (rule since 1 Dec 2026): one page at a time in the built-in browser, read it, then the next; no scripted
  fetch or JavaScript loops over many URLs; stop at the first 403, bot check or "access denied" and return what is
  still UNCHECKED. Never retry a blocked site. Why: RACKs rev1k, a sonnet scout's fetch burst got Farnell to answer 403
  for the rest of the day, 22 order codes stayed open.

### Doc-drift checker — haiku, effort low
- Job: given old → new values (e.g. "10 ms" → "3.4–12 ms", "53.6 V" → "54.4 V"), grep every `.md`, `.py` comment and
  README in the project and list each stale occurrence with file:line.
- Run: after every revision.

### Pinout extractor — sonnet, effort medium (two independent runs for ICs with > 8 pins or any power/regulator IC)
- Job: from the datasheet of the exact orderable part and package, extract pin number → name → function, pin 1 and
  view (top/bottom), exposed pad net. Save a text extract of the datasheet pages to `review/ds/<part>.txt` with document
  number and revision.
- The designer compares the two extractions and the KiCad footprint pad numbering by script against `design.py`.
  Any disagreement goes to an opus agent with both extractions and the datasheet.
- Why two runs: the hard defects so far were pinout errors (LT3094 wired as LT3045 on SmallDet rev 1; ADP7118 SENSE and
  SS grounded on CD-CTL). Two cheap runs plus a script beat one expensive read.

### Script runner — sonnet, effort low/medium
- Job: run a named flow (regenerate from `design.py`, schematic, parity check, DRC, renders, STEP export, silk clean,
  order CSV) and report pass/fail with the exact numbers. Fix only mechanical breakage (paths, env vars, API renames);
  anything touching circuit or placement comes back to the designer.
- Brief includes: the subst drive, KiCad python path, env vars (`references/kicad-flow.md`), "close KiCad first".
- **Rule (owner, 1 Dec 2026; trial since 25 Nov):** fix / regenerate / DRC / render loops of more than ~10 tool calls,
  and every routing fix round (rip, relink, refill, toe and clearance nudges, DRC), go to a sonnet script runner or
  routing worker that returns a short result (numbers, pass/fail, files written, board sha1), not to the designer. The
  designer decides what to change and checks the result. Every designer call re-reads the whole designer context from
  cache: CD-PWR "do rev G7" 145 calls at ~300k context, ~$23; RACKs rev1f fix round ~$44 and Phases 6-11 $160 in the
  designer against $77 for all subagents of the same span.
- **Fresh designer session per phase from Phase 6 on:** close the phase in `CLAUDE.md` (state, open items, sha1s), then
  start the next phase in a new session that reads `CLAUDE.md`; at least compact at each phase end.

### Calc and sim writer — sonnet, effort medium
- Job: write `hand_calc_*.py` lines (quantity, formula with values, result, limit, margin) or an ngspice deck for a
  named scenario set, run it, return the table. The designer judges.
- Not used as review evidence (the reviewer builds its own).

### Schematic reviewer, stage A (first full review) — fable, effort high
- Input: the hand-out folder only (`review/00-overview.md` written to be read cold), `design.py`, netlist, schematic PDF,
  limits, decisions with the designer's open concerns, checklists. Read-only: report, do not edit design files; scratch
  in its own folder.
- Must: build its own model (hand calcs, SPICE with input clamps, sub-threshold FETs, one-way regulators, supplies that
  cannot sink); evidence per finding (datasheet doc/rev/page, calculation, deck and result, or board measurement);
  severity Blocker/Major/Minor/Note; format in `references/review.md`.
- For a board with latches, enables, supervisors or sequencing, add a second reviewer: **fault-logic reviewer — fable,
  effort high**, scoped to `checklists.md` "Fault logic" only. Run both in parallel, in the background.
- For a small board (RFswitch size: < ~40 parts, no protection logic) keep fable but at effort medium.

### Master — fable (the owner's choice, 24 Nov 2026: "fable is the master")
Fable has the last word among the agents. Besides the first full reviews and the top of every escalation ladder:
- **Arbiter, effort high:** when two reviewers disagree, when the designer disputes a finding, or when pinout
  extractions still disagree after opus. Give it both positions with their evidence; it decides and states why. The
  owner can still overrule it.
- **Release sign-off, effort medium:** last review before Phase 10, scoped to the release checklist and everything
  changed since the last full review. No fab or milling pack is prepared before it returns no open Blocker/Major.
  Medium is enough for a board that has been through stage B and its re-reviews (confirmed 1 Dec 2026: RACKs sign-off
  ~$10, 6 real Minors incl. header drill vs the maker's recommended hole, no false positive); use high only when the
  sign-off is the first full review of a changed block.

### Delta reviewer (stage A′, A″, …) — opus, effort high
- Input: diff of `design.revN-1.py` vs `design.py`, rows marked *GN*, the designer's change table, the previous
  findings, the previous reviewer's model (it may start from it and must say what it adds; it must first reproduce the
  previous failure with that model as a sanity check).
- Escalate to fable when: the delta touches protection, latch, enable or sequencing logic; or the previous delta found a
  Major caused by a fix; or this is the third delta in a row.

### PCB reviewer, stage B — opus, effort high (fable for heavy power ≥ 5 A, mains/HV, or RF above ~3 GHz)
- Input: board file + rule file, node table as confirmed by stage A, `checklists.md` "PCB", mechanics, the designer's DRC,
  power-path and analog reports (to reproduce, not to trust), `references/analog-layout.md` for B6/B10, and the
  designer's `amp_layout_check.py` table (to reproduce with its own run). Record the board sha1.
- Output: findings plus a B1 table of every heavy path (narrowest copper, vias, spokes) and a B6 table of every
  supply pin's decoupling gap.
- Placement gate (Phase 6) on precision analog boards (TIA, in-amp, µV DC, pA inputs): a short opus/medium placement
  review against `references/analog-layout.md` before routing; cheaper than finding it in stage B after routing.

### Targeted re-review — opus, effort medium
- **Required after every fix round that only the designer verified** (fixes to review findings, late moves, silk and
  doc edits that touch the board), not only before release. Scope = the changed items only plus their neighbours
  (clearances, fills, silk, vias moved). The next round's fixes get their own re-review.
- Why: CD-PWR 25 Nov 2026: B2 (~$5) found a false designer claim (vias "moved off pads" that were still in them) and a
  side effect of a fix (VP-VN gap 0.45 mm); B3 (~$3) found a via the designer's scan missed and a stale count. The best
  defects per $ in the ledger; a designer check of its own fix shares its blind spot.
- **Minor-only loop (rule since 1 Dec 2026):** once a review leaves 0 Blocker / 0 Major, the owner picks the Minors to
  fix, the designer fixes all of them in **one** batch (by a script runner, above) and one re-review follows. A further
  round only when that re-review finds a defect in changed copper or a changed rule; before a third round, stop and ask
  the owner (fix, accept as a Note, or leave for the next revision). Why: RACKs Phase 8 ran 5 fix rounds and 5
  re-reviews after a clean stage B (~$86 designer + ~$36 reviews) to close 22 Minors, most created by the previous
  round; one (a DRC rule silently overridden by a later rule) was real, so keep the re-review, batch the fixes.

### Routing worker — sonnet, effort medium
- Job: run a routing stage (Freerouting staged run or stage 4 on open connections with existing copper locked),
  post-route fixes, `astar_link.py` for single open links; then report the routing metric (below).
- The worker never sits on a long job. Every step longer than ~1 min (Freerouting, zone fill, DRC, render) starts under
  the watchdog, detached, and the worker returns at once with the run name:
  `python <skill>/scripts/run_watched.py --runs pcb/runs --name <stage>-<n> --timeout <s> --stall 600 --detach -- <cmd>`.
  Routing runs as two short agents: a *launcher* (prepare work copy, lock, export, start the watched run, return) and an
  *evaluator* (after the run ends: import, post-route fixes, checks, metric). The main session waits between them
  (below). A crashed agent then loses nothing: the job, its log and `status.json` survive it.

### Routing escalation 1 — opus, effort high
- Job: diagnose why connections stay open or copper stays narrow; may nudge or rotate parts (≤ 2 mm, or rotation) with
  the reason, re-lay heavy or sensitive copper by rule, adjust net-class rules within the fab or milling rule set.
  Must not move amplifier clusters or anything the owner signed off in the placement gate without asking the designer.

### Routing escalation 2 — fable, effort high
- Job: whole-board strategy: floorplan change, layer assignment, stack-up, connector side, split of the board. Returns a
  proposal; the designer takes it to the owner because placement was owner-approved.

### Enclosure CAD builder — sonnet, effort medium
- Job: build the box / panel / bracket in Fusion (Autodesk_Fusion tools, local MCP fallback) or Inventor (inventor
  MCP + `inventor-modeling` skill) from the parameter table in `references/enclosure.md`; export STEP and 3MF/STL;
  run the interference check with the board STEP; report clearances.
- Fit judge — opus, effort medium: reads the interference results and the print/CNC rules, decides what must change.

### Release packer — sonnet, effort medium
- Job: build the milling pack or the fab pack, stencil text, BOM and order CSVs, release zip, from the checklist in
  `checklists.md` "Release". Stock re-check goes to the stock scout the same day.

## Progress metrics (what "no progress" means)

| Loop | Metric (lower is better) | Escalate when |
|---|---|---|
| Schematic review | open Blocker + Major | two rounds without the count falling, or the repeat-Major rule fires |
| Minor-only fix loop (0 B / 0 M) | open Minors, new Minors caused by the last fix | before round 3: ask the owner (targeted re-review, Minor-only loop) |
| Routing | vector (unconnected, DRC errors, narrow-copper paths, sensitive-net violations) | two passes at a tier without any element falling and none rising |
| Pinout check | disagreements between extractions / footprint | any disagreement → opus |
| Fit check | interference hits not on the accepted list | two CAD rounds without the count falling |
| Sim / debug | scenarios failing for an unexplained reason | two attempts without an explanation |

Top tier without progress → stop, write the state in `CLAUDE.md`, ask the owner. Typical real causes: placement,
outline, layer count, an architecture choice, or a missing input from Phase 0.

## How to brief a subagent

The brief is all it knows. Include: goal and the deliverable file; files to read (paths); tool hints (KiCad python,
subst drive, env vars, MCP tools); constraints (read-only, scratch folder, rule set: milling or fab); what was already
ruled out; output format and length (findings ≤ ~1000 words plus files); the metric to report. Do not include the
designer's verdict on the question being reviewed.

Put this line in every brief: "Return the report as text in your final message; scratch files only in <stage folder>;
do not write into design or review files." Subagent writes outside their folder are often refused by policy, and a
refused report costs a retry (CD-PWR stage B and B2); the designer saves the returned text (below).

Run independent jobs in parallel in one message (schematic and fault-logic reviewers; stock scout and pinout
extractors). Run long jobs (Freerouting ≈ 40 min) in the background.

## Long jobs and crashed agents

Agents die or hang on long tool calls (a foreground Bash call is cut at 2–10 min; a hung `pcbnew` call never returns),
and then there is nothing to inspect. So:
- Long jobs never run in an agent's foreground. Start them with `scripts/run_watched.py --detach`; it writes
  `<runs>/<name>/status.json` every 5 s (state, elapsed, seconds since the log last grew, Freerouting pass, unrouted,
  best unrouted and the pass it was reached, log tail) and kills the process tree on `--timeout` or a silent log
  (`--stall`). Final states: done, failed (exit code), timeout, stalled; `--status` also flags *watchdog-died*
  (heartbeat > 60 s old).
- Pass `--lock <board file>` for anything that writes a board: a second job on the same board is refused (RACKs: two
  `make_pcb.py` on one board at once). Stop a job only with `--stop <name>`, which kills the whole process tree:
  stopping the shell task is not enough (CD-PWR, 24 Nov: TaskStop killed bash, its python/ngspice child ran on for 3 h
  and the session sat silent waiting for it).
- Simulation batches: one watched run per case with its own `--timeout` (a stuck ngspice case uses CPU and may print
  nothing, so set `--stall 0` and rely on the timeout); a case that times out is reported as "not run", never dropped.
- Before ending a turn with background work open, tell the owner what is running, its status file and when it should
  end. A session that waits silently on a hung job looks to the owner exactly like a crashed agent.
- The main session waits on the status file, not on an agent: Monitor with an until-loop on
  `state != running`, or `run_watched.py --runs pcb/runs --status` when woken. Never poll by sleeping in an agent.
- An agent that returns nothing, or never returns within its expected time: check `--status` and the work copy, stop
  the agent, record "crashed" in the ledger, and start a fresh evaluator on the run's results. Never resume a crashed
  agent's context.
- Failure handling: 1st failure of a stage → read `status.json` tail and `job.log`, fix the cause, rerun once. 2nd
  failure of the same stage → no blind retry: routing escalation 1 (opus) diagnoses from the logs. Known causes:
  zone fill on a fresh `BOARD()` (segfault), a KiCad GUI holding the board, Java heap (`-Xmx4g`), unfilled zones in the
  DSN, `kicad-cli` started in the background without a timeout (hung for hours in another project), a long path
  without `subst`.
- Ledger outcome values: done, failed, timeout, stalled, crashed (agent), watchdog-died.

If a reviewer's file write is blocked, save its text verbatim yourself and say so at the top of the file.

## Ledger (`agent-ledger.md` in the project)

```
| Date | Phase | Role | Model / effort | Task | Metric before → after | In + cache write | Cache read | Out | ~$ | Min | Verdict |
| 2026-11-25 | 8 | targeted re-review B3 | opus / medium | G7.1 changes | 7 findings (G71-001..007) | 152k | 4.0M | 47k | 3.3 | 7 | useful |
| 2026-11-25 | 8 | designer | opus (main) | "Yes, do rev G7" | G7B findings 8 → 0 | 249k | 46.5M | 141k | 22.7 | 144 | — |
```

- **Tokens = billed volume, from `scripts/token_audit.py`**, not the Agent tool's `total_tokens`. That figure is about
  the agent's final context size; billing counts every call re-reading its context from cache. CD-PWR stage B: Agent
  503k vs 483k in + 19.3M cache read + 182k out ≈ $28; the old column under-stated cost 10–40× and hid the driver
  (cache read). Keep the Agent figure as "end context" in the task text if useful.
- **Log the designer too**, one row per owner request (`token_audit.py --windows`). It is usually the largest cost:
  CD-PWR 16–25 Nov designer ~$311 vs all 15 subagents ~$124.
- **Start at the first subagent of the project.** If the ledger started late, backfill it with `token_audit.py` over
  the earlier sessions (CD-PWR: 8 runs, ~$44, were missing until the 25 Nov audit).
- Run `python <skill>/scripts/token_audit.py <session.jsonl> --since <phase start> --windows --out review/token_audit_<date>.md`
  at each phase end. Transcripts are in `%USERPROFILE%\.claude\projects\<project path>\<session id>.jsonl` (newest =
  current session; subagents in `<session id>\subagents\`). A row for the request still running is partial: rerun later.

Verdict: useful / partial / wasted / escalated. At each phase end, read the ledger and answer: which roles always
succeed (try a lower tier or effort next time); which roles escalated (start them a tier higher); which jobs found real
defects per token. Write the proposal in the tuning log below and ask the owner before changing the defaults.

## Tuning log

| Date | Change | Evidence (project, ledger rows) |
|---|---|---|
| 2026-11-24 | Initial roster from RFswitch and CD-PWR history | CD-PWR stage A found 13 Major the designer's checks missed; reviewer-built models found G3–G5 Majors |
| 2026-11-24 | Fable is the master: first full reviews on every board size, arbiter of disputes, release sign-off | owner's decision |
| 2026-11-25 | kicad-happy (aklofas, commit 6b9767e) not adopted as a standard pre-review layer; via-in-pad and edge checks added to B8 | CD-PWR G6 (stage A7 clean): ~120 error/warning findings, judged by opus/high: 1 new Note (6 vias in SMD paste pads), rest false positive / not applicable / known. Its schematic and EMC rules misread linear lab boards; geometry checks are accurate. Runner sonnet 86k tokens, judge opus 208k tokens |
| 2026-11-25 | Long jobs under `scripts/run_watched.py`; routing split into launcher / watched run / evaluator | owner: routing agents crashed or hung with nothing to inspect; CD-PWR Freerouting logs reached their best at pass 3/350, 16/175, 4/207 |
| 2026-11-25 | Ledger records billed tokens (in + cache write, cache read, out, ~$) from `scripts/token_audit.py`; designer logged per owner request; ledger from the first subagent | CD-PWR audit (`review/tools/token_audit_2026-11-25.md`): stage B fable 503k "tokens" in the old column = 19.3M cache read, ~$28; B3 159k = 4.0M, ~$3.3; designer 16–25 Nov ~$311 vs subagents ~$124; 8 early runs (~$44) missing |
| 2026-11-25 | Targeted re-review (opus/medium) required after every designer-only fix round | CD-PWR B2 ~$5: false via-in-pad claim + fix side effect (G7B-001/002); B3 ~$3: missed via in C71.2 + stale count (G71-001/007) |
| 2026-11-25 | Trial, not a rule yet: fix/regenerate loops > ~10 calls to a sonnet script runner; compact the designer at phase ends | CD-PWR "do rev G7": 145 designer calls at ~300k context, 46.5M cache read, ~$23. Measure on the next revision |
| 2026-11-25 | B8 via-in-pad criterion = drill circle intersects an SMD pad (`scripts/via_in_pad.py`); brief line "return the report as text" | designer's "centre in pad" scan missed C71.2 (drill 0.08 mm in); stage B and B2 report writes refused, B3 briefed with the line returned cleanly |
| 2026-11-25 | Kept: fable for stage B on heavy power, opus for deltas and re-reviews, haiku for lookups | stage B fable ~$28: 1 Blocker + 2 Major invisible to DRC; G2–G5 opus deltas $10–15 each, all useful; haiku lookups ~$0.03 each |
| 2026-11-25 | Depth level (Light / Standard / Full) and AI spend cap asked first in intake (Round 0); Full = this roster, Light/Standard step reviews down; cap reported at 80 %, never enforced silently | owner request; RACKs rev1 (Full) $102 to end of stage A, 54 % in two fable/high reviews; CD-PWR ~$435; evals 96 % vs 63 % checks passed at equal tokens |
| 2026-12-01 | Minor-only loop: one batch fix + one re-review after a review with 0 B / 0 M; ask the owner before round 3 (targeted re-review section, metrics table) | RACKs Phase 8: 5 designer rounds (~$86) + 5 opus/medium re-reviews (~$36) for 22 Minors after a clean stage B, most caused by the previous round; one real (rule order) |
| 2026-12-01 | Script runner trial made a rule for fix loops and routing fix rounds; fresh designer session per phase from Phase 6 | RACKs Phases 6-11: designer $160 (1117 calls, 288 M cache read) vs subagents $77; rev1f fix round ~$44 in the designer |
| 2026-12-01 | Kept: fable / medium for the release sign-off | RACKs sign-off ~$10: 6 real Minors (header drill vs maker hole, BOM gaps, fab notes), no false positive; opus/medium re-review after it ~$4.4, 3 real Minors |
| 2026-12-01 | Stock scout browses one page at a time, no fetch loops, stops at the first 403 / bot check | RACKs rev1k: sonnet scout fetch burst -> Farnell 403 for the day, 22 codes open |
| 2026-12-01 | `release_gate.py`: DNP and Fitted columns read with opposite senses; ${KIPRJMOD} made absolute in the lib tables of the DRC copy | RACKs rev1k: `Fitted = yes` read as DNP (old gate passed a BOM with a fitted line missing its MPN, reading 2 of 61 lines; new gate fails it); 6 lib_footprint_issues warnings in the copy from `${KIPRJMOD}/../rack.pretty` |
