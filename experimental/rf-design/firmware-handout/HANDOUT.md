# Firmware handout: spin clock for the YIG Ising ring board

| | |
|---|---|
| Board, revision | YIG Ising machine, ring RF electronics at 3.125 GHz, A3 study |
| Netlist | `YIG_Ising_RingRF.net`, sha256 483bfa410cc5e309 |
| Handout date, status | 15 December 2026, draft |
| Hardware state | schematic and routed board. **Not built, nothing measured.** RF levels, delays and losses are calculated or from datasheets |
| Firmware owner, hardware owner | the lab; ask the person who gave you this folder |

## 1. Start here

You are a Claude session that writes the firmware for the controller that drives this board. The controller is **not on the board**: it is
a separate module connected by one coax cable. You have only this folder. Read it completely, then answer with a short plan and your
open questions, before writing code.

- **Deliver:** firmware project for the chosen controller, a host-side script for the serial commands, unit tests that run without hardware,
  a README with build and flash steps, a test log with the table of section 13.
- **Definition of done:** tests 1 to 8 passed. Tests 9 to 11 need the finished board and stay open until then.
- **Do not change the hardware.** Anything the board makes impossible or unsafe goes into [hardware-requests.md](hardware-requests.md).
  The owner takes it to the hardware session.
- **Do not energise hardware yourself.** Connecting the clock to the board, switching the supply and every RF step need the owner.
- **Numbers:** use the values here. If a datasheet disagrees, stop and report it. Never guess a value marked "unknown".
- The tables marked `auto` in the source come from the netlist. Do not edit them.

## 2. What the board does

Short 3.125 GHz pulses circulate in a ring: board → YIG delay line → board. Each pulse is one "spin". One round trip takes about 271 ns. A
phase-sensitive amplifier on the board lets every pulse settle to one of two phases, 0 or π: these are the two spin states.

```
 RF IN ─ coupler ─ SWITCH U2 ─ amplifier ─ attenuator (SW1, by hand) ─ amplifier ─ phase-sensitive amplifier ─ coupler ─ RF OUT
   ↑                  ↑                                                              ↑                           │        │
   │            SPIN CLK, J4  ←──── your controller                        pump from REF IN (generator)        TAP OUT     │
   └──────────────────────────────── YIG delay line, 271 ns ───────────────────────────────────────────────────────────────┘
```

The switch U2 cuts the circulating signal into pulses. **The firmware makes the clock for this switch, nothing else.** N pulses fit in the
ring when the clock period is the round-trip time divided by N. The example machine uses N = 4.

## 3. Job of the firmware

| | |
|---|---|
| Must do | give N slots per round trip (N = 1 to 4), equal to within one edge step, HIGH during the pulse; adjustable round-trip time and pulse width; start and stop on command; a marker output for the oscilloscope; output LOW whenever it is not running |
| Must never do | hold SPIN CLK HIGH longer than one pulse (the ring then oscillates continuously); drive J4 from 5 V logic; change the pattern in the middle of a round trip |
| Done by hardware | loop opens by itself without a clock (R6 pulls the input LOW); edge cleaning (Schmitt trigger U10); phase decision of the spins |
| Set by hand | loop gain at the DIP switch SW1 (0 to 31.5 dB); pump level and frequency at the generator on REF IN; coupling attenuators outside |
| Not possible on this board | reading anything back: no level detector, no supply-good signal, no temperature. No control of the gain or the pump. The controller cannot know whether the ring is running |

Coupling between the spins is made with cables in this version. A digital coupling path would have to answer within one round trip and is not
part of this job.

## 4. Controller and tools

The controller is not chosen. Propose one, with the reason, and let the owner decide. Requirements:

| Requirement | Value | Why |
|---|---|---|
| Clock output | 3.3 V push-pull CMOS, 2 outputs with fixed relation (SPIN CLK, marker) | U10 thresholds, section 7 |
| Output impedance | about 50 Ω including a series resistor at the controller | J4 is high impedance: the cable is then terminated at its source and the edge stays clean |
| Edge placement | 1 ns steps or finer (assumed) | a slot is only 67.75 ns; see section 8 |
| Jitter | below 0.3 ns rms from one round trip to the next (assumed). The fixed rounding of the slots to edge steps does not count | small against the 16 ns edges of the switch |
| Timing source | hardware timer, PLL, serialiser or FPGA logic. Never a software loop or an interrupt | one late edge ends the stored spin states |
| Host connection | USB serial | section 12 |
| Level in reset, while flashing, unpowered | LOW, or high impedance with an internal pull-up of at least 30 kΩ | with R6 = 10 kΩ that gives at most 0.83 V, a safe LOW for U10. A stronger pull-up closes the ring |

