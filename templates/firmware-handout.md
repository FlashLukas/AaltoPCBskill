# Firmware handout: {{TITLE}}

| | |
|---|---|
| Board, revision | {{TITLE}}, {{REV}} |
| Netlist | `{{NETLIST}}`, sha256 {{HASH}} |
| Handout date, status | {{DATE}}, TODO: draft / released / updated with measured values |
| Hardware state | TODO: schematic only / layout / built / measured; what has not been verified |
| Firmware owner, hardware owner | TODO |

## 1. Start here

You are a Claude session that writes the firmware for this board. You have only this folder. Read sections 1 to 10 before writing
code, then answer with a short plan and your open questions.

- **Deliver:** TODO: e.g. firmware project, host-side unit tests, README with build and flash steps, test log.
- **Definition of done:** every row of the acceptance table (section 13) passed or marked "needs hardware".
- **Do not change the hardware.** Anything the board makes impossible or unsafe goes into `hardware-requests.md`
  (what, why, which pin or part, consequence if unchanged). The owner takes it to the hardware session.
- **Do not energise hardware yourself.** Flashing and every power or RF step on a real board need the owner's go-ahead.
- **Numbers:** use the values here. If a datasheet disagrees, stop and report it. Never guess a value marked "unknown".
- Pin numbers and levels below come from the netlist. The text marked `auto` is generated; do not edit it.

## 2. What the board does

TODO: five to ten lines and a block diagram. What goes in, what comes out, what the firmware makes it do.

## 3. Job of the firmware

| | |
|---|---|
| Must do | TODO |
| Must never do | TODO |
| Done by hardware, not by firmware | TODO |
| Set by hand (switches, trimmers, outside instruments) | TODO |

## 4. Controller and tools

TODO: exact controller or module and why, or the requirements plus examples that do not fit, clock, supply (also when only USB is plugged), framework and version, programmer and
connector, debug port, pins not to use (boot straps, debug, shared with the module's own parts).

## 5. Pin map

<!-- auto:pinmap -->
<!-- /auto -->

TODO: per pin the mode, initial value written before the direction is set, interrupt or DMA, alternate function.

**Found while drafting** (floating at reset, no series resistor, two drivers):

<!-- auto:flags -->
<!-- /auto -->

TODO: answer every line above.

## 6. Parts the firmware deals with

<!-- auto:parts -->
<!-- /auto -->

TODO: per bus: address or chip select, mode, highest clock, register settings with the datasheet page, start-up delay.

## 7. Signals and numbers

TODO: one row per quantity: net, range, formula from counts to units and back, resolution, error, what an impossible value means.

## 8. Timing

TODO: one row per requirement: minimum, typical, maximum, where it comes from, what happens if it is missed. Include delays and rise
times of the parts between the pin and the thing it controls, and how values are rounded to the steps of the hardware.

## 9. States and sequences

TODO: table of states (power-up, reset, idle, run, fault, firmware update, power-down, controller missing) with every output in each
state. Then the allowed transitions and the order of steps, on and off. Name the safe state. When does a new setting act, also while idle?
What is a refused command, what is a fault? What does every auxiliary output (marker, trigger, LED) do in each state?

## 10. Limits and protection

| Limit | Value | Enforced by hardware or firmware | If violated |
|---|---|---|---|
| TODO | | | |

## 11. RF

TODO (delete for boards without RF): frequency plan; level plan with the highest allowed level per input; truth table of every switch
and attenuator with insertion loss; switching and settling times; order of bias, RF and control; hot switching allowed or not;
synthesiser registers and lock detection; detector calibration; digital clocks whose harmonics fall in band.

## 12. Host interface and stored data

TODO: port, protocol, commands with units and ranges, error replies, what is stored, calibration format, defaults.

## 13. Tests and acceptance

| # | Where | Test | Expected | Status |
|---|---|---|---|---|
| 1 | host, no hardware | TODO | | |
| 2 | controller alone, scope | TODO | | |
| 3 | board, no RF | TODO | | |
| 4 | board with RF, owner present | TODO | | |

## 14. Unknown or not verified

| # | Item | Effect on the firmware | Who settles it, how |
|---|---|---|---|
| O1 | TODO | | |

## 15. Where the numbers come from

| Number | Source | Status: datasheet / calculated / measured / assumed |
|---|---|---|
| TODO | | |

## 16. Files in this folder

TODO: schematic PDF, netlist, `pinmap.csv`, level plan, datasheet list with links.

## 17. Changes

| Date | Board revision | What changed for the firmware |
|---|---|---|
| {{DATE}} | {{REV}} | first version |
