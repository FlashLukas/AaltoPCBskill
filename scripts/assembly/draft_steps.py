#!/usr/bin/env python3
"""Draft the assembly step list (steps.json) from board.json + heights.json; the designer then edits it.
  python draft_steps.py board.json heights.json steps.json [--bom bom.csv] [--labels labels.csv]
                        [--boards 3] [--title "..."] [--rev G2]
Rules (from the SmallDet handout, references/hand-assembly.md):
  - side with the tallest / heaviest SMD parts first, on the hotplate; the other side second with hot air
  - within a side: passives, diodes, transistors, ICs, then trimmers / connectors / tall parts; low before tall
  - one step per value + footprint, all boards in parallel
  - THT parts in a hand-soldering phase, a "wires and flat pads" step per side; then clean and inspect, and a last
    "Commissioning" step whose link points to the commissioning manual (scripts/commissioning/)
Polarity class is a GUESS from ref prefix and footprint: check every pin1 / plus / cathode step against the part and
the silkscreen. Pad "1" carries the mark (KiCad stock: diode pad 1 = K, tantalum pad 1 = +); check custom footprints."""
import json, csv, re, sys, argparse
for _s in (sys.stdout, sys.stderr): _s.reconfigure(errors='replace')   # Windows console (cp1252)
ap = argparse.ArgumentParser(); ap.add_argument('board'); ap.add_argument('heights'); ap.add_argument('out')
ap.add_argument('--bom'); ap.add_argument('--labels'); ap.add_argument('--boards', type=int, default=3)
ap.add_argument('--title'); ap.add_argument('--rev', default='')
a = ap.parse_args()
B = json.load(open(a.board)); Hh = json.load(open(a.heights)); H = Hh['parts']
NOPLACE = ('H', 'FID', 'LOGO', 'G', 'NT', 'MH')
def placeable(p):
    return p['pads'] and not p.get('dnp') and not p['ref'].startswith(NOPLACE) and not p['fp'].startswith(('MountingHole', 'Fiducial'))
def is_tht(p): return p['tht'] if 'tht' in p else any(q['th'] for q in p['pads'])
def no_paste(p): return not is_tht(p) and p.get('paste') is False      # wire pads, SMD test pads: not stencilled
def pkg(fp):
    m = re.match(r'(?:R|C|L|LED|D|Fuse|CP_Tantalum_Case-\w|CP_Elec)_(\d{4})_', fp)
    if m: return m.group(1)
    m = re.match(r'CP_Tantalum_Case-(\w)', fp)
    if m: return 'tantalum case ' + m.group(1)
    return re.split(r'_(?:Pad|HandSolder|\d+\.?\d*x\d+\.?\d*mm|Metric)', fp)[0]
def pol(p):
    r, fp, v = p['ref'], p['fp'], (p['val'] + ' ' + mpn.get(p['ref'], '')).lower()
    pre = re.match(r'[A-Z]+', r).group(0) if re.match(r'[A-Z]+', r) else ''
    if 'tantalum' in fp.lower() or fp.startswith(('CP_', 'C_Elec')): return 'plus'
    if pre in ('D', 'LED', 'TVS', 'ZD'):
        if len(p['pads']) > 2: return 'pin1'
        return 'bidir' if re.search(r'bi\b|bidir|\bca\b|bidirectional', v) else 'cathode'
    if pre in ('U', 'IC', 'Q', 'RV', 'VR', 'J', 'P', 'SW', 'Y', 'X', 'K', 'T', 'TR'): return 'pin1'
    return 'none'
RANK = {'R': 0, 'C': 0, 'L': 0, 'FB': 0, 'F': 0, 'D': 1, 'LED': 1, 'TVS': 1, 'Q': 2, 'U': 3, 'IC': 3}
def rank(p):
    m = re.match(r'[A-Z]+', p['ref']); return RANK.get(m.group(0) if m else '', 4)
def hgt(p):
    h = H.get(p['ref']); return (h['above'] if p['side'] == 'F' else h['below']) if h else 0.0
mpn = {}
if a.bom:
    rd = csv.DictReader(open(a.bom, encoding='utf-8-sig')); cols = rd.fieldnames or []
    rc = next((c for c in cols if c.lower() in ('ref', 'refs', 'reference', 'references', 'designator', 'designators')), None)
    mc = next((c for c in cols if c.lower() in ('mpn', 'manufacturer part number', 'mfr part', 'mfr. part #', 'part number')), None)
    if rc and mc:
        for row in rd:
            for r in re.split(r'[,\s;]+', row[rc] or ''):
                if r: mpn[r] = row[mc]
    else: print('BOM: no ref / MPN column found in', cols)
labels = set()
if a.labels:
    for r in csv.DictReader(open(a.labels, encoding='utf-8-sig')):
        labels.add((r['front_value'], r['front_pkg'])); labels.add((r['back_value'], r['back_pkg']))
