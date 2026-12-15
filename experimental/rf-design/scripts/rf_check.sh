# RF layout rules on the board, with the checker of the skill
cd "$(dirname "$0")"
"/c/Program Files/KiCad/10.0/bin/python.exe" ../../../scripts/rf_layout_check.py ../kicad/YIG_Ising_RingRF.kicad_pcb --width 0.50 --gap 0.35 --er 3.66 --fmax 6.25 --gain 49.6 --expect 32 \
  --box 21.4x26 --box 15.9x26 --box 7.3x26 --box 15.6x26 --out ../rf_check.md "$@"
