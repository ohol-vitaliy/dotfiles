---
name: kicad-pcb
description: Scripted KiCad 10 work through the AppImage - new projects with a generated schematic (also hierarchical sub-sheets and schematic notes), placement scripts, hand routing from a coordinate plan (hand.py), grid auto-routing that keeps existing tracks (pf.py), PNG previews, silkscreen reference and pin labels, zone fills, 4-to-2-layer conversion, panels with covers or several boards, keyholes and slots, custom footprints, DRC/ERC with schematic parity, PDF renders, and a safe copy into the project. Use when asked to create a KiCad project, edit a schematic or its notes, place, route or re-route a board, cut its layer count, change labels, holes, slots or outline, make covers or a panel, check or render a KiCad board, or review a PCB - also for one-line edits to project files.
---

# KiCad PCB (scripted)

Scripts are in `~/.claude/skills/kicad-pcb/scripts/` (called `$K` below). The table at the end says which scripts are generic and which hold example data. The example data comes from one board, called "the example board" below: a 30x50 mm IR remote with a PIC10F322, a TSSOP-16 shift register, 7 buttons, a CR2032 holder on B.Cu (net `2032`), a 5 mm LED in a top-edge slot and a programming header J4. Refs, nets and sizes in the examples are that board's; project names on the current machine are unrelated.

## Environment

Check the machine before the first kicad run. In brackets: what one machine had (KiCad 10.0.7 AppImage, 2 CPUs, 3.7 GB RAM, busybox userland).

- **KiCad install.** `command -v kicad kicad-cli`; also look in `~/.local/bin` and `~/Applications`. Version: `kicad kicad-cli version` (AppImage) or `kicad-cli version`. [AppImage at `~/.local/bin/kicad`; `~/.local/bin` was not always on PATH in Bash calls, so use the full path.]
- **AppImage:** the first argument selects the tool. The commands in this skill use this form:
  - `kicad kicad-cli ...`
  - `kicad python3.11 script.py` or `kicad python3.11 -c "..."` (pcbnew can only be imported here). [10.0.7 bundles python3.11 only; another version may bundle a different one.]
  - `kicad sh -c ...` does not work ("Unknown option 'c'"). Run shell-like steps through `kicad python3.11 -c` (os.listdir, shutil.copy).
- **Other installs** (distro package, Flatpak; not tried): use `kicad-cli` and the python in which `python3 -c "import pcbnew"` works, in place of `kicad kicad-cli` and `kicad python3.11`. check.sh and view.sh call `$HOME/.local/bin/kicad`; change that line for such an install.
- sexp.py, netls.py, crt.py and desc.py need only plain `python3`. [System python3 had no pcbnew.]
- **Library data.** AppImage: `os.environ['APPDIR'] + '/share/kicad/footprints/<Lib>.pretty'` and `.../share/kicad/symbols/<Lib>.kicad_symdir/<Sym>.kicad_sym` (KiCad 10 keeps one file per symbol). Other installs: `find / -type d -name Resistor_SMD.pretty 2>/dev/null`.
  - APPDIR and its mount (under `$TMPDIR`, e.g. `/tmp/.mount_kicadXXXX`) exist only while a kicad process runs. The same path comes back on each run, so it works as an argument to the next kicad process, but plain `ls`/`cat`/python3 on it fail once the process has exited.
  - To read library files with plain tools, copy them out first from inside `kicad python3.11 -c` (shutil.copy into `$S/fp/` or `$S/lib/`).
- **3D models:** look for a `3dmodels` dir next to `footprints`. [The AppImage had none, so nothing that needs STEP files worked.]
- The AppImage can be very slow under memory pressure (seen once: first pcbnew import over 5 min, then 13-60 s per run). Then plan and check in plain python3 on the board text (pads, courtyards, clearances) and run pcbnew only for the build steps.
- **Shell aliases:** `alias` lists them; Bash calls load them too. Always use `command cp -f`, `command ls`, `command rm`, `command free`. [`cp` = `cp -riv`, `ls` = `ls -XlhF --color=always`, `free` = `free -h --total`, `gs` = `git status`, rm prompts.]
- **Userland:** `command ls --version 2>&1 | head -1` names GNU coreutils; busybox rejects the option. [busybox: `ls --full-time`, not `--time-style`.]
- **Tools:** `sh -c 'for t in gs pdftoppm pdftotext mutool rsvg-convert magick convert openscad shellcheck; do command -v $t; done'` (in `sh -c`, so an alias such as `gs` = `git status` does not count as found) and `python3 -c "import numpy"`. [Only shellcheck was there.]
  - The Read tool shows a whole small PDF (including PDFs that web fetches saved); it can't select pages. For a zoomed look at copper, use png.py with a window.
- kicad python prints noise on stderr. Filter it with `2>&1 | grep -v -e Fontconfig -e 'memory leak' -e Debug`. A pipeline that ends in this grep exits 1 when the script printed nothing; that is not a failure.
- **CPU and RAM:** `nproc`, `command free -m`. Run at most one router job per CPU. [2 CPUs, 3.7 GB: at most 2 router jobs.]
- **/tmp:** `grep ' /tmp ' /proc/mounts` shows whether it is a tmpfs, which a reboot wipes (see the `$W` rule under Workflow). [tmpfs; the machine rebooted mid-session.]
- `pcb drc` on the live project file hung while KiCad had it open (.lck present). Run DRC/ERC on copies only.
- kicad-cli writes a `<name>.kicad_prl` next to the board it reads. That is one more reason never to point it at the project dir.
- AppImage: leave TMPDIR alone for kicad runs. With TMPDIR set to the scratchpad, the AppImage mounted there and ERC hung after printing its result until the timeout killed it (seen once). With the default TMPDIR, ERC took 46 s.
- A schematic netlist export once took more than 120 s; use `timeout 300` for kicad-cli calls.

## pcbnew quirks (KiCad 10)