parts = [p for p in B['parts'] if placeable(p)]
wires = [p for p in parts if no_paste(p)]                                  # hand work: wires or probes, no step of their own
parts = [p for p in parts if p not in wires]
smd = [p for p in parts if not is_tht(p)]; tht = [p for p in parts if is_tht(p)]
sides = [s for s in ('F', 'B') if any(p['side'] == s for p in smd)]
sides.sort(key=lambda s: -max(hgt(p) for p in smd if p['side'] == s))     # tallest SMD side first (hotplate)
JIG = {'F': 'jig A (top side up)', 'B': 'jig B (bottom side up)'}
NAME = {'F': 'Top side', 'B': 'Bottom side'}
N = a.boards; steps = []
def group(ps):
    g = {}
    for p in ps: g.setdefault((p['val'], p['fp']), []).append(p)
    return sorted(g.values(), key=lambda L: (max(rank(p) for p in L), max(hgt(p) for p in L), L[0]['val']))
def part_step(L, phase):
    p = L[0]; refs = sorted((q['ref'] for q in L), key=lambda r: (re.sub(r'\d', '', r), int(re.sub(r'\D', '', r) or 0)))
    s = dict(kind='part', phase=phase, title=p['val'], pkg=pkg(p['fp']), refs=refs, pol=pol(p), note='',
             mpn=mpn.get(refs[0], ''), side=p['side'])
    lab = (p['val'], pkg(p['fp']))
    if lab in labels: s['label'] = list(lab)
    else: s['tray'] = ''                                    # fill in: tray / bag / drawer
    return s
for i, s in enumerate(sides):
    method = 'hotplate' if i == 0 else 'hot air'
    ph = '%s · paste + %s' % (NAME[s], method)
    steps.append(dict(kind='proc', phase=ph, side=s, title='%s: paste' % NAME[s],
                      text='Clean the %s with IPA. Board into %s, lock the cam, align the stencil, one pass of paste. '
                           'Check the finest-pitch pads; wipe and redo rather than fix.' % ('boards' if N > 1 else 'board', JIG[s])))
    for L in group([p for p in smd if p['side'] == s]): steps.append(part_step(L, ph))
    if i == 0:
        steps.append(dict(kind='proc', phase=ph, side=s, title='%s: reflow on the hotplate' % NAME[s],
                          text='Out of the jig onto the hotplate (never reflow in the PETG jig). Preheat ~150 °C 60–90 s, '
                               'peak ~235–245 °C (SAC), cool undisturbed. Inspect ICs, fix bridges with flux + wick.'))
    else:
        steps.append(dict(kind='proc', phase=ph, side=s, title='%s: hot air' % NAME[s],
                          text='Lift the board out of the jig onto standoffs at the mounting holes. ~300–330 °C, low '
                               'airflow, passives first, ICs last. Keep hot air off plastic bodies on the other side.'))
if tht or wires:
    ph = 'Hand soldering'
    for L in group(tht):
        st = part_step(L, ph); st['side'] = 'F' if L[0]['side'] == 'F' else 'B'; steps.append(st)
    for s in ('F', 'B'):
        w = [p['ref'] for p in wires if p['side'] == s]
        if w: steps.append(dict(kind='proc', phase=ph, side=s, title='%s: wires and flat pads' % NAME[s], show=w,
                                text='No paste on these pads: %s. Tin the pads, pre-tin the wires, solder flat. '
                                     'FILL IN which wire goes where, or delete this step.' % ' '.join(w)))
ph = 'Check and commission'
steps.append(dict(kind='proc', phase=ph, side=sides[0] if sides else 'F', title='Clean and inspect',
                  text='IPA both sides, loupe under every IC, ohm check of each supply rail to GND.'))
steps.append(dict(kind='proc', phase=ph, side=sides[0] if sides else 'F', title='Commissioning',
                  text='Commission each board with the commissioning manual (scripts/commissioning/): checks before '
                       'power, current-limited first power, rails, adjustments, function; one record column per board.',
                  link='FILL IN the https link of the published commissioning page', linktext='Open the commissioning manual'))
title = a.title or ('%s%s · assembly' % (B.get('name', 'Board'), (' rev ' + a.rev) if a.rev else ''))
key = re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-') + '-v1'
out = dict(title=title, sub='%d board%s · stencil + paste · %s' % (N, 's' if N > 1 else '',
           ', '.join('%s %s' % (NAME[s].lower(), 'hotplate' if i == 0 else 'hot air') for i, s in enumerate(sides)) or 'hand'),
           boards=N, key=key, exclude=sorted(p['ref'] for p in B['parts'] if p not in parts and p['pads']), steps=steps)
json.dump(out, open(a.out, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
need = [s for s in steps if s['kind'] == 'part' and s['pol'] in ('pin1', 'plus', 'cathode')]
print('%d steps (%d part steps); sides %s; %d polarity steps to check by hand; trays to fill: %d; no MPN: %d'
      % (len(steps), sum(s['kind'] == 'part' for s in steps), ' -> '.join(sides), len(need),
         sum(1 for s in steps if s.get('tray') == ''), sum(1 for s in steps if s['kind'] == 'part' and not s['mpn'])))
