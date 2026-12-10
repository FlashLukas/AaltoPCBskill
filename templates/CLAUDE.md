# <Project>: project map and state

Read first. Skill: aalto-pcb-skill. Owner: short, precise English; verified numbers.

## What this is
One paragraph.

## Source of truth
| File | Role |
|---|---|
| `design.py` | circuit (parts, nets, MPNs); run it to regenerate netlist, BOM, pin tables |
| `brief.md`, `01-limits-and-interfaces.md`, `05-decisions.md` | requirements, limits, decisions |
| `pcb/` | board, rule file, scripts |
| `review/` | hand-out and findings |
| `mech/` | STEP, box/brackets, fit check |
| `agent-ledger.md` | subagent log |

## Environment
subst drive, KiCad python, env vars, tools.

## State (rev <X>, <date>)
Phase / open gate. Part and net counts. DRC result. Checks run. Open items, most important first.

## Decisions already made (do not reopen without asking)
- Depth level <Light / Standard / Full>, AI spend cap <$ or none> (intake Round 0, <date>).

## Revision history
| Rev | Date | Change | Review |
|---|---|---|---|
