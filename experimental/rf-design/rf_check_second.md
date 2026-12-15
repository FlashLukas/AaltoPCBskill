# RF layout check: YIG_Ising_RingRF.kicad_pcb

32 RF nets, line 0.50 / gap 0.35 mm, er 3.66, 6.25 GHz: wavelength in the substrate 25.1 mm.

| Rule | | Limit | Result | Worst place |
|---|---|---|---|---|
| R0 | All RF nets recognised | 32 RF nets | pass | 32 found |
| R1 | No square corners in RF lines | arcs, or a miter that was calculated | FAIL 17 | 90 deg at (70.0, 26.2), AT2.5 / U6.12 |
| R2 | Bend radius | >= 3 line widths = 1.50 mm | pass | all larger |
| R3 | Line keeps its width; necks at pads are short | neck <= lambda/20 = 1.25 mm | pass | ok |
| R4 | Stubs on RF lines | <= lambda/20 = 1.25 mm | pass | none |
| R5 | Ground gap beside the line | 0.35 +- 0.06 mm, away from pads | FAIL 41 | no ground within 2 mm at (98.7, 35.3), R3.1 / U8.5 (count = points every 0.1 mm) |
| R6 | Unbroken ground on the next layer | no gap under the line or its ground slots | pass | ok, cut on purpose: launch J1, launch J2, launch J3, launch J5, launch J6 |
| R7 | Ground via row on both sides of the line | pitch <= lambda/20 = 1.25 mm | FAIL 11, WARN 117 | 4.19 mm near (69.5, 26.7), AT2.5 / U6.12 |
| R8 | Width between the two via rows | < lambda/4 = 6.3 mm | pass | ok |
| R9 | Ground vias at every grounded RF or bias part | >= 2 within 0.75 mm of its pad | FAIL 19 | C11 has 0, C12 has 0, C13 has 0, C15 has 0, C16 has 0, C17 has 0 |
| R10 | Vias in the ground paddle of RF chips | <= 0.5 mm2 per via | WARN 1 | U2 4 vias, 0.65 mm2 each |
| R11 | RF lines of different stages apart | no parallel run > lambda/20 within 2.7 mm | pass | ok |
| R12 | Neighbouring inductors at right angles | not parallel within 10 mm | WARN 4 | L7 and L8 parallel, 5.6 mm apart |
| R13 | Every piece of top ground has a via | no floating copper | pass | 2 pieces, all tied |
| R14 | Gain on the board against isolation without a shield | 45 dB isolation, 10 dB margin | FAIL 1 | 49.6 dB gain, no shield (isolation figure: small boards, open) |
| R15 | Lid over the whole board without walls | first resonance > 6.25 GHz | INFO | 2.27 GHz: in band, so do not close the box without walls or absorber |
