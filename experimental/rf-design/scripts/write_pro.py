"""Board rules: saved last, because pcbnew rewrites the project file with defaults."""
import json, os
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kicad", "YIG_Ising_RingRF.kicad_pro")
R = dict(min_through_hole_diameter=.25, min_via_diameter=.45, min_via_annular_width=.1, min_copper_edge_clearance=.25, min_text_height=.6, min_text_thickness=.08,
         min_clearance=.15, min_track_width=.2, min_hole_to_hole=.2, min_hole_clearance=.2)
d = json.load(open(P)) if os.path.exists(P) else {}
d.setdefault("meta", {"filename": os.path.basename(P), "version": 3}); d.setdefault("board", {}).setdefault("design_settings", {}).setdefault("rules", {}).update(R)
json.dump(d, open(P, "w"), indent=1)
