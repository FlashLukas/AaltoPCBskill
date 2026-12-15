# Phase 0: intake

Goal: pin down what the board must do and the limits it lives in, before any part or topology is chosen. On CD-PWR
most late changes (five review rounds) came from inputs that were not fixed at the start: the supply cannot sink
current, the cold-coil corner, what the panel switch means for safety, the power-up order.

## How to ask

- Ask in rounds of at most four questions (AskUserQuestion when the answer is a choice; plain chat when it is a number
  or a description). Start with function; don't ask what the files or the owner's earlier projects already answer
  (look in the project folder and similar projects first, e.g. Photodiode-differential, Lock-In, SMAWave, ppmsRfChip).
- Where the owner doesn't know yet, write an assumption with "(assumed, confirm)" and move on. Collect the open ones in
  `brief.md` "Open questions" with who decides.
- Offer a recommendation with each choice. He likes decisions made for him once he says "deliver".

## Round 0: depth and spend (ask first, every new project)

Before the function questions, ask how deep the flow should go and what it may cost. One AskUserQuestion with two
questions; recommend a level from what the opening message already says about the board (energy, precision, safety
states, quantity).

1. **Depth level**: Light / Standard / Full (table below). It sets how long the intake is, how many pinout runs, and
   which model and effort each review gets. Every phase gate stays at every level; only the depth of each step changes.
2. **AI spend cap** for the project (subagents + designer, as counted by `scripts/token_audit.py`): none / ~$30 /
   ~$80 / ~$150, or a number.

| | Light | Standard | Full |
|---|---|---|---|
| Fits | adapter, breakout, passive or low-energy one-off fixture | typical lab board: analog front end, MCU board, < 5 A | precision analog, heavy power ≥ 5 A, mains/HV, RF > 3 GHz, protection/safety states, a series |
| Intake | Round 1; Round 2 only for what is unknown; assumptions marked | Rounds 1–2; Round 3 if the board has states or stored energy; the matching domain add-on | all rounds and add-ons; node table |
| Pinouts (Phase 2) | one sonnet run + footprint script check; reuse earlier checks of the same orderable part | two runs for power/regulator ICs and parts new to the owner, one run + script check for the rest | two runs for every IC > 8 pins and every power IC |
| Stage A schematic review | opus / medium | opus / high; fable / medium if the board has protection logic | fable / high, plus fault-logic review fable / high |
| Delta and targeted re-reviews | opus / medium, scope = the changes | opus / high delta, opus / medium re-review | as Standard; fable after a repeat Major |
| Stage B PCB review | opus / medium | opus / high | opus / high; fable / high for heavy power, HV, RF |
| Release sign-off | fable / medium | fable / medium | fable / high |
| Rough AI spend (estimate) | ~$10–30 | ~$30–80 | ~$80–150 to the first schematic review; $300+ with many revisions |

Spend estimates come from the ledgers: RACKs rev1 (Full) $102 to the end of stage A, of which the two fable/high
reviews were $54.5; CD-PWR (seven revisions, heavy power) about $435; single opus/default reviews $3–8 on small boards.
Recalibrate the row from the ledgers at each project end.

Record the level and cap in `brief.md` and in `CLAUDE.md` "Decisions already made". The owner's choice is his OK for
the roster changes of that level on this project (`references/agents.md`, "Depth levels").

Cap handling: at each phase end, run the token audit. At 80 % of the cap, tell the owner the spend so far and the
estimate for the remaining phases before starting the next phase, and ask whether to raise the cap or step the level
down. Never step a review down silently, and never cut a gate to stay under the cap. The owner may change the level
at any gate; log it in `05-decisions.md`.

## Round 1: function

1. What does it do, in one sentence? What goes in, what comes out?
2. Signals: type (DC, audio, RF, pulse, digital bus), range, bandwidth or frequency, accuracy / noise / distortion target,
   source impedance, load (model it at every corner: cold and warm, open, short, capacitive, inductive).
3. Power: where it comes from (USB, bench supply, mains brick, battery, another board), its behaviour (can it sink? CC
   or CV on overload? ramp speed? isolated?), its range.
4. Interfaces: connectors, pin maps, logic levels, cable lengths, who drives what, what may be powered while this board
   is off (back-feed).

## Round 2: where and how it lives

1. Environment: bench, rack, enclosure, cryostat or PPMS insert, vacuum, strong magnetic field, temperature range, air
   for cooling.
2. Mechanics: available space, mounting, heights under or over other parts, heatsink, where cables enter.
3. Quantity, deadline, rough budget; one prototype or a series.
4. Parts already in the drawer (the owner had OPA549T in stock on CD-PWR).

## Round 3: states and safety (skip for passive / trivial boards)

1. Is any control an E-stop? What must the output do when any supply, the logic supply, or a cable is missing?
2. Power-up and power-down order requirements of the load (e.g. ADRF5020: VDD before VSS; VSS abs max −2.75 V).
3. What happens on a fault: latch or auto-retry, what the operator or controller sees.
4. What is left to firmware (write it down as a rule; it goes into the limits section).

## Domain add-ons

**RF**: frequency range; impedance; transmission line type (microstrip, CPW, grounded CPW); substrate the owner uses
(FR4 1.6, RO3003 0.254, RO4350B 0.168, Taconic RF-60A 0.25 were all used before) and its Dk tolerance; connector
(SMA edge launch, 2.92 mm, end-launch vs vertical) and its recommended footprint; via-fence need; calibration structures
(thru, line, open/short) on the same panel; VNA de-embedding plan.

**Magnet, PPMS, cryo**: non-magnetic parts and finish (ENIG and nickel-barrier connectors are magnetic: use immersion
silver, bare copper/OSP or hard gold without nickel, non-magnetic SMA); cryo-rated parts and solder; thermal
contraction; outgassing (no resin prints in vacuum without checking); wiring count through the insert.

**Precision analog**: noise budget, offset and drift budget, calibration in firmware or trimmers, guard rings, sense
(Kelvin) points, ground scheme.

**Power**: worst-case dissipation per device (linear bridge: P = 2·Vs·I − I²·R, maximum Vs²/R at I = Vs/R; check the
cold load), thermal path to air at the stated temperature, energy paths for every stop (disable at full current,
supply loss, open load), fuse DC voltage and interrupting rating.

**Digital / MCU**: MCU or module, programming/debug interface, clock, USB, isolation, who writes the firmware (default:
another Claude session, which gets the folder from `references/firmware-handout.md`).

## Outputs

- `brief.md` (template in `templates/brief.md`): purpose, signals, power, interfaces, environment, mechanics,
  quantity/deadline, decisions already made, open questions.
- `01-limits-and-interfaces.md`: per quantity normal / limit / protection; operating states with expected steady-state
  signals; every connector pin with net, level, direction; every jumper.
- `CLAUDE.md` "Decisions already made (do not reopen without asking)".

Gate: the owner confirms both documents.
