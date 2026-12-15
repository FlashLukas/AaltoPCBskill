# Firmware handout for another Claude session

Read in Phase 2 (if anything on the board is controlled by code), Phase 4 (first handout), Phase 10 (release) and
Phase 11 (measured values). Covers microcontroller, FPGA and "external controller on a connector" boards, RF boards included.

The firmware is written in a **separate session** that has never seen this conversation. It gets one folder,
`firmware-handout/`, that can be read cold and copied anywhere. Hardware and firmware sessions can then work in parallel.

Example, filled in for the RF board: `experimental/rf-design/firmware-handout/HANDOUT.md`.

## When

| Phase | What | State of the handout |
|---|---|---|
| 0 | Ask: what is controlled by code, who writes it, which controller does the owner know, what must happen without it | rows in `brief.md` |
| 2 | Choose pins with the firmware in mind: alternate functions, boot straps, timers, interrupts | - |
| 4 | Schematic reviewed: draft, fill, cold read. The firmware session can start | draft |
| 10 | Board released: `--update`, `--check`, revision and file list | released |
| 11 | First board measured: real delays, offsets, levels replace calculated ones | measured |

Every later netlist change: run `--update`, then read the difference. A changed pin is a line in "Changes" and a message the
owner can paste to the firmware session.

## How

```
python scripts/firmware/firmware_handout.py board.net --controller U1 --out firmware-handout
python scripts/firmware/firmware_handout.py board.net --controller J4 --through U10 --out firmware-handout
python scripts/firmware/firmware_handout.py board.net --controller U1 --out firmware-handout --update
python scripts/firmware/firmware_handout.py board.net --controller U1 --out firmware-handout --check
```

`--controller` is the chip or module with the code, or the connector(s) an outside controller is plugged into. `--through` follows a
signal through a buffer, driver or level shifter to the part behind it. The script reads the KiCad netlist and writes the
pin map (net, direction, level at reset, filter, series parts, what it reaches), `pinmap.csv`, the part list and a list of
flags: pins that float until the code runs, outputs against outputs. The rest is the designer's knowledge and has to be written
by the hardware session: it is the only one that knows it. Template: `templates/firmware-handout.md`.

1. **Draft** with the script. Every flag is a question to the schematic first: a floating gate is a hardware fault and
   not a line of code.
2. **Fill** sections 2 to 15 from `brief.md`, `01-limits-and-interfaces.md`, `05-decisions.md`, the level plan and the datasheets. Delete
   sections that do not apply, with one line why.
3. **Copy** the schematic PDF, netlist and calculations the text refers to into the folder. KiCad writes the full path of the
   schematic, user name included, into the netlist (`(source "...")`): cut it to the file name before the folder leaves the PC. Datasheets as links, with page numbers.
4. **Check** with `--check`: no TODO left, netlist unchanged, generated tables current, every `REF.PIN` in the text exists, no
   absolute paths, every named file present.
5. **Cold read.** A fresh agent (sonnet) gets the folder and nothing else: "Write the plan and list everything you would have to
   guess." Answer each guess in the handout, not in the chat. Repeat once if the list had a wrong pin, polarity or limit. The first cold read of
   the example found no wrong pin, but two different voltage limits for one input, a rest time shorter than its own rule, and a dozen
   guesses: when a new setting acts, what the marker does in each state, how values are rounded, what a refused command does. It also
   proposed a controller with a step five times too coarse, so the text now names what does not fit.
6. **Hand over.** Give the owner the folder and an opening message to paste:

   > Read HANDOUT.md in this folder completely. You write the firmware for this board. First answer with your plan, the open questions
   > and anything in the handout that contradicts a datasheet. Do not write code before I agree.

## What makes it good

- **Polarity, default and units on every signal.** "Enable" is not enough: HIGH = on, 10 kΩ to ground, off during reset.
- **The whole signal path.** The pin, the buffer, the series resistor and the part that acts, with the delays summed.
- **Every output in every state**, also while the controller is in reset, unpowered, being flashed or unplugged.
- **Who enforces a limit.** A limit that only firmware keeps is marked as such and gets a test. Damage limits belong in hardware.
- **Status of each number:** datasheet, calculated, measured or assumed. Unknown values are listed as unknown.
- **What firmware cannot do** on this board, so that nobody searches for a pin that is not there.
- **Acceptance values**, so the firmware session can tell by itself whether it is finished.
- **One way back:** the firmware session writes `hardware-requests.md`; it does not edit design files.

## RF boards: also write down

- Truth table per switch and attenuator **as seen from the controller pin** (a buffer may invert), with loss per state.
- Switching time, settling time, and the shortest useful pulse after the edges are subtracted.
- Order: supply, bias, control state, RF on. Off in reverse. Whether switching under power is allowed, up to which level.
- Highest level per RF connector, and which firmware state could exceed it (full gain, loop closed, attenuator at 0 dB).
- Synthesiser: reference, registers, lock time, what to do when lock is lost, output muted until locked.
- Harmonics of digital clocks and of the pulse pattern that fall in the RF band.
- What must be measured and stored as calibration, over which frequency and temperature.
- RF design in this skill is not verified on a real board yet: mark levels, delays and losses as calculated until measured.