**Too coarse:** everything that places edges on a 100 to 200 MHz clock, 5 to 10 ns per step. That includes ordinary timers and the PIO of an
RP2040 or RP2350. **May fit** (check in the datasheet): a microcontroller timer with sub-nanosecond edge placement, such as the
high-resolution timer of some STM32G4 and STM32H7 parts, or a small FPGA with output serialisers or PLL phase steps.

A two-channel pulse generator can replace the controller for first tests.

## 5. Pin map

From the controller's side of the cable, followed through the buffer U10 to the switch:

<!-- auto:pinmap -->
| Ref | Pin | Pin name | Net | Direction at the controller | Level with the controller in reset | Capacitors | Clamps | Reaches |
|---|---|---|---|---|---|---|---|---|
| J4 | 1 | In | Net-(J4-In) | out | LOW: 10k R6 to GND | - | - | U10.2 SN74LVC1G17DBVR via R8 1k; U2.2 CTRL M3SWA-2-50DRA+ via R8 1k + U10 (SN74LVC1G17DBVR) + R9 49R9 |

Supply and unused pins: J4.2 GND.
<!-- /auto -->

J4 is an SMA jack; pin 1 is the centre, pin 2 ground. Initial state of the controller pin: LOW, written before the pin becomes an output.

**Found while drafting:**

<!-- auto:flags -->
- none
<!-- /auto -->

## 6. Parts the firmware deals with

<!-- auto:parts -->
| Ref | Part | Pins reached | Datasheet |
|---|---|---|---|
| U2 | M3SWA-2-50DRA+ | U2.2 | - |
| U10 | SN74LVC1G17DBVR | U10.2 | - |
<!-- /auto -->

