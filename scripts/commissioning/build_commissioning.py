#!/usr/bin/env python3
"""Check the edited commissioning.json and write the manual in two forms.
  python build_commissioning.py commissioning/commissioning.json commissioning/ [--draft]
Writes commissioning.md (printable manual with an empty record table per section, one column per board) and
index.html (the same manual as a page: each board gets an input per check, values outside min..max turn red,
the record is kept in the browser and exported as CSV). Publish index.html as a private claude.ai artifact.

Refuses (exit 1) while any "FILL IN" text or any "guess": true is left, unless --draft (then the page shows them)."""
import sys, os, json, html, argparse
for _s in (sys.stdout, sys.stderr): _s.reconfigure(errors='replace')   # Windows console (cp1252)

ap = argparse.ArgumentParser()
ap.add_argument('json'); ap.add_argument('outdir'); ap.add_argument('--draft', action='store_true')
a = ap.parse_args()
raw = open(a.json, encoding='utf-8').read()
d = json.loads(raw)
L = 'ABCDEFGH'[:d.get('boards', 1)]

bad = []
def walk(o, path):
    if isinstance(o, dict):
        if o.get('guess'): bad.append('%s: guess not confirmed (delete "guess" once checked)' % path)
        for k, v in o.items():
            if k != 'hints': walk(v, '%s.%s' % (path, k))
    elif isinstance(o, list):
        for i, v in enumerate(o): walk(v, '%s[%d]' % (path, i))
    elif isinstance(o, str) and 'FILL IN' in o:
        bad.append('%s: %s' % (path, o[:90]))
walk(d, 'root')
for si, s in enumerate(d['sections']):
    for ci, c in enumerate(s['checks']):
        if c.get('kind') == 'value' and c.get('min') is None and c.get('max') is None and 'FILL IN' not in c.get('expect', ''):
            print('note: %d.%d "%s" has no min/max, so the page cannot mark it pass or fail' % (si + 1, ci + 1, c['what'][:60]))
if bad:
    print('%d open items:' % len(bad)); [print('  ' + b) for b in bad[:40]]
    if not a.draft: sys.exit(1)

os.makedirs(a.outdir, exist_ok=True)
lim = lambda c: ('%s .. %s %s' % ('' if c.get('min') is None else c['min'], '' if c.get('max') is None else c['max'],
                                  c.get('unit', ''))).strip() if c.get('min') is not None or c.get('max') is not None else ''
md = ['# ' + d['title'], '']
if d.get('purpose'): md += [d['purpose'], '']
md += ['Boards: %s. Fill one column per board; a value outside the limits stops that board until it is explained.' % ', '.join(L), '']
if d.get('equipment'): md += ['**Equipment:** ' + '; '.join(d['equipment']) + '.', '']
for s in d.get('safety', []): md += ['> **Safety:** ' + s, '']
md += ['## Connections', '', '| Ref | What | Pins |', '|---|---|---|']
for c in d['connectors']:
    md.append('| %s | %s | %s |' % (c['ref'], c.get('what') or c['value'], ', '.join('%s %s' % (n, net) for n, net in c['pins'])))
md += ['', '**Test points:** ' + ', '.join('%s %s' % (t['ref'], t['net']) for t in d['testpoints']), '']
for si, s in enumerate(d['sections']):
    md += ['## %d · %s' % (si + 1, s['title']), '']
    if s.get('note'): md += [s['note'], '']
    md += ['| # | Check | Expected | ' + ' | '.join(L) + ' |', '|---|---|---|' + '---|' * len(L)]
    for ci, c in enumerate(s['checks']):
        exp = c.get('expect', '') or ('done' if c.get('kind') == 'tick' else '')
        md.append('| %d.%d | %s | %s | %s |' % (si + 1, ci + 1, c['what'] + (' *' + c['note'] + '*' if c.get('note') else ''),
                                               exp, ' | '.join([' '] * len(L))))
    md.append('')
md += ['## Notes per board', ''] + ['- **%s:** ' % x for x in L] + ['']
open(os.path.join(a.outdir, 'commissioning.md'), 'w', encoding='utf-8').write('\n'.join(md))

tpl = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'commissioning_template.html'), encoding='utf-8').read()
pub = dict(d); pub.pop('hints', None)
page = tpl.replace('__TITLE__', html.escape(d['title'])).replace('__DATA__', json.dumps(pub, ensure_ascii=False).replace('<', '\\u003c'))
open(os.path.join(a.outdir, 'index.html'), 'w', encoding='utf-8').write(page)
n = sum(len(s['checks']) for s in d['sections'])
print('%d checks in %d sections, %d boards; wrote commissioning.md and index.html (%.0f kB)%s'
      % (n, len(d['sections']), len(L), len(page.encode()) / 1024, ' - DRAFT' if bad else ''))
