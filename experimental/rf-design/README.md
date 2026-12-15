# Experimental: RF board design

**Status: experimental, RF design not verified on a real board yet.** This folder shows how far the skill's process carries over to a GHz board. The example has a
reviewed schematic and a fully routed, reviewed board. It is not built and not measured, so read it as a record of the process
and not as a proven design.

![Routed board, top side with labels](img/rf_board_routed_labels.png)

## The example

The RF electronics of a ring Ising machine that uses a YIG delay line, after Litvinenko et al., Communications Physics
2023 ([s42005-023-01348-0](https://doi.org/10.1038/s42005-023-01348-0)). The paper uses connectorised modules. The
question was whether one board with catalogue parts could replace them.

- **Ring, 3.125 GHz:** coupler, pulse switch, two amplifiers with a digital attenuator between them, phase-sensitive
  amplifier, low-pass filter, coupler.
- **Pump, 6.25 GHz:** doubler, filter, amplifier, filter, pad, then into the combiner in front of the phase-sensitive
  amplifier.
- **Outside the board:** delay line, signal generator, coupling path.

## How it went, step by step

| Step | What was done | What came out |
|---|---|---|
| 1. Read the source | Took the signal chain, levels and timing from the paper | Table of requirements: 39 dB line loss, 20 dB linear gain, +10 dBm after the phase-sensitive amplifier |
| 2. Choose parts | Datasheets and stock, one part per function | 85 parts in 34 BOM lines ([BOM.csv](BOM.csv)) |
| 3. Level plan | Every level around the ring calculated from datasheet values ([levels.txt](levels.txt)) | Up to 10.6 dB loop gain with the pump off |
| 4. Circuit as code | [design.py](scripts/design.py) generates schematic, netlist and BOM | ERC 0 errors, 333 pin connections match |
| 5. Independent review | A second agent rebuilt the level plan from the datasheets | 6 Major findings in two rounds, among them a pump that was too weak; all changed in the design, the last changes not reviewed again |
| 6. Lines and material | Line impedance and loss by formula ([rf.py](scripts/rf.py)) | 0.254 mm RO4350B, 0.50 mm line, 0.35 mm gap |
| 7. Land patterns | Six patterns drawn from the maker's drawings ([make_fp.py](scripts/make_fp.py)) | Not yet compared with real parts |
| 8. Placement | Coordinates in [place.py](scripts/place.py), board built by [build_pcb.py](scripts/build_pcb.py) | See the board below |
| 9. Matching | Typical S-parameters chained with the drawn line lengths ([match.py](scripts/match.py)) | See the results below |
| 10. RF layout rules | Published guidance turned into rules with limits ([rf-layout.md](../../references/rf-layout.md)) and a checker for the board file ([rf_layout_check.py](../../scripts/rf_layout_check.py)) | No broken rule, 3 warnings ([rf_check.md](rf_check.md)) |
| 11. Routing | Supply, gain-switch and clock lines as coordinates in [routes.py](scripts/routes.py), drawn before the ground vias | 0 open connections, 0 rule errors; see below |
| 12. Board review | A separate agent read the board against the datasheets and measured the copper | 2 Major faults, both invisible to ERC, DRC and parity; see below |
| 13. Firmware handout | Folder for a separate Claude session that programs the spin clock | [firmware-handout](firmware-handout/HANDOUT.md): pin map, timing, states, limits, tests, unknowns |

Schematic: [schematic.pdf](schematic.pdf)

![Schematic, revision A3](img/schematic.png)

## Board

![3D view of the routed RF board](img/rf_board_routed_3d.jpg)

![Top view of the routed RF board](img/rf_board_routed_top.jpg)

The RF path is one row in signal order. The combiner and everything after it sit 5 mm lower, so that the line enters the
combiner through one quarter circle. The pump comes in from below and crosses nothing.

| Measured on the board file | Value |
|---|---|
| Bends in RF lines | all arcs, radius at least 3 line widths (1.5 mm) |
| Ground-via rows beside the lines, target λ/20 = 1.25 mm at 6.25 GHz | kept, except 11 places with up to 1.8 mm |
| Grounded RF and bias parts | at least 2 ground vias each |
| Amplifier output to choke / choke to 10 pF | 0.9 / 0.4 mm |
| Attenuator supply pin to its 100 nF | 1.1 mm |
| Regulator to its nearest input / output capacitor | 1.0 / 1.0 mm |
| Shield | strips for walls around four compartments, no shield part chosen |
| Ground gap at the SMA centre pads | 0.36 mm |
| Longest 5 V branch | about 62 mΩ, 5 mV drop |
| Ground vias in total | 1010 |
| Open connections | 0 |

KiCad reports 0 rule errors, and the board matches the schematic. Distances:
[placement_check.txt](placement_check.txt).

The RF layout check ([rf_check.md](rf_check.md)) finds no broken rule. Four warnings are left: the 11 via gaps, where a part or
pad stands in the way; the two lines leaving the switch, side by side for up to 1.7 mm; about 1 mm without ground at the control
pin between those two lines; and up to 49.6 dB of gain on one board, which needs the shield.

The RF parts drawn for this project have no 3D models, so the renders show only their pads.

### Supply and control lines

![Supply and control lines by layer](img/rf_board_supply_layers.png)

- **Layer 2** is ground only, so every RF line keeps its return path.
- **5 V** runs as a star on layer 3, between two ground areas, with one branch per amplifier. Each branch is 0.8 mm wide and narrows to
  0.3 mm where it passes a row of ground vias.
- **3.3 V** is on layer 4, the gain switch on layers 3 and 4, the switch clock on layer 3 outside the shield.
- Print version: [routing.pdf](routing.pdf). Notes for the fab: [fab-notes.md](fab-notes.md).

### What the board review found

| Fault | Why no KiCad check saw it | Now |
|---|---|---|
| Ground pin 4 of the attenuator was missing in our symbol, so its pad floated 1 mm from the RF input | ERC knows only the symbol, parity only the netlist, DRC accepts a pad without a net | Fixed. The board script and [release_gate.py](../../scripts/release_gate.py) now stop on such pads |
| Open vias in the paddles hold more solder than the stencil prints | Not a layout rule | Fab notes ask for filled and capped vias |
| Ground gap at the SMA pads 0.155 instead of 0.35 mm | Our own clearance rule for fine-pitch pads allowed it | Fixed. New rule R17 in the RF checker |
| Live parts 0.2 mm from the shield strips | No rule knows where a wall will stand | Fixed, at least 0.45 mm |

The same agent then checked the changes and found one more small point, two missing ground vias at a capacitor. They are added.
That last change was checked by the scripts only.

## Results so far (calculated)

| Item | Value |
|---|---|
| Return loss of the ring parts at 3.125 GHz | 15 to 36 dB, so no matching networks |
| Ring gain at 8 dB attenuation, pump off | 41.6 dB, flat within 0.1 dB over 60 MHz |
| Share of mismatch in that gain | +0.6 dB; −0.9 to +0.7 dB for other line lengths |
| Line loss | 0.84 dB on 78 mm |
| SMA centre pad over solid inner ground | 24 Ω, 8 dB return loss |
| SMA centre pad with layers 2 and 3 cut away | 52 Ω |

The S-parameters are the maker's typical values with the amplifiers in small signal. Details: [matching.txt](matching.txt).

## What is open

- The gain of the phase-sensitive amplifier cannot be taken from datasheets. It needs a measurement, best on a small
  test board with only the pump chain, the combiner and that amplifier.
- Isolation between the stages was not calculated and no shield is chosen. The ring has about 60 dB of amplifier gain, so
  this matters.
- No field simulation was made. The fab has to confirm the line width for its real layer stack.
- The supply and gain-switch lines leave the first shield compartment without a small capacitor at the wall.
- The land patterns are not yet compared with real parts.

## What an RF phase in the skill needs

1. Choose material and line size **before** placement, because pad sizes and ground gaps depend on them.
2. Place the RF path as one row in signal order, and the supply parts around it afterwards.
3. Check the connector launch separately. It was the worst mismatch on this board.
4. Chain the S-parameters with the drawn lengths after every placement round.
5. Measure the distances on the board file; a clean picture is not enough.
6. Draw the supply and control lines before the ground-via rows, or the rows are in the way.
7. Compare every symbol with the pin table of the datasheet, pin by pin.
8. Look at the picture too, zoomed in: clean checks are not enough either. Every fault found by eye becomes a rule in the
   checker.

Points 1 and 5 to 8 are now in [rf-layout.md](../../references/rf-layout.md) and in the skill's checklist.

## Rebuild it

Needs Python with PyMuPDF, and KiCad 10 in its standard Windows folder. The scripts overwrite the files in `kicad/`.

```
bash scripts/run_all.sh    # schematic, netlist, BOM, ERC
bash scripts/run_pcb.sh    # footprints, board, ground fill, DRC
bash scripts/rf_check.sh   # RF layout rules
python scripts/match.py    # matching on the drawn lines
```
