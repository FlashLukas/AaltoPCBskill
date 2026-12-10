#!/usr/bin/env python3
"""3D-printed paste/placement jig, one plate per pasted side, plus a cam clamp, from board.json + heights.json.
  python jig_gen.py board.json heights.json outdir [--config jig.json]
Writes outdir/jig_A.scad (top side up), jig_B.scad (bottom side up, mirrored pocket) for every side that has SMD
parts, cam.scad, jig_A.svg / jig_B.svg (top-view previews) and jig_report.txt (checks). Then:
  openscad -o jig_A.stl jig_A.scad   (same for B and the cam), slice in PrusaSlicer: PETG, 0.2 mm, ironing on top.
Geometry rules (SmallDet Rev 3g handout; references/hand-assembly.md):
  pocket = outline + CL, depth = board thickness - 0.2 (board stands 0.2 proud, the stencil rests on the board);
  reliefs under the other side's parts = tallest body there + margin; under THT leads = lead length + 0.6;
  flat pads (test points, wire pads) 1.0; Ø14 finger notches on two opposite edges; labels in a strip off the pocket;
  lateral flush cam on a corner / rounded ear, pivot GAP from the edge at 45° outward, spiral r 5.0 -> 6.6 over 120°
  (lead ~7.5° < PETG-on-FR4 friction ~17°, self-locking), locks clockwise seen from above. Never reflow in the jig.
jig.json (all optional): {"cl":0.2,"margin":0.8,"cam":"auto"|"BR"|"BL"|"TR"|"TL"|{"c":[x,y],"ear":3.25,"dir":"BR"},
  "notches":[[x,y],[x,y]], "flat":["TP*","J1"], "no_relief":["H*"], "layer":0.2, "bed":[250,210]}   (KiCad mm, y down)"""
import json, math, sys, os, re, argparse, fnmatch
for _s in (sys.stdout, sys.stderr): _s.reconfigure(errors='replace')   # Windows console (cp1252)
ap = argparse.ArgumentParser(); ap.add_argument('board'); ap.add_argument('heights'); ap.add_argument('outdir')
ap.add_argument('--config'); a = ap.parse_args()
B = json.load(open(a.board)); Hh = json.load(open(a.heights)); C = json.load(open(a.config)) if a.config else {}
os.makedirs(a.outdir, exist_ok=True)
T_BOARD = B.get('thickness', Hh.get('thickness', 1.6)); LAYER = C.get('layer', 0.2)
POCKET = round(math.floor((T_BOARD - 0.2) / LAYER + 1e-6) * LAYER, 2)      # 1.6 -> 1.4
CL = C.get('cl', 0.2); DIL = C.get('margin', 0.8); FLAT = 1.0
CAM_T = 2.8; REC_D = 3.0; R0 = 5.0; R1 = 6.6; REC_R = R1 + 0.5; PIN_D = 5.0; PIN_H = 4.0; HOLE_D = 5.25; HOLE_H = 4.5
GAP = 6.0; NOTCH_R = 7.0; NOTCH_D = 4.0; FONT = 'Liberation Sans:style=Bold'
flat_pat = C.get('flat', ['TP*']); skip_pat = C.get('no_relief', ['H*', 'FID*', 'LOGO*'])
def match(r, pats): return any(fnmatch.fnmatchcase(r, p) for p in pats)
OL = B['outline']; xs = [p[0] for p in OL]; ys = [p[1] for p in OL]
BX0, BX1, BY0, BY1 = min(xs), max(xs), min(ys), max(ys); BCX, BCY = (BX0 + BX1) / 2, (BY0 + BY1) / 2
H = Hh['parts']
tht = {p['ref'] for p in B['parts'] if (p['tht'] if 'tht' in p else any(q['th'] for q in p['pads']))}
nopaste = {p['ref'] for p in B['parts'] if p.get('paste') is False and p['ref'] not in tht}   # wire / test pads
smd_sides = {p['side'] for p in B['parts'] if p['pads'] and p['ref'] not in tht and p['ref'] not in nopaste
             and not match(p['ref'], skip_pat + flat_pat)}
def inside(x, y, poly):
    c = False; n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
    return c
