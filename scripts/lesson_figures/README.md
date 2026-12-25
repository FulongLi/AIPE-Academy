# Figure modules

One Python module per lesson, found by `scripts/build_lesson_figures.py` by its place. What a module holds is said in
`scripts/figure_tools.py`; how its figures are drawn, in `docs/curriculum-guide.md`. A module name begins with a
lower-case letter and says its lesson (`m1_averaging.py`); its figures go to a folder under `assets/` that no older
`build_*_figures.py` script writes.
