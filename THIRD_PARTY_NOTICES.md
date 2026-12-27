# Third-party notices

The licence of this repository's own content is in [LICENSE.md](LICENSE.md). The material below comes from elsewhere and keeps its own terms.

## Electric Symbols for Inkscape (Paderborn University, LEA)

| | |
| --- | --- |
| What is used | The outlines of eighteen circuit symbols: MOSFET with body diode, IGBT with diode, NPN transistor, thyristor, diode, Schottky diode, Zener diode, inductor, capacitor, resistor, fuse, source circle, two-winding transformer with polarity dots, operational amplifier, power ground, signal ground, chassis, protective earth |
| Where it lies here | `scripts/schematic_symbols.json`, and through it every schematic that `scripts/schematic_kit.py` draws under `assets/` |
| Source | "Electric Symbols for Inkscape", Paderborn University, Department of Power Electronics and Electrical Drives (LEA), <https://github.com/upb-lea/Inkscape_electric_Symbols> |
| Licence | Creative Commons CC0 1.0 Universal (public domain dedication), <https://creativecommons.org/publicdomain/zero/1.0/> |
| Copy read | `assets/master/Inkscape_Symbols_All.svg` in FulongLi/AIPE-Sketcher at commit `7e0539d68bff134b6f731efede46652e0966c9c9`, SHA-256 `4472eaa66f4f94ff2679b38ed994b345e428fad2817800545c0f7741805b4ab3`, read on 2026-12-25 |

The sheet's licence was not checked again at its source for this repository; it is recorded as AIPE Sketcher's own notice states it (confirmed there on 2026-10-20 from the upstream `LICENSE` file and from the declaration in the sheet's metadata). CC0 places no conditions on use, so this notice is a record of provenance and a courtesy credit.

`scripts/tools/extract_schematic_symbols.py` wrote the JSON file from the sheet: each symbol's strokes as absolute segments, moved to the symbol's reference point and scaled to the sheet's grid step. Nothing was redrawn. The arrowheads of the transistor symbols, which the sheet draws with a marker, are written as small filled triangles. The sheet itself is not in this repository.

## AIPE Sketcher

| | |
| --- | --- |
| What is used | The pin map of the symbols above (symbol ids, reference points and terminals, from `aipe_sketch/pins.py`), the source marks drawn over the plain circle (`aipe_sketch/parts.py`), and the layout rules of `docs/layout-rules.md`, which `scripts/schematic_kit.py` states and checks in its own code |
| Source | <https://github.com/FulongLi/AIPE-Sketcher> at commit `7e0539d68bff134b6f731efede46652e0966c9c9` |
| Licence | MIT License, Copyright (c) 2026 Fulong Li |

No code of AIPE Sketcher is copied: the kit is written for this repository's figure style and its two editions of every figure. AIPE Sketcher is not a dependency of the build; the figure scripts stay on the Python standard library.

The symbols the kit draws itself (the ideal switch, the marks of the DC, AC and current sources, the diamonds of the dependent sources, the signs of the operational amplifier, the terminal circle) and all block-diagram elements of `scripts/block_kit.py` are original to this repository.

The symbols added for single-line diagrams, machines and sources of energy (rotating machines, among them the machine with a wound rotor, the two- and three-winding transformers with their connection marks, busbar, circuit breaker closed and open, disconnector, series impedance, current transformer, converter, load, external grid, photovoltaic cell and module, battery, wind turbine, shaft) and all elements of the phasor diagrams of `scripts/phasor_kit.py` are original drawings of this repository, made of lines, circles and text to the common conventions of electrical drawings; nothing is traced or copied from a standard, a book, a tool or a website.

The names "AIPE", "AIPE Sketcher" and "AIPE Labs" are not licensed by any of the above.
