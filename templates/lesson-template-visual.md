# Lesson title (one line, no front matter)

> Module: `<module-id>` · <module name>, lesson N of M · Level: beginner | undergraduate | graduate · Suggested time: NN minutes · Lab: `labs/<domain>/<script>.py`

Two sentences: the engineering question this lesson answers and why it matters. No equations here.

## What you will be able to do

- one observable ability (compute, decide, predict, explain ...)
- a second one
- a third one at most

## The key picture

![What the figure shows, in one or two full sentences, for a reader who cannot see it](../../../assets/<domain>/<module>/<figure>.svg)

*Figure 1. One sentence that says what to look at.*

## First idea (four to six idea sections; the heading names the idea)

![Alternative text](../../../assets/<domain>/<module>/<figure>.svg)

*Figure 2. Caption.*

<!-- A circuit is drawn with scripts/schematic_kit.py and a block diagram with scripts/block_kit.py, never by hand
     (docs/curriculum-guide.md, "Schematics and block diagrams"). One figure of the lesson should be interactive where
     a quantity is worth exploring; its caption then ends: "On the AIPE website the <quantity> can be changed." -->

One idea, built around this one figure. Short paragraphs: three sentences at most. Define every symbol where it first appears. Display mathematics in kramdown/MathJax form, with `\lvert x \rvert` for an absolute value (a bare `|` inside mathematics is refused, because the website would read the line as a table row). A formula is set on one line and is not broken, so keep it narrower than a phone's line: one formula to a display, not several side by side, and a long one broken at a relation or an operator into two displays, the second beginning with `{}` and that sign (`tests/test_formula_widths.py` measures every formula):

$$
d = \frac{1 + m}{2}
$$

## Second idea

![Alternative text](../../../assets/<domain>/<module>/<figure>.svg)

*Figure 3. Caption.*

...

## Worked example

One example with real numbers and SI units, as numbered steps. Keep it to the numbers that carry the argument: 12 to 15, and never more than 15 (the build counts them, fractions and multiples written in words included); the lab prints the rest. A quantity the reader needs is given as a number with its unit, never paraphrased. Every number is printed by the lab with its default inputs and known to a test (`tests/test_<module>_lessons.py` formats the lab values and lists the givens); never type a result by hand. Mark assumed parameters as assumed. End with one line that says what kind of result this is, for example: "Model results with ideal switches, not measurements."

## Try it

```sh
python labs/<domain>/<script>.py
python labs/<domain>/<script>.py --one-parameter changed
```

What the script needs, what it compares itself with when an AIPE tool or a solver is installed, and that it says which part it skipped when they are not. One prediction to make before running.

## Check yourself

1. Five questions, conceptual and numerical.
2. ...
3. ...
4. ...
5. ...

<details><summary>Answers</summary>

1. Worked answers, one per question.
2. ...
3. ...
4. ...
5. ...

</details>

## Where AIPE uses this

The AIPE tool or data set that does this for real, with a link to its documentation at a release tag, and what the lab takes from it. Say plainly when no AIPE tool does it yet.

## Sources

Further reading; nothing below is reproduced here.

- Author, *Title*, edition, publisher, year: which part is relevant.
- MIT <number> — <official title> (<Term Year>), <official URL from references/mit-ocw-catalogue.json>

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [<title of the lesson before this one in curriculum/map.json>](<relative path>). Next: [<title of the lesson after it>](<relative path>).
