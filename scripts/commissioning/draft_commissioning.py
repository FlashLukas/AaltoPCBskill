#!/usr/bin/env python3
"""Draft the commissioning manual of a board from its routed .kicad_pcb (run with KiCad's python, KiCad closed).
  KPY draft_commissioning.py pcb/<b>.kicad_pcb commissioning/commissioning.json --boards N [--rev X] [--sch <b>.kicad_sch]

What it reads: connectors (J/P/X/CN) with pin -> net, test points (TP) and their nets, supply rails (net names that look
like supplies), trimmers (RV/VR), fuses (F), LEDs, and the text notes of the schematic (next to the board, or --sch),
which are copied as hints for the designer, never as values.

What it writes: commissioning.json with the sections
  1 Before power   visual tick, ohm check of every rail at its test point (prefilled: not a short)
  2 First power    supply, current limit, current per rail             FILL IN
  3 Rails          voltage at each rail test point, guessed from the net name ("guess": true until confirmed)
  4 Adjustments    one check per trimmer: what it sets, where, target  FILL IN
  5 Function       one test per output connector                       FILL IN
  6 Close          label, record filed
The designer fills every FILL IN and confirms every guess from 01-limits-and-interfaces.md and the design notes;
build_commissioning.py refuses the manual while either is left."""
import sys, re, json, os, argparse
for _s in (sys.stdout, sys.stderr): _s.reconfigure(errors='replace')   # Windows console (cp1252)
import pcbnew

ap = argparse.ArgumentParser()
ap.add_argument('pcb'); ap.add_argument('out')
ap.add_argument('--boards', type=int, default=1); ap.add_argument('--rev', default='')
ap.add_argument('--sch', default=''); ap.add_argument('--title', default='')
a = ap.parse_args()

b = pcbnew.LoadBoard(a.pcb)
name = os.path.splitext(os.path.basename(a.pcb))[0]
FILL = 'FILL IN'
GND = re.compile(r'^/?(A|D|P|S)?GND\w*$|^/?(VSS|0V|EARTH|CHASSIS)$', re.I)
RAIL = re.compile(r'^/?([+-]\d+(\.\d+)?V\d*|[+-]?\d+V\d+|\+?\d+(\.\d+)?V|V(CC|DD|EE|BUS|IN|BAT|SYS)\w*|[+-]V\w*)(_\w+)?$', re.I)


def nn(n): return n.lstrip('/')


def nominal(net):
    """Volts from a supply net name: +6V -> 6, -12V -> -12, 3V3 -> 3.3, +5V_DET -> 5. None if no number."""
    m = re.match(r'^/?([+-]?)(\d+)(?:V(\d+)|(?:\.(\d+))?V)', net)
    if not m: return None
    v = float(m.group(2) + '.' + (m.group(3) or m.group(4) or '0'))
    return -v if m.group(1) == '-' else v


fps = sorted(b.GetFootprints(), key=lambda f: (re.sub(r'\d', '', f.GetReference()), int(re.sub(r'\D', '', f.GetReference()) or 0)))
pads = lambda f: sorted({(p.GetNumber(), p.GetNetname()) for p in f.Pads() if p.GetNumber()},
                        key=lambda t: (len(t[0]), t[0]))
conn, tps, trims, fuses, leds = [], [], [], [], []
gnd_tp = None
for f in fps:
    r, v = f.GetReference(), f.GetValue()
    pre = re.sub(r'\d.*', '', r).upper()
    if pre in ('J', 'P', 'X', 'CN', 'CON'):
        conn.append(dict(ref=r, value=v, pins=[[n, nn(net)] for n, net in pads(f)], what=''))
    elif pre == 'TP':
        net = nn(pads(f)[0][1]) if pads(f) else ''
        tps.append(dict(ref=r, net=net))
        if GND.match(net) and not gnd_tp: gnd_tp = r
    elif pre in ('RV', 'VR', 'POT'):
        trims.append(dict(ref=r, value=v, nets=[nn(n) for _, n in pads(f)]))
    elif pre == 'F':
        fuses.append('%s %s' % (r, v))
    elif pre in ('LED',) or (pre == 'D' and re.search(r'led', f.GetFPID().GetLibItemName().wx_str() + v, re.I)):
        leds.append(r)

# supply rails: supply-looking nets that carry a test point (those are the ones that can be measured), then the rest
nets = {}
for p in b.GetPads():
    n = p.GetNetname()
    if n and RAIL.match(n) and not GND.match(n): nets.setdefault(nn(n), set()).add(p.GetParentFootprint().GetReference())
