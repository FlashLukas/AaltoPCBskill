"""Release gate: refuse a release pack unless the board, its sources and its outputs agree.

Checks (each PASS / WARN / FAIL / SKIP; SKIP always says why, so a gap is never silent):
  drc        kicad-cli DRC with schematic parity on a temporary copy (rule file copied beside it; ${KIPRJMOD} in the
             lib tables made absolute, so project libraries outside the board folder still resolve):
             0 errors, 0 unconnected, parity only on --allow-parity refs (e.g. mounting holes H1-H4)
  pads       no numbered copper pad without a net: a pin missing in the symbol leaves a floating pad that ERC, DRC and
             parity do not report (DAT-31R5A ground pin 4, YIG ring board)
  netclass   every net-class name and pattern in the .kicad_pro also appears in the build script(s) (--generator),
             so a rebuild does not drop it (CD-PWR G6: EN_VPL, QA_G were on the board but not in build_pcb.py)
  stale      no source (generator, design.py, board, schematics, --sources) newer than the oldest output
  bom        every fitted BOM line has an MPN (column matched by name), --bom CSV; a DNP column (DNP / do not place /
             not fitted) and a Fitted / Populate column are read with opposite senses
  gerbers    a Gerber for every copper layer of the board and Edge.Cuts, a drill file, every file complete
             (format header, M02 end, drawing operations present)
Exit code 1 if any FAIL. Writes the table to stdout and, with --out, a markdown file for the release record.

Usage:
  python release_gate.py --board pcb/x.kicad_pcb [--generator pcb/build_pcb.py ...] [--gerbers out/gerbers]
         [--bom x-bom.csv] [--sources design.py ...] [--allow-parity H1,H2,H3,H4] [--kicad-cli PATH] [--out gate.md]
Stdlib only. kicad-cli path: --kicad-cli, env KICAD_CLI, or the KiCad 10 default on Windows.
"""
import argparse, csv, glob, hashlib, json, os, re, shutil, subprocess, sys, tempfile, time

KCLI_DEFAULT = r'C:\Program Files\KiCad\10.0\bin\kicad-cli.exe'
R = []


def res(check, status, detail):
    R.append((check, status, detail))


def sha1(p):
    h = hashlib.sha1()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


def copper_layers(board_text):
    m = re.search(r'\(layers\s*(.*?)\n\s*\)', board_text, re.S)
    blk = m.group(1) if m else ''
    return [n for n, t in re.findall(r'\(\d+\s+"([^"]+\.Cu)"\s+(\w+)', blk) if t in ('signal', 'power', 'mixed', 'jumper')]