| Problem | What to do |
|---|---|
| After `b.Remove(x)`, later footprints from `GetFootprints()` or `FootprintLoad` come back as untyped `SwigPyObject` ("not iterable") | Collect items in lists and do every `Remove` just before `Save` |
| Module-level `pcbnew.FootprintLoad` does not work | `IO = pcbnew.PCB_IO_KICAD_SEXPR(); IO.FootprintLoad(libdir + '/Lib.pretty', name)`. Load prototypes before `LoadBoard`; copy them with `pcbnew.FOOTPRINT(proto)` |
| `FOOTPRINT.GetFieldByName` does not exist | `HasField(name)`, `GetField(name)`, `GetFields()`. Built-in fields: `fp.GetField(pcbnew.FIELD_T_DESCRIPTION)`, `FIELD_T_DATASHEET` |
| A footprint not in the schematic (holes, slots) breaks parity | `fp.SetBoardOnly(True)` |
| Oval NPTH slot needed | MountingHole_2.1mm with `p.SetDrillShape(pcbnew.PAD_DRILL_SHAPE_OBLONG)`, `p.SetDrillSize(V(w, l))`, `p.SetSize(pcbnew.F_Cu, V(1, 1))`. Its round courtyard (r 2.35) hits neighbours: shrink the F.CrtYd circle with `g.SetEnd(g.GetCenter() + V(1.0, 0))` |
| Pad size and shape calls need a layer | `p.GetSize(layer)`, `p.GetShape(layer)`, `p.SetSize(pcbnew.F_Cu, v)` |
| Setting `m.m_Offset` (3D model) does not persist | After saving, patch `(xyz 0 0 0)` after the model line in the file text (ledmod.py) |
| A new footprint must link to its symbol | `fp.SetPath(pcbnew.KIID_PATH('/' + symbol_uuid))`, `SetSheetname('/')`, `SetSheetfile('x.kicad_sch')` (root sheet). Sub-sheet: see "New project and schematic" |
| Footprints added or replaced from the library have empty Description/Datasheet and no Sim.* fields: parity `footprint_symbol_field_mismatch` | Set Description and Datasheet from the symbol (FIELD_T_*), or run desc.py (example values). Copy other fields (for example Sim.Pins) from the old footprint |
| A switch or battery holder has two pads with the same number | `fp.SetDuplicatePadNumbersAreJumpers(True)`. The router then treats them as one group, so wiring one pad is enough |
| Scripted copies keep duplicate UUIDs | KiCad replaces them on the next save, so a board the user re-saved differs only in uuids (check with sem.py) |
| DRC names the wrong part ("Segment of D6", "J4" for J5) | Same cause: copies made with `FOOTPRINT(proto)` share the prototype's UUIDs. Find the real item by the coordinates in the report |
| A part is removed from the board | Also remove its symbol from the schematic copy (text edit), and its `lib_symbols` cache entry when no other symbol uses that lib_id, then run ERC |
| Zones are not filled by scripts; DRC after a move reports errors from stale fills | `pcbnew.ZONE_FILLER(b).Fill(b.Zones())` before Save, or `kicad kicad-cli pcb drc --refill-zones --save-board --output r.rpt b.kicad_pcb` (needs `b.kicad_pro` next to it). Refill after every move of parts, tracks or vias |
| `starved_thermal` on a corner THT pad (only one spoke fits) | Zone pad connection `pcbnew.ZONE_CONNECTION_FULL` |
| `starved_thermal` on an SMD pad in a GND pour | `pcbnew.ZONE_CONNECTION_THT_THERMAL`: SMD pads join solid, THT pads keep thermal reliefs. Suits hot-plate reflow; zones.py uses it |
| GND pour island shows as unconnected | island_removal_mode 0 drops pour islands cut off by B.Cu tracks or slots. Add a GND via that bridges into the main pour |
| Moving a footprint by script (D4 with patched 3D offset) or editing its courtyard gives `lib_footprint_mismatch` | The user ignores this warning. When a footprint must change shape, prefer a stock library footprint that fits (L1/L2 went to the Vishay IM-1 axial footprint) over editing one |
| A courtyard past the outer board edge is not checked | It is once a slot or keyhole sits there: J3/J4 courtyards stuck 0.17 mm into a new slot |
| Edge.Cuts arc | `s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_ARC); s.SetArcGeometry(start, mid, end)` |
| Shift a whole board section | `item.Move(V(dx, 0))` for footprints, tracks, zones and drawings selected by bounding box; move outline segment ends one by one |
| Text size on silk | Measure with `GetEffectiveTextShape()` or `GetBoundingBox()`. 0.8 mm text with 0.15 stroke spans about +-0.475 mm around its centre line; a 1x02 header's silk box reaches +-1.38..1.44 mm from the pin centre |

Rotation: a pad at local (x, y) on a footprint at angle t sits at `pos + (x cos t + y sin t, -x sin t + y cos t)`. So rot 90 maps (x, y) to (y, -x), rot 270 to (-y, x). The pad angle in the file is absolute. Field `SetTextAngleDegrees` is absolute too.

## Workflow

Variables: `P` = project dir, `W=~/claude-work/x` (durable work dir), `S` = scratchpad, `K=~/.claude/skills/kicad-pcb/scripts`, `x` = project name.

A reboot wipes /tmp when it is a tmpfs (see Environment), and the scratchpad with it: one project's build scripts and work boards were lost that way. Keep work copies and every script the task may need again (schematic generator, layout, board builder, silk FIX table, commit message) in `$W`, outside any repo; use `$S` and mktemp only for throwaway output (renders, reports, test runs).

1. **Work on copies.** `mkdir -p $W; command cp -f $P/*.kicad_pcb $P/*.kicad_sch $P/*.kicad_pro $W/`, plus `sym-lib-table`, `fp-lib-table` and `*.pretty` dirs if the project has them. Nothing goes into `$P` before step 9, not even a one-line label edit.
2. **Netlist.**
   - Export: `timeout 300 kicad kicad-cli sch export netlist --format kicadsexpr -o $W/net.net $W/x.kicad_sch`
   - List: `python3 $K/netls.py $W/net.net`
   - Schematic view: `kicad kicad-cli sch export pdf -o $W/sch.pdf $W/x.kicad_sch`, then Read the PDF. Check notes and labels for overlaps there.
