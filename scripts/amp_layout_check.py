"""Measure low-noise placement around amplifiers: supply-pin decoupling and sensitive nets (references/analog-layout.md).

Run with KiCad's python (needs pcbnew), on the board or a copy; it only reads.
  python amp_layout_check.py board.kicad_pcb --rails +15V,-15V,+5V --gnd GND
         [--sensitive SUM,A_FB,INA_P,INA_N] [--refs U3,U5,U7] [--skip U16:10] [--hf-max 3] [--via-max 1] [--node-max 5]
         [--out note.md]
Supply pins: pads on a listed rail. If the footprints carry pin types (schematic-linked with typed symbols), only
power pins count; otherwise list rail-tied inputs with --skip (the report marks gaps > 20 mm as a likely tied input).

Per IC supply pin on a listed rail (ICs = refs starting with U, or --refs):
  nearest HF cap (<= 220 nF) and nearest bulk cap (>= 1 uF) with one pad on that rail and the other on GND,
  pad-to-pad gap (mm, between pad outlines), same side or not, and the gap from that cap's GND pad to the nearest GND via
  or GND through-hole pad.
Per sensitive net: parts on it, copper length per layer, vias, and the farthest pad from the net's first IC pin
(the summing-node spread). Flags values over the targets. Exit 0 always: it is a measurement, the designer judges.
"""
import argparse, collections, math, re, sys
import pcbnew

MM = 1e6


def box(item):
    b = item.GetBoundingBox()
    return (b.GetLeft() / MM, b.GetTop() / MM, b.GetRight() / MM, b.GetBottom() / MM)


def gap(a, b):
    dx = max(0.0, a[0] - b[2], b[0] - a[2]); dy = max(0.0, a[1] - b[3], b[1] - a[3])
    return math.hypot(dx, dy)


