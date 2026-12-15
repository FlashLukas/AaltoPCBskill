# KiCad scripted flow: environment, placement, routing, checks

## Windows environment (owner's PC)

- KiCad 10: use its own Python (has `pcbnew`): `"C:\Program Files\KiCad\10.0\bin\python.exe"`;
  CLI `C:\Program Files\KiCad\10.0\bin\kicad-cli.exe` (scripts read `KICAD_CLI`).
- Long paths: OneDrive paths exceed 260 characters under `pcb\lib\...`. Map the project to a drive and work from it:
  `subst W: "<long path>\<project>"`. `subst` does not survive a reboot: check `subst` output at session start.
- `KICAD_FP=C:/Program Files/KiCad/10.0/share/kicad/footprints` for footprint-copying scripts.
- Freerouting 2.1.0: `%USERPROFILE%\tools\freerouting-2.1.0.jar`, Java 21 JRE under `%USERPROFILE%\tools\jre\`
  (`JAVA` env var). Full run ≈ 40 min: run in the background.
- Write scripts to a file and run the file; long heredocs piped into KiCad's Python hung in earlier sessions.
- Close KiCad before a script writes a board (a GUI saved rev D over rev E on close once).
- Fusion: Autodesk_Fusion connector, or the local MCP server `http://127.0.0.1:27182/mcp` through
  `cd-pwr\pcb\mech\fusion_mcp_client.py` (`list | script <file.py> [ro] | call <tool> <json>`). No Autodesk cloud saves
  without asking.

## pcbnew pitfalls

- Keep Python references to removed board items alive (`_ALIVE.append(items)`), or later SWIG lookups break.
- `via.GetWidth()` without a layer opens an invisible assert dialog: the script **hangs** with no output. Use
  `via.GetWidth(pcbnew.F_Cu)`. `PCB_VIA` is a subclass of `PCB_TRACK`, so `isinstance(x, PCB_TRACK)` lets vias into a loop over
  tracks; a loop that worked hangs once the board gets signal vias. Filter on `GetClass()` (YIG ring, 15 Dec 2026).
- A build that normally takes a minute and prints nothing for three is hung, not slow: stop it and look for the line above.
- One board per process: run each routing stage as its own process.
- New footprints need their library id set, or DRC reports library issues.
- Zone fill on a freshly built `BOARD()` can segfault: save, `LoadBoard()`, `BuildConnectivity()`, then fill.
- Don't `fp.Remove(item)` on library footprints before `FootprintSave`; move unwanted silk to F.Fab instead.
- Regenerating the schematic changes symbol UUIDs: re-link footprints (`link_from_sch.py`) after every schematic
  regeneration; footprint paths `/<sheet uuid>/<symbol uuid>` must match.
- 3D model paths: rewrite old `${KISYS3DMOD}/*.wrl` to KiCad 10 `.step` before a STEP export; custom models via
  `${KIPRJMOD}`.
- The `.kicad_dru` rule file is per board name: a work copy `gN.kicad_pcb` without `gN.kicad_dru` fills zones with the
  default clearance (76 false errors on CD-PWR G5, again on G7.1). Copy `.kicad_pro` and `.kicad_dru` beside every
  work copy **before** `LoadBoard()`: custom rules are read at load, so copying them after loading and before the
  refill does not help.
- The board stack-up descriptor is not wrapped in KiCad 10 python (`GetStackupDescriptor().GetList()` fails in 10.0.5).
  Read thickness and layers from the `(stackup ...)` block of the `.kicad_pcb` text instead.
- Check after a KiCad GUI save that net-class assignments survived.

## Placement (Phase 6)

- Amplifier-centred: each amplifier with its feedback and input network at its own pins, 100 nF at each supply pin,
  sensitive nodes short, signal flow readable. The owner rejected a shelf-packed grid for this reason. Detailed rules
  (summing node, TIA guard and plane cut-outs, in-amp RG/REF/input pair, RFI filter, decoupling, supply-line RC/ferrite
  filters, thermal EMF): `references/analog-layout.md`. Measure with `scripts/amp_layout_check.py` before routing
  (validated on CD-PWR G6: SUM 24.4 mm copper, INA821 inputs 8.9 / 8.4 mm, U8 DG412 decoupling 5.3–6.6 mm flagged).
- Mechanics drive the floorplan: power devices on the heatsink face, nothing near screws on the wrong potential,
  bottom parts low where the board sits near a wall, keep-outs under bodies above the board.
- Place by script per cluster, then measure and show: farthest part on each summing/sensitive node, each 100 nF to its
  pin, sensitive net lengths (CD-PWR rev E: SUM 24 mm, was 90 mm in rev D). Plot (`plot_png.py`): bottom bodies,
  screw circles, coloured ratsnest.
- Milled / hand-assembled 2-layer: all SMD and routing on the bottom, THT on top soldered from the bottom; top as a
  ground plane only where needed, stitched with few vias. Isolation barriers: separate pours, ≥ 1 mm gap, nothing
  crossing. ~7 mm copper keep-out around mounting holes. Rule-area keep-out under small IC bodies.
- Connector wire entries at the board edge; check the wire-entry side on the 3D model and on one real part. When a
  connector turns 180°, reverse its pin numbers in the generator so pads keep their nets.

## Routing (Phase 7)

