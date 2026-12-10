#!/usr/bin/env python3
"""Check steps.json against the board and write data.json for the placement-guide page.
  python build_steps.py board.json steps.json data.json [--labels labels.csv]
Fails (exit 1) when a placeable part is in no step and not in "exclude", a step names an unknown ref, a ref is in two
steps, a part step has neither a tray text nor a label found in labels.csv, or a FILL IN text is left.
labels.csv = the printed parts-organiser trays: tray,front_value,front_pkg,back_value,back_pkg."""
import json, csv, sys, argparse
for _s in (sys.stdout, sys.stderr): _s.reconfigure(errors='replace')   # Windows console (cp1252)
ap = argparse.ArgumentParser(); ap.add_argument('board'); ap.add_argument('steps'); ap.add_argument('out')
ap.add_argument('--labels'); a = ap.parse_args()
B = json.load(open(a.board)); St = json.load(open(a.steps, encoding='utf-8')); parts = {p['ref']: p for p in B['parts']}
tray = {}
if a.labels:
    for r in csv.DictReader(open(a.labels, encoding='utf-8-sig')):
        tray[(r['front_value'], r['front_pkg'])] = 'Tray %s · front pocket' % r['tray']
        tray[(r['back_value'], r['back_pkg'])] = 'Tray %s · back pocket' % r['tray']
err = []; seen = {}
for i, s in enumerate(St['steps'], 1):
    if 'FILL IN' in s.get('text', '') + s.get('note', '') + s.get('link', ''): err.append('step %d "%s": FILL IN text left' % (i, s['title']))
    if s['kind'] != 'part': continue
    for r in s['refs']:
        if r not in parts: err.append('step %d: unknown ref %s' % (i, r))
        elif r in seen: err.append('%s in steps %d and %d' % (r, seen[r], i))
        seen[r] = i
    if s.get('label'):
        t = tray.get(tuple(s['label']))
        if not t: err.append('step %d "%s": no tray label %s in labels.csv' % (i, s['title'], s['label']))
        else: s['tray'] = '%s · label “%s / %s”' % (t, *s['label'])
    if not s.get('tray'): err.append('step %d "%s": no tray / label' % (i, s['title']))
    if s['refs'] and s['refs'][0] in parts: s.setdefault('side', parts[s['refs'][0]]['side'])
excl = set(St.get('exclude', []))
NOPLACE = ('H', 'FID', 'LOGO')
placeable = [r for r, p in parts.items() if p['pads'] and not p.get('dnp') and not r.startswith(NOPLACE)]
missing = sorted(set(placeable) - set(seen) - excl)
if missing: err.append('not in any step and not excluded: ' + ' '.join(missing))
data = dict(meta=dict(title=St['title'], sub=St.get('sub', ''), boards=int(St.get('boards', 3)), key=St['key']),
            board=dict(outline=B['outline'], holes=B['holes'],
                       parts=[dict(r=p['ref'], v=p['val'], s=p['side'], x=p['x'], y=p['y'], bb=p['bb'],
                                   pads=[[q['n'], q['x'], q['y'], q['w'], q['h'], q['side'], 1 if q['sh'] == 0 else 0]
                                         for q in p['pads']]) for p in B['parts']]),
            steps=St['steps'])
n = sum(len(s.get('refs', [])) for s in St['steps'])
print('%d steps, %d refs placed per board, %d boards' % (len(St['steps']), n, data['meta']['boards']))
if err:
    print('NOT READY:'); [print('  ' + e) for e in err]; sys.exit(1)
json.dump(data, open(a.out, 'w', encoding='utf-8'), separators=(',', ':'), ensure_ascii=False)
print('wrote', a.out, '- not in any step: none')