def check_drc(a, board):
    cli = a.kicad_cli or os.environ.get('KICAD_CLI') or (KCLI_DEFAULT if os.path.exists(KCLI_DEFAULT) else shutil.which('kicad-cli'))
    if not cli: res('drc', 'SKIP', 'kicad-cli not found (pass --kicad-cli)'); return
    src = os.path.dirname(os.path.abspath(board)); stem = os.path.splitext(os.path.basename(board))[0]
    tmp = tempfile.mkdtemp(prefix='gate_')
    try:
        for f in os.listdir(src):                     # board, rules, project, schematics, lib tables
            if f in ('fp-lib-table', 'sym-lib-table'):
                # project-relative libraries (${KIPRJMOD}/../x.pretty) would point into the temp dir: make them absolute
                # (RACKs rev1k: 6 lib_footprint_issues warnings in the copy, 0 in place)
                txt = open(os.path.join(src, f), encoding='utf-8').read()
                open(os.path.join(tmp, f), 'w', encoding='utf-8').write(txt.replace('${KIPRJMOD}', src.replace(os.sep, '/')))
            elif f.startswith(stem + '.') and f.split('.')[-1] in ('kicad_pcb', 'kicad_pro', 'kicad_dru', 'kicad_sch') \
               or f.endswith('.kicad_sch'):
                shutil.copy2(os.path.join(src, f), tmp)
        if not os.path.exists(os.path.join(tmp, stem + '.kicad_dru')):
            res('drc', 'WARN', f'no {stem}.kicad_dru beside the board: DRC runs with project rules only')
        rep = os.path.join(tmp, 'drc.json')
        try:
            subprocess.run([cli, 'pcb', 'drc', '--severity-all', '--schematic-parity', '--format', 'json', '-o', rep,
                            os.path.join(tmp, stem + '.kicad_pcb')], capture_output=True, timeout=a.drc_timeout)
        except subprocess.TimeoutExpired:
            res('drc', 'FAIL', f'kicad-cli DRC did not finish in {a.drc_timeout} s'); return
        if not os.path.exists(rep): res('drc', 'FAIL', 'kicad-cli wrote no report'); return
        d = json.load(open(rep, encoding='utf-8'))
        errs = [v for v in d.get('violations', []) if v.get('severity') == 'error']
        warns = [v for v in d.get('violations', []) if v.get('severity') == 'warning']
        unc = d.get('unconnected_items', [])
        allow = {x.strip() for x in (a.allow_parity or '').split(',') if x.strip()}
        par_bad = []
        for p in d.get('schematic_parity', []):
            txt = ' '.join(i.get('description', '') for i in p.get('items', [])) + ' ' + p.get('description', '')
            refs = set(re.findall(r'\b([A-Z]{1,3}\d+[A-Z]?)\b', txt))
            if not refs or not refs <= allow: par_bad.append(p.get('description', '') + ' ' + txt[:80])
        etypes = {}
        for v in errs: etypes[v.get('type')] = etypes.get(v.get('type'), 0) + 1
        detail = f"errors {len(errs)} {etypes or ''}, unconnected {len(unc)}, parity outside allowed {len(par_bad)}, warnings {len(warns)}"
        if par_bad: detail += '; parity e.g. ' + '; '.join(par_bad[:3])
        res('drc', 'FAIL' if errs or unc or par_bad else 'PASS', detail)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def check_pads(text):
    """Numbered copper pads without a net: the symbol has no such pin. ERC, DRC and parity are all silent about it."""
    bad = []
    for f in re.split(r'\n\t\(footprint ', text)[1:]:
        ref = re.search(r'\(property "Reference" "([^"]*)"', f); ref = ref.group(1) if ref else '?'
        if re.search(r'\(attr[^)]*board_only', f): continue
        for p in re.split(r'\n\t\t\(pad ', f)[1:]:
            p = p.split('\n\t\t)')[0]; m = re.match(r'"([^"]*)" (\w+)', p)
            if m and m.group(1) and m.group(2) != 'np_thru_hole' and '.Cu' in p and '(net ' not in p: bad.append(f'{ref}.{m.group(1)}')
    bad = sorted(set(bad))
    res('pads', 'FAIL' if bad else 'PASS', f'numbered pads the schematic does not know: {", ".join(bad[:8])}' if bad else 'every numbered pad has a net or a no-connect pin')


def check_netclass(a, board):
    pro = os.path.splitext(board)[0] + '.kicad_pro'
    if not os.path.exists(pro): res('netclass', 'SKIP', 'no .kicad_pro beside the board'); return
    if not a.generator: res('netclass', 'SKIP', 'no --generator given: cannot tell whether a rebuild keeps the classes'); return
    ns = json.load(open(pro, encoding='utf-8')).get('net_settings', {})
    gen = '\n'.join(open(g, encoding='utf-8', errors='replace').read() for g in a.generator)
    lits = set(re.findall(r"""['"]([^'"\n]+)['"]""", gen))
    missing = []
    for c in ns.get('classes', []):
        if c.get('name') not in ('Default',) and c.get('name') not in lits: missing.append(f"class {c.get('name')}")
    for p in ns.get('netclass_patterns', []):
        if p.get('pattern') not in lits: missing.append(f"{p.get('netclass')}:{p.get('pattern')}")
    for net, cls in (ns.get('netclass_assignments') or {}).items():
        if net not in lits: missing.append(f"{cls}:{net} (assignment)")
    n = len(ns.get('netclass_patterns', []))
    res('netclass', 'FAIL' if missing else 'PASS',
        f"{n} patterns in .kicad_pro; missing in generator: {len(missing)}" + (': ' + ', '.join(missing[:20]) if missing else ''))