3. **Schematic edits** are text edits on the `$W` copy (patterns: sch_edit.py, and "New project and schematic" below). Run ERC afterwards.
4. **Placement.**
   - Put OUTLINE and PLACE (ref -> x, y, angle) in placement.py.
   - Run `kicad python3.11 $K/prep.py $W/x.kicad_pcb $W/placed.kicad_pcb <footprint dir> $W/net.net $W/x.kicad_sch`.
   - Footprint dir (AppImage; other installs: see Environment): `$(kicad python3.11 -c "import os; print(os.environ['APPDIR'])" 2>/dev/null)/share/kicad/footprints`.
   - To try different button positions: `kicad python3.11 $K/swap.py placed.kicad_pcb sw_CFAEBDG.kicad_pcb CFAEBDG`.
   - Before routing, dump the real pad positions (pads.py) and compare them with the plan.
   - pads.py also lists unnumbered pads without a net (paste openings). Take copper sizes from the numbered pads only: an SHTC3 centre pad is 0.70 x 1.60 copper, its paste opening 0.50 x 1.40.
5. **Inspect placement.**
   - Render: `sh $K/view.sh b.kicad_pcb out.pdf [layers] [scale]`, then Read the PDF. Default layers: Cu, Edge, Fab, Courtyard. The scale argument did not zoom visibly in one session; use png.py with a window for detail.
   - Text dumps: `pads.py` (pads/nets), `python3 crt.py` (courtyard extents), `keepout.py b REF...` (footprint rule areas), `edges.py`.
6. **Route.** Hand-route first (hand.py, see "Hand routing" below), then let pf.py do what is left. pf.py keeps the hand tracks as fixed copper.
   - Router run, in the background: `timeout 1800 kicad python3.11 $K/pf.py $W/hand.kicad_pcb $W/routed.kicad_pcb $W/plan.py 30 2>&1 | grep -v -e Fontconfig -e 'memory leak' -e Debug > $W/routed.log`
   - A full-board run takes 5-7 min. With most nets hand-routed it is much faster.
   - What the router added: `kicad python3.11 $K/newtr.py $W/hand.kicad_pcb $W/routed.kicad_pcb` (per net: length, vias, segments).
   - Stats: `kicad python3.11 $K/qstat.py b` gives total length, vias, and the long nets.
   - Look at it: `kicad python3.11 $K/png.py b out.png x0 y0 x1 y1 [px/mm]`, then Read the PNG.
   - Fill the zones (see quirks) before DRC.
7. **Silkscreen and fields.**
   - `kicad python3.11 $K/silk.py $W/routed.kicad_pcb $W/final.kicad_pcb` (takes minutes; example board constants, see "Board constants"). `FIX` (ref -> (x, y, angle)) sets refs by hand: they are placed first and block the search for the TARGETS refs.
   - Dense boards: set every ref by hand. On a 32x22 mm board with 0402 + SOT-23 clusters between two DPAKs the greedy search found no spot for some refs and put others 4-8 mm from their part. What worked: dump pad and silk boxes of the area, place each ref next to its own pads at 0 or 90 deg (0.8 mm text spans about +-0.69 x (-0.51..+0.44) mm around its position for two characters (measured on "D3"); at 90 deg x spans pos-0.51..pos+0.44), then run DRC and fix what it reports.
   - `python3 $K/desc.py $W/final.kicad_pcb` (edits the copy in place; skips H* refs, so board-only holes and slots keep their empty Description).
8. **Check.**
   - `sh $K/check.sh $W/final.kicad_pcb $W/x.kicad_sch $W/x.kicad_pro`. It copies the board, the schematic, every other `*.kicad_sch` (sub-sheets), the lib tables and `*.pretty` dirs from the schematic's dir into a mktemp dir, then runs DRC with `--schematic-parity` (printing a summary by violation type) and ERC.
   - Target: 0 unconnected, 0 parity issues, only violations that were there before. `lib_footprint_mismatch` alone counts as clean.
   - Look at the render: `sh $K/view.sh $W/final.kicad_pcb $W/f.pdf F.Cu,B.Cu,Edge.Cuts,F.Silkscreen 3.6`. Or one side at a time with `F.Cu,Edge.Cuts,F.Fab` and `B.Cu,Edge.Cuts,B.Fab`.
   - Quick error-only DRC: `sh $K/qdrc.sh b.kicad_pcb x.kicad_pro` prints counts per violation type, the unconnected count and the first unconnected pairs with coordinates. By hand: `kicad kicad-cli pcb drc --severity-error --output r.rpt b.kicad_pcb`, with the project's `.kicad_pro` copied next to it as `b.kicad_pro`, because the design rules are stored there.
   - Silk over pads: `kicad python3.11 $K/silkchk.py b.kicad_pcb [F|B]`; a line with names after `pads:` or `silk:` is an overlap. Needed when the project sets the silk DRC rules to ignore: DRC then never reports them. It boxes the glyph outline; `GetBoundingBox()` is about 0.25 mm larger per side (measured on 0.8 mm refs).
   - THT connector and wire pads: GND square (`rect`), every other pad round (`circle`), see User rules. List each `thru_hole` pad's shape and net from the board text and fix any that differ.
   - Slots and keyholes: `kicad kicad-cli pcb export drill --format excellon --excellon-separate-th --excellon-oval-format route -o $T/ b.kicad_pcb`; the NPTH file shows routed slots as G00/M15/G01/M16.
9. **Copy into the project.**
   - `command ls -a $P | grep -i -e lck -e lock` must print nothing (lock files look like `~x.kicad_pro.lck`). If it does, KiCad has the project open: finish the work in `$W`, then ask the user to close KiCad without saving and to say when. Copy only after that.
   - The project file must be unchanged since your last copy: `cmp $W/<last copied>.kicad_pcb $P/x.kicad_pcb`. On the first copy, use `git -C $P diff --quiet -- x.kicad_pcb x.kicad_sch` instead. Check the schematics the same way.
   - If it differs, do not overwrite. Run `kicad python3.11 $K/sem.py $W/<last> $P/x.kicad_pcb` and compare uuid-stripped sorted text (`grep -v '(uuid "' f | sort`).
     - Only uuids changed (or KiCad cleared stale `drc_exclusions` in the .kicad_pro): keep the user's files and re-apply only your change.
     - The user edited the board in KiCad (seen once: R1 moved, tracks re-routed): from then on work on the user's file, not from your build scripts, and change only what was asked.
   - Copy with `command cp -f`, then `cmp`, then check.sh on the project files, then `git -C $P status --short .`
   - If `$P/production/` exists (Fabrication Toolkit output, `fabrication-toolkit-options.json`), it is now out of date: tell the user to export again before ordering.
   - Project kept as a zip (`x.zip` next to the other projects): the same `cmp` check on the zip against your last copied zip. Repack with python zipfile (ZIP_DEFLATED), same member order, then compare every member byte by byte with the old zip so only the intended files differ. Run check.sh on an extracted copy before copying.