No bus, no address, no register. Datasheets: [M3SWA-2-50DRA+](https://www.minicircuits.com/pdfs/M3SWA-2-50DRA+.pdf) (control levels page 2,
switching and truth table page 3), [SN74LVC1G17](https://www.ti.com/lit/ds/symlink/sn74lvc1g17.pdf) (thresholds table 5-1).

**Truth table as seen from the controller.** Neither U10 nor the cable inverts.

| SPIN CLK | Control pin of U2 | Ring | RF path |
|---|---|---|---|
| HIGH | HIGH | closed, pulse passes | common to RF2, into the first amplifier |
| LOW | LOW | open | common to RF1, into the 50 Ω load R2 |
| not connected, controller off | LOW through R6 | open | as LOW |

## 7. Signals and numbers

| Signal | Level | Note |
|---|---|---|
| SPIN CLK HIGH at J4 | 2.5 to 3.45 V (3.3 V logic ± 5 %) | U10 switches at about 1.6 to 2.1 V rising |
| Highest voltage the input survives | 5 V | for foreign sources only, not a working value |
| SPIN CLK LOW at J4 | 0 to 0.5 V | U10 switches at about 1.0 to 1.35 V falling |
| Load at J4 | 10 kΩ to ground, and 1 kΩ in series with about 4.5 pF | not 50 Ω |
| A generator set for "50 Ω load" | gives twice the displayed voltage here: 3.3 V shown is 6.6 V, **too much** | set it to "high impedance", 3.3 V, and look at it on the scope before connecting J4 |
| Control pin of U2 | LOW below 0.5 V, HIGH above 2.31 V (0.7 × 3.3 V) | driven by U10, no action needed |

Conversions, with the round-trip time `T`, number of spins `N` and pulse width `W`:

| Quantity | Formula | At T = 271 ns, N = 4 |
|---|---|---|
| Slot (clock period) | T / N | 67.75 ns |
| Clock frequency | N / T | 14.760 MHz |
| Round-trip rate (marker) | 1 / T | 3.690 MHz |
| Duty cycle | W · N / T | 50 % at W = 33.875 ns |

## 8. Timing

| Item | Value | Status |
|---|---|---|
| Delay line | 271 ns | paper |
| Round trip T | 271 ns plus the cables (about 5 ns per metre) plus 0.4 ns of board lines and the delay of the parts | unknown until test 10. The default of 271.0 is only a place to start the sweep |
| Range of T to support | 250 to 320 ns | assumed |
| Step of T | 1 ns or finer | assumed |
| Rounding | T is rounded once to a whole number of edge steps; the reply shows the value used. All round trips are then equal: no dithering from one to the next | rule |
| Slots per round trip | exactly N. If T is not divisible by N, some slots are one step longer, always the same ones; the sum is T | rule |
| Pulse width W | 20 to 45 ns, default 34 ns; starts with the slot | assumed |
| LOW time per slot | at least 20 ns, so W ≤ T / N − 20 ns. For N = 4 and T = 250 ns: W ≤ 42.5 ns | assumed, from the 16 ns edges |
| Delay J4 to switch control, rising / falling edge | 3.0 to 4.5 ns / 4.0 to 5.3 ns from the input resistor, plus up to 4.6 ns in U10 | calculated / datasheet |
| Change of the pulse width by the input | 0.5 ns shorter to 2.3 ns longer than sent | calculated from the line above |
| Switch, control edge to RF | 29 ns typical | datasheet, at 5 V and 500 MHz; here 3.3 V and 3.125 GHz |
| Switch, RF rise and fall | 16 ns typical | datasheet, same condition |
| Flat top of a 34 ns pulse | about 18 ns | calculated |
| N = 8 | not possible: 17 ns pulses with 16 ns edges | calculated |
| Build-up from noise to full level | at least 30 round trips, 8 µs, at 2 dB excess gain | calculated |
| Emptying the ring before a new run | clock LOW for at least 5 × T (1.36 µs at 271 ns) | assumed; everything stored is gone after 1 to 2 |

The fixed delay of about 36 ns between the clock and the RF pulse does not matter for the ring: only the period has to fit. It matters
when the marker is compared with the RF pulse on the oscilloscope.

**If the period is wrong** by d per round trip, every pulse arrives d later than its window and the switch cuts its edge on each pass. The
pulse gets weaker and the gain needed goes up; for a large error the ring stops. The right T is found by a sweep (test 10).

## 9. States and sequences

| State | SPIN CLK | Entered by |
|---|---|---|
| Off, reset, flashing, cable unplugged | LOW by R6 | power loss, reset |
| IDLE | LOW | power-up, `STOP`, internal fault (clock or timer error), watchdog, host timeout if switched on |
| RUN | pattern, starts with slot 1 | `RUN` |
| BURST | M round trips of the pattern, then LOW for the rest time; repeated R times, then IDLE | `BURST` |
| HOLD | constant HIGH, ring closed all the time | **not in the first version.** Leave it out of the build until O3 in section 14 is answered |

- **Marker:** HIGH for the first quarter of the round trip (T / 4, rounded to a step), starting with slot 1, independent of N, W and the mask. Mode `TRIP`: in every round trip. Mode `BURST`: only in the
  first round trip after a start or a rest. LOW in IDLE and during the rest.
- After power-up always IDLE. Never restore RUN from memory.
- `STOP` works in RUN and BURST: the running round trip is finished, then LOW. Reaction below 1 µs. No pulse is cut short.
- **Changing values:** `T`, `N`, `W` and `MASK` only prepare a new set. `APPLY` checks the set as a whole and takes it over at the next round-trip boundary,
  in IDLE at once. A new `N` sets the prepared mask to all 1. `RUN` and `BURST` do an `APPLY` first. An impossible set is refused as a whole.
- A refused command is not a fault: it returns an error, and the running pattern stays as it is.
- Watchdog on. After a watchdog reset: IDLE, and the reason is reported on the next `STATUS?`.

**Safe state: SPIN CLK LOW.** The amplifiers stay on, but the ring is open.

Order on the bench, done by the owner:

- **On:** board supply; SW1 at 31.5 dB (all OFF); controller to RUN; pump on; lower the attenuation at SW1 until the ring runs.
- **Off:** controller to IDLE, which opens the ring; pump off; SW1 to 31.5 dB; board supply off.

## 10. Limits and protection

| Limit | Value | Enforced by | If violated |
|---|---|---|---|
| Voltage at J4 | 0 to 3.45 V from the controller; 5 V is the damage limit of the input | controller hardware | U10 damaged |
| SPIN CLK HIGH for longer than 45 ns | never | **firmware only**, also after a stuck timer: the watchdog must catch it | continuous 3.125 GHz, about +16 dBm at RF OUT (calculated). The board is calculated to stand it; whether the delay line does is unknown (O3 in section 14) |
| Clock when the host is gone | keep running or stop, `TIMEOUT`; default keep running | firmware | - |
| N, T, W, LOW time | section 8 | firmware | no damage, the ring does not run |
| RF OUT cabled straight to RF IN | only with SW1 at 4 dB or more | the owner | at 0 dB the second amplifier U5 gets +17.6 dBm, at 4 dB +13.6 dBm. Its limit is +16 dBm continuous (same part as U7 in [levels.txt](levels.txt)) |
| RF IN from an outside source | 0 dBm | the owner | amplifier damage |

By calculation no clock pattern damages the board itself as long as the cables and SW1 follow the last two lines. For the delay line this is
not known.

## 11. RF

- **Frequencies:** signal 3.125 GHz, pump 6.25 GHz, reference 3.125 GHz at +14 to +16 dBm. The delay line passes about 60 MHz.
- **Switch under power:** it switches with every clock edge by design. Level there about −34 dBm, its limit is +30 dBm.
- **Switch loss** about 1.1 dB when closed; isolation when open about 45 dB (between the datasheet values for 2 and 4.5 GHz). A LOW slot is
  therefore not silent: a pulse 45 dB below the others can remain.
- **Spectrum:** the pulses put side lines at multiples of 14.76 MHz around 3.125 GHz. The delay line passes 60 MHz in all, ±30 MHz. The first
  line on each side passes, the second (±29.5 MHz) sits at the band edge and nearly vanishes at 50 % duty. So pulses in the ring look rounded, with edges of about 12 ns (calculated). This is not a firmware fault.
- **Clock harmonics:** the 212th harmonic of the spin clock is 3129 MHz, inside the band of the delay line. Use a clock without needless fast edges on long open wires, and
  keep the controller outside the shielded part of the board.
- **Levels:** see [levels.txt](levels.txt). All calculated.

## 12. Host interface and stored data

Proposal, change it only after asking the owner. USB serial, one command per line, reply `OK`, a value, or `ERR <code> <text>`.

| Command | Range, unit | Default |
|---|---|---|
| `T <ns>`, `T?` | 250.0 to 320.0 ns; the reply is the rounded value | 271.0 |
| `N <n>`, `N?` | 1 to 4 | 4 |
| `W <ns>`, `W?` | 20 to 45 ns | 34 |
| `MASK <bits>`, `MASK?` | exactly N characters 0 or 1, first one = slot 1; 0 = slot stays LOW. A new `N` sets it to all 1. All 0 is allowed: `RUN` then gives only the marker | 1111 |
| `APPLY` | takes the prepared set over, see section 9 | - |
| `RUN`, `STOP` | - | - |
| `BURST <M> <rest_ns> <R>` | M 1 to 1 000 000 round trips; rest 5 × T to 1 s, with the T in use, counted from the end of the last round trip; R 1 to 1 000 000, 0 = until `STOP` | - |
| `MARKER TRIP` or `BURST` | see section 9 | TRIP |
| `TIMEOUT <s>` | 0 = off; otherwise 1 to 3600 s without any command, then IDLE, in RUN and BURST | 0 |
| `SAVE` | stores T, N, W, mask, marker, timeout with a checksum. Bad checksum at start: defaults. Never the RUN state | - |
| `STATUS?` | state, used and prepared set, edge step, reason of the last reset, firmware version, board revision A3 | - |

Lines end with LF, a CR before it is ignored. Every command gets exactly one reply line. Times have one decimal. If several errors apply, the
lowest number is sent. Stored values are checked like typed ones; if one fails, all defaults are used.

Errors: `ERR 1 unknown command`, `ERR 2 value out of range`, `ERR 3 set not possible` (for example W > T / N − 20 ns), `ERR 4 not in this state`,
`ERR 5 internal fault`. `N`, `T`, `W` and `MASK` are accepted in every state, `SAVE` only in IDLE. `BURST` during RUN, or `RUN` during BURST, gives `ERR 4`: send `STOP` first.
Free to choose and to document: baud rate, storage layout, version string, names of the reset reasons.

There is no calibration data on the board. T found in test 10 is the only value worth storing.

## 13. Tests and acceptance

| # | Where | Test | Expected | Status |
|---|---|---|---|---|
| 1 | host, no hardware | slot arithmetic for all T in steps and N = 1 to 4 | sum of the slots = the rounded T; each slot within one step of T / N; every round trip the same | open |
| 2 | host, no hardware | limits and parser | every value outside section 8 and 12 refused; state, running set and prepared set unchanged | open |
| 3 | host, no hardware | state machine, all transitions of section 9 | no path to HIGH except RUN and BURST | open |
| 4 | controller, scope, 50 Ω source, scope at 1 MΩ | reset, power-up, flashing | output LOW or high impedance all the time, no pulse | open |
| 5 | controller, scope | RUN with defaults | 14.760 MHz on average, HIGH 34 ± 1 ns, 3.0 to 3.45 V, marker at 3.690 MHz and 68 ± 1 ns wide | open |
| 6 | controller, scope | change T, N, W while running; STOP | after `APPLY` the change comes at a round-trip boundary; no pulse shorter than W | open |
| 7 | controller, scope | MASK 1010, BURST 100 2000 10 | two pulses per round trip; 27.1 µs pattern, 2 µs rest, 10 times, then IDLE | open |
| 8 | controller, 24 h | frequency counter on the marker, one reading per minute; jitter of the marker period on a scope at the start and at the end | round trip within 0.1 ns of the first reading, jitter below 0.3 ns rms | open |
| 9 | board powered, no RF, owner present | scope probe at the side of R9 towards U2 | same pattern, 0 to 3.3 V, at most 11 ns after J4, HIGH 0.5 ns shorter to 2.3 ns longer | open |
| 10 | ring closed, owner present | TAP OUT on a fast scope, sweep T in 1 ns steps | a range of T with stable pulses; take its middle. N pulses, spacing T / N | open |
| 11 | ring running, owner present | BURST with 200 round trips, many repeats | pulses grow in some 8 µs or more and end in one of two phases | open |

Delay in test 9: 3.0 to 5.3 ns in the input resistor plus up to 4.6 ns in U10. A difference between the two edges inside U10 is not included.

## 14. Unknown or not verified

| # | Item | Effect on the firmware | Who settles it, how |
|---|---|---|---|
| O1 | Controller not chosen | everything in section 4 | owner, after your proposal |
| O2 | Real round-trip time with cables, and its drift with field and temperature | range and step of T; maybe a slow automatic adjustment later | hardware owner, test 10 |
| O3 | Highest level the delay line takes | whether HOLD may exist, and for how long | owner, from the delay line data |
| O4 | Switch times at 3.3 V and 3.125 GHz | default and minimum of W | hardware owner, first board |
| O5 | Excess gain with the pump on | build-up time, length of a burst | hardware owner, first board |
| O6 | Edge step of 1 ns and jitter of 0.3 ns are assumptions | choice of the controller | confirm with a pulse generator before buying |

## 15. Where the numbers come from

| Number | Source | Status |
|---|---|---|
| 271 ns, 60 MHz, 3.125 and 6.25 GHz, 4 spins | Litvinenko et al., Commun. Phys. 2023, [s42005-023-01348-0](https://doi.org/10.1038/s42005-023-01348-0) | paper |
| Polarity, resistors, what drives what | netlist, sha256 above | design, not built |
| 16 ns, 29 ns, control levels, +30 dBm, isolation | M3SWA-2-50DRA+ datasheet, pages 2 and 3 | datasheet, typical |
| thresholds 1.6 to 2.1 V and 1.0 to 1.35 V | SN74LVC1G17 datasheet, table 5-1, between its values for 3 V and 4.5 V | interpolated for 3.3 V |
| 4.5 pF, 4.6 ns | SN74LVC1G17 datasheet, table 5-1 and features | datasheet |
| Input delays, pulse width change | 1 kΩ × 4.5 pF, 3.3 V step, thresholds above; pads and cable plug not counted | calculated |
| Build-up 8 µs | 60 dB from noise to signal ([levels.txt](levels.txt)), 2 dB per round trip | calculated |
| +16 dBm at RF OUT with the ring closed; +17.6, +13.6 and +16 dBm in section 10 | [levels.txt](levels.txt) | calculated |
| 1 ns step, 0.3 ns jitter, ranges of T and W, 20 ns LOW, 5 × T | chosen by the hardware session | assumed |

## 16. Files in this folder

| File | Content |
|---|---|
| [schematic.pdf](schematic.pdf) | full schematic; the clock input is at the top left |
| [YIG_Ising_RingRF.net](YIG_Ising_RingRF.net) | KiCad netlist |
| [pinmap.csv](pinmap.csv) | pin map of section 5 for scripts |
| [levels.txt](levels.txt) | level plan |
| [hardware-requests.md](hardware-requests.md) | your way back to the hardware session |

## 17. Changes

| Date | Board revision | What changed for the firmware |
|---|---|---|
| 15 December 2026 | A3 study | first version, after two cold reads by a separate agent |
| 15 December 2026 | A3 study, routed | nothing. The netlist changed in one ground pin (U4 pin 4) |