rails = []                                              # upstream first: highest |V|, + before -
for n in sorted(nets, key=lambda n: (-abs(nominal(n) or 0), (nominal(n) or 0) < 0, -len(nets[n]), n)):
    at = [t['ref'] for t in tps if t['net'] == n]
    if not at and len(nets[n]) < 3: continue           # a connector-only net such as +12V_EXT: listed with its connector
    rails.append(dict(net=n, at=at, nominal=nominal(n), parts=len(nets[n])))

g = gnd_tp or 'GND'
where = lambda r: '%s (%s)' % ('/'.join(r['at']), r['net']) if r['at'] else '%s (no test point: FILL IN a pad on it)' % r['net']
S = []
S.append(dict(title='Before power', checks=
    [dict(what='Visual: no bridges under the ICs, polarity of every diode, tantalum and IC as in the guide page, '
               'flux cleaned (IPA both sides)', kind='tick')] +
    [dict(what='Ohms %s to %s, meter on the 2 kΩ range' % (where(r), g), kind='value', unit='Ω', min=100, max=None,
          expect='> 100 Ω, may rise while the caps charge; a short reads < 10 Ω') for r in rails]))
S.append(dict(title='First power, current-limited', checks=[
    dict(what='Supply: %s. Which connector, which pins, in what order' % FILL, kind='tick'),
    dict(what='Current limit on the bench supply: %s' % FILL, kind='tick')] +
    [dict(what='Current drawn on the %s supply right after switch-on' % r['net'], kind='value', unit='mA',
          min=None, max=None, expect=FILL) for r in rails if r['nominal'] is not None and abs(r['nominal']) >= 9][:2]))
S.append(dict(title='Rails', checks=[
    dict(what='Voltage %s to %s' % (where(r), g), kind='value', unit='V',
         min=round(r['nominal'] * (0.95 if r['nominal'] > 0 else 1.05), 3) if r['nominal'] is not None else None,
         max=round(r['nominal'] * (1.05 if r['nominal'] > 0 else 0.95), 3) if r['nominal'] is not None else None,
         expect=('%+.2f V ±5 %%' % r['nominal']) if r['nominal'] is not None else FILL,
         guess=True) for r in rails]))
if trims:
    S.append(dict(title='Adjustments', checks=[
        dict(what='%s (%s): sets %s. Condition: %s. Turn until' % (t['ref'], t['value'], FILL, FILL), kind='value',
             unit='V', min=None, max=None, expect=FILL) for t in trims]))
outs = [c for c in conn                                 # a named signal net on it (not a supply, GND or Net-(...))
        if any(n and not (RAIL.match(n) or GND.match(n) or n.startswith('Net-(') or n.startswith('unconnected'))
               for _, n in c['pins'])]
S.append(dict(title='Function', checks=[
    dict(what='%s (%s): %s' % (c['ref'], c['value'], FILL), kind='value', unit='V', min=None, max=None, expect=FILL)
    for c in outs[:6]] or [dict(what=FILL, kind='tick')]))
S.append(dict(title='Close', checks=[
    dict(what='Label the board with its letter and the date; note any rework in the record', kind='tick'),
    dict(what='Record exported (CSV) and filed with the project', kind='tick')]))

hints = []
sch = a.sch or os.path.splitext(a.pcb)[0] + '.kicad_sch'
if os.path.exists(sch):
    for m in re.finditer(r'\(text "((?:[^"\\]|\\.)*)"', open(sch, encoding='utf-8').read()):
        t = m.group(1).replace('\\n', ' ').strip()
        if t and t not in hints: hints.append(t)

title = a.title or '%s%s · commissioning' % (name, (' rev ' + a.rev) if a.rev else '')
out = dict(title=title, board=name, rev=a.rev, boards=a.boards,
           key=re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-') + '-v1',
           purpose=FILL, equipment=['Bench supply with current limit: %s' % FILL, 'DMM', 'IPA and a loupe'],
           safety=[], connectors=conn, testpoints=tps, fuses=fuses, leds=leds,
           sections=S, hints=hints)
os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
json.dump(out, open(a.out, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
n = sum(len(s['checks']) for s in S)
print('%d checks in %d sections; %d connectors, %d test points (GND: %s), %d rails, %d trimmers; %d schematic notes as hints'
      % (n, len(S), len(conn), len(tps), gnd_tp or 'none', len(rails), len(trims), len(hints)))
print('rails:', ', '.join('%s @ %s%s' % (r['net'], '/'.join(r['at']) or '-', '' if r['nominal'] is not None else ' (no value in name)')
                          for r in rails))
print('to fill: %d FILL IN, %d guesses' % (json.dumps(out).count(FILL), json.dumps(out).count('"guess": true')))