10. **Git.** Claude never commits. Write the message to a file in `$W`, list what `git add -A` stages (mention unrelated modified files it would pick up), and hand over `! git add -A` and `! git commit -F <file>`.

Project PDFs: `pdfs/x.pdf` (schematic, all sheets) and `pdfs/x_pcb.pdf` (board), in a `pdfs/` dir next to the project dirs if the repo has one; follow the names already there. If the repo has a batch export script (look for `plot_all*.sh` next to the projects), use it, and read it first to see what it skips (existing PDFs, for example). By hand, export after the copy in step 9, from a mktemp copy of the project files (kicad-cli writes a `.kicad_prl` next to the files it reads):
```
D=$P/../pdfs; T=$(mktemp -d)
command cp -f $P/*.kicad_sch $P/x.kicad_pcb $P/x.kicad_pro $T/   # plus sym-lib-table, fp-lib-table, *.pretty if present
timeout 300 kicad kicad-cli sch export pdf -o $D/x.pdf $T/x.kicad_sch
timeout 300 kicad kicad-cli pcb export pdf --mode-multipage -l F.Cu,B.Cu,F.Silkscreen --cl Edge.Cuts --black-and-white --scale 4 -o $D/x_pcb.pdf $T/x.kicad_pcb
command rm -r $T
```
- The board PDF has one page per layer, each with the outline (`--cl` adds Edge.Cuts to every page).
- 4-layer boards: put `In1.Cu,In2.Cu` between F.Cu and B.Cu. Find them with `grep '"In[0-9]*\.Cu"' x.kicad_pcb` in the layers header.
- Bottom silk: add `B.Silkscreen` when `grep -q '(layer "B.SilkS"' x.kicad_pcb` finds any; it plots mirrored, as seen from the front.
- `--scale 0` fits the board to the page. A fixed scale: 2.5 for 60 x 70 mm, 4 for 32.5 x 21.65 mm.
- Read both PDFs afterwards: silk labels, notes and tables must not overlap.
- A batch script that skips existing PDFs: delete only the PDF that must change. After a schematic-only change, delete `x.pdf` and keep `x_pcb.pdf` (its cksum stayed the same).

Copy a project under a new name: in the new files, sed `"old.kicad_sch"` -> `"new.kicad_sch"` (sheetfile in the board), `(project "old"` -> `(project "new"` (schematic instances), and the file names in `.kicad_pro` and `.kicad_prl`. Then `grep` for leftovers of the old name and run check.sh. Create the new dir with `mkdir` (fails if it exists) and never touch the original project.
- Also rename project-named files (`old.kicad_sym`, `old.pretty`) after checking whether the lib tables reference them.
- Update revision text on both silk layers (`grep -n 'gr_text "' x.kicad_pcb`): one board had a second "V1 revN" block on B.Silkscreen.
- A repo's batch PDF script may take both zips and folders (read it); then the new project can be a folder even when the earlier revisions are zips.

## 4 layers to 2

Done once: a 20x40 mm board (TSSOP-20 MCU on F.Cu, LoRa module on B.Cu, headers and module kept in place).
1. `python3 $K/make2l.py old.kicad_pcb two_layer.kicad_pcb $W/base.kicad_pcb`. The `layers` block comes from any 2-layer board in the repo; the stackup goes, thickness becomes 1.6, every track, via, arc and zone (rule areas too) is deleted. Footprints stay. The `.kicad_pro` needed no change (`grep In1 x.kicad_pro` was empty).
2. Re-place with a MOVES script (moves.py pattern). Besides the parts the user fixed, keep sensors that may line up with enclosure holes, and say so in the report.
3. Hand-route everything (pf.py did not converge there, see pf.py router).
4. `kicad python3.11 $K/zones.py in.kicad_pcb out.kicad_pcb [net=GND]`: F.Cu and B.Cu pours 0.3 mm inside the board edge box, clearance 0.25, min width 0.2, thermal gap 0.25 / spoke 0.3, THT thermal, islands removed, filled. It adds zones and never replaces, so give it a board without zones.
5. Stitch: a GND via next to each F.Cu GND pad that its F pour fragment does not tie to the rest. `kicad python3.11 $K/frag.py b [net]` lists every fill fragment with the pads and vias it touches; a fragment with neither a via nor a THT pad is an island. `kicad python3.11 $K/zpt.py b F|B x,y ...` names the fragment under each point, to find where a pour got cut.
6. Result: 34 vias, 14 of them GND stitching (the 4-layer original had 31), 529 mm, DRC and parity clean.

## New project and schematic

New projects were made from scratch: a python3 generator (gen_sch.py) wrote the `.kicad_sch` text, and a pcbnew script (build.py) made the board from the netlist. Those scripts lived in scratchpads that are gone; rebuild them from these notes and keep them in `$W`.

