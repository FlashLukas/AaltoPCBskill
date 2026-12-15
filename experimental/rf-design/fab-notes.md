# Fab and assembly notes, YIG Ising ring board, study A3

Draft for a later order. Nothing has been sent to anyone.

| Item | Value |
|---|---|
| Size, layers | 124 × 78 mm, 4 layers, 1.6 mm, parts on the top side only |
| Stackup | 35 µm copper; 0.254 mm RO4350B; 35 µm; 0.93 mm FR-4; 35 µm; 0.25 mm FR-4; 35 µm. **Ask the fab whether 0.93 mm between the cores can be built** and which thickness it uses instead. The 0.254 mm RO4350B must stay |
| Impedance | 0.50 mm line, 0.35 mm gap on layer 1 over layer 2: 50 Ω ± 10 %, please confirm |
| **Vias in the ground paddles** | all 0.25 mm vias inside the paddles of U2 to U7, U9, U11 and U13: **filled and capped (IPC-4761 type VII)**. Open vias would take more solder than the stencil prints: 0.085 mm³ printed against 0.29 mm³ in the holes under one amplifier |
| Other vias | 0.25 and 0.30 mm drill, tented |
| Smallest track, gap | 0.20 mm; 0.15 mm between pads of one chip |
| Copper thieving | none. No copper may be added on the RF layers |
| Finish | ENIG, as in the board file. It contains nickel, which is magnetic: ask for a nickel-free finish if the board sits close to the YIG magnet |
| Solder mask | open strips 1 mm wide on layer 1 are intended (landing for shield walls) |
| Assembly | stencil and reflow. RF grounds are joined to the copper area without spokes, so warm up the whole board. Small 0402 parts with one pad in solid copper: L1, L3, L5, L7 and the capacitors at the amplifiers |
| By hand | J7 and RN1, after reflow |
