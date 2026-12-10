"""Via-in-pad check for checklist B8 (stencil reflow wicks paste down an open via hole).

Run with KiCad's python (needs pcbnew); it only reads the board.
  python via_in_pad.py board.kicad_pcb [--ring 0.2] [--out note.md]

Per via, against every SMD pad on a copper layer the via reaches:
  FAIL  the drill circle intersects the pad (any net): paste and solder go down the hole. Move the via or plug it.
  NOTE  the via ring comes within --ring mm of a pad of its own net (tented via, solder mask web may be thin).
The criterion is the drill circle, not the via centre: a "centre in pad" scan missed a drill 0.08 mm into C71.2 on
CD-PWR G7.1 (25 Nov 2026). Exit code 1 if any FAIL, else 0.
"""
import argparse, sys
import pcbnew

U = pcbnew.ToMM


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('board'); ap.add_argument('--ring', type=float, default=0.2); ap.add_argument('--out')
    a = ap.parse_args()
    b = pcbnew.LoadBoard(a.board)
    smd = [p for f in b.GetFootprints() for p in f.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD]
    fail, note, nvia = [], [], 0
    for t in b.GetTracks():
        if t.Type() != pcbnew.PCB_VIA_T: continue
        nvia += 1
        c = t.GetPosition(); hole = pcbnew.SHAPE_CIRCLE(c, int(t.GetDrill() / 2))
        for p in smd:
            L = pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
            if not t.IsOnLayer(L): continue
            row = (p.GetParentFootprint().GetReference() + '.' + p.GetNumber(), t.GetNetname(), p.GetNetname(),
                   round(U(c.x), 3), round(U(c.y), 3), round(U(t.GetDrill()), 2))
            if p.GetEffectiveShape(L).Collide(hole, 0): fail.append(row)
            elif p.GetNetname() == t.GetNetname() and t.GetEffectiveShape(L).Collide(p.GetEffectiveShape(L), pcbnew.FromMM(a.ring)):
                note.append(row)
    lines = ['# Via-in-pad check: %s' % a.board, '',
             'Vias: %d. FAIL (drill circle touches an SMD pad): %d. NOTE (own-net ring within %.2f mm of a pad): %d.'
             % (nvia, len(fail), a.ring, len(note)), '']
    for tag, rows in (('FAIL', fail), ('NOTE', note)):
        if not rows: continue
        lines += ['| %s | Pad | Via net | Pad net | Via x | Via y | Drill |' % tag, '|---|---|---|---|---|---|---|']
        lines += ['| %s | %s | %s | %s | %.3f | %.3f | %.2f |' % ((tag,) + r) for r in rows] + ['']
    text = '\n'.join(lines)
    print(text)
    if a.out: open(a.out, 'w', encoding='utf-8').write(text + '\n')
    sys.exit(1 if fail else 0)


if __name__ == '__main__':
    main()