Schematic text (KiCad 10, version 20260306):
- `lib_symbols`: copy symbol blocks from the `lib_symbols` of another schematic in the repo (`grep -l '(symbol "Device:R"' */*.kicad_sch`) or from the AppImage symbol files copied out to `$S/lib`. Rename the top symbol to `Lib:Name`. A symbol with `(extends ...)` needs its parent; check before copying.
- Each placed symbol carries `(instances (project "x" (path "/<root uuid>" (reference "R1") (unit 1))))`.
- `(justify center)` is invalid and makes the file fail to load ("Failed to load schematic"). For centred text leave justify out. Bisect by element type when a generated file does not load.
- Field angle and justify apply in the symbol's frame: on a symbol rotated 90/270 use field angle 90 for horizontal text.
- Pin positions: library (px, py) -> (px, -py), then rotate `x' = sx cos + sy sin, y' = -sx sin + sy cos`, then mirror: `(mirror x)` negates y', `(mirror y)` negates x' (rotation first, checked by netlist: a P-FET at rot 90 + mirror y got S left, D right, G down). Draw wires to these points and verify with the netlist (netls.py).
- A label anywhere on a wire segment joins that net, not only at the wire's end (checked by netlist). Pins touching the middle of a wire were not tested: split the wire at the pin.
- Power symbols (+BATT, GND) plus PWR_FLAG keep ERC at 0. Holes (H*): in_bom no, otherwise parity reports `footprint_symbol_mismatch` ("Exclude from bill of materials").
- The root uuid must match the `.kicad_pro`: `d['sheets'] = [[root, 'Root']]` and `d['schematic']['top_level_sheets'][0]['uuid'] = root`. Hard-code the root uuid in the generator; symbol uuids are new on each run, so rebuild the board's footprint paths after every regeneration.
- `json.dump` of the .kicad_pro drops the trailing newline; add it back.
- Libraries missing from the user's global tables (`~/.config/kicad/10.0/*-lib-table`; Sensor_Optical and OptoDevice were missing): add a project `sym-lib-table` / `fp-lib-table` with `${KICAD10_SYMBOL_DIR}Sensor_Optical.kicad_symdir` / `${KICAD10_FOOTPRINT_DIR}OptoDevice.pretty`.
- A circuit taken from the web (schematic image, Gerbers): verify the netlist against the source and say which connections were read from a picture. Once a coupled inductor's phasing was settled from the author's Gerbers.
- Notes are `(text "line\nline" (at x y 0) ...)` blocks; tables can be native KiCad tables (KiCad keeps bold cells on re-save). Keep them ASCII (uF, C, ||). Design caveats, value tables, fitting options and assembly hints go into these notes, not only into the chat reply.
  - 1.27 mm text runs about 2.09 mm per line (measured in the PDF). Leave about 7 mm between note blocks; when a block grows by a line, move the blocks below it.
  - A native table has no position of its own: every `(table_cell ...)` has its own `(at x y 0)`. To move a table, shift every cell's `at`.

Hierarchical sub-sheet:
- A `(sheet ...)` block in the root with instances path `/<root>` and page "2".
- Symbols in the sub-sheet use instance path `/<root>/<sheet uuid>`. The sub-sheet file has no sheet_instances.
- `.kicad_pro` "sheets" gets `[sheet_uuid, "Name"]`.
- Board footprints: `SetPath(KIID_PATH('/' + sheet_uuid + '/' + sym_uuid))`, `SetSheetname('/Name/')`, `SetSheetfile('sub.kicad_sch')`. Net names get the sheet prefix (`/Name/NET`).
- References must be unique across sheets: renumber before merging circuits.
- Disable a block but keep it in the schematic (for example an unused protection block): on its root `(sheet ...)` block set `(in_bom no) (on_board no) (dnp yes)`. The netlist export then leaves out all its parts, the board needs none of its footprints, parity and ERC stay 0, and the root page shows the sheet crossed out. Keep the refs of the other blocks unchanged.

Redraw a sheet without touching the board (the user found a sheet "hella confusing" and wanted it laid out like another one, board unchanged):
- Move the existing symbols by ref and keep every block, so symbol UUIDs, refs, values, footprints and pins stay. Never regenerate them: new symbol UUIDs break the board's footprint paths.
- Drop every wire, label and junction, then draw new ones to computed pin positions (sch_relayout.py: PLACE ref -> x, y, rot, mirror, ref/value offsets; build() draws the nets). Resistor pin 1 is the top end at rot 0; rotate 180 instead of swapping pins.
- Layout that read well: the power path along the top (IN -> pass FET -> fuses -> OUT), control parts below, a gate line under them, the LED chain at the right, the terminal bottom left.
- Check: ERC 0; export the netlist and compare it with the netlist the board was built from (net name -> sorted ref/pin list, and per component value, footprint and tstamps), which must be identical; then check.sh on the unchanged board (0 parity).

Board from scratch:
- Template: the header (general, layers, setup) of an existing project's `.kicad_pcb` up to the first footprint, plus `)`. The `.kicad_pro` comes from the same project (design rules: clearance 0.2, edge 0.5, track 0.2, via 0.6/0.3, min text 0.8, tented vias), with file name and root uuid changed and stale `drc_exclusions` cleared.
- Footprints from prototypes with ref, value, Description/Datasheet, path, sheet name/file and nets from the netlist (prep.py is the same pattern). Skip pads that are not in the netlist (NPTH pads have number "").
- Edge.Cuts outline, a B.Cu GND zone (clearance 0.3, min thickness 0.25, FULL connection), hand routes (hand.py), zone fill, check.sh.

Custom footprint (example: `LED_0805_5730`, one land for an 0805 or a 5730 LED): a project library `x.pretty/` with an fp-lib-table entry `(lib (name "x") (type "KiCad") (uri "${KIPRJMOD}/x.pretty") (options "") (descr ""))`. check.sh copies `*.pretty` dirs.

## pf.py router

`kicad python3.11 pf.py <unrouted.kicad_pcb> <out.kicad_pcb> <plan.py or module> [iters=30]`

- **Input:** tracks and vias already on the board inside the grid are kept as fixed copper. Each one becomes a connection point of its net, so a net only needs to reach its hand-routed part. Tracks outside the grid (for example on the covers) are ignored. Vias also block new vias within 0.6 mm.
- **Output:** one line per iteration (`iter N ... fails [...] overflow {...}`), then `saved <out> clean` or `NOT CLEAN`. The last iteration is saved either way.

Plan fields (a plain python module):

| Field | Meaning | Example board (plan5b.py) |
|---|---|---|
| WIDTHS | net -> track width in mm. Default 0.2; half-width must be <= 0.3. Follow the track width rule under "User rules" | GND 0.3, 2032 0.3, Net-(D4-K) 0.6 (the user later rejected the 0.6: use 0.3) |
| BCOST | B.Cu cost factor (default 1.6) | 1.6 |
| VIA | via cost (default 30) | 30 |
| ORDER | nets routed first, in this order. Other multi-pad nets follow | 7 shift-register Q nets, then LED, GND, power, MCU |
| RESERVE | `(layer 0=F 1=B, x0, y0, x1, y1)` regions closed to other nets, including their vias | `(0, 13.8, 12.5, 16.2, 39.7)` |
| BLOCK | net -> list of `(x0, y0, x1, y1)` areas that net may not enter (both layers) | plan6.py: cluster nets kept out of the left side and the H2 corner |
| RESERVE_NETS | the only nets allowed in RESERVE | the Q nets |

