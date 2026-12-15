"""Draft, update and check a firmware handout for another Claude session (guide: references/firmware-handout.md).

  python firmware_handout.py board.net --controller U1 [--controller J3] [--through U10] --out firmware-handout
  ... --update   rewrite the generated tables and pinmap.csv, keep the written text
  ... --check    exit 1 if TODOs are left, the netlist changed, a REF.PIN does not exist, a file is missing

Input is the KiCad netlist (kicad-cli sch export netlist). Only the --out folder is written.
"""
import argparse, collections, csv, datetime, hashlib, io, os, re, shutil, sys

ap = argparse.ArgumentParser()
ap.add_argument('netlist'); ap.add_argument('--out', required=True)
ap.add_argument('--controller', action='append', required=True, help='reference of the chip, module or connector; repeat')
ap.add_argument('--through', action='append', default=[], help='buffer or driver to follow: U10, or U1:1>2,3>4 (input>output) if the symbol has no pin types; repeat')
ap.add_argument('--rail', action='append', default=[], help='extra net name to treat as a supply; repeat')
ap.add_argument('--update', action='store_true'); ap.add_argument('--check', action='store_true')
a = ap.parse_args(); sys.stdout.reconfigure(encoding='utf-8')
PAIR = {}                                         # U1:1>2,3>4 gives the pin pairs when the symbol has no pin types
for t in a.through:
    if ':' in t: PAIR.update({(t.split(':')[0], x.split('>')[0]): x.split('>')[1] for x in t.split(':')[1].split(',')})
a.through = [t.split(':')[0] for t in a.through]


def parse(txt):
    st = [[]]
    for t in re.finditer(r'"((?:[^"\\]|\\.)*)"|([()])|([^\s()"]+)', txt):
        if t.group(2) == '(': st.append([])
        elif t.group(2) == ')': x = st.pop(); st[-1].append(x)
        else: st[-1].append(t.group(1) if t.group(1) is not None else t.group(3))
    return st[0][0]
def get(n, k, d=''): return next((x[1] if len(x) > 1 else d for x in n if isinstance(x, list) and x and x[0] == k), d)
def sub(n, k): return [x for x in n if isinstance(x, list) and x and x[0] == k]


raw = open(a.netlist, 'rb').read(); net = parse(raw.decode('utf-8'))
# the export date and path change on every run, the circuit does not: hash parts and nets only
COMP, NETS, PIN = {}, collections.defaultdict(list), {}
for c in sub(sub(net, 'components')[0], 'comp'):
    f = {get(x, 'name'): (x[2] if len(x) > 2 and isinstance(x[2], str) else '') for s in sub(c, 'fields') for x in sub(s, 'field')}
    COMP[get(c, 'ref')] = dict(value=get(c, 'value'), mpn=f.get('MPN', '') or f.get('Manufacturer_Part_Number', ''), fp=get(c, 'footprint'), ds=get(c, 'datasheet') or f.get('Datasheet', ''))
for n in sub(sub(net, 'nets')[0], 'net'):
    for x in sub(n, 'node'):
        r, p = get(x, 'ref'), get(x, 'pin'); fn = re.sub(r'_%s$' % re.escape(p), '', get(x, 'pinfunction')); NETS[get(n, 'name')].append((r, p, fn, get(x, 'pintype'))); PIN[r, p] = get(n, 'name')
HASH = hashlib.sha256(repr(sorted((r, c['value'], c['mpn']) for r, c in COMP.items())).encode() + repr(sorted((n, sorted(x[:2] for x in l)) for n, l in NETS.items())).encode()).hexdigest()[:16]
sheet = sub(sub(net, 'design')[0], 'sheet'); tb = sub(sheet[0], 'title_block')[0] if sheet and sub(sheet[0], 'title_block') else []
TITLE, REV = get(tb, 'title') or os.path.splitext(os.path.basename(a.netlist))[0], get(tb, 'rev') or 'no revision in the title block'