def check_stale(a, board, outputs):
    if not outputs: res('stale', 'SKIP', 'no outputs given (--gerbers / --bom)'); return
    srcs = [board] + list(a.generator or []) + list(a.sources or [])
    srcs += glob.glob(os.path.join(os.path.dirname(os.path.abspath(board)), '*.kicad_sch'))
    srcs = [s for s in srcs if os.path.isfile(s)]
    newest = max(srcs, key=os.path.getmtime); oldest = min(outputs, key=os.path.getmtime)
    dt = os.path.getmtime(newest) - os.path.getmtime(oldest)
    fmt = lambda p: time.strftime('%Y-%m-%d %H:%M', time.localtime(os.path.getmtime(p)))
    res('stale', 'FAIL' if dt > 1 else 'PASS',
        f"newest source {os.path.basename(newest)} {fmt(newest)}; oldest output {os.path.basename(oldest)} {fmt(oldest)}"
        + (' -> regenerate outputs' if dt > 1 else ''))


def check_bom(a):
    if not a.bom: res('bom', 'SKIP', 'no --bom given'); return []
    rows = list(csv.DictReader(open(a.bom, encoding='utf-8-sig', errors='replace')))
    if not rows: res('bom', 'FAIL', 'BOM is empty'); return [a.bom]
    cols = rows[0].keys()
    mcol = next((c for c in cols if re.search(r'\bmpn\b|manufacturer.?part|mfr.?(part|no|#)|part.?number', c or '', re.I)), None)
    # Two column senses (RACKs rev1k: a 'Fitted = yes' column was read as DNP, so every fitted line was skipped and the
    # check passed falsely): a DNP column marks lines NOT fitted; a Fitted / Populate column marks lines fitted.
    neg = re.compile(r'dnp|do.?not.?(place|populate|fit)|not.?(fitted|populated|placed)|no.?(fit|pop)', re.I)
    pos = re.compile(r'fitted|populate|mounted|place', re.I)
    dcol = next((c for c in cols if neg.search(c or '')), None)
    fcol = None if dcol else next((c for c in cols if pos.search(c or '')), None)
    if not mcol: res('bom', 'FAIL', f'no MPN column among {list(cols)[:12]}'); return [a.bom]
    val = lambda r, c: str(r.get(c, '')).strip().lower()
    if dcol:
        live = [r for r in rows if val(r, dcol) not in ('1', 'yes', 'y', 'true', 'dnp', 'x', 'not fitted', 'nf')]
    elif fcol:
        known = ('1', 'yes', 'y', 'true', 'x', 'fitted', '0', 'no', 'n', 'false', 'dnp', 'not fitted', 'nf', '')
        odd = sorted({val(r, fcol) for r in rows} - set(known))
        if odd: res('bom', 'WARN', f"column '{fcol}' read as 'fitted'; unknown values {odd[:5]} counted as fitted")
        live = [r for r in rows if val(r, fcol) not in ('0', 'no', 'n', 'false', 'dnp', 'not fitted', 'nf')]
    else:
        live = rows
    bad = [r for r in live if not str(r.get(mcol, '')).strip()]
    rcol = next((c for c in cols if re.search(r'^ref|designator', c or '', re.I)), None)
    ex = ', '.join(str(r.get(rcol, '?'))[:20] for r in bad[:8]) if rcol else ''
    sense = f"DNP column '{dcol}'" if dcol else f"fitted column '{fcol}'" if fcol else 'no DNP / fitted column'
    res('bom', 'FAIL' if bad else 'PASS', f"{len(live)} of {len(rows)} lines fitted ({sense}), MPN column '{mcol}', missing {len(bad)}" + (f': {ex}' if bad else ''))
    return [a.bom]