How it works:
- PathFinder-style negotiated congestion on a 0.1 mm grid with 2 layers.
  - Every iteration re-routes all nets.
  - Overlap cost starts at 0.5 and grows x1.5 per iteration; overflow cells get +0.3 history.
- A* moves in 8 directions with turn penalties 3/10/40 (45/90/135 deg).
  - A via needs both layers free at the 0.3 class.
  - No vias in novia cells: within 0.45 mm of SMD pads, in rule areas, or in the battery circle.
  - No via within 0.9 mm of the net's own vias.
- Pads are grouped per (ref, number) when duplicate pads are jumpers, otherwise per pad.
  - The tree grows nearest-first from the root group.
  - The root is the first group with a cell the net owns at its width class. Fix for a TSSOP 0.65 mm pad, which has no free 0.3 mm cell.
  - Groups that fail are retried after each success.
  - Empty groups are dropped and groups that share cells (a pad and the fixed track on it) are merged.
- Board and footprint rule areas (no tracks / no vias) are used by their bounding box.
- The grid border counts as a board edge (edge clearance applies). On a panel the outline continues past the main board through the bridges, so without this the router used the bridge area next to the slot.
- route.py `outline_points()` skips Edge.Cuts circles (the cover button holes); otherwise the outline does not close ("open outline").
- New vias are 0.6/0.3 mm.

Board constants to edit for a new board:

| Where | Example board value | Meaning |
|---|---|---|
| route.py `G, NX, NY` | 0.1, 301, 501 | grid covers 0..30 x 0..50 mm |
| route.py `CLR, EDGE, M, HS` | 0.2, 0.5, 0.075, (0.1, 0.15, 0.3) | clearance, edge clearance, margin, half-width classes |
| route.py `HOLE_KEEP` | 3.05 | keepout radius around `H*` footprints |
| route.py `BAT_C, BAT_R` | (15, 25), 10.7 | B.Cu circle: only GND, no vias |
| pf.py `setup()` interior skip | `2 < x < 28 and 2 < y < 48` minus corners, chamfer `x + y < 9`, LED slot `10 < x < 20 and y < 9` | cells assumed far from every edge. Must exclude every edge feature, or tracks end up in the edge clearance (happened at the LED slot) |
| pf.py hole filter | `0 < cx < 30 and 0 < cy < 50` | only holes on the board get keepouts |
| moves.py `XMAX`, MOVES | 30.5, the example board's final placement | tracks left of XMAX are deleted (main board only, not the covers) |
| silk.py `W, H`, skip box, TARGETS | 601x1001 at 0.05 mm, `11 < x < 19 and y < 8` | label grid, the same edge rule, which refs get moved |

On the 4-to-2-layer board (20x40 mm, TSSOP-20 MCU) pf.py did not converge: after 30 iterations (8 min) LINE still failed and 4 nets overflowed. Hand-route such boards from the start.

Debug a blocked net: `r = PF(b, {}, outline_points(b), 1.2, 20); r.setup()`, then print `r.fixed[layer][hidx(hw)]` around the pad (0 = free, -1 = blocked, n = net id) and `r.pads[name]`.

## Hand routing (hand.py)

Hand-route the structural nets and every dense cluster. The grid router makes staircase paths and stray vias there, even with BLOCK areas. Every board finished so far was fully hand-routed, with DRC 0 unconnected and no pf.py run.

`kicad python3.11 $K/hand.py <in.kicad_pcb> <out.kicad_pcb> <plan.py>`

Plan: a list `R` of entries.

| Entry | Meaning |
|---|---|
| `('t', net, 'F' or 'B', width, [(x, y), ...])` | polyline of tracks |
| `('v', net, x, y)` or `('v', net, x, y, dia, drill)` | via, default 0.6/0.3 mm |

On a panel, write each board's plan in local coordinates and add the board's x offset when building `R`.

Steps:
1. Re-place and strip: moves.py (MOVES ref -> x, y, angle) moves parts and deletes every track with x < XMAX, so the main board has no copper and the covers keep theirs.
   `kicad python3.11 $K/moves.py $W/base.kicad_pcb $W/placed.kicad_pcb`
2. Pad coordinates: `kicad python3.11 $K/pads.py $W/placed.kicad_pcb | grep -A8 '^U2 '`.
3. Write the plan, apply it with hand.py.
4. Courtyards: `python3 $K/crt.py` (front and back parts may overlap each other, for example everything over BT1).
5. Fill zones, then DRC: check.sh. The unconnected count lists what is still open.
6. Optional: pf.py for the rest (it keeps the hand tracks).
7. Look at it with png.py: F.Cu red, B.Cu blue, pads green, vias black rings, drill holes grey. 20-40 px/mm over a 20 mm square takes about 10 s; a whole 30x50 mm board at 16 px/mm is fine. Only Edge.Cuts segments are drawn (no arcs).