bad = [r for r in a.controller+a.through if r not in COMP]
if bad: sys.exit('not in the netlist: ' + ', '.join(bad))
short = lambda n: n.rsplit('/', 1)[-1]
gnd = lambda n: bool(re.match(r'(A|D|P|S)?GND\w*$|VSS\w*$|0V$|EARTH$|CHASSIS$', short(n), re.I))
rail = lambda n: gnd(n) or n in a.rail or short(n) in a.rail or bool(re.match(r'[+-]\d|\+?V(CC|DD|IN|BUS|BAT|REF|EE|S|IO)\w*$|\+?\d+V\d*\w*$', short(n), re.I))
pins = collections.defaultdict(list)
for (r, p), n in PIN.items(): pins[r].append((p, n))
typ = {(r, p): t for l in NETS.values() for r, p, f, t in l}; fun = {(r, p): f for l in NETS.values() for r, p, f, t in l}
label = lambda r: '%s (%s)' % (r, COMP[r]['mpn'] or COMP[r]['value']) if (COMP[r]['mpn'] or COMP[r]['value']) else r


def walk(start, me):
    """Follow a net through series parts. Returns pulls, caps, clamps and the ends with the parts passed."""
    pulls, caps, clamps, ends, seen = [], [], [], [], {start}; q = [(start, [])]
    while q:
        n, via = q.pop(0)
        for r, p, f, t in NETS[n]:
            if r in me and n == start: continue
            o = [x for x in pins[r] if x[0] != p]; k = re.match(r'[A-Z]+', r).group(0)
            if k in ('R', 'FB', 'L', 'JP', 'F') and len(o) == 1:
                m = o[0][1]
                if rail(m): pulls.append((COMP[r]['value'], r, m, via))
                elif m not in seen: seen.add(m); q.append((m, via+['%s %s' % (r, COMP[r]['value'])]))
            elif k == 'RN' and p != '1' and rail(PIN.get((r, '1'), '')): pulls.append((COMP[r]['value'], '%s.%s' % (r, p), PIN[r, '1'], via))
            elif k == 'C' and len(o) == 1:
                if rail(o[0][1]): caps.append('%s %s' % (r, COMP[r]['value']))
                elif o[0][1] not in seen: seen.add(o[0][1]); q.append((o[0][1], via+['%s %s (blocks DC)' % (r, COMP[r]['value'])]))
            elif k in ('D', 'TVS', 'Z') and any(rail(x[1]) for x in o): clamps.append(r)
            elif k == 'TP': ends.append((r, p, 'test point', 'passive', via))
            elif r in a.through and via and via[-1] == label(r): pass           # the output pin we just came out of
            else:
                ends.append((r, p, f, t, via))
                if (r, p) in PAIR:
                    n2 = PIN[r, PAIR[r, p]]
                    if n2 not in seen: seen.add(n2); q.append((n2, via+[label(r)]))
                elif r in a.through and 'input' in t:
                    for p2, n2 in pins[r]:
                        if typ[r, p2].split('+')[0] in ('output', 'tri_state') and n2 not in seen: seen.add(n2); q.append((n2, via+[label(r)]))
    return pulls, caps, clamps, ends


