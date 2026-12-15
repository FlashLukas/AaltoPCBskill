# Lessons and anti-patterns

## A fix that works in one mode breaks another (CD-PWR G1–G6)

| Fix | Mode it broke | Finding |
|---|---|---|
| Clamp on-time latch (protects the dump resistor from a high supply) | rail collapse with both supplies lost: latch set, clamp blocked, 74–100 V | G1-001 Blocker |
| Time-constant match C127 (fixes G1-001) | power-up: latch sets and a power cycle does not clear it | G2-001 |
| Saturation detector | legitimate saturation of a large inductor at full current | G1-002 |
| Bridge-balance window | normal saturation asymmetry; disabled state (device leakage) | G3-001, G3-002 |
| Enable mask at power-up | the same mask acted in a sag while running: board restarted by itself, no fault | G4-001 |
| Arm latch ordered by +15 V before +5 V | +5 V back-fed through a logic input clamp from a powered controller | G5-001 |

Run every fix through the full state list before handing it to review.

## Model omissions that hid real faults

Ideal switches for threshold transistors; no input-clamp diodes; regulators as two-way sources; missing capacitors on
protection supply nodes; comparators assumed working (or dead) near their minimum supply; supplies that sink current.

## Documented figures drifting from the circuit

"About 10 ms" stayed after resistor changes made it 3.4–12 ms; "≥ 1 s off" was 0.6 s to > 6 s; "53.6 V" was 54.4 V
with the hysteresis network. Generate figures from code where possible; grep for old values on every change.

## Other

- "0 unconnected" is not "sound": check copper width on every heavy path after every routing run.
- Ask the safety-meaning question first ("is ENABLE an E-stop?"); fail-safe direction follows for every control.
- Tolerance of a current limit changes copper sizing and coordination with other limits.
- Functions left to firmware are written as rules in the limits section and in the controller doc.
- A protection single point needs a periodic test in bring-up / maintenance.
- Work copies under another name lose the rule file and project settings.
- The LT3094 was wired like an LT3045 (SmallDet rev 1): pinout checks against the exact part, every time.
- Measure the enclosure first (SmallDet rev 3 re-layout); ship a STEP with every model; keep a release zip per rev.
- A milled-rules layout fabs unchanged; switching late to a fab was free on RFswitch.
- Stock changes daily: two capacitors were backordered on RFswitch order day; Mouser was dropping ADI parts and the eval
  board. Buy spares of anything being discontinued.
- A picture replaced under the same file name on GitHub can show the old version in a reader's browser after a click. New
  picture, new file name.
- A fresh agent that reads a handout cold finds the guesses its author cannot see: two limits for one pin, a rest time below its own
  rule.
- A KiCad window left open saved an old board over the new one. Close KiCad before scripts write.