How to plan (what worked on the example board):
- Check every clearance by arithmetic before writing a point. Edge to edge must be >= 0.2 mm (exactly 0.200 passed DRC): centre distance minus the track half-widths and the pad half-sizes. DRC catches what was missed.
- Start and end tracks at pad centres, not at pad edges.
- Track widths: one width per net, from the rule under "User rules". Mixed widths on one net were called "questionable and not consistent".
- GND as a B.Cu pour with a via next to each F.Cu GND pad worked on two later boards (the user did not ask to change it; the example board itself has GND tracks). Watch for pour islands.
- Pour gaps: a pour passes between two items only if gap - 2 x zone clearance >= zone min width (clearance 0.25, min width 0.2: a 0.7 mm gap). A via 0.6 mm from a track cut a B.Cu pour in two; moving the track bend 0.4 mm away fixed it. On one board the fill also stayed 0.5 mm from the board edge (cause not checked; the board's copper-edge rule was 0), so THT header pads near the edge block it there.
- THT pads change layers for free: a B.Cu track that ends in a THT pad joins the F.Cu tracks there without a via (three nets on one board).
- Lanes that leave from under an IC body to vias need >= 0.6 mm pitch: a 0.2 mm track clears a 0.6 mm via by 0.2 only at 0.1 + 0.2 + 0.3. Parallel lanes that all turn the same way: the inner lane turns first, or they cross.
- Use large pads as hubs. A track or via that ends inside a pad is connected.
  - The battery GND pad (B.Cu, d17.8) is the GND hub. A straight B.Cu spine runs from it into the cluster, with one via per enclosed GND pad.
  - The battery + tab (B.Cu) is the 2032 hub. U2.16 has a via straight into it, and J4.6 reaches it with one B.Cu track.
- Route under IC bodies on F.Cu. TSSOP-16 leaves about 4 mm between its pad rows: the example board runs 2032 (pin 16 to pin 10), GND (pin 8 out to a via) and RA3 there. SOT-23-6 leaves 0.96 mm between its rows, enough for one 0.3 mm track. 12x12 switch bodies (PTS125) also have room underneath for several tracks.
- Vias are tented (board setup), so vias under parts and labels are fine.
- **Order of connector pins.** Walk around the cluster counter-clockwise from the header, and list the header pins from right to left. If the two orders match, every link runs side by side; if they are reversed, every link crosses every other. On the example board, J4 was reversed. Rotating J4 by 180 deg (same pad positions, pin 1 at the other end) fixed the bottom area. That changes how the flash clip goes on, so tell the user.
- Cross on the other layer: parallel B.Cu lanes (0.45 mm pitch for 0.2 mm tracks) pass under single F.Cu tracks.
- A net that is boxed in on one layer needs a via. Example: GND between the RC parts, boxed in by SER and RA0. Put the via where B.Cu is free and join a B.Cu spine.
- Turn parts so the needed pad faces its route (C11 was turned 180 deg so its GND pad sits next to the spine via).
- Long nets that cut through a crowded area can go around the board edge instead. On the example board, QC (F.Cu) and QE (B.Cu) run along the bottom edge under J4 and up the right edge.
- Use 45-degree corners and keep parallel lanes at a fixed pitch. Where a lane passes a keepout circle (HOLE_KEEP r3.05 around the mounting holes), follow its edge with a 45-degree segment.
- Keep the function-to-switch mapping (and so the firmware) when buttons move; say so in the report.
- Labels: in a dense cluster the greedy silk.py pushes labels 3-4 mm away from their parts. On the example board the six cluster labels were placed by hand; use silk.py `FIX` for that.

## Panels, covers, keyholes

Covers (covers.py):
- The main board stays at x 0. The outline (chamfer, corners, LED slot) is copied to x+PITCH (front cover) and x+2*PITCH (back cover).
- Between the boards, the vertical edges are replaced by 2 mm NPTH oval slots (MountingHole_2.1mm, drill 2 x SLOT_L) in the 2 mm gaps.
  - Short lines at y J0/J1 close the outline.
  - That leaves bridges between the slot ends and the corner arcs. The user asked for bigger bridges than the 2.5 mm covers.py gives: one panel went to 5 mm (slots 76.5 -> 71.5 mm). Start with about 5 mm.
- Covers get the same M3 holes (MountingHole_3.2mm_M3_DIN965, SetBoardOnly, refs hidden) and nothing else.
  - The front cover also gets BTN_D Edge.Cuts circles over each SWn and F.Silkscreen labels LBL_DY above them. For 12x12 buttons with caps: 13 mm holes, labels 8 mm above the hole centre, size 1.5. Cyrillic label text renders fine.
- Run it on the single routed board (it needs H1-H4; on the example board it also removes H5). Never run it on a board that is already a panel. A 12x12-button board needed a sed copy with PITCH 33.5 / W 31.5 / J0, J1 5 / 86.5 / BTN_D 13 / LBL_DY -8.
- Verify:
  - `kicad python3.11 $K/slots.py panel.kicad_pcb`
  - the drill export from step 8: the NPTH file must show the 2.000 tool with routed slots at the slot x positions.

Several boards on one panel (a main board + 2 small converter boards):
- One project, the extra circuits on a sub-sheet, the boards side by side at x offsets, one GND zone per board (separate GND nets), refs renumbered.
- The user later wanted the panel not to look split: no slots, mouse bites or V-cuts. The boards sit in one rectangle with copper-free gaps where the user cuts. The example board's covers were removed the same way.
- Mounting holes were replaced by keyholes (Edge.Cuts cutouts) in the gaps: M2, a 2.2 mm slot over a 4.5 mm head hole, centres 5 mm apart, total 8.35 mm tall, centred vertically. Each keyhole sits whole in its gap, at least 0.5 mm from every pour and clear of every courtyard; also check that a screw head (about 4 mm) sliding along the slot clears tall parts (C2, header plastic).
- When something does not fit (a keyhole, a hole, a bigger land), the user prefers shifting the whole board section over squeezing parts or shrinking holes ("just shift the whole right board to make the place").

## Routing quality lessons

- With poor placement the grid router makes long loops. The user called the final result "still bad looking and convoluted", even though it had 524 mm of track, 28 vias and 0 unconnected.
- Shorten nets with placement first, and measure with qstat.py.
- Plan the structural nets before auto-routing local ones:
  - wiring channels
  - one layer per direction
  - battery keepout (non-GND nets off B.Cu under the cell)
  - mounting-hole courtyards
- If parts may be swapped (buttons), screen the permutations with a cheap estimate and route only the best few. That took the example board from 517 to 497 mm and removed a net that wrapped around a corner.
- A reserved center channel (RESERVE) helped only together with a good permutation.
- Each new edge feature (slot, notch) needs the interior skip boxes in pf.py and silk.py updated.
- What finally fixed "convoluted": hand routing (see Hand routing). In the auto-routed version the U2/U5/J4 cluster was the mess. Hand-routing everything gave 24 vias (was 28), 636 mm (was 527; about 127 mm of that is the QC/QE edge runs), straight lanes and DRC clean. Judge neatness from a png.py picture, not from the numbers.
- Tightening pf.py (BLOCK areas, hand-routed neighbours kept fixed) still produced staircases and vias next to pads in the cluster. Use pf.py for leftovers in open areas only.
- A 12x12-button board (7 buttons, 2 columns): all 7 button nets on F.Cu with no vias, pull-down resistors in 2 mm strips along both side edges, their common net on B.Cu down each edge: 21 vias, about 571 mm.

## User rules

- The user runs DRC. Reviews should go beyond DRC: current capacity, FET gate drive, circuit logic, mechanical clearances, silk and polarity, assembly.
- Via-in-pad is not a finding. Report only concrete faults, never speculative or debatable items, and keep the list short.
- Track widths: as few classes as possible, one width per net. 0.2 mm for signals, 0.3 mm for power, GND and LED current paths, unless a calculated current needs more. The user saw "no reason to use 0.6 for led".
- Silkscreen: no reference text for holes and pin/wire pads (H*, J*); refs only for parts that get placed. Put function labels next to connector pins (BAT+, BAT-, PIR+, OUT, LED+ ...), F.Silkscreen text 0.8 mm / 0.15.
- Through-hole connector and wire pads: the GND pad is square (`rect`), every other pad round (`circle`). Library footprints often make pin 1 `roundrect` or `rect`, whatever its net, so check each THT pad after placing.
  - Text edit on the board: `(pad "N" thru_hole <shape>` -> `rect` or `circle`, and drop the `(roundrect_rratio ...)` line. Then refill the zones, because a square pad needs more pour clearance at its corners.
  - DRC then reports `lib_footprint_mismatch` on those footprints; the user ignores it.
  - Done once with a small python3 regex script on the two terminal blocks of a protection board (6 pads).
- Boards with several independent blocks: put a block name on F.Silkscreen inside each block (for example DIODE, OVP). 1.0 mm text with a 0.2 mm stroke reads as a name, not as a pin label.
- SMD parts on F.Cu (hot-plate reflow); only big hand-solderable parts on B.Cu. The user hand-solders 0402: never upsize passives for soldering.
- Fab limits seen so far: one panel had to fit 100 x 100 mm (main board + both covers); a 3-board panel had to look like one board.
- Design notes, value tables and fitting options go into the schematic notes.
- "Split like <an existing project with covers or extra boards>" means extra boards on the same project's panel with their circuit on a sub-sheet, not a new project (a separately made project once had to be merged back).
- Read the memory notes of the current repo, if any: PCB review scope, review items already rejected, soldering and layout preferences.
- Reports go to the terminal as text.
- No commits by Claude (see step 10).

## Scripts

Run with `kicad python3.11` unless marked `python3` or `sh`.

| Script | Kind | Purpose |
|---|---|---|
| pf.py | generic engine | negotiated-congestion router (above); keeps existing tracks as fixed copper |
| hand.py | generic | applies a hand-route plan (tracks and vias): `hand.py in out plan.py` |
| png.py | generic | PNG preview of copper, pads, vias, drills in a window: `png.py board out.png x0 y0 x1 y1 [px/mm]` |
| newtr.py | generic | tracks and vias in board 2 that board 1 lacks, per net with length and via count |
| route.py | generic engine, example constants | grid constants, Shape/rect, `outline_points()`, Router (`inside`/`edge_dist` used by pf.py and silk.py; its own main is the older sequential router) |
| check.sh (sh) | generic | DRC + parity + ERC on mktemp copies: `check.sh board sch pro`; also copies sub-sheets, lib tables and `*.pretty` from the schematic's dir |
| view.sh (sh) | generic | layers to PDF: `view.sh board out.pdf [layers] [scale]` |
| sem.py | generic | semantic diff of two boards (footprints, ref text, tracks, drawings, zones) |
| pads.py | generic | footprints with pad positions, nets, sizes |
| edges.py | generic | Edge.Cuts shapes and footprint positions |
| slots.py | generic | oval/NPTH pads, footprint edge cuts, rule areas |
| keepout.py | generic | rule-area outlines of the named refs, relative to the footprint |
| netdump.py | generic | track segments and vias of the named nets |
| qstat.py | generic | total track length, vias, long nets |
| netls.py (python3) | generic | components and nets from a kicadsexpr netlist |
| crt.py (python3) | generic | courtyard extents per footprint from the board text |
| make2l.py (python3) | generic | 4 to 2 layers: `make2l.py board two_layer_template out`; layers from the template, stackup dropped, thickness 1.6, all tracks, vias, arcs and zones removed |
| zones.py | generic | filled F.Cu + B.Cu pour on a net: `zones.py in out [net=GND]`; adds, never replaces |
| frag.py | generic | fill fragments of a net's pours with the pads and vias each touches: `frag.py board [net=GND]` |
| zpt.py | generic | fill fragment under each point: `zpt.py board B x,y ...` (layer F or B) |
| silkchk.py | generic | silk text glyph boxes against pads and other text: `silkchk.py board [B]` (default F) |
| qdrc.sh (sh) | generic | error-only DRC on a mktemp copy: `qdrc.sh board pro`; counts by type, unconnected count and pairs |
| sexp.py | generic module | s-expression parse/find/one |
| placement.py | example module | OUTLINE (chamfer, R3 corners) and PLACE |
| prep.py | example | adds R21-R27/R1/D1, sets nets from the netlist, applies placement and outline, drops D9-D12 |
| swap.py | example | button permutation (slots A-G) for SW1-SW7 and R21-R27 |
| plan5b.py, plan5c.py | example plans | 5b produced the earlier auto-routed board; 5c is the variant with lower via cost |
| moves.py | example | final placement moves (MOVES) and deletes main-board tracks (x < XMAX) |
| hplan.py | example hand plan | every route of the final board (hand.py input) |
| plan6.py | example plan | pf.py plan with BLOCK, used on top of a partial hand route |
| silk.py | example constants | moves reference labels to the nearest free spot at 0/90 deg; FIX places refs by hand |
| desc.py (python3) | example | fills empty Description fields (D -> LED, else Resistor); skips H* refs |
| ledmod.py | example | swaps D4 for a horizontal 5 mm LED in a top-edge slot, moves H3/H4, patches the 3D offset |
| covers.py | example | panel with front/back covers, button holes and labels |
| sch_edit.py (python3) | example | schematic text edit: drops BAT54C parts, adds R symbols, labels, wires |
| sch_relayout.py (python3) | generic engine, example data | redraws a sheet: moves symbols by ref (UUIDs kept), drops and redraws wires, labels, junctions from computed pins: `sch_relayout.py in.kicad_sch out.kicad_sch`; PLACE and build() hold an OVP sheet (P-FET, 4 fuses, TL431) |

Not in the skill (they lived in session scratchpads that are gone): the schematic generator and board builder for new projects, a plain-python placement/route checker with PDF output (written when the AppImage was slow), a greedy silk placer with fixed positions, and the keyhole/section-shift scripts. The notes above describe what they did.