num = lambda p: [int(x) if x.isdigit() else x for x in re.split(r'(\d+)', p)]
rows, flags, parts = [], [], {}
for c in a.controller:
    for p, n in sorted(pins[c], key=lambda x: num(x[0])):
        fn, me = fun[c, p], set(a.controller)
        if rail(n) or n.startswith('unconnected-'):
            rows.append([c, p, fn, 'not connected' if n.startswith('unconnected-') else n, 'supply' if rail(n) else '-', '', '', '', '']); continue
        pulls, caps, clamps, ends = walk(n, me)
        direct = [e for e in ends if not any('(' in v and v.split()[0] in a.through for v in e[4])] or ends
        T = {e[3].split('+')[0] for e in direct}; od = any('open_collector' in e[3] for e in direct)
        d = 'out' if T and T <= {'input', 'passive', 'power_in'} and 'input' in T else 'in' if T & {'output', 'open_collector', 'tri_state'} and 'bidirectional' not in T else 'in/out' if 'bidirectional' in T else 'see part'
        own = [x for x in pulls if not any(v.split()[0] in a.through for v in x[3])]
        up, dn = [x for x in own if not gnd(x[2])], [x for x in own if gnd(x[2])]
        pl = '; '.join('%s %s to %s%s' % (v, r, short(m), ' behind '+' + '.join(via) if via else '') for v, r, m, via in own)
        lvl = ('divider: ' if up and dn else 'HIGH: ' if up else 'LOW: ' if dn else 'floats') + pl
        if not own and d in ('out', 'see part') and ends: flags.append('%s.%s `%s`: no pull resistor on this board%s. Undefined until the code runs, unless the far end holds it.' % (c, p, short(n), '' if d == 'out' else ', direction not known from the symbols'))
        if od and not up: flags.append('%s.%s `%s`: open-drain output without a pull-up on the board.' % (c, p, short(n)))
        drv = [e for e in direct if e[3].split('+')[0] == 'output' and not e[4]]
        if len(drv) > 1: flags.append('%s.%s `%s`: more than one output on the net: %s.' % (c, p, short(n), ', '.join('%s.%s' % e[:2] for e in drv)))
        if not ends and not own: flags.append('%s.%s `%s`: reaches no part.' % (c, p, short(n)))
        for e in ends: parts.setdefault(e[0], []).append('%s.%s' % (e[0], e[1]))
        rows.append([c, p, fn, short(n), d, lvl, ', '.join(caps), ', '.join(clamps), '; '.join('%s.%s%s %s%s' % (r, q, ' '+f if f and f != '~' else '', COMP[r]['mpn'] or COMP[r]['value'], ' via '+' + '.join(via) if via else '') for r, q, f, t, via in ends)])
HEAD = ['Ref', 'Pin', 'Pin name', 'Net', 'Direction at the controller', 'Level with the controller in reset', 'Capacitors', 'Clamps', 'Reaches']
tab = lambda h, l: '\n'.join(['| '+' | '.join(h)+' |', '|'+'---|'*len(h)]+['| '+' | '.join(str(x).replace('|', '/') or '-' for x in r)+' |' for r in l])
live = [r for r in rows if r[4] not in ('supply', '-')]; rest = [r for r in rows if r[4] in ('supply', '-')]
AUTO = {'pinmap': tab(HEAD, live) + ('\n\nSupply and unused pins: ' + ', '.join('%s.%s %s' % (r[0], r[1], r[3]) for r in rest) + '.' if rest else ''),
        'flags': '\n'.join('- '+f for f in flags) or '- none',
        'parts': tab(['Ref', 'Part', 'Pins reached', 'Datasheet'], [[r, COMP[r]['mpn'] or COMP[r]['value'], ', '.join(sorted(set(v))), COMP[r]['ds'] if COMP[r]['ds'].startswith('http') else '-'] for r, v in sorted(parts.items(), key=lambda x: num(x[0])) if not r.startswith('TP')])}
H = os.path.join(a.out, 'HANDOUT.md'); NAME = os.path.basename(a.netlist)
def put(t):
    for k, v in AUTO.items(): t = re.sub(r'(<!-- auto:%s -->\n).*?(<!-- /auto -->)' % k, lambda m: m.group(1)+v+'\n'+m.group(2), t, flags=re.S)
    return t
def plain():                                      # the netlist without folder names of this computer
    return re.sub(r'\((source|uri) "([^"]*)"', lambda m: '(%s "%s"' % (m.group(1), re.split(r'[\\/]+', m.group(2))[-1]), raw.decode('utf-8')).replace('\r\n', '\n')
def pincsv():
    f = io.StringIO(); w = csv.writer(f, lineterminator='\n'); w.writerow(HEAD); w.writerows(rows); return f.getvalue()