def nearest_on_outline(px, py):
    best = None
    for i in range(len(OL)):
        x1, y1 = OL[i]; x2, y2 = OL[(i + 1) % len(OL)]; dx, dy = x2 - x1, y2 - y1; L = dx * dx + dy * dy or 1e-9
        t = max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / L)); q = (x1 + t * dx, y1 + t * dy)
        d = math.hypot(q[0] - px, q[1] - py)
        if best is None or d < best[0]: best = (d, q)
    return best[1]
def reliefs(up):
    """(x0,y0,x1,y1, depth below the pocket floor, ref) in KiCad mm, for the plate with side `up` facing up."""
    down = 'B' if up == 'F' else 'F'; out = []
    body = Hh['max_below_bottom'] if up == 'F' else Hh['max_above_top']        # bodies of the side facing the plate
    leads = Hh.get('tht_leads_below', 0) if up == 'F' else Hh.get('tht_leads_above', 0)
    for p in B['parts']:
        r = p['ref']
        if match(r, skip_pat) or not p['pads']: continue
        x, y, w, h = p['bb']; hp = H.get(r)
        if p['side'] == up and r in tht:                                          # leads of THT parts on the up side
            d = max(hp['below'] if up == 'F' else hp['above'], 0.5) + 0.6 if hp else max(leads, 2.5) + 0.6
        elif (match(r, flat_pat) or r in nopaste) and r not in tht: d = FLAT if p['side'] == down else None   # flat SMD / wire pads
        elif p['side'] == down:                                                   # bodies facing the plate: own height
            d = (hp['above'] if down == 'F' else hp['below']) + DIL if hp else body + DIL
        else: d = None
        if d is None: continue
        pads = [q for q in p['pads'] if (q['side'] in (down, 'A'))] if (p['side'] != down) else None
        if pads:   # only the lead area, not the whole body outline of a part on the up side
            x = min(q['x'] for q in pads); y = min(q['y'] for q in pads)
            w = max(q['x'] + q['w'] for q in pads) - x; h = max(q['y'] + q['h'] for q in pads) - y
        out.append((x - DIL, y - DIL, x + w + DIL, y + h + DIL, round(d, 2), r))
    return out
REL = {s: reliefs(s) for s in ('F', 'B')}
def circle_hits(cx, cy, r, rects):
    return [q[5] for q in rects if math.hypot(max(q[0] - cx, 0, cx - q[2]), max(q[1] - cy, 0, cy - q[3])) < r]
