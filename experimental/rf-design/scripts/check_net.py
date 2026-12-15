"""Compare the KiCad netlist with design.py. Usage: python check_net.py <net.net>"""
import re, sys
from design import PARTS, NC, NC_INTERNAL, nets
t = open(sys.argv[1], encoding="utf8").read(); t = t[t.index("(nets"):]
got = {}
for b in re.split(r'\(net\s+\(code', t)[1:]:
    n = re.search(r'\(name "([^"]*)"', b).group(1).lstrip("/")
    for r, p in re.findall(r'\(node\s+\(ref "([^"]+)"\)\s+\(pin "([^"]+)"', b): got[(r, p)] = n
want = {k: n for n, v in nets().items() for k in v}
bad = [(k, n, got.get(k)) for k, n in want.items() if got.get(k) != n]
# unnamed nets are auto-named: compare by membership
grp = {}
for k, n in got.items(): grp.setdefault(n, set()).add(k)
bad = [(k, n, g) for k, n, g in bad if grp.get(g) != nets()[n]]
nc = {(r, p) for d in (NC, NC_INTERNAL) for r, ps in d.items() for p in ps}
extra = [k for k in got if k not in want and k not in nc]
ncbad = [k for k in nc if k in got and len(grp[got[k]]) > 1]
print(f"{len(want)} pin connections compared, {len(nets())} nets; mismatches: {bad or 'none'}; unexpected pins: {extra or 'none'}; NC pins wired: {ncbad or 'none'}")
sys.exit(bool(bad or extra or ncbad))
