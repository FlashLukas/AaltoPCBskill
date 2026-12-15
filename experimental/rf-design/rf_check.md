# RF layout check: YIG_Ising_RingRF.kicad_pcb

32 RF nets, line 0.50 / gap 0.35 mm, er 3.66, 6.25 GHz: wavelength in the substrate 25.1 mm.

| Rule | | Limit | Result | Worst place |
|---|---|---|---|---|
| R0 | All RF nets recognised | 32 RF nets | pass | 32 found |
| R1 | No square corners in RF lines | arcs, or a miter that was calculated | pass | 14 arcs |
| R2 | Bend radius | >= 3 line widths = 1.50 mm | pass | all larger |
| R3 | Line keeps its width; necks at pads are short | neck <= lambda/20 = 1.25 mm | pass | ok |
| R4 | Stubs on RF lines | <= lambda/20 = 1.25 mm | pass | 0.95 mm at (97.3, 55.0), FL1.3 / L7.1 / U13.2 |
| R5 | Ground gap beside the line | 0.35 +- 0.06 mm, away from pads | WARN 4 | ok; accepted: control pin of U2 sits between its two RF outputs, 1 mm is 1/50 wavelength at 3.1 GHz (count = points every 0.1 mm) |
| R17 | Ground gap beside wide RF pads (connector launch) | >= 0.29 mm | pass | ok |
| R6 | Unbroken ground on the next layer | no gap under the line or its ground slots | WARN 8 | ok, cut on purpose: launch J1, launch J2, launch J3, launch J5, launch J6; accepted: control pin of U2 sits between its two RF outputs, 1 mm is 1/50 wavelength at 3.1 GHz |
| R7 | Ground via row on both sides of the line | pitch <= lambda/20 = 1.25 mm | WARN 11 | 1.79 mm near (26.0, 31.4), C3.1 / U2.1 |
| R8 | Width between the two via rows | < lambda/4 = 6.3 mm | pass | ok |
| R9 | Ground vias at every grounded RF or bias part | >= 2 within 0.75 mm of its pad | pass | ok |
| R10 | Vias in the ground paddle of RF chips | <= 0.5 mm2 per via | pass | U4 9 vias, 0.47 mm2 each |
| R11 | RF lines of different stages apart | no parallel run > lambda/20 within 2.7 mm | WARN 2 | C3.2 / R2.1 beside C2.2 / L1.1 / U3.2, 2.3 mm apart for 1.7 mm |
| R12 | Neighbouring inductors at right angles | not parallel within 10 mm | pass | ok |
| R13 | Every piece of top ground has a via | no floating copper | pass | 2 pieces, all tied |
| R14 | Gain on the board against isolation without a shield | 45 dB isolation, 10 dB margin | WARN 1 | 49.6 dB gain, shield compartments planned (isolation figure: small boards, open) |
| R15 | Lid over the whole board without walls | first resonance > 6.25 GHz | INFO | 2.27 GHz: in band, so do not close the box without walls or absorber |
| R16 | Shield compartment 21.4x26 mm | first resonance > 1.2 fmax = 7.5 GHz | pass | 9.1 GHz (empty box, low lid) |
| R16 | Shield compartment 15.9x26 mm | first resonance > 1.2 fmax = 7.5 GHz | pass | 11.1 GHz (empty box, low lid) |
| R16 | Shield compartment 7.3x26 mm | first resonance > 1.2 fmax = 7.5 GHz | pass | 21.3 GHz (empty box, low lid) |
| R16 | Shield compartment 15.6x26 mm | first resonance > 1.2 fmax = 7.5 GHz | pass | 11.2 GHz (empty box, low lid) |
