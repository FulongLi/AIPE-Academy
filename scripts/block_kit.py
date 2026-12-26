"""Block diagrams for lesson figures: one forward path, feedback below it, blocks of even size.

Every control diagram of a lesson is drawn through this module, never by hand-placed boxes and lines. A figure
script names the elements of the forward path in order and says where the feedback returns; the kit sets the sizes,
spaces the elements evenly, draws the arrows and refuses a diagram that does not fit or that breaks a rule.

    bd = BlockDiagram(fig, y=70)
    bd.signal(sym("i", "d", "*"))                      # the name of the arrow that enters
    e = bd.sum(below=MINUS)
    bd.block("PI", sym("K", "p", ", ") + sym("K", "i"))
    bd.block("1/(R + sL)", T("plant", "..."))
    bd.signal(sym("i", "d"))                           # the name of the arrow that leaves
    bd.feedback(to=e, label=T("sampled once per switching period", "..."))
    bd.draw()

Rules, which hold by construction or are checked:

    forward path   on one line, left to right; the reader follows the signal as a sentence. In the narrow edition
                   a path too long for the width of a phone runs top to bottom instead, with the feedback at its left
    feedback       leaves at a dot on the forward line, returns below it and enters a summing junction from below;
                   a second loop returns one level lower, so that no line crosses another. A short local return
                   round one or two blocks (level 0: an anti-windup path) runs above the line and enters from above
    groups         a dashed outline with a name round neighbouring elements of the forward path ("digital controller")
    blocks         one height for all; one width for all where the line has room, otherwise each as wide as its
                   text needs, in steps; two lines of text at most, or a glyph and one line
    spacing        the same distance between all elements of the forward path
    arrows         end at the edge of what they enter; none crosses a block; signs stand outside the junction,
                   beside the arrow they belong to
    signal names   above their arrow, never on it
    two channels   a second forward path under the first (`channel()`), in the same columns: the d and the q axis of
                   a current controller. The upper channel returns above its line, the lower below, so that the room
                   between them is free for the links from one channel to a summing junction of the other (`link`);
                   a block that both pass (`share`) is drawn once, across both lines. A link runs at right angles,
                   on a lane of its own, and is refused where it would cross such a block

Glyphs stand for what a formula would not say at a glance: saturation, PWM, sampler, hold, delay, a comparator, a
droop, a rate limit, a curve with a maximum, an integrator, a dead band. The CC0 symbol sheet the schematic kit uses
has only four signal symbols (a divider, a limiter and two look-up tables); the limiter is the model of the
saturation glyph here, everything else is this module's own drawing.

House style: ink lines, neutral blocks, one accent for the block the figure is about. See scripts/figure_style.py.
"""
from __future__ import annotations

import figure_style as lib
from figure_style import WIDTH, Figure, n, plain_length, size, units

MINUS = "\u2212"
GLYPHS = ("saturation", "pwm", "sampler", "hold", "delay", "comparator", "droop", "rate", "curve", "integrator", "deadband")
GLYPH_HALF = {"comparator": 8.0, "integrator": 8.0}  # half the height of a glyph in units; 6 where nothing is said
# Width of a character in em, by class: a block is sized to its text, so the estimate is finer than the one used for
# wrapping prose. It errs on the wide side; the padding of a block takes up what a fallback font adds.
NARROW, WIDE = set("ijlI.,:;'!|()[]/ \u00b7"), set("mwMW@%\u2248")


def text_width(markup: str, kind: str = "text") -> float:
    def em(ch: str) -> float:
        if ord(ch) > 0x2E7F:
            return 1.0
        if ch in NARROW:
            return 0.32
        if ch in WIDE:
            return 0.88
        return 0.68 if ch.isupper() else 0.6 if ch.isdigit() else 0.57

    return sum(em(ch) for ch in plain_length(markup)) * size(kind)