def check_gerbers(a, board_text):
    if not a.gerbers: res('gerbers', 'SKIP', 'no --gerbers dir given'); return []
    files = [f for f in glob.glob(os.path.join(a.gerbers, '*')) if os.path.isfile(f)]
    if not files: res('gerbers', 'FAIL', f'{a.gerbers} is empty'); return []
    probs = []
    need = copper_layers(board_text) + ['Edge.Cuts']
    for L in need:
        key = L.replace('.', '_')
        if not any(key in os.path.basename(f) for f in files): probs.append(f'no Gerber for {L}')
    drills = [f for f in files if f.lower().endswith(('.drl', '.xln', '.exc'))]
    if not drills: probs.append('no drill file')
    for f in files:
        if f in drills or not f.lower().endswith(('.gbr', '.gtl', '.gbl', '.gm1', '.gko', '.g1', '.g2', '.g3', '.g4', '.gto', '.gbo', '.gts', '.gbs', '.gtp', '.gbp')):
            continue
        t = open(f, encoding='ascii', errors='replace').read()
        if '%FS' not in t: probs.append(f'{os.path.basename(f)}: no format header')
        if 'M02*' not in t: probs.append(f'{os.path.basename(f)}: truncated (no M02)')
        if re.search(r'_Cu\.|Edge_Cuts|_Mask\.', os.path.basename(f)) and not re.search(r'D0?[123]\*', t):
            probs.append(f'{os.path.basename(f)}: no drawing operations')   # empty user/paste/fab layers are fine
    for f in drills:
        t = open(f, encoding='ascii', errors='replace').read()
        if 'M30' not in t: probs.append(f'{os.path.basename(f)}: truncated (no M30)')
    res('gerbers', 'FAIL' if probs else 'PASS',
        f"{len(files)} files, copper layers {len(need) - 1}, drill files {len(drills)}" + ('; ' + '; '.join(probs[:10]) if probs else ''))
    return files


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--board', required=True); ap.add_argument('--generator', nargs='*')
    ap.add_argument('--gerbers'); ap.add_argument('--bom'); ap.add_argument('--sources', nargs='*')
    ap.add_argument('--allow-parity'); ap.add_argument('--kicad-cli'); ap.add_argument('--out')
    ap.add_argument('--drc-timeout', type=int, default=900); ap.add_argument('--no-drc', action='store_true')
    a = ap.parse_args()
    board = a.board; bt = open(board, encoding='utf-8', errors='replace').read()
    if a.no_drc: res('drc', 'SKIP', '--no-drc given')
    else: check_drc(a, board)
    check_pads(bt); check_netclass(a, board)
    outs = check_gerbers(a, bt) + check_bom(a)
    check_stale(a, board, outs)
    head = f"Release gate {time.strftime('%Y-%m-%d %H:%M')} board {os.path.basename(board)} sha1 {sha1(board)[:12]}"
    lines = [head, '', '| Check | Result | Detail |', '|---|---|---|'] + [f'| {c} | {s} | {d} |' for c, s, d in R]
    fails = [c for c, s, _ in R if s == 'FAIL']; skips = [c for c, s, _ in R if s == 'SKIP']
    lines += ['', 'GATE: ' + ('FAIL (' + ', '.join(fails) + ')' if fails else 'PASS') +
              (f"; not performed: {', '.join(skips)}" if skips else '')]
    txt = '\n'.join(lines); print(txt)
    if a.out: open(a.out, 'w', encoding='utf-8').write(txt + '\n')
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