SIGN = {'BR': (1, 1), 'BL': (-1, 1), 'TR': (1, -1), 'TL': (-1, -1)}
def cam_at(tag, c=None, ear=None):
    sx, sy = SIGN[tag]; u = (sx / math.sqrt(2), sy / math.sqrt(2))
    if c is None:
        ext = max(OL, key=lambda p: sx * p[0] + sy * p[1]); s0 = sx * ext[0] + sy * ext[1]
        near = [p for p in OL if s0 - (sx * p[0] + sy * p[1]) < 4.0 and math.hypot(p[0] - ext[0], p[1] - ext[1]) < 8]
        c, ear = ext, 0.0
        if len(near) >= 3:                                   # rounded corner: circle through first, middle, last point
            near.sort(key=lambda p: math.atan2(p[1] - BCY, p[0] - BCX))
            (x1, y1), (x2, y2), (x3, y3) = near[0], near[len(near) // 2], near[-1]
            dd = 2 * (x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
            if abs(dd) > 1e-6:
                ux = ((x1*x1+y1*y1)*(y2-y3)+(x2*x2+y2*y2)*(y3-y1)+(x3*x3+y3*y3)*(y1-y2))/dd
                uy = ((x1*x1+y1*y1)*(x3-x2)+(x2*x2+y2*y2)*(x1-x3)+(x3*x3+y3*y3)*(x2-x1))/dd
                rr = math.hypot(x1 - ux, y1 - uy)
                if 0.3 < rr < 8: c, ear = (ux, uy), rr
    px, py = c[0] + u[0] * (ear + GAP), c[1] + u[1] * (ear + GAP)
    hits = sorted(set(sum((circle_hits(px, py, REC_R, REL[s]) for s in smd_sides), [])))
    return dict(tag=tag, c=c, ear=round(ear, 2), p=(px, py), hits=hits)
cc = C.get('cam', 'auto')
if isinstance(cc, dict): CAM = cam_at(cc.get('dir', 'BR'), tuple(cc['c']), cc.get('ear', 0.0))
elif cc in SIGN: CAM = cam_at(cc)
else: CAM = min((cam_at(t) for t in ('BR', 'TR', 'BL', 'TL')), key=lambda k: len(k['hits']))
gap_real = math.hypot(*(nearest_on_outline(*CAM['p'])[i] - CAM['p'][i] for i in (0, 1)))
NOT = C.get('notches') or [list(nearest_on_outline(BX0, BCY)), list(nearest_on_outline(BX1, BCY))]
if math.hypot(NOT[0][0] - CAM['p'][0], NOT[0][1] - CAM['p'][1]) < NOTCH_R + REC_R + 2 or \
   math.hypot(NOT[1][0] - CAM['p'][0], NOT[1][1] - CAM['p'][1]) < NOTCH_R + REC_R + 2:
    NOT = C.get('notches') or [list(nearest_on_outline(BCX, BY0)), list(nearest_on_outline(BCX, BY1))]
STRIP_TOP = CAM['tag'][0] == 'B'          # label strip on the KiCad-top edge when the cam is at the bottom
def tf(x, y, m): return ((-x if m else x), -y)
f2 = lambda p: '[%.3f,%.3f]' % p
rep = ['board %s: %.1f x %.1f mm, thickness %.2f, pocket depth %.2f, CL %.2f' % (B.get('name', ''), BX1 - BX0, BY1 - BY0, T_BOARD, POCKET, CL),
       'cam corner %s, contact %s, ear r %.2f, pivot (%.2f, %.2f) KiCad; pivot to board edge %.2f mm (target %.1f); recess hits reliefs: %s'
       % (CAM['tag'], tuple(round(v, 2) for v in CAM['c']), CAM['ear'], CAM['p'][0], CAM['p'][1], gap_real, GAP, ', '.join(CAM['hits']) or 'none'),
       'notches at %s (KiCad mm)' % ', '.join('(%.1f, %.1f)' % tuple(n) for n in NOT)]
warn = []
if CAM['hits']: warn.append('cam recess cuts into reliefs of ' + ' '.join(CAM['hits']) + ': pick another corner ("cam" in jig.json)')
if abs(gap_real - GAP) > 0.3: warn.append('pivot-to-edge %.2f mm differs from %.1f: check the ear centre / radius' % (gap_real, GAP))
plates = [('A', 'F'), ('B', 'B')]
for name, up in plates:
    if up not in smd_sides: rep.append('jig %s: no SMD parts on the %s side, not generated' % (name, 'top' if up == 'F' else 'bottom')); continue
    m = up == 'B'; rel = REL[up]
    deepest = max([q[4] for q in rel] + [1.0])
    T = round(min(16.0, max(8.0, POCKET + deepest + 2.6)), 1)
    ol = [tf(x, y, m) for x, y in OL]; px, py = tf(*CAM['p'], m)
    oxs = [p[0] for p in ol]; oys = [p[1] for p in ol]
    x0 = min(min(oxs) - 9, px - REC_R - 3); x1 = max(max(oxs) + 9, px + REC_R + 3)
    y0 = min(min(oys) - 9, py - REC_R - 3); y1 = max(max(oys) + 9, py + REC_R + 3)
    if STRIP_TOP: y1 += 13; ly = max(oys) + 9 + 6.5     # KiCad top edge = high y in the plate frame
    else: y0 -= 13; ly = min(oys) - 9 - 6.5
    lx = (min(oxs) + max(oxs)) / 2
    side_txt = 'BOTTOM SIDE UP' if m else 'TOP SIDE UP'
    s = ['// %s assembly jig %s (%s) - generated by jig_gen.py from board.json; edit jig.json, not this file' % (B.get('name', ''), name, side_txt),
         '$fn=64;', 'T=%s; pocket=%s;' % (T, POCKET), 'difference(){',
         '  translate([%.3f,%.3f,0]) linear_extrude(T) offset(r=3) offset(delta=-3) square([%.3f,%.3f]);' % (x0, y0, x1 - x0, y1 - y0),
         '  // board pocket', '  translate([0,0,T-pocket]) linear_extrude(pocket+1) offset(r=%s) polygon([%s]);' % (CL, ','.join(f2(p) for p in ol)),
         '  // reliefs: depth below the pocket floor']
    through = []
    for q in rel:
        (ax, ay), (bx, by) = tf(q[0], q[1], m), tf(q[2], q[3], m)
        rx, ry, rw, rh = min(ax, bx), min(ay, by), abs(bx - ax), abs(by - ay)
        d = POCKET + q[4]
        if d > T - 1.2: through.append(q[5]); z, hgt = -1, T + 2
        else: z, hgt = T - d, d + 1
        s.append('  translate([%.3f,%.3f,%.2f]) cube([%.3f,%.3f,%.2f]); // %s' % (rx, ry, z, rw, rh, hgt, q[5]))
    for n in NOT:
        nx, ny = tf(n[0], n[1], m); s.append('  translate([%.3f,%.3f,T-%s]) cylinder(r=%s,h=%s); // finger notch' % (nx, ny, NOTCH_D, NOTCH_R, NOTCH_D + 1))
    s += ['  // cam recess + pivot hole',
          '  translate([%.3f,%.3f,T-%s]) cylinder(r=%s,h=%s);' % (px, py, REC_D, REC_R, REC_D + 1),
          '  translate([%.3f,%.3f,T-%s]) cylinder(d=%s,h=%s);' % (px, py, REC_D + HOLE_H, HOLE_D, HOLE_H + 1),
          '  // labels (engraved 0.6 mm, in the strip off the pocket)',
          '  translate([%.2f,%.2f,T-0.6]) linear_extrude(1) text("%s  %s",size=4.2,halign="center",valign="center",font="%s");' % (lx, ly + 2.4, name, side_txt, FONT),
          '  translate([%.2f,%.2f,T-0.6]) linear_extrude(1) text("%s  |  cam: turn CW to lock",size=2.8,halign="center",valign="center",font="%s");'
          % (lx, ly - 3.2, re.sub(r'[^A-Za-z0-9 ._-]', '', B.get('name', ''))[:28], FONT), '}']
    open(os.path.join(a.outdir, 'jig_%s.scad' % name), 'w').write('\n'.join(s) + '\n')
    # checks: floor left under the board, support along the edge
    g = 0.5; tot = sup = 0; e_tot = e_sup = 0
    def relieved(x, y): return any(q[0] <= x <= q[2] and q[1] <= y <= q[3] for q in rel)
    yy = BY0 + g / 2
    while yy < BY1:
        xx = BX0 + g / 2
        while xx < BX1:
            if inside(xx, yy, OL) and not any(math.hypot(xx - h[0], yy - h[1]) < h[2] for h in B['holes']):
                tot += 1; sup += not relieved(xx, yy)
            xx += g
        yy += g
    for i in range(len(OL)):
        x1_, y1_ = OL[i]; x2_, y2_ = OL[(i + 1) % len(OL)]; L = math.hypot(x2_ - x1_, y2_ - y1_)
        for k in range(int(L)):
            t = (k + 0.5) / L; ex, ey = x1_ + t * (x2_ - x1_), y1_ + t * (y2_ - y1_)
            ex += (BCX - ex) * 0.5 / max(1, math.hypot(BCX - ex, BCY - ey)); ey += (BCY - ey) * 0.5 / max(1, math.hypot(BCX - ex, BCY - ey))
            e_tot += 1; e_sup += not relieved(ex, ey)
    fl = sup / max(tot, 1); ed = e_sup / max(e_tot, 1)
    rep.append('jig %s (%s): plate %.1f x %.1f x %.1f mm, %d reliefs, deepest %.2f below the floor%s; floor under the board %.0f %%, '
               'edge support %.0f %%' % (name, side_txt.lower(), x1 - x0, y1 - y0, T, len(rel), deepest,
                                         (', through-cut: ' + ' '.join(through)) if through else '', 100 * fl, 100 * ed))
    bed = C.get('bed', [250, 210])                      # Prusa MK4S
    if not ((x1 - x0 <= bed[0] and y1 - y0 <= bed[1]) or (x1 - x0 <= bed[1] and y1 - y0 <= bed[0])):
        warn.append('jig %s: plate %.0f x %.0f mm does not fit the %d x %d mm bed' % (name, x1 - x0, y1 - y0, bed[0], bed[1]))
    if fl < 0.25: warn.append('jig %s: only %.0f %% of the board rests on the floor' % (name, 100 * fl))
    if ed < 0.35: warn.append('jig %s: only %.0f %% of the edge is supported; the board may tilt under the squeegee' % (name, 100 * ed))
    # SVG preview, top view of the plate (plate frame: y up -> SVG y = -y)
    sc = 4; W, Hs = (x1 - x0) * sc, (y1 - y0) * sc
    X = lambda x: (x - x0) * sc; Y = lambda y: (y1 - y) * sc
    v = ['<svg xmlns="http://www.w3.org/2000/svg" width="%.0f" height="%.0f" viewBox="0 0 %.0f %.0f" font-family="sans-serif">' % (W, Hs, W, Hs),
         '<rect width="100%" height="100%" rx="12" fill="#d9e1e8" stroke="#555"/>',
         '<polygon points="%s" fill="#f7f7f2" stroke="#222" stroke-width="1.5"/>' % ' '.join('%.1f,%.1f' % (X(p[0]), Y(p[1])) for p in ol)]
    for q in rel:
        (ax, ay), (bx, by) = tf(q[0], q[1], m), tf(q[2], q[3], m)
        shade = '#7a5' if q[4] <= FLAT + 0.01 else ('#c84' if q[5] not in through else '#a33')
        v.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" fill-opacity=".55"><title>%s %.1f</title></rect>'
                 % (X(min(ax, bx)), Y(max(ay, by)), abs(bx - ax) * sc, abs(by - ay) * sc, shade, q[5], q[4]))
    for n in NOT:
        nx, ny = tf(n[0], n[1], m); v.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#68a" fill-opacity=".45"/>' % (X(nx), Y(ny), NOTCH_R * sc))
    v.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#a6c" fill-opacity=".45"/><circle cx="%.1f" cy="%.1f" r="%.1f" fill="#333"/>'
             % (X(px), Y(py), REC_R * sc, X(px), Y(py), HOLE_D / 2 * sc))
    v.append('<text x="%.1f" y="%.1f" font-size="%.0f" text-anchor="middle" font-weight="bold">%s  %s</text>' % (X(lx), Y(ly + 1), 4.2 * sc, name, side_txt))
    v.append('<text x="10" y="%.0f" font-size="10">orange relief, red through-cut, green flat pad, blue notch, violet cam</text></svg>' % (Hs - 6))
    open(os.path.join(a.outdir, 'jig_%s.svg' % name), 'w').write('\n'.join(v))