class BlockDiagram:
    def __init__(self, fig: Figure, y: float, left: float = 4.0, right: float = WIDTH - 4.0, ring: bool = False):
        """`ring=True` for a loop that nothing enters and nothing leaves: no arrow before the first element and none
        after the last, and the return path leaves the last block itself."""
        self.fig, self.y, self.left, self.right, self.enter, self.ring = fig, y, left, right, not ring, ring
        self.path: list[dict] = []         # elements and signal names of the forward path, in order
        self.loops: list[dict] = []
        self.injections: list[dict] = []
        self.groups: list[dict] = []
        self.links: list[dict] = []        # between two channels; one list for both
        self.upper: BlockDiagram | None = None
        self.lower: BlockDiagram | None = None
        self.drawn = False

    # ---- what a figure script says
    def signal(self, name: str) -> None:
        """Name the arrow at this place of the forward path (before the first element: the input)."""
        if self.path and self.path[-1]["kind"] == "signal":
            raise ValueError("Block diagram: two signal names in a row; one arrow has one name")
        self.path.append({"kind": "signal", "name": name})

    def sum(self, left: str = "+", below: str | None = None, above: str | None = None) -> dict:
        """A summing junction; the signs of what enters from the left, from below and from above."""
        element = {"kind": "sum", "signs": {"left": left, "below": below, "above": above}}
        self.path.append(element)
        return element

    def block(self, title: str | None = None, sub: str | None = None, glyph: str | None = None, accent: bool = False) -> dict:
        """A block with one or two lines of text, or with a glyph and one line under it."""
        if glyph is not None and glyph not in GLYPHS:
            raise ValueError(f"Block diagram: unknown glyph {glyph!r}; one of {', '.join(GLYPHS)}")
        if (title is None) == (glyph is None):
            raise ValueError("Block diagram: a block has a title or a glyph, not both and not neither")
        element = {"kind": "block", "title": title, "sub": sub, "glyph": glyph, "accent": accent}
        self.path.append(element)
        return element

    def feedback(self, to: dict, take: dict | None = None, via: list[tuple] | None = None, label: str | None = None, level: int = 1) -> None:
        """A path from the forward line back to a summing junction, below the line.

        `take` is the element after which the signal is taken (default: the last one, the output); `via` lists blocks
        on the way back as (title, sub) pairs, in the order the signal meets them; `level` 2 is a second, outer loop.
        """
        side = "above" if level == 0 else "below"
        if to["kind"] == "sum" and to["signs"][side] is None:
            raise ValueError(f"Block diagram: a feedback path ends in a summing junction that has a sign for what comes from {side}")
        if level == 0 and take is None:
            raise ValueError("Block diagram: a local return (level 0) names the element after which it is taken")
        self.loops.append({"to": to, "take": take, "via": via or [], "label": label, "level": level})

    def group(self, first: dict, last: dict, label: str) -> None:
        """A dashed outline round the elements from `first` to `last` of the forward path, with its name above it."""
        self.groups.append({"first": first, "last": last, "label": label})

    def inject(self, to: dict, label: str) -> None:
        """A signal that enters a summing junction from above: a feed-forward term or a disturbance."""
        if to["kind"] != "sum" or to["signs"]["above"] is None:
            raise ValueError("Block diagram: an injected signal enters a summing junction that has a sign for what comes from above")
        self.injections.append({"to": to, "label": label})

    # ---- two channels
    def channel(self) -> "BlockDiagram":
        """A second forward path under this one, in the same columns. It takes its elements like this one and is
        drawn with it: `draw()` is called on the first channel only."""
        if self.ring or self.lower is not None or self.upper is not None:
            raise ValueError("Block diagram: a diagram has one second channel, and a ring has none")
        self.lower = BlockDiagram(self.fig, self.y, self.left, self.right)
        self.lower.upper, self.lower.links = self, self.links
        return self.lower

    def share(self, element: dict) -> dict:
        """Pass a block of the other channel at this place of the forward path: it is drawn once, across both lines."""
        mate = self.upper or self.lower
        if mate is None or element.get("kind") != "block" or not any(item is element for item in mate.path):
            raise ValueError("Block diagram: a shared block is a block of the other channel")
        element["shared"] = True
        self.path.append(element)
        return element

    def link(self, take: dict, to: dict, label: str | None = None) -> None:
        """A signal taken after `take` in this channel that enters a summing junction of the other channel, from the
        side that faces this one: a cross-coupling term, a decoupling term."""
        mate = self.upper or self.lower
        side = "above" if self.upper is None else "below"
        if mate is None or not any(item is take for item in self.path) or not any(item is to for item in mate.path):
            raise ValueError("Block diagram: a link leaves after an element of this channel and enters a summing junction of the other")
        if to["kind"] != "sum" or to["signs"][side] is None:
            raise ValueError(f"Block diagram: a link ends in a summing junction that has a sign for what comes from {side}")
        self.links.append({"from": self, "take": take, "to": to, "label": label})

    def pair_rules(self) -> None:
        """What two channels keep to, so that the room between them is free for their links."""
        lower = self.lower
        if any(loop["level"] != 0 for loop in self.loops) or any(loop["level"] == 0 for loop in lower.loops):
            raise ValueError("Block diagram: of two channels the upper returns above its line (level 0) and the lower below it, "
                             "so that the room between them is free for the links")
        if lower.injections or self.groups or lower.groups:
            raise ValueError("Block diagram: two channels take no group, and the lower one no signal from above: the room between them belongs to the links")
        ends, starts = [id(link["to"]) for link in self.links], [(id(link["from"]), id(link["take"])) for link in self.links]
        if len(set(ends)) < len(ends) or len(set(starts)) < len(starts):
            raise ValueError("Block diagram: a summing junction takes one link, and one link leaves after an element of a channel")
        for link in self.links:  # a feedback path leaves the middle of an arrow between two elements, where a link would meet it
            if link["take"] is not link["from"].named()[0][-1] and any(loop["take"] is link["take"] for loop in link["from"].loops):
                raise ValueError("Block diagram: between two elements one signal is taken, by a link or by a feedback path, not by both")

    def dotted(self) -> set[int]:
        """The arrows, by their place, on which the dot of a link stands or may stand: those a link leaves and, of two
        channels, the last. Their names stand at the end of the arrow, clear of the dots."""
        if self.upper is None and self.lower is None:
            return set()
        return {next(i for i, e in enumerate(link["from"].named()[0]) if e is link["take"]) + 1 for link in self.links} | {len(self.named()[0])}

    def between(self) -> float:
        """The room between the blocks of two channels: a lane for every link and its name."""
        return max(units(30.0), 2 * units(12.0) + len(self.links) * (size("small") * 1.25 + units(8.0)) + units(4.0))

    def draw_links(self) -> None:
        """The links of two channels: each leaves its line at a dot, runs on a lane of its own and enters a summing
        junction of the other channel. Two links that couple the channels crosswise cross once, without a dot."""
        fig, lower, h, r = self.fig, self.lower, self.height, self.radius
        text, lane = size("small") * 1.25, size("small") * 1.25 + units(8.0)
        ranks, runs = {True: 0, False: 0}, []
        for link in self.links:
            source, down = link["from"], link["from"] is self  # taken in the upper channel, a link goes down
            name = plain_length(link["label"]) if link["label"] else "without a name"
            arrow = source.arrows[next(i for i, e in enumerate(source.elements) if e is link["take"]) + 1]
            tx = arrow["x0"] + units(18.0 if down else 27.0)  # beside the dot of a feedback path, each channel at its own place
            sx = self.centre(link["to"])
            ly = lower.y - h / 2 - units(12.0) - text - ranks[down] * lane if down else self.y + h / 2 + units(12.0) + text + ranks[down] * lane
            ranks[down] += 1
            for block in self.elements:
                if block.get("shared") and block["x0"] < max(sx, tx) and block["x0"] + block["w"] > min(sx, tx):
                    raise ValueError(f"Block diagram: the link {name!r} would cross the block {plain_length(block['title'] or block['glyph'])!r} "
                                     "that both channels pass; take it and let it enter on one side of that block")
            box = None
            if link["label"]:
                half = text_width(link["label"], "small") / 2
                if 2 * half + units(10.0) > abs(tx - sx):
                    raise ValueError(f"Block diagram: the name of the link {name!r} is longer than its line; shorten it")
                box = ((sx + tx) / 2 - half, ly + units(3.0) if down else ly - units(3.0) - text, (sx + tx) / 2 + half, ly + units(3.0) + text if down else ly - units(3.0))
            end = lower.y - r if down else self.y + r
            runs.append({"name": name, "box": box, "upright": ((tx, min(source.y, ly), max(source.y, ly)), (sx, min(ly, end), max(ly, end)))})
            fig.node(tx, source.y, "inkf")
            fig.polyline([(tx, source.y), (tx, ly), (sx, ly)], "ink")
            fig.arrow(sx, ly, sx, end, "ink", "inkf")
            if box:
                fig.text((sx + tx) / 2, box[3] - size("small") * 0.3, link["label"], "s secf", "middle", raw=True)
        for run in runs:
            for other in runs:
                if run["box"] and other is not run and any(run["box"][0] - units(3.0) < x < run["box"][2] + units(3.0) and top < run["box"][3] and low > run["box"][1]
                                                           for x, top, low in other["upright"]):
                    raise ValueError(f"Block diagram: the name of the link {run['name']!r} lies on the link {other['name']!r}; shorten it")

    # ---- sizes
    def named(self) -> tuple[list[dict], list[str | None]]:
        """The elements of the forward path, and the names of the arrows: one before each element and one after the last."""
        elements = [e for e in self.path if e["kind"] != "signal"]
        names: list[str | None] = [None] * (len(elements) + 1)
        index = 0
        for item in self.path:
            if item["kind"] == "signal":
                names[index] = item["name"]
            else:
                index += 1
        return elements, names

    def block_text_width(self, element: dict, pad: float | None = None) -> float:
        widths = [text_width(element["title"], "text")] if element["title"] else [units(34.0)]
        if element["sub"]:
            widths.append(text_width(element["sub"], "small"))
        return max(widths) + 2 * units(self.pad if pad is None else pad)

    def layout(self) -> None:
        elements, names = self.named()
        if not elements:
            raise ValueError("Block diagram: no element on the forward path")
        if self.ring and (self.path[-1]["kind"] != "block" or self.path[0]["kind"] != "block" or len(self.loops) != 1):
            raise ValueError("Block diagram: a ring begins and ends with a block and has one return path")
        if not self.ring and self.path[-1]["kind"] != "signal":
            raise ValueError("Block diagram: name the arrow that leaves the last element")
        # In the wide edition a block is given air: at 720 px a block that hugs its text looks timid.
        roomy = lib.EDITION == "wide"
        self.height = size("text") * 1.35 + size("small") * 1.35 + units(22.0 if roomy else 12.0)
        # The arrows: one before each element and one after the last. A named arrow is as long as its name needs.
        # Two channels share their columns: a block is as wide, and an arrow as long, as the wider of the two needs.
        mate = self.upper or self.lower
        mate_elements, mate_names = mate.named() if mate else ([], [])
        if mate and [e["kind"] for e in mate_elements] != [e["kind"] for e in elements]:
            raise ValueError("Block diagram: two channels have the same elements in the same order, so that their columns agree")
        room = self.right - self.left
        # From roomy to tight: one width for all blocks and one distance between all elements while the line has room;
        # then each block as wide as its text needs, in steps; then the least that still reads well on a phone.
        for self.pad, self.radius, plain, head, equal in ((14.0 if roomy else 9.0, units(10.0 if roomy else 9.0), 26.0 if roomy else 22.0, 16.0, True),
                                                          (9.0, units(9.0), 22.0, 16.0, False),
                                                          (7.0, units(8.0), 14.0, 8.0, False), (5.0, units(8.0), 10.0, 6.0, False)):
            natural = {id(e): max(self.block_text_width(e), self.block_text_width(other)) for e, other in zip(elements, mate_elements or elements) if e["kind"] == "block"}
            step = units(12.0)
            widths = dict.fromkeys(natural, max(natural.values(), default=0.0)) if equal else {k: step * -(-v // step) for k, v in natural.items()}
            if self.pad == 5.0:
                widths = natural
            need = [max(units(plain) if name is None else max(units(plain), text_width(name, "small") + units(head)) for name in pair)
                    for pair in zip(names, mate_names or names)]
            need[-1] = max(need[-1], units(plain + 8.0))  # the last arrow also carries the take-off dot
            for k in self.dotted():  # the dots of a feedback path and of two links, then the name, then the head
                after = [text_width(name, "small") + units(13.0) for name in (names[k], (mate_names or names)[k]) if name]
                need[k] = max(need[k], units(27.0) + max(after, default=units(10.0)))
            gaps = [max(need)] * len(need) if equal else need
            if not self.enter:
                gaps[0] = 0.0
            if self.ring:
                gaps[-1] = 0.0
            sums = sum(2 * self.radius for e in elements if e["kind"] == "sum")
            if sum(widths.values()) + sums + sum(gaps) <= room + 1e-6:
                break
        else:
            if lib.EDITION == "narrow":
                return False
            raise ValueError("Block diagram: the forward path does not fit one line; shorten the texts or split the diagram")
        slack = room - (sum(widths.values()) + sums + sum(gaps))
        if equal:  # a short path in a wide figure: let the blocks and the distances grow before the margins do
            wider = min(0.5 * slack / max(len(widths), 1), 0.6 * max(widths.values(), default=0.0))
            widths = {key: value + wider for key, value in widths.items()}
            slack = room - (sum(widths.values()) + sums + sum(gaps))
            grow = min(slack / max(sum(1 for g in gaps if g), 1), 1.2 * max(gaps))
            gaps = [g + grow if g else g for g in gaps]
            slack = room - (sum(widths.values()) + sums + sum(gaps))
        x = self.left + slack / 2.0
        self.arrows = []
        for k, element in enumerate(elements):
            start = x
            x += gaps[k]
            element["x0"] = x
            element["w"] = 2 * self.radius if element["kind"] == "sum" else widths[id(element)]
            self.arrows.append({"x0": start, "x1": x, "name": names[k]})
            x += element["w"]
        self.arrows.append({"x0": x, "x1": x + gaps[-1], "name": names[-1]})
        for k in self.dotted():
            self.arrows[k]["dotted"] = True
        self.elements = elements
        return True

    # ---- the narrow edition of a long path: top to bottom
    def draw_down(self) -> None:
        fig, h, r = self.fig, self.height, units(8.0)
        if fig.fixed:
            raise ValueError("Block diagram: a frame of an interactive figure has a fixed canvas; its diagram must fit one line on a phone")
        fig.grows = True
        elements = [e for e in self.path if e["kind"] != "signal"]
        names: list[str | None] = [None] * (len(elements) + 1)
        index = 0
        for item in self.path:
            if item["kind"] == "signal":
                names[index] = item["name"]
            else:
                index += 1
        self.pad = 9.0
        width = max([self.block_text_width(e) for e in elements if e["kind"] == "block"], default=0.0)
        via_width = max([self.block_text_width({"title": title, "sub": sub}) for loop in self.loops for title, sub in loop["via"]], default=0.0)
        levels = sorted({loop["level"] for loop in self.loops if loop["level"] > 0})
        local = any(loop["level"] == 0 for loop in self.loops)
        # Return lines stand at the left, the outer loop outermost; a loop with blocks on its way back needs their width.
        # A local return (level 0) stands at the right.
        lane = max(via_width, units(18.0))
        returns = {level: self.left + lane / 2 + (len(levels) - 1 - k) * units(16.0) for k, level in enumerate(levels)}
        x_main = max(returns.values(), default=self.left) + lane / 2 + units(18.0) + width / 2
        beside = max([text_width(name, "small") for name in names if name] + [text_width(i["label"], "small") + units(26.0) for i in self.injections]
                     + ([width / 2 + units(10.0) + lane] if local else []), default=0.0)
        if x_main + max(width / 2, units(8.0) + beside) > self.right:
            raise ValueError("Block diagram: too wide for a phone even top to bottom; shorten the texts")
        x_main = max(x_main, (self.left + self.right) / 2 - (beside - lane) / 4)
        if x_main + max(width / 2, units(8.0) + beside) > self.right:
            x_main = self.right - max(width / 2, units(8.0) + beside)
        returns[0] = x_main + width / 2 + units(10.0) + lane / 2
        y = self.y - h / 2 + ((size("small") + units(10.0)) if self.groups else 0.0)
        centres, stops, tops = {}, [], {}
        for k, element in enumerate(elements):
            gap = 0.0 if (k == 0 and not self.enter) else units(20.0) if names[k] is None else size("small") * 1.9
            if gap and any(group["first"] is element for group in self.groups):
                gap += size("small") + units(8.0)  # room for the name of the group above its outline
            size_y = 2 * r if element["kind"] == "sum" else h
            if gap:
                fig.arrow(x_main, y, x_main, y + gap, "ink", "inkf")
                if names[k]:
                    fig.text(x_main + units(7.0), y + gap / 2 + size("small") * 0.2, names[k], "s", raw=True)
            stops.append((y, y + gap))
            y += gap
            centres[id(element)] = y + size_y / 2
            tops[id(element)] = (y, y + size_y)
            if element["kind"] == "sum":
                fig.circle(x_main, y + r, r, "ink white")
                signs = element["signs"]
                if signs["left"]:
                    fig.text(x_main - units(5.0), y - units(3.0), signs["left"], "s secf", "end")
                if signs["below"]:
                    fig.text(x_main - r - units(4.0), y + r + size("small") * 1.0, signs["below"], "s secf", "end")
                if signs["above"]:
                    fig.text(x_main + r + units(4.0), y + r + size("small") * 1.0, signs["above"], "s secf")
            else:
                self.draw_block(x_main - width / 2, y + h / 2, width, element)
            y += size_y
        out = 0.0 if self.ring else max(units(28.0), size("small") * 1.9)
        if out:
            fig.arrow(x_main, y, x_main, y + out, "ink", "inkf")
            if names[-1]:
                fig.text(x_main + units(7.0), y + out * 0.72, names[-1], "s", raw=True)
        stops.append((y, y + out))
        bottom = y + out
        for injection in self.injections:
            cy = centres[id(injection["to"])]
            fig.arrow(x_main + r + units(22.0), cy, x_main + r, cy, "ink", "inkf")
            fig.text(x_main + r + units(26.0), cy + size("small") * 0.35, injection["label"], "s", raw=True)
        for loop in self.loops:
            after = elements.index(loop["take"]) if loop["take"] is not None else len(elements) - 1
            top, end = stops[after + 1]
            ty = top + units(9.0) if after + 1 == len(elements) else (top + end) / 2
            cy = centres[id(loop["to"])]
            leave = x_main
            if self.ring:  # the return leaves the last block itself, from its left edge
                ty, leave = centres[id(elements[-1])], x_main - width / 2
            if cy >= ty:
                raise ValueError("Block diagram: a feedback path returns to a junction before its take-off point")
            x = returns[loop["level"]]
            edge = (r if loop["to"]["kind"] == "sum" else width / 2) * (1 if loop["level"] == 0 else -1) + x_main
            if not self.ring:
                fig.node(x_main, ty, "inkf")
            via = loop["via"]
            if not via:
                fig.polyline([(leave, ty), (x, ty), (x, cy)], "ink")
            else:
                span = ty - cy
                if len(via) * h + units(20.0) * (len(via) + 1) > span:
                    raise ValueError("Block diagram: the blocks of a feedback path do not fit beside the forward path")
                gap = (span - len(via) * h) / (len(via) + 1)
                fig.polyline([(leave, ty), (x, ty)], "ink")
                at = ty
                for title, sub in via:
                    fig.arrow(x, at, x, at - gap, "ink", "inkf")
                    self.draw_block(x - via_width / 2, at - gap - h / 2, via_width, {"title": title, "sub": sub})
                    at -= gap + h
                fig.line(x, at, x, cy, "ink")
            fig.arrow(x, cy, edge, cy, "ink", "inkf")
            if loop["label"] and loop["level"] == 0:   # beside the lane at the right, under its lower corner
                fig.text(min(x + lane / 2, self.right), ty + size("small") * 1.2, loop["label"], "s secf", "end", raw=True)
            elif loop["label"]:
                bottom = max(bottom, ty) + size("small") * 1.5
                fig.text(self.left, bottom, loop["label"], "s secf", raw=True)
                bottom += size("small") * 0.4
        for group in self.groups:
            top, low = tops[id(group["first"])][0] - units(7.0), tops[id(group["last"])][1] + units(7.0)
            fig.rect(x_main - width / 2 - units(7.0), top, width + units(14.0), low - top, "sec dash o", units(6.0))
            fig.text(x_main + units(8.0), top - units(5.0), group["label"], "s secf", raw=True)
        fig.see(self.y - h / 2, bottom)

    @staticmethod
    def centre(element: dict) -> float:
        return element["x0"] + element["w"] / 2.0

    # ---- drawing
    def draw_block(self, x0: float, yc: float, w: float, element: dict, tall: float = 0.0) -> None:
        """A block about the height `yc`; one that two channels pass is `tall` units higher, to span both lines."""
        fig, h = self.fig, self.height
        fig.rect(x0, yc - (h + tall) / 2, w, h + tall, "accent f" if element.get("accent") else "neutral f", units(5.0))
        # Two lines stand centred in the block, whatever its height; a glyph takes the place of the first line.
        both_lines = size("text") + size("small") * 1.35
        title_y = yc - both_lines / 2 + size("text") * 0.82
        sub_y = title_y + size("small") * 1.35
        if element.get("glyph") and element.get("sub"):
            # The glyph stands in the middle of the room above its line of text, clear of it, or the block is refused.
            top, text_top = yc - h / 2, sub_y - size("small") * 0.75
            half = units(GLYPH_HALF.get(element["glyph"], 6.0))
            if text_top - top < 2 * half + units(4.0):
                raise ValueError(f"Block diagram: the block is too low for the glyph {element['glyph']!r} and a line under it")
            self.glyph(element["glyph"], x0 + w / 2, (top + text_top) / 2)
        elif element.get("glyph"):
            self.glyph(element["glyph"], x0 + w / 2, yc)
        elif element.get("sub"):
            fig.text(x0 + w / 2, title_y, element["title"], "", "middle", raw=True)
        else:
            fig.text(x0 + w / 2, yc + size("text") * 0.35, element["title"], "", "middle", raw=True)
        if element.get("sub"):
            fig.text(x0 + w / 2, sub_y, element["sub"], "s secf", "middle", raw=True)

    def glyph(self, name: str, cx: float, cy: float) -> None:
        fig, u = self.fig, units(1.0)
        if name == "saturation":
            fig.polyline([(cx - 13 * u, cy + 6 * u), (cx - 6 * u, cy + 6 * u), (cx + 6 * u, cy - 6 * u), (cx + 13 * u, cy - 6 * u)], "ink")
        elif name == "pwm":
            fig.polyline([(cx - 13 * u, cy + 6 * u), (cx - 4 * u, cy - 6 * u), (cx - 4 * u, cy + 6 * u), (cx + 5 * u, cy - 6 * u), (cx + 5 * u, cy + 6 * u),
                          (cx + 13 * u, cy - 4.7 * u)], "ink")
        elif name == "sampler":
            fig.line(cx - 13 * u, cy + 3 * u, cx - 5 * u, cy + 3 * u, "ink")
            fig.line(cx - 5 * u, cy + 3 * u, cx + 4 * u, cy - 5 * u, "ink")
            fig.line(cx + 5 * u, cy + 3 * u, cx + 13 * u, cy + 3 * u, "ink")
        elif name == "hold":
            fig.polyline([(cx - 13 * u, cy + 6 * u), (cx - 13 * u, cy + 2 * u), (cx - 4 * u, cy + 2 * u), (cx - 4 * u, cy - 2 * u), (cx + 5 * u, cy - 2 * u),
                          (cx + 5 * u, cy - 6 * u), (cx + 13 * u, cy - 6 * u)], "ink")
        elif name == "comparator":
            fig.polyline([(cx - 9 * u, cy - 8 * u), (cx + 9 * u, cy), (cx - 9 * u, cy + 8 * u), (cx - 9 * u, cy - 8 * u)], "ink")
            fig.line(cx - 7 * u, cy - 3.5 * u, cx - 3.5 * u, cy - 3.5 * u, "ink thin")
            fig.line(cx - 5.25 * u, cy - 5.2 * u, cx - 5.25 * u, cy - 1.8 * u, "ink thin")
            fig.line(cx - 7 * u, cy + 3.5 * u, cx - 3.5 * u, cy + 3.5 * u, "ink thin")
        elif name == "delay":
            fig.polyline([(cx - 13 * u, cy + 6 * u), (cx - 9 * u, cy + 6 * u), (cx - 9 * u, cy - 6 * u), (cx - 2 * u, cy - 6 * u)], "sec")
            fig.polyline([(cx - 2 * u, cy + 6 * u), (cx + 4 * u, cy + 6 * u), (cx + 4 * u, cy - 6 * u), (cx + 13 * u, cy - 6 * u)], "ink")
        elif name == "droop":  # the output falls as the load rises
            fig.line(cx - 13 * u, cy - 6 * u, cx + 13 * u, cy + 6 * u, "ink")
        elif name == "rate":  # a step, in secondary ink, and what follows it at a limited slope
            fig.polyline([(cx - 13 * u, cy + 6 * u), (cx - 7 * u, cy + 6 * u), (cx - 7 * u, cy - 6 * u), (cx + 13 * u, cy - 6 * u)], "sec")
            fig.polyline([(cx - 13 * u, cy + 6 * u), (cx - 7 * u, cy + 6 * u), (cx + 7 * u, cy - 6 * u), (cx + 13 * u, cy - 6 * u)], "ink")
        elif name == "curve":  # a characteristic with one maximum, steeper beyond it
            fig.polyline([(cx + (x - 13.0) * u, cy - 6 * u + 12 * u * ((x - 16.0) / (16.0 if x < 16.0 else 10.0)) ** 2) for x in range(27)], "ink")
        elif name == "integrator":  # the integral sign
            fig.add(f'<path d="M{n(cx - 5 * u)} {n(cy + 6.4 * u)} C{n(cx - 4.6 * u)} {n(cy + 8.6 * u)} {n(cx - 1.7 * u)} {n(cy + 8.8 * u)} {n(cx - 1.1 * u)} {n(cy + 5 * u)} '
                    f'L{n(cx + 1.1 * u)} {n(cy - 5 * u)} C{n(cx + 1.7 * u)} {n(cy - 8.8 * u)} {n(cx + 4.6 * u)} {n(cy - 8.6 * u)} {n(cx + 5 * u)} {n(cy - 6.4 * u)}" class="ink"/>')
            fig.see(cy - 8 * u, cy + 8 * u)
        elif name == "deadband":  # nothing passes round zero
            fig.polyline([(cx - 13 * u, cy + 6 * u), (cx - 5 * u, cy), (cx + 5 * u, cy), (cx + 13 * u, cy - 6 * u)], "ink")

    def draw(self) -> None:
        if self.drawn:
            raise ValueError("Block diagram: drawn twice")
        if self.upper is not None and not self.upper.drawn:
            raise ValueError("Block diagram: the second channel is drawn with the first; call draw() on that one")
        self.drawn = True
        if self.lower is not None:
            self.pair_rules()
        if not self.layout():
            if self.lower is not None:
                raise ValueError("Block diagram: two channels do not run top to bottom, and these do not fit one line on a phone; shorten the path")
            self.draw_down()
            return
        if self.lower is not None:
            self.lower.y = self.y + self.height + self.between()
        fig, y, h, r = self.fig, self.y, self.height, self.radius
        if not fig.fixed:
            fig.grows = True  # the diagram decides its own depth: loops and the blocks on their way back
        # Forward path.
        for arrow in self.arrows:
            if arrow["x1"] - arrow["x0"] < 1e-6:
                continue
            fig.arrow(arrow["x0"], y, arrow["x1"], y, "ink", "inkf")
            if arrow["name"] and arrow.get("dotted"):  # at the end of the arrow, clear of the dots and of what leaves them
                fig.text(arrow["x1"] - units(9.0), y - units(6.0), arrow["name"], "s", "end", raw=True)
            elif arrow["name"]:
                fig.text((arrow["x0"] + arrow["x1"]) / 2 - units(3.0), y - units(6.0), arrow["name"], "s", "middle", raw=True)
        for element in self.elements:
            if element["kind"] == "sum":
                cx = self.centre(element)
                fig.circle(cx, y, r, "ink white")
                signs = element["signs"]
                if signs["left"]:
                    fig.text(cx - r - units(4.0), y + size("small") * 1.05, signs["left"], "s secf", "end")
                if signs["below"]:
                    fig.text(cx + units(5.0), y + r + size("small") * 0.95, signs["below"], "s secf")
                if signs["above"]:
                    fig.text(cx + units(5.0), y - r - units(3.0), signs["above"], "s secf")
            elif not element.get("shared"):
                self.draw_block(element["x0"], y, element["w"], element)
            elif self.lower is not None:  # a block both channels pass: once, by the upper channel, across both lines
                self.draw_block(element["x0"], (y + self.lower.y) / 2, element["w"], element, self.lower.y - y)
        # Injections from above.
        for injection in self.injections:
            cx = self.centre(injection["to"])
            top = y - h / 2 - units(16.0) - (size("small") + units(8.0) if self.groups else 0.0)
            fig.arrow(cx, top, cx, y - r, "ink", "inkf")
            fig.text(cx, top - units(5.0), injection["label"], "s", "middle", raw=True)
        # Feedback paths below.
        drop = h / 2 + units(18.0)
        via_drop = h + units(16.0)
        deepest = 0.0
        levels = sorted({loop["level"] for loop in self.loops if loop["level"] > 0})
        has_via = {level: any(loop["via"] for loop in self.loops if loop["level"] == level) for level in sorted({loop["level"] for loop in self.loops})}
        offsets, running = {}, y
        if 0 in has_via:  # a local return runs above the line
            offsets[0] = y - (via_drop if has_via[0] else drop)
        highest = y - h / 2
        for group in self.groups:
            x0, x1 = group["first"]["x0"] - units(8.0), group["last"]["x0"] + group["last"]["w"] + units(8.0)
            top = y - h / 2 - units(8.0)
            fig.rect(x0, top, x1 - x0, h + units(16.0), "sec dash o", units(6.0))
            fig.text(x0 + units(2.0), top - units(6.0), group["label"], "s secf", raw=True)
            highest = min(highest, top - units(6.0) - size("small"))
        for level in levels:
            running += (via_drop if has_via[level] else drop) if level == levels[0] else (via_drop if has_via[level] else units(22.0))
            offsets[level] = running
            if has_via[level]:
                running += h / 2 - units(6.0)
        for loop in self.loops:
            after = self.elements.index(loop["take"]) if loop["take"] is not None else len(self.elements) - 1
            arrow = self.arrows[after + 1]
            tx = arrow["x0"] + (arrow["x1"] - arrow["x0"]) * 0.5 if after + 1 < len(self.arrows) - 1 else arrow["x0"] + units(9.0)
            sx = self.centre(loop["to"])
            start = y
            if self.ring:  # the return leaves the last block itself, from its lower edge
                tx, start = self.centre(self.elements[-1]), y + h / 2
            if sx >= tx:
                raise ValueError("Block diagram: a feedback path returns to a junction before its take-off point")
            fy = offsets[loop["level"]]
            up = loop["level"] == 0
            if up and any(sx < self.centre(i["to"]) < tx for i in self.injections):
                raise ValueError("Block diagram: a signal injected from above would cross a local return")
            if not self.ring:
                fig.node(tx, y, "inkf")
            via = loop["via"]
            if not via:
                fig.polyline([(tx, start), (tx, fy), (sx, fy)], "ink")
            else:
                widths = [self.block_text_width({"title": title, "sub": sub}) for title, sub in via]
                widths = [max(widths)] * len(widths)
                span = tx - sx
                if sum(widths) + units(24.0) * (len(via) + 1) > span:
                    raise ValueError("Block diagram: the blocks of a feedback path do not fit under the forward path")
                gap = (span - sum(widths)) / (len(via) + 1)
                fig.polyline([(tx, start), (tx, fy)], "ink")
                x = tx
                for (title, sub), w in zip(via, widths):
                    fig.arrow(x, fy, x - gap, fy, "ink", "inkf")
                    self.draw_block(x - gap - w, fy, w, {"title": title, "sub": sub})
                    x -= gap + w
                fig.line(x, fy, sx, fy, "ink")
            reach = r if loop["to"]["kind"] == "sum" else h / 2
            fig.arrow(sx, fy, sx, y - reach if up else y + reach, "ink", "inkf")
            if up:
                top = fy - (h / 2 if via else 0.0)
                if loop["label"]:
                    fig.text((sx + tx) / 2, top - units(5.0), loop["label"], "s secf", "middle", raw=True)
                    top -= units(5.0) + size("small")
                highest = min(highest, top)
                continue
            bottom = fy + (h / 2 if via else 0.0)
            if loop["label"]:
                label_y = bottom + size("small") * 1.3
                mid = (sx + tx) / 2
                half = text_width(loop["label"], "small") / 2
                mid = min(max(mid, self.left + half), self.right - half)
                fig.text(mid, label_y, loop["label"], "s secf", "middle", raw=True)
                bottom = label_y + size("small") * 0.4
            deepest = max(deepest, bottom)
        fig.see(highest, max(deepest, y + h / 2))
        if self.lower is not None:
            self.lower.draw()
            self.draw_links()