if a.check:
    t = open(H, encoding='utf-8').read(); out = []; say = lambda k, m: out.append((k, m))
    n = len(re.findall(r'\bTODO\b', t)); n and say('FAIL', '%d TODO left' % n)
    if HASH not in t: say('FAIL', 'the netlist changed since the handout was written (now %s): run --update and read the difference' % HASH)
    if put(t) != t: say('FAIL', 'a generated table is not current: run --update')
    cs = os.path.join(a.out, 'pinmap.csv')
    if not os.path.exists(cs) or open(cs, encoding='utf-8').read() != pincsv(): say('FAIL', 'pinmap.csv is missing or not current')
    for r, p in sorted(set(re.findall(r'\b([A-Z]{1,3}\d+)\.(\d+)\b', t))):
        if r in COMP and (r, p) not in PIN: say('FAIL', '%s.%s is not in the netlist' % (r, p))
    for r in sorted(set(re.findall(r'\b((?:U|J|SW|RN|FB|FL|AT)\d+)\b', t))):
        if r not in COMP: say('FAIL', 'part %s is not in the netlist' % r)
    for r in sorted(set(re.findall(r'\b([RCLQD]\d{1,3})\b', t))):
        if r not in COMP: say('WARN', '%s looks like a part but is not in the netlist' % r)
    for l in sorted(set(re.findall(r'\]\(([^)#\s]+)', t))):
        if not l.startswith('http') and not os.path.exists(os.path.join(a.out, l)): say('FAIL', 'file not in the folder: '+l)
    for l in sorted(set(re.findall(r'\b[A-Za-z]:[\\/](?!/)[^\s`|)]+|/(?:home|Users)/[^\s`|)]+', t))): say('FAIL', 'absolute path: '+l)
    for f in sorted(os.listdir(a.out)):
        if f != 'HANDOUT.md' and f.rsplit('.', 1)[-1] in ('md', 'txt', 'csv', 'net', 'json', 'h', 'py') and re.search(r'[A-Za-z]:\\+Users|/(home|Users)/\w', open(os.path.join(a.out, f), encoding='utf-8', errors='replace').read()): say('FAIL', 'absolute path inside '+f)
    if re.search(r'\]\(\.\./', t): say('WARN', 'links that leave the folder: the firmware session may not have them')
    if 'hardware-requests.md' not in t: say('WARN', 'no way back for hardware requests')
    for k, m in out: print(k, m)
    print('%d pins, %d flags in the generated list, netlist %s: %s' % (len(rows), len(flags), HASH, 'FAIL' if any(k == 'FAIL' for k, _ in out) else 'ok')); sys.exit(any(k == 'FAIL' for k, _ in out))
if a.update:
    t = open(H, encoding='utf-8').read(); t = re.sub(r'sha256 \w+', 'sha256 '+HASH, put(t), count=1)
elif os.path.exists(H): sys.exit(H + ' exists: use --update, it keeps the written text')
else:
    os.makedirs(a.out, exist_ok=True); t = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'templates', 'firmware-handout.md'), encoding='utf-8').read()
    for k, v in dict(TITLE=TITLE, REV=REV, NETLIST=NAME, HASH=HASH, DATE=datetime.date.today().isoformat()).items(): t = t.replace('{{%s}}' % k, v)
    t = put(t)
open(H, 'w', encoding='utf-8', newline='\n').write(t); open(os.path.join(a.out, 'pinmap.csv'), 'w', encoding='utf-8', newline='\n').write(pincsv())
if os.path.abspath(a.netlist) != os.path.abspath(os.path.join(a.out, NAME)): open(os.path.join(a.out, NAME), 'w', encoding='utf-8', newline='\n').write(plain())
print('%s: %d pins, %d live signals, %d parts reached, %d flags, %d TODO' % (H, len(rows), len(live), len(parts), len(flags), len(re.findall(r'\bTODO\b', t)))); print(AUTO['flags'])