- Simple boards: route by explicit coordinates in `routes.py` (deterministic, reviewable). About 50 connections took
  a handful of rebuilds. Print all pad positions first, draw the lines before the ground vias are placed, and let the via
  script keep clear of them. Use the true distance to each track: a bounding box around a slanted track on the bottom layer
  blocked good via places on the YIG ring board.
- Lines through a row of ground vias (shield wall, RF line): narrow them to 0.3 mm there and cross midway between two vias, then
  the row keeps its pitch.
- Dense boards: heavy-current copper by rule first (`powerbus()`: 3 mm buses, 2 mm stubs, vias per device; Kelvin
  `sense_lines()` as nested lanes, no vias), lock it, then Freerouting in stages (heavy connections, plane stitching
  vias for SMD pads on planes, then the rest), then post-route fixes (dangling ends, pours, thermal spokes, 3D models).
- Later revisions are incremental: `update_from_net.py` (scripted "update PCB from schematic"), `lock_state.py lock`,
  `ROUTE_STAGE=4` on open connections only (often twice), `lock_state.py restore`, `post_route.py`, last links with
  `astar_link.py`, rule file copy and refill, `link_from_sch.py`, `silk_clean.py`, DRC.
- Freerouting is not deterministic: keep the old board until a new one is better by the metric.
- Freerouting silently completes power connections with thin track (V− to three OPA549 at 0.5 mm when the 2 mm pass
  failed), boxes pads in, and routes sensitive lines badly. Always run the power-path and analog checks after a run.
- Escalation ladder for stuck routing: `references/agents.md`.

Freerouting rules (from CD-PWR logs and from nobkat/auto-pcb-skill, autonomous-circuit):
- Every run under the watchdog (`scripts/run_watched.py`, see `references/agents.md` "Long jobs"), on a work copy.
  CD-PWR-style `route.py` prints nothing while Freerouting runs (its output goes to `pcb/freerouting<N>.log`), so pass
  that log, or the watchdog kills a healthy run as stalled:
  `python <skill>/scripts/run_watched.py --runs pcb/runs --name g7-stage4-1 --cwd W:\pcb --env ROUTE_STAGE=4
   --progress-log freerouting3.log --lock W:\pcb\<work copy>.kicad_pcb --timeout 1800 --stall 600 --detach --
   <KiCad python> route.py <jar> 40 40`
- Give each run its own DSN/SES/log names (or folder): CD-PWR's `route.py` reuses `pcb/freerouting3.log` and the first
  G6 stage-4 log was overwritten.
- `kicad-cli` and pcbnew calls inside scripts get their own `timeout=`; a DRC of a work copy runs parity only if a
  schematic with the same name sits beside it, and a board saved without its `.kicad_pro` beside it falls back to
  Default-only net classes (DRC then checks the wrong rules).
- Short runs, not long ones. CD-PWR reached its best unrouted count at pass 3 of 350, 16 of 175 and 4 of 207: the rest
  was wasted. Use `-mp 40`–`60` and `--router.job_timeout` 8–10 min; if `passes_since_best` in the status grows past
  ~30, a second run with a different start (stage order, locked set, nudged part) beats a longer one. Freerouting
  writes the `.ses` only when it ends, so let its own job_timeout end it; the watchdog `--timeout` is the backstop
  (job_timeout + 5–10 min).
- Export the DSN without zones (unfilled zones act as obstacles; runs died at 34–40 unrouted elsewhere); pour after
  routing.
- Before each re-route, delete all unlocked tracks and vias of the nets being routed; lock what must stay.
- Fan out SMD pads on plane nets with a via before routing (CD-PWR stage 2 does this).
- Net-class clearance must be below the smallest pad gap of the parts on that class (0.5 mm pitch → 0.22 mm gap), or
  the router gives up on those pads without an error.
- Completion = the unrouted/`incomplete_count` in the log and 0 unconnected in KiCad DRC, never "no clearance errors".
- Keep the build script and the board's net classes in step: a class or pattern added on the board (or by a GUI save)
  and missing in `build_pcb.py` is lost at the next rebuild (CD-PWR G6: EN_VPL, QA_G). The release gate checks this.

## Checks (Phase 8)

| Check | Tool | Gate |
|---|---|---|
| DRC with parity | `kicad-cli pcb drc --severity-all --schematic-parity -o drc.rpt <board>` (rule file beside the board) | 0 errors, 0 unconnected, parity only listed items (e.g. mounting holes without symbols) |
| Narrow copper on heavy paths | `check_power_paths.py` (validate its "heavy pad" definition per board) | none below the net-class width |
| Sensitive nets | `review_analog.py`: copper per layer, vias, nearest aggressor on same and facing layer | within what the owner accepted; confirm surprising figures by hand |
| Ground robustness (2-layer) | delete top pour and vias on a copy, re-run DRC: islands depending on one via | every island ≥ 2 vias or a local cap return |
| Silk | `silk_clean.py`: ref next to its part, outside courtyards, nothing over edges or holes; connectors read "J4 POT" | DRC silk warnings 0 or listed |
| Renders | top, bottom mirrored, bottom x-ray, silk-only; `kicad-cli pcb render` | looked at, not just generated |
| STEP | export with every 3D model (home-made boxes for parts without one) | handed to the fit check |
