#!/usr/bin/env python3
"""Part heights above the top / below the bottom of the board, per part, from the footprints' 3D models.
  python part_heights.py board.kicad_pcb board.json heights.json [--manual heights.csv] [--models DIR] [--cli KICAD_CLI]
Works on a temporary copy of the board (the project file is never written): model paths ${KICAD*_3DMODEL_DIR} are
replaced by the installed library, ${KIPRJMOD} by the project folder, and .wrl by .step where only the STEP exists
(KiCad 10 ships STEP only). kicad-cli then exports one STL per part (--component-filter REF --no-board-body),
one at a time, and the z range is read; z = 0 is the bottom copper. No OCP / cadquery needed.
Never run these exports in parallel: kicad-cli instances share a temp file and swap results (seen: C4 got U1's height).
--manual: CSV ref,above_top,below_bottom for parts without a model or with a wrong one (datasheet heights win).
Parts whose model file is missing are listed as MISSING: give them a manual height (at least the tallest per side)
before generating a jig. The jig uses each part's own height; the per-side maxima are the fallback."""
import sys, os, re, json, struct, subprocess, tempfile, shutil, glob, argparse, csv
for _s in (sys.stdout, sys.stderr): _s.reconfigure(errors='replace')   # Windows console (cp1252)
ap = argparse.ArgumentParser(); ap.add_argument('pcb'); ap.add_argument('board_json'); ap.add_argument('out')
ap.add_argument('--manual'); ap.add_argument('--models'); ap.add_argument('--cli')
a = ap.parse_args()
def find(pat):
    c = sorted(glob.glob(pat)); return c[-1] if c else None
cli = a.cli or shutil.which('kicad-cli') or find(r'C:\Program Files\KiCad\*\bin\kicad-cli.exe') or 'kicad-cli'
models = (a.models or os.environ.get('KICAD10_3DMODEL_DIR') or find(r'C:\Program Files\KiCad\*\share\kicad\3dmodels')
          or '/usr/share/kicad/3dmodels').replace('\\', '/')
prj = os.path.dirname(os.path.abspath(a.pcb)).replace('\\', '/')
B = json.load(open(a.board_json)); t = B.get('thickness', 1.6)
def resolve(path):
    p = re.sub(r'\$\{KICAD\d*_3DMODEL_DIR\}', models, path).replace('${KIPRJMOD}', prj)
    if not os.path.isabs(p): p = os.path.join(prj, p)
    if p.lower().endswith('.wrl') and not os.path.exists(p):
        for ext in ('.step', '.stp'):
            if os.path.exists(p[:-4] + ext): return p[:-4] + ext
    return p if os.path.exists(p) else None
tmp = tempfile.mkdtemp(prefix='heights_')
try:
    s = open(a.pcb, encoding='utf-8').read()
    def fix(m):
        r = resolve(m.group(1)); return '(model "%s"' % (r.replace('\\', '/') if r else m.group(1))
    s = re.sub(r'\(model\s+"([^"]*)"', fix, s)
    brd = os.path.join(tmp, 'b.kicad_pcb'); open(brd, 'w', encoding='utf-8').write(s)
    def zrange(path):
        d = open(path, 'rb').read()
        if len(d) < 84: return None
        if d[:5] == b'solid' and b'facet' in d[:400]:
            zs = [float(l.split()[3]) for l in d.decode(errors='ignore').splitlines() if l.strip().startswith('vertex') and len(l.split()) >= 4]
        else:
            n = struct.unpack('<I', d[80:84])[0]; zs = []
            for i in range(n):
                v = struct.unpack('<9f', d[84 + 50 * i + 12:84 + 50 * i + 48]); zs += [v[2], v[5], v[8]]
        return (min(zs), max(zs)) if zs else None
    man = {}
    if a.manual:
        for r in csv.DictReader(open(a.manual, encoding='utf-8-sig')):
            man[r['ref']] = (float(r['above_top'] or 0), float(r['below_bottom'] or 0))
    rows = {}; missing = []; todo = []
    for p in B['parts']:
        ref = p['ref']
        if ref in man: rows[ref] = dict(above=man[ref][0], below=man[ref][1], src='manual'); continue
        if not p['pads'] or ref.startswith(('H', 'FID', 'LOGO')): continue
        if p.get('paste') is False and not p.get('tht'): continue       # wire / test pads: flat, no body
        if any(resolve(m) for m in p.get('models', [None]) if m): todo.append(ref)
        else: missing.append(ref)
    def run(ref):
        out = os.path.join(tmp, re.sub(r'\W', '_', ref) + '.stl')
        subprocess.run([cli, 'pcb', 'export', 'stl', '--no-board-body', '--component-filter', ref, '-f', '-o', out, brd],
                       capture_output=True, text=True, timeout=180)
        return ref, (zrange(out) if os.path.exists(out) else None)
    for ref in todo:
            ref, z = run(ref)
            if z is None: missing.append(ref); continue
            rows[ref] = dict(above=round(max(0.0, z[1] - t), 2), below=round(max(0.0, -z[0]), 2), src='model')
    side = {p['ref']: p['side'] for p in B['parts']}
    tht = {p['ref'] for p in B['parts'] if (p['tht'] if 'tht' in p else any(q['th'] for q in p['pads']))}
    real = {k: v for k, v in rows.items() if not k.startswith(('H', 'TP'))}
    top = max([v['above'] for k, v in real.items() if side[k] == 'F'] + [0])        # bodies on the top side
    bot = max([v['below'] for k, v in real.items() if side[k] == 'B'] + [0])        # bodies on the bottom side
    pins_below = max([v['below'] for k, v in real.items() if side[k] == 'F' and k in tht] + [0])   # THT leads
    pins_above = max([v['above'] for k, v in real.items() if side[k] == 'B' and k in tht] + [0])
    tall = sorted(rows.items(), key=lambda kv: -max(kv[1]['above'], kv[1]['below']))[:12]
    for k, v in tall: print('%-6s %s  above top %5.2f  below bottom %5.2f  (%s)' % (k, side.get(k, '?'), v['above'], v['below'], v['src']))
    print('board %.2f mm; top-side bodies max %.2f above top, bottom-side bodies max %.2f below bottom; '
          'THT leads %.2f below / %.2f above' % (t, top, bot, pins_below, pins_above))
    missing.sort(key=lambda r: (re.sub(r'\d', '', r), int(re.sub(r'\D', '', r) or 0)))
    print('%d parts measured; MISSING (no model, give a manual height): %s' % (len(rows), ' '.join(missing) or 'none'))
    json.dump(dict(thickness=t, max_above_top=top, max_below_bottom=bot, tht_leads_below=pins_below,
                   tht_leads_above=pins_above, parts=rows, missing=missing), open(a.out, 'w'), indent=1)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