def cap_value(v):
    """'100n', '100nF', '10u', '4.7uF', '1u 50V', '100n X7R' -> farads, or None."""
    m = re.search(r'(\d+(?:[.,]\d+)?)\s*([pnuµm]?)\s*F?\b', v.replace('µ', 'u'))
    if not m: return None
    x = float(m.group(1).replace(',', '.'))
    return x * {'p': 1e-12, 'n': 1e-9, 'u': 1e-6, 'm': 1e-3, '': 1.0}[m.group(2)]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('board'); ap.add_argument('--rails', required=True); ap.add_argument('--gnd', default='GND')
    ap.add_argument('--sensitive', default=''); ap.add_argument('--refs', default='')
    ap.add_argument('--hf-max', type=float, default=3.0); ap.add_argument('--via-max', type=float, default=1.0)
    ap.add_argument('--node-max', type=float, default=5.0); ap.add_argument('--out')
    ap.add_argument('--skip', default='', help='REF:PIN pads on a rail that are not supply pins (e.g. U16:10 tied input)')
    a = ap.parse_args()
    rails = [r.strip() for r in a.rails.split(',') if r.strip()]; gnd = a.gnd
    sens = [s.strip() for s in a.sensitive.split(',') if s.strip()]
    only = {r.strip() for r in a.refs.split(',') if r.strip()}
    skip = {s.strip() for s in a.skip.split(',') if s.strip()}
    b = pcbnew.LoadBoard(a.board)
    fps = {f.GetReference(): f for f in b.GetFootprints()}

    # decoupling candidates: two-pad C* with one pad on a rail and the other on GND
    caps = collections.defaultdict(list)      # rail -> [(ref, value F, rail pad box, gnd pad box, flipped)]
    for ref, f in fps.items():
        if not ref.startswith('C'): continue
        pads = list(f.Pads())
        if len(pads) != 2: continue
        n = [p.GetNetname() for p in pads]
        for i in (0, 1):
            if n[i] in rails and n[1 - i] == gnd:
                caps[n[i]].append((ref, cap_value(f.GetValue()), box(pads[i]), box(pads[1 - i]), f.IsFlipped()))
    gnd_vias = [box(t) for t in b.GetTracks() if t.GetClass() == 'PCB_VIA' and t.GetNetname() == gnd]
    gnd_tht = [box(p) for f in fps.values() for p in f.Pads()
               if p.GetNetname() == gnd and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
    gnd_holes = gnd_vias + gnd_tht

    out = ['# Amplifier layout check', '', f'Board `{a.board}`; rails {", ".join(rails)}; GND `{gnd}`. Targets: HF cap '
           f'pad-to-pad <= {a.hf_max} mm, cap GND pad to GND via <= {a.via_max} mm, sensitive-node spread <= {a.node_max} mm, '
           'no via on a sensitive node.', '',
           '## Supply-pin decoupling', '',
           '| IC | pin | rail | HF cap | value | gap mm | side | GND via mm | bulk cap | gap mm | flag |', '|---|---|---|---|---|---|---|---|---|---|---|']
    flags = 0
    for ref in sorted(fps, key=lambda r: (len(r), r)):
        if not ref.startswith('U') or (only and ref not in only): continue
        f = fps[ref]
        for p in f.Pads():
            rail = p.GetNetname()
            if rail not in rails: continue
            ptype = (p.GetPinType() or '').lower()       # set when footprints are linked to the schematic
            if ptype and not ptype.startswith('power'):   # an input tied to a rail (unused comparator input) is not a supply pin
                continue
            if f'{ref}:{p.GetNumber()}' in skip: continue
            pb = box(p); cand = caps.get(rail, [])
            hf = [(gap(pb, c[2]), c) for c in cand if c[1] is not None and c[1] <= 220e-9]
            bulk = [(gap(pb, c[2]), c) for c in cand if c[1] is not None and c[1] >= 1e-6]
            fl = []
            if hf:
                d, c = min(hf, key=lambda x: x[0])
                gv = min((gap(c[3], h) for h in gnd_holes), default=float('nan'))
                side = 'same' if c[4] == f.IsFlipped() else 'OTHER'
                if d > 20: fl.append('no local cap: rail-tied input? (--skip if so)')
                elif d > a.hf_max: fl.append('HF far')
                if not gv <= a.via_max: fl.append('GND via far')
                if side != 'same': fl.append('other side')
                hft = f'{c[0]} | {c[1] * 1e9:.0f} nF | {d:.2f} | {side} | {gv:.2f}'
            else:
                fl.append('no HF cap'); hft = '- | - | - | - | -'
            if bulk:
                d2, c2 = min(bulk, key=lambda x: x[0]); bt = f'{c2[0]} {c2[1] * 1e6:g} uF | {d2:.1f}'
            else:
                bt = '- | -'
            flags += bool(fl)
            out.append(f'| {ref} | {p.GetNumber()} | {rail} | {hft} | {bt} | {", ".join(fl)} |')

    if sens:
        out += ['', '## Sensitive nets', '',
                '| net | parts | copper mm (per layer) | vias | spread mm (farthest pad from first IC pin) | flag |',
                '|---|---|---|---|---|---|']
        L = collections.defaultdict(lambda: collections.Counter()); V = collections.Counter()
        for t in b.GetTracks():
            n = t.GetNetname()
            if n not in sens: continue
            if t.GetClass() == 'PCB_VIA': V[n] += 1
            elif t.GetClass() in ('PCB_TRACK', 'PCB_ARC'): L[n][t.GetLayerName()] += t.GetLength() / MM
        for n in sens:
            pads = [(f.GetReference(), p) for f in fps.values() for p in f.Pads() if p.GetNetname() == n]
            if not pads:
                out.append(f'| {n} | (net not found) | | | | |'); continue
            ics = [x for x in pads if x[0].startswith('U')]
            o = (ics or pads)[0][1].GetPosition()
            far = max(pads, key=lambda x: math.hypot((x[1].GetPosition().x - o.x) / MM, (x[1].GetPosition().y - o.y) / MM))
            spread = math.hypot((far[1].GetPosition().x - o.x) / MM, (far[1].GetPosition().y - o.y) / MM)
            fl = []
            if V[n]: fl.append(f'{V[n]} via')
            if spread > a.node_max: fl.append('spread')
            flags += bool(fl)
            parts = sorted({r for r, _ in pads}, key=lambda r: (r[0], len(r), r))
            cu = ', '.join(f'{k} {v:.1f}' for k, v in sorted(L[n].items())) or 'unrouted'
            out.append(f'| {n} | {" ".join(parts)} | {sum(L[n].values()):.1f} ({cu}) | {V[n]} | {spread:.1f} '
                       f'({far[0]} from {(ics or pads)[0][0]}) | {", ".join(fl)} |')
    out += ['', f'{flags} rows flagged. Flags are measurements against targets, not verdicts: state the reason or the fix '
            'for each in the placement note.']
    txt = '\n'.join(out); print(txt)
    if a.out: open(a.out, 'w', encoding='utf-8').write(txt + '\n')


if __name__ == '__main__':
    main()
