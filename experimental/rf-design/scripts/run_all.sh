set -e
K="/c/Program Files/KiCad/10.0/bin/kicad-cli.exe"; cd "$(dirname "$0")"
python design.py; python levels.py > ../levels.txt; python make_sch.py ../kicad; cd ../kicad
"$K" sch upgrade YIG_Ising_RingRF.kicad_sch >/dev/null; "$K" sym upgrade YIG_Ising_RingRF.kicad_sym >/dev/null
"$K" sch erc --severity-all -o ../erc.rpt YIG_Ising_RingRF.kicad_sch; "$K" sch export netlist -o ../net.net YIG_Ising_RingRF.kicad_sch >/dev/null
"$K" sch export pdf -o ../YIG_Ising_RingRF.pdf YIG_Ising_RingRF.kicad_sch >/dev/null; cd ../scripts; python check_net.py ../net.net
python make_bom.py
python -c "import pymupdf; pymupdf.open(\"../YIG_Ising_RingRF.pdf\")[0].get_pixmap(dpi=200).save(\"../YIG_Ising_RingRF.png\")"
