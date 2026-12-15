# RF layout rules on the board, with the checker of the skill
cd "$(dirname "$0")"
"/c/Program Files/KiCad/10.0/bin/python.exe" ../../../scripts/rf_layout_check.py ../kicad/YIG_Ising_RingRF.kicad_pcb --width 0.50 --gap 0.35 --er 3.66 --fmax 6.25 --gain 49.6 --expect 32 \
  --accept '25.7,30.3,1.0:control pin of U2 sits between its two RF outputs, 1 mm is 1/50 wavelength at 3.1 GHz' \
  --dc '^(\+5V|\+3\.3V|/ATT.*|Net-\((D1-A|D1-K|D2-A|J4-In|R8-Pad2|R9-Pad1|U2-CTRL|U4-16|U4-N.*|U11-SET)\))$' \
  --box 21.4x26 --box 15.9x26 --box 7.3x26 --box 15.6x26 --out ../rf_check.md "$@"
