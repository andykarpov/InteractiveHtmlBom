# FPGA continuity maps

Highlight in the ibom page (and draw as PNG) the pads to probe after soldering an FPGA in a BGA
package by hand: the far ends of all its signal nets. Multimeter in diode mode, the red probe on
ground, the black one on each marked pad: about the same reading everywhere is good, 0 is a short
to ground, nothing means that the ball has not seated.

The plugin of this fork reads the pads from the `HighlightPins` field of a part (pad numbers
separated by commas, for example `1,3,A5`) in the PCB file.

```
T=tools/continuity-map
$T/pins.py board.kicad_pcb pins.json            # which pads: see the rule in pins.py
$T/insert_fields.py project_dir pins.json       # the fields into .kicad_sch and .kicad_pcb
INTERACTIVE_HTML_BOM_NO_DISPLAY=1 python3 InteractiveHtmlBom/generate_interactive_bom.py \
    project_dir/board.kicad_pcb --no-browser --dest-dir out --name-format board-ibom
$T/check_ibom.js out/board-ibom.html pins.json  # all of them lit, nothing else
$T/render_map.js out/board-ibom.html F top-map.png
$T/render_map.js out/board-ibom.html B bottom-map.png
```

For an old revision out of the git history: `pins.py old.kicad_pcb pins.json --write-pcb new.kicad_pcb`
and make the ibom page from the new file, the sources stay as they are.

Needed: Python with the `pcbnew` module of KiCad, Node.js, Google Chrome (only `render_map.js`).
The FPGA is found by its value (`XC6S...`). Fonts of the board that are not installed are
replaced in the page and in the PNG (the Karabas-MegaBuzz boards use "C64 Pro").

Options used for the boards so far (all the others: none):

| Board | Options of `pins.py` |
| --- | --- |
| Karabas Mini rev.G, G1, G2, G3 | `--add R14.1` (CONF_PRG_B) |
| Karabas-MegaBuzz revA3 | `--from-fields` (the set was picked by hand) |
