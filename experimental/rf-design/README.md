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
| 8. Placement | Coordinates in [place.py](scripts/place.py), board built by [build_pcb.py](scripts/build_pcb.py) | See the two rounds below |
| 9. Matching | Typical S-parameters chained with the drawn line lengths ([match.py](scripts/match.py)) | See the results below |

Schematic: [schematic.pdf](schematic.pdf)

![Schematic, revision A3](img/schematic.png)

## Placement: first round and current state

The very first build had 10 short circuits and one line crossing, from two-pin parts placed the wrong way round and a
pump line on the wrong side of the combiner. "First round" below is the first version without them.

| First round | Current |
|---|---|
| ![First placement round, 3D view](img/3d_first.jpg) | ![Current placement, 3D view](img/3d_now.jpg) |
| ![First placement round, top view](img/top_first.jpg) | ![Current placement, top view](img/top_now.jpg) |

The RF row fitted at once, because its order follows the signal. The measurements found what the picture did not show:

| Measured on the board file | First round | Current |
|---|---|---|
| Attenuator supply pin to its 100 nF | 3.8 mm | 1.1 mm |
| Regulator to its nearest input / output capacitor | 2.0 / 2.3 mm | 1.0 / 1.0 mm |
| Regulator set pin to its capacitor | 4.4 mm | 1.3 mm |
| Amplifier supply: choke, capacitors, ferrite bead | unconnected | joined by one short rail |
| Ground vias beside the SMA centre pads | none | a row on each side |
| Ground vias in total | 679 | 757 |
| KiCad silkscreen warnings | 39 | 0 |
| Open supply and control connections | 69 | 53 |

Both rounds: 0 electrical rule errors, the board matches the schematic, and no RF line is open. Full list:
[placement_check.txt](placement_check.txt).

The RF parts drawn for this project have no 3D models, so the renders show only their pads.

## Results so far (calculated)

| Item | Value |
|---|---|
| Return loss of the ring parts at 3.125 GHz | 15 to 36 dB, so no matching networks |
| Ring gain at 8 dB attenuation, pump off | 41.6 dB, flat within 0.1 dB over 60 MHz |
| Share of mismatch in that gain | +0.6 dB; −0.8 to +0.7 dB for other line lengths |
| Line loss | 0.85 dB on 79 mm |
| SMA centre pad over solid inner ground | 24 Ω, 8 dB return loss |
| SMA centre pad with layers 2 and 3 cut away | 52 Ω |

The S-parameters are the maker's typical values with the amplifiers in small signal. Details: [matching.txt](matching.txt).

## What is open

- The gain of the phase-sensitive amplifier cannot be taken from datasheets. It needs a measurement, best on a small
  test board with only the pump chain, the combiner and that amplifier.
- Isolation between the stages was not calculated. The ring has about 60 dB of amplifier gain, so this matters.
- No field simulation was made. The fab has to confirm the line width for its real layer stack.
- 53 supply, gain-switch and clock connections are not routed.
- Nobody has reviewed the board yet.

## What an RF phase in the skill would need

1. Choose material and line size **before** placement, because pad sizes and ground gaps depend on them.
2. Place the RF path as one row in signal order, and the supply parts around it afterwards.
3. Check the connector launch separately. It was the worst mismatch on this board.
4. Chain the S-parameters with the drawn lengths after every placement round.
5. Measure the distances on the board file; a clean picture is not enough.

## Rebuild it

Needs Python with PyMuPDF, and KiCad 10 in its standard Windows folder. The scripts overwrite the files in `kicad/`.

```
bash scripts/run_all.sh    # schematic, netlist, BOM, ERC
bash scripts/run_pcb.sh    # footprints, board, ground fill, DRC
python scripts/match.py    # matching on the drawn lines
```