def cam_profile(n=180):
    pts = []
    for i in range(n):
        t = 360 * i / n
        r = R0 + (R1 - R0) * t / 120 if t <= 120 else (R1 if t <= 150 else R1 - (R1 - R0) * (t - 150) / 210)
        aa = math.radians(-t); pts.append((r * math.cos(aa), r * math.sin(aa)))   # drawn at -theta: locks CW when installed pin-down
    return pts
open(os.path.join(a.outdir, 'cam.scad'), 'w').write('''// cam clamp: printed pin up, installed pin down; turn clockwise (seen from above) to lock
$fn=64;
difference(){
  union(){
    linear_extrude(%s) polygon([%s]);
    translate([0,0,%s]) cylinder(d=%s,h=%s);
    translate([0,0,%s]) cylinder(d1=%s,d2=%s,h=0.8);
  }
  // screwdriver / coin slot and lobe pointer on the face that is up when installed (z=0, printed on the bed)
  translate([-4.5,-0.6,-1]) cube([9,1.2,2.0]);
  translate([0,0,-1]) linear_extrude(1.6) rotate(-135) polygon([[%s,0],[%s,1.0],[%s,-1.0]]);
}
''' % (CAM_T, ','.join(f2(p) for p in cam_profile()), CAM_T, PIN_D, PIN_H, CAM_T, PIN_D + 1.6, PIN_D, R1 - 0.4, R1 - 2.4, R1 - 2.4))
rep += ['WARNING: ' + w for w in warn] or ['checks: no warnings']
open(os.path.join(a.outdir, 'jig_report.txt'), 'w').write('\n'.join(rep) + '\n'); print('\n'.join(rep))
