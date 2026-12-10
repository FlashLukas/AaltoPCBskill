# <BOARD> rev <N>: stage <X> (<schematic|PCB>) review findings

Reviewer (role, model), date. Scope (diff basis, rows, docs read). Basis (files, datasheets with revisions, scripts,
models and their pessimism). Connectivity (netcheck, padcheck, schematic export, DRC on a copy, board sha1).

## Summary
| Blocker | Major | Minor | Note |
|---|---|---|---|

What this revision achieves. What it introduces or leaves.

| Previous ID | Status (Resolved / Partly / Not / Moot) | Remaining |
|---|---|---|

## Scenarios
| Scenario | Result (with counts) | File |
|---|---|---|

## Must change before the next stage

## Not performed / limits
- Model omissions (ideal parts, missing clamps/leakage/sub-threshold, regulators two-way, supplies that can sink):
- States and corners not run:
- Values and pinouts taken on trust (not checked against the datasheet of the orderable part):
- Checklist items skipped, with reason:

## False positives / overrides
| Source (designer claim, DRC, power-path, analyzer) | Item | Why rejected |
|---|---|---|

## Findings
### <ID> <Severity> [PRE-EXISTING since rev X, if so]: <one-line claim>
Where. Mechanism. Evidence: basis (datasheet / simulation / calculation / raw file / inference) and reference
(part no., doc rev, page and verbatim quote; or deck + result file; or tool + coordinates). Blocker/Major need one of the
first three. Proposed fix. Designer response: (left empty for the designer)
