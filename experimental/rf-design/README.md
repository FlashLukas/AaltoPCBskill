# Experimental: RF board design

**Status: experimental.** This folder shows how far the skill's process carries over to a GHz board. The example has a
checked schematic, a rough placement and drawn 50 Ω lines. It is not fully routed, not built and not measured, so read
it as a record of the process and not as a proven design.

![Rough placement with the RF lines drawn](img/placement.png)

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
| 4. Circuit as code | [design.py](scripts/design.py) generates schematic, netlist and BOM | ERC 0 errors, 332 pin connections match |
| 5. Independent review | A second agent rebuilt the level plan from the datasheets | 6 Major findings in two rounds, among them a pump that was too weak; all changed in the design, the last changes not reviewed again |
| 6. Lines and material | Line impedance and loss by formula ([rf.py](scripts/rf.py)) | 0.254 mm RO4350B, 0.50 mm line, 0.35 mm gap |
| 7. Land patterns | Six patterns drawn from the maker's drawings ([make_fp.py](scripts/make_fp.py)) | Not yet compared with real parts |
| 8. Placement | Coordinates in [place.py](scripts/place.py), board built by [build_pcb.py](scripts/build_pcb.py) | See the three rounds below |
| 9. Matching | Typical S-parameters chained with the drawn line lengths ([match.py](scripts/match.py)) | See the results below |
| 10. RF layout rules | Published guidance turned into rules with limits ([rf-layout.md](../../references/rf-layout.md)) and a checker for the board file ([rf_layout_check.py](../../scripts/rf_layout_check.py)) | 4 broken rules → 0, 3 warnings left ([rf_check.md](rf_check.md)) |

Schematic: [schematic.pdf](schematic.pdf)

![Schematic, revision A3](img/schematic.png)

## Placement: three rounds

The very first build had 10 short circuits and one line crossing, from two-pin parts placed the wrong way round and a
pump line on the wrong side of the combiner. "First round" below is the first version without them.

| First round | Second round | Current |
|---|---|---|
| ![First placement round, 3D view](img/3d_first.jpg) | ![Second placement round, 3D view](img/3d_second.jpg) | ![Current placement, 3D view](img/3d_now.jpg) |
| ![First placement round, top view](img/top_first.jpg) | ![Second placement round, top view](img/top_second.jpg) | ![Current placement, top view](img/top_now.jpg) |

**First to second round.** The RF row fitted at once, because its order follows the signal. The measurements found what the picture did not show:

| Measured on the board file | First round | Second round |
|---|---|---|
| Attenuator supply pin to its 100 nF | 3.8 mm | 1.1 mm |
| Regulator to its nearest input / output capacitor | 2.0 / 2.3 mm | 1.0 / 1.0 mm |
| Regulator set pin to its capacitor | 4.4 mm | 1.3 mm |
| Amplifier supply: choke, capacitors, ferrite bead | unconnected | joined by one short rail |
| Ground vias beside the SMA centre pads | none | a row on each side |
| Ground vias in total | 679 | 757 |
| KiCad silkscreen warnings | 39 | 0 |
| Open supply and control connections | 69 | 53 |

**Second to current round.** The second round passed every check there was: design rules, match with the schematic, and the
matching calculation. A person looking at the picture then saw that the line into the combiner U6 climbs and folds back
with a square corner. None of those checks looks at bends.

![The line into the combiner before and after](img/combiner_corner.png)

The combiner and everything after it moved 5 mm down, so the line now enters through one quarter circle. Then came the RF
rules and the checker, which looks for exactly these things. On the board file:

| RF rule | Second round | Current |
|---|---|---|
| Square corners | 17 | 0, all bends are arcs of at least 3 line widths (1.5 mm) |
| Ground gap beside the line wrong | at one termination resistor | nowhere |
| Widest gap in the ground-via rows; target λ/20 = 1.25 mm at 6.25 GHz | 4.2 mm | 1.7 mm, in 8 places above the target |
| Grounded parts with fewer than 2 ground vias | 19 | 0 |
| Neighbouring inductors parallel | 4 pairs | none |
| Strips for shield walls | none | around four compartments |
| Ground vias in total | 757 | 1021 |

Full tables: [second round](rf_check_second.md), [current](rf_check.md). The three warnings left are the 8 via gaps, where a
part or pad stands in the way; the two lines leaving the switch, side by side for up to 1.6 mm; and up to 49.6 dB of gain on one board,
which needs the shield.

All rounds: 0 electrical rule errors, the board matches the schematic, and no RF line is open. Full list:
[placement_check.txt](placement_check.txt).

The RF parts drawn for this project have no 3D models, so the renders show only their pads.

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
- 53 supply, gain-switch and clock connections are not routed.
- The board has had no independent review; only the kink above was found by eye.

## What an RF phase in the skill needs

1. Choose material and line size **before** placement, because pad sizes and ground gaps depend on them.
2. Place the RF path as one row in signal order, and the supply parts around it afterwards.
3. Check the connector launch separately. It was the worst mismatch on this board.
4. Chain the S-parameters with the drawn lengths after every placement round.
5. Measure the distances on the board file; a clean picture is not enough.
6. Look at the picture too, zoomed in: clean checks are not enough either. Every fault found by eye becomes a rule in the
   checker.

Points 1, 5 and 6 are now in [rf-layout.md](../../references/rf-layout.md) and in the skill's checklist.

## Rebuild it

Needs Python with PyMuPDF, and KiCad 10 in its standard Windows folder. The scripts overwrite the files in `kicad/`.

```
bash scripts/run_all.sh    # schematic, netlist, BOM, ERC
bash scripts/run_pcb.sh    # footprints, board, ground fill, DRC
bash scripts/rf_check.sh   # RF layout rules
python scripts/match.py    # matching on the drawn lines
```
