cd "$(dirname "$0")"; B="/c/Program Files/KiCad/10.0/bin"; N=../kicad/YIG_Ising_RingRF.kicad_pcb
python make_fp.py && "$B/python.exe" build_pcb.py && "$B/python.exe" fill.py $N && python write_pro.py || exit 1
"$B/kicad-cli.exe" pcb drc --severity-all --schematic-parity -o ../drc.rpt $N | tail -3
python - <<'P'
import re, collections
t=open('../drc.rpt',encoding='utf8').read(); c=collections.Counter(re.findall(r'^\[(\w+)\]',t,re.M)); print(dict(c))
P
