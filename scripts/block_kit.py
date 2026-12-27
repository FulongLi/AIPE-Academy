"""Block diagrams for lesson figures: one forward path, feedback below it, blocks of even size.

Every control diagram of a lesson is drawn through this module, never by hand-placed boxes and lines. A figure
script names the elements of the forward path in order and says where the feedback returns; the kit sets the sizes,
spaces the elements evenly, draws the arrows and refuses a diagram that does not fit or that breaks a rule. An error
says which two things would meet and what to change.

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
    returns        each has a lane of its own, as far from the next as the blocks on its way back and its name need:
                   under one another where the path runs left to right, side by side at the left where it runs top
                   to bottom. Of two returns on one side of the line the one that reaches round the other has the
                   higher level; two that would cross, or share a summing junction, are refused, and so are two whose
                   lanes do not fit beside the path on a phone
    injected       a signal enters a summing junction from above (`inject`), in the lower of two channels from below.
                   Under a return (a feed-forward inside a loop) it stands between the line and that return, which
                   stands off by the height of its name; it enters no junction that a return enters from that side
    what is added  by a return, an injected signal or a group lies on nothing: a block of a return on no line and no
                   other block, a name on no line, no block, no outline and no other name, and nothing above the
                   drawing area. A diagram in which something would is refused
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
                   for the same reason a signal is injected into the upper channel from above, into the lower from below;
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
PATH = "path"  # the owner of what stands on the forward path, in the record of what stands where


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


def widest(markup: str) -> float:
    """The width of a small text by the more generous of the two estimates: what must stay inside the canvas."""
    return max(text_width(markup, "small"), lib.text_width(markup, "small"))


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
        self.marks: list[tuple] = []       # what stands where, so that nothing a return or an injected signal brings lies on anything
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
        """A signal that enters a summing junction from above: a feed-forward term or a disturbance. In the lower of
        two channels it enters from below, where that channel has its free side."""
        if to["kind"] != "sum" or (self.upper is None and to["signs"]["above"] is None):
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
        if any(injection["to"]["signs"]["below"] is None for injection in lower.injections) or self.groups or lower.groups:
            raise ValueError("Block diagram: two channels take no group, and the lower one no signal from above: the room between them belongs to the links; "
                             "a signal injected into the lower channel enters a summing junction that has a sign for what comes from below")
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

    def tapped(self) -> set[int]:
        """The arrows, by their place, that a local return leaves upwards, through the place where a name would stand:
        such a name stands beyond the take-off point."""
        out = set()
        for channel in (self, self.upper or self.lower):
            elements = channel.named()[0] if channel else []
            for loop in channel.loops if channel else []:
                if loop["level"] == 0:
                    out |= {k + 1 for k, element in enumerate(elements) if element is loop["take"]}
        return out - self.dotted()

    def edged(self) -> dict[int, list[bool]]:
        """The arrows, by their place, that pass the outline of a group, with whether they leave one and whether they
        enter one. The name of such an arrow stands in the part outside the outline."""
        elements, out = self.named()[0], {}
        for group in self.groups:
            for k, element in enumerate(elements):
                if element is group["first"]:
                    out.setdefault(k, [False, False])[1] = True
                if element is group["last"]:
                    out.setdefault(k + 1, [False, False])[0] = True
        return out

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

    # ---- returns and injected signals: what they may do, and what stands where
    @staticmethod
    def element_name(element: dict) -> str:
        return "a summing junction" if element["kind"] == "sum" else f"the block {plain_length(element['title'] or element['glyph'])!r}"

    def return_name(self, loop: dict) -> str:
        """What an error calls a return: its level and what a reader sees of it."""
        kind = "the local return" if loop["level"] == 0 else f"the return of level {loop['level']}"
        if loop["label"]:
            return f"{kind} {plain_length(loop['label'])!r}"
        if loop["via"]:
            return f"{kind} with the block {plain_length(loop['via'][0][0])!r}"
        return f"{kind} from the output" if loop["take"] is None else f"{kind} taken after {self.element_name(loop['take'])}"

    def return_rules(self) -> None:
        """What the returns of one forward path keep to, so that each has a lane of its own and none crosses another.

        Two returns on one side of the line stand side by side, or one reaches round the other and has the higher
        level; they share no summing junction. An injected signal enters no junction that a return enters from the
        same side."""
        elements = self.named()[0]
        place = {id(element): k for k, element in enumerate(elements)}
        for loop in self.loops:
            if id(loop["to"]) not in place or (loop["take"] is not None and id(loop["take"]) not in place):
                raise ValueError("Block diagram: a feedback path is taken after an element of its own forward path and returns to one of them")
            loop["at"] = (place[id(loop["to"])], place[id(loop["take"])] if loop["take"] is not None else len(elements) - 1)
            loop["stems"] = []
        for k, first in enumerate(self.loops):
            for second in self.loops[k + 1:]:
                if (first["level"] == 0) != (second["level"] == 0):
                    continue  # one above the line, one below it
                inner, outer = sorted((first, second), key=lambda loop: loop["level"])
                names = f"{self.return_name(inner)} and {self.return_name(outer)}"
                (enter, leave), (far_enter, far_leave) = inner["at"], outer["at"]
                if leave < far_enter or far_leave < enter:
                    continue  # side by side
                if enter == far_enter:
                    raise ValueError(f"Block diagram: {names} enter the same summing junction from the same side; give each a junction of its own")
                if not (far_enter < enter and leave <= far_leave and outer["level"] > inner["level"]):
                    raise ValueError(f"Block diagram: {names} would cross or lie on each other: of two returns on one side of the line the one "
                                     "that reaches round the other takes the higher level, and returns of one level stand side by side; "
                                     "change a level, take a return elsewhere or split the diagram")
                if leave == far_leave:
                    outer["stems"].append(inner)  # one signal for both: the inner return branches off the outer at a dot
        side = "below" if self.upper is not None else "above"
        for injection in self.injections:
            for loop in self.loops:
                if loop["to"] is injection["to"] and (loop["level"] > 0) == (side == "below"):
                    raise ValueError(f"Block diagram: the injected signal {plain_length(injection['label'])!r} and {self.return_name(loop)} enter the same "
                                     f"summing junction from {side}, and no other side is free; give the signal a summing junction of its own")

    def mark(self, kind: str, owner: object, what: str, x0: float, y0: float, x1: float, y1: float) -> None:
        """Enter a `box`, a `line` or a `name` in the record of what stands where; `owner` is what it belongs to."""
        self.marks.append((kind, owner, what, min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)))

    def mark_name(self, owner: object, what: str, x: float, y: float, markup: str, anchor: str = "start") -> None:
        width = text_width(markup, "small")
        left = x - {"start": 0.0, "middle": width / 2, "end": width}[anchor]
        self.mark("name", owner, what, left, y - size("small") * 0.8, left + width, y + size("small") * 0.25)

    def mark_outline(self, group: dict, x0: float, y0: float, x1: float, y1: float) -> None:
        for piece in ((x0, y0, x1, y0), (x0, y1, x1, y1), (x0, y0, x0, y1), (x1, y0, x1, y1)):
            self.mark("line", ("group", id(group)), f"the outline of the group {plain_length(group['label'])!r}", *piece)

    def obstacle(self, mark: tuple) -> tuple | None:
        """What a mark would lie on, if anything: something that belongs to another owner, nearer than two pixels."""
        gap = units(2.0)
        for other in self.marks:
            if other is not mark and other[1] != mark[1] and mark[3] - gap < other[5] and other[3] - gap < mark[5] and mark[4] - gap < other[6] and other[4] - gap < mark[6]:
                return other
        return None

    def check_marks(self) -> None:
        """The promise of the kit for what a return, an injected signal or a group adds to the forward path: a block
        of a return lies on no line and no block, a name on no line, no block and no other name. A diagram that
        would break it is refused."""
        for mark in self.marks:
            if mark[0] == "line" or mark[1] == PATH and mark[0] == "box":
                continue
            other = self.obstacle(mark)
            if other is not None:
                raise ValueError(f"Block diagram: {mark[2]} would lie on {other[2]}; shorten a text, drop a block from a return, "
                                 "take the return elsewhere or split the diagram")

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
            for k in self.tapped():  # the take-off point in the middle of the arrow (at the start of the last), then the name, then the head
                after = max([text_width(name, "small") for name in (names[k], (mate_names or names)[k]) if name], default=0.0)
                if after:
                    need[k] = max(need[k], 2 * (after + units(14.0)) if k < len(need) - 1 else units(27.0) + after + units(13.0))
            for k, (leaves, enters) in self.edged().items():  # the outline of a group stands eight pixels off its blocks, on the arrow
                if names[k]:
                    need[k] += units(8.0) * (leaves + enters)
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
        for k in self.dotted() | self.tapped():
            self.arrows[k]["dotted"] = True
        for k, (leaves, enters) in self.edged().items():
            self.arrows[k]["aside"] = units(3.0) if leaves and enters else units(7.0) if leaves else -units(4.0)
            self.arrows[k]["short"] = units(8.0) if enters else 0.0
        self.elements = elements
        return True

    # ---- the narrow edition of a long path: top to bottom
    def draw_down(self) -> None:
        fig, h, r = self.fig, self.height, units(8.0)
        if fig.fixed:
            raise ValueError("Block diagram: a frame of an interactive figure has a fixed canvas; its diagram must fit one line on a phone")
        fig.grows = True
        elements, names = self.named()
        place = {id(element): k for k, element in enumerate(elements)}
        self.pad = 9.0
        width = max([self.block_text_width(e) for e in elements if e["kind"] == "block"], default=0.0)
        # A return with blocks on its way back needs a lane as wide as they are; one without, the width of a line.
        wide_of = {level: max([self.block_text_width({"title": title, "sub": sub}) for loop in self.loops if loop["level"] == level
                               for title, sub in loop["via"]], default=0.0) for level in {loop["level"] for loop in self.loops}}
        levels = sorted(level for level in wide_of if level > 0)
        local = 0 in wide_of
        lane = max(max(wide_of.values(), default=0.0), units(18.0))  # the widest lane
        # Return lines stand at the left, the outer loop outermost, each on a lane of its own: two plain lines 16 pixels
        # apart, a lane with blocks as far from its neighbour as the blocks of both need. A local return (level 0)
        # stands at the right.
        returns, order, x = {}, levels[::-1], self.left
        for k, level in enumerate(order):
            if k == 0:
                x = self.left + max(wide_of[level], units(18.0)) / 2
            elif wide_of[level] or wide_of[order[k - 1]]:
                x += max(units(16.0), (wide_of[level] + wide_of[order[k - 1]]) / 2 + units(12.0))
            else:
                x += units(16.0)
            returns[level] = x
        edge = returns[levels[0]] + max(wide_of[levels[0]], units(18.0)) / 2 if levels else self.left + lane / 2
        x_main = edge + units(18.0) + width / 2
        # The lane of a local return is clear of the blocks, and of what stands beside the arrows that return passes.
        lane0, reach = max(wide_of.get(0, 0.0), units(18.0)), width / 2 + units(16.0 if self.groups else 10.0)
        for loop in self.loops:
            if loop["level"] == 0:
                enter, leave = loop["at"]
                reach = max([reach] + [units(13.0) + text_width(names[k], "small") for k in range(enter + 1, leave + 1) if names[k]]
                            + [r + units(32.0) + text_width(i["label"], "small") for i in self.injections if enter < place[id(i["to"])] <= leave])
        beside = max([text_width(name, "small") for name in names if name] + [text_width(i["label"], "small") + units(26.0) for i in self.injections]
                     + ([reach + lane0] if local else []), default=0.0)
        if x_main + max(width / 2, units(8.0) + beside) > self.right:
            blocked = sorted((level for level in levels if wide_of[level]), key=lambda level: -wide_of[level])
            if len(levels) > 1 and blocked:  # two returns side by side, of which one at least has blocks: say which
                pair = sorted(blocked[:2] if len(blocked) > 1 else [blocked[0], min((level for level in levels if level != blocked[0]), key=lambda level: abs(level - blocked[0]))])
                first, second = (self.return_name(next(loop for loop in self.loops if loop["level"] == level and (loop["via"] or not wide_of[level]))) for level in pair)
                raise ValueError(f"Block diagram: {first} and {second} do not both fit beside the forward path on a phone, each on a lane of its own: "
                                 f"they and the path need {(x_main + max(width / 2, units(8.0) + beside) - self.left) / units(1.0):.0f} of the "
                                 f"{(self.right - self.left) / units(1.0):.0f} pixels there are; shorten the texts of their blocks or of the path, "
                                 "drop a block from a return or split the diagram")
            raise ValueError("Block diagram: too wide for a phone even top to bottom; shorten the texts")
        least = x_main
        x_main = max(x_main, (self.left + self.right) / 2 - (beside - lane) / 4)
        if x_main + max(width / 2, units(8.0) + beside) > self.right:
            x_main = self.right - max(width / 2, units(8.0) + beside)
        over = x_main + max([units(7.0) + widest(name) for name in names if name] + [r + units(26.0) + widest(i["label"]) for i in self.injections], default=0.0) - (WIDTH - units(1.0))
        if over > 0.0:  # by the more generous estimate of its width a name would end beyond the canvas
            if x_main - over < least:
                raise ValueError("Block diagram: too wide for a phone even top to bottom; shorten the texts")
            x_main -= over
        returns[0] = x_main + reach + lane0 / 2
        taps = {loop["at"][1] + 1: None for loop in self.loops if loop["level"] == 0}  # the arrows a local return leaves, and where
        y = self.y - h / 2 + ((size("small") + units(10.0)) if self.groups else 0.0)
        centres, stops, tops = {}, [], {}
        for k, element in enumerate(elements):
            gap = 0.0 if (k == 0 and not self.enter) else units(20.0) if names[k] is None else size("small") * 1.9
            named = gap  # the name stands beside the upper part of an arrow that something makes longer
            skirt = units(9.0) if gap and names[k] and k and any(group["last"] is elements[k - 1] for group in self.groups) else 0.0
            gap += skirt  # the name stands under the outline of the group that the arrow leaves
            if gap and names[k] and k in taps:
                gap += size("small")  # a local return leaves under the name
                taps[k] = y + skirt + size("small") * 1.9
                named -= size("small") * 0.3
            if gap and any(group["first"] is element for group in self.groups):
                gap += size("small") + units(8.0)  # room for the name of the group above its outline
            size_y = 2 * r if element["kind"] == "sum" else h
            if gap:
                fig.arrow(x_main, y, x_main, y + gap, "ink", "inkf")
                self.mark("line", PATH, "the forward path", x_main, y, x_main, y + gap)
                if names[k]:
                    fig.text(x_main + units(7.0), y + skirt + named / 2 + size("small") * 0.2, names[k], "s", raw=True)
                    self.mark_name(PATH, f"the name {plain_length(names[k])!r} on the forward path", x_main + units(7.0), y + skirt + named / 2 + size("small") * 0.2, names[k])
            stops.append((y, y + gap))
            y += gap
            centres[id(element)] = y + size_y / 2
            tops[id(element)] = (y, y + size_y)
            half = r if element["kind"] == "sum" else width / 2
            self.mark("box", PATH, f"{self.element_name(element)} of the forward path", x_main - half, y, x_main + half, y + size_y)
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
        if out and names[-1] and len(elements) in taps:
            out += units(6.0)  # a local return leaves above the name
        if out:
            fig.arrow(x_main, y, x_main, y + out, "ink", "inkf")
            self.mark("line", PATH, "the forward path", x_main, y, x_main, y + out)
            if names[-1]:
                fig.text(x_main + units(7.0), y + out * 0.72, names[-1], "s", raw=True)
                self.mark_name(PATH, f"the name {plain_length(names[-1])!r} on the forward path", x_main + units(7.0), y + out * 0.72, names[-1])
        stops.append((y, y + out))
        bottom = y + out
        for index, injection in enumerate(self.injections):
            cy, who = centres[id(injection["to"])], f"the injected signal {plain_length(injection['label'])!r}"
            fig.arrow(x_main + r + units(22.0), cy, x_main + r, cy, "ink", "inkf")
            fig.text(x_main + r + units(26.0), cy + size("small") * 0.35, injection["label"], "s", raw=True)
            self.mark("line", ("injection", index), who, x_main + r + units(22.0), cy, x_main + r, cy)
            self.mark_name(("injection", index), f"the name of {who}", x_main + r + units(26.0), cy + size("small") * 0.35, injection["label"])
        corners = []
        for index, loop in enumerate(self.loops):
            who, owner = self.return_name(loop), ("return", index)
            after = loop["at"][1]
            top, end = stops[after + 1]
            ty = top + units(9.0) if after + 1 == len(elements) else (top + end) / 2
            if loop["level"] == 0 and taps.get(after + 1) is not None:
                ty = taps[after + 1]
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
            for piece in ((leave, ty, x, ty), (x, ty, x, cy), (x, cy, edge, cy)):
                self.mark("line", owner, who, *piece)
            via, block_width = loop["via"], wide_of[loop["level"]]
            if not via:
                fig.polyline([(leave, ty), (x, ty), (x, cy)], "ink")
            else:
                span = ty - cy
                if len(via) * h + units(18.0) * (len(via) + 1) > span:
                    raise ValueError(f"Block diagram: the blocks of a feedback path do not fit beside the forward path: {who} has {len(via)} on its way back and "
                                     "room for fewer between its take-off point and its junction; drop a block or let the return reach round more of the path")
                gap = (span - len(via) * h) / (len(via) + 1)
                fig.polyline([(leave, ty), (x, ty)], "ink")
                at = ty
                for title, sub in via:
                    fig.arrow(x, at, x, at - gap, "ink", "inkf")
                    self.draw_block(x - block_width / 2, at - gap - h / 2, block_width, {"title": title, "sub": sub})
                    self.mark("box", owner, f"the block {plain_length(title)!r} of {who}", x - block_width / 2, at - gap - h, x + block_width / 2, at - gap)
                    at -= gap + h
                fig.line(x, at, x, cy, "ink")
            fig.arrow(x, cy, edge, cy, "ink", "inkf")
            for inner in loop["stems"]:
                fig.node(returns[inner["level"]], ty, "inkf")
            if loop["label"] and loop["level"] == 0:
                corners.append((owner, who, x, ty, loop["label"]))
            elif loop["label"]:
                bottom = max(bottom, ty) + size("small") * 1.5
                self.fits_a_phone(who, loop["label"])
                fig.text(self.left, bottom, loop["label"], "s secf", raw=True)
                bottom += size("small") * 0.4
        for group in self.groups:
            top, low = tops[id(group["first"])][0] - units(7.0), tops[id(group["last"])][1] + units(7.0)
            fig.rect(x_main - width / 2 - units(7.0), top, width + units(14.0), low - top, "sec dash o", units(6.0))
            self.mark_outline(group, x_main - width / 2 - units(7.0), top, x_main + width / 2 + units(7.0), low)
            fig.text(x_main + units(8.0), top - units(5.0), group["label"], "s secf", raw=True)
            self.mark_name(("group", id(group)), f"the name of the group {plain_length(group['label'])!r}", x_main + units(8.0), top - units(5.0), group["label"])
        # The name of a local return: beside its lane at the right, under its lower corner, where that place is free;
        # otherwise under the diagram with the names of the other returns.
        for owner, who, x, ty, label in corners:
            self.mark_name(owner, f"the name of {who}", min(x + lane0 / 2, self.right), ty + size("small") * 1.2, label, "end")
            if self.obstacle(self.marks[-1]) is None:
                fig.text(min(x + lane0 / 2, self.right), ty + size("small") * 1.2, label, "s secf", "end", raw=True)
                continue
            del self.marks[-1]
            bottom = max(bottom, ty) + size("small") * 1.5
            self.fits_a_phone(who, label)
            fig.text(self.left, bottom, label, "s secf", raw=True)
            bottom += size("small") * 0.4
        fig.see(self.y - h / 2, bottom)
        self.check_marks()

    def fits_a_phone(self, who: str, label: str) -> None:
        """The name of a return stands on one line under a diagram that runs top to bottom."""
        if self.left + widest(label) > self.right:
            raise ValueError(f"Block diagram: the name of {who} is wider than a phone, where it stands on one line under the diagram; shorten it")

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
        self.return_rules()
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
            self.mark("line", PATH, "the forward path", arrow["x0"], y, arrow["x1"], y)
            if arrow["name"] and arrow.get("dotted"):  # at the end of the arrow, clear of the dots and of what leaves them
                fig.text(arrow["x1"] - units(9.0) - arrow.get("short", 0.0), y - units(6.0), arrow["name"], "s", "end", raw=True)
                self.mark_name(PATH, f"the name {plain_length(arrow['name'])!r} on the forward path", arrow["x1"] - units(9.0) - arrow.get("short", 0.0), y - units(6.0),
                               arrow["name"], "end")
            elif arrow["name"]:
                fig.text((arrow["x0"] + arrow["x1"]) / 2 - units(3.0) + arrow.get("aside", 0.0), y - units(6.0), arrow["name"], "s", "middle", raw=True)
                self.mark_name(PATH, f"the name {plain_length(arrow['name'])!r} on the forward path", (arrow["x0"] + arrow["x1"]) / 2 - units(3.0) + arrow.get("aside", 0.0),
                               y - units(6.0), arrow["name"], "middle")
        for element in self.elements:
            rows = (y, y) if not element.get("shared") else (y, self.lower.y) if self.lower is not None else (self.upper.y, y)
            half = r if element["kind"] == "sum" else h / 2
            self.mark("box", PATH, f"{self.element_name(element)} of the forward path", element["x0"], rows[0] - half, element["x0"] + element["w"], rows[1] + half)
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
        # Where each return leaves the forward line and where it enters.
        below = self.upper is not None  # the lower of two channels has its free side below: its injected signals enter there
        for loop in self.loops:
            after = loop["at"][1]
            arrow = self.arrows[after + 1]
            loop["tx"] = arrow["x0"] + (arrow["x1"] - arrow["x0"]) * 0.5 if after + 1 < len(self.arrows) - 1 else arrow["x0"] + units(9.0)
            loop["sx"] = self.centre(loop["to"])
            if self.ring:  # the return leaves the last block itself, from its lower edge
                loop["tx"] = self.centre(self.elements[-1])
            if loop["sx"] >= loop["tx"]:
                raise ValueError("Block diagram: a feedback path returns to a junction before its take-off point")
        # An injected signal that enters under a return (a feed-forward inside a loop) stands between the line and that
        # return, which stands off by the height of the signal's name. The name keeps clear of the returns beside it.
        facing = [loop for loop in self.loops if (loop["level"] > 0) == below]
        covered = any(loop["sx"] < self.centre(injection["to"]) < loop["tx"] for injection in self.injections for loop in facing)
        stand_off = size("small") + units(10.0) if covered else 0.0
        grouped = size("small") + units(8.0) if self.groups else 0.0  # the name of a group, above its outline
        highest, deepest = y - h / 2, 0.0
        # Injections from above; in the lower of two channels from below.
        for index, injection in enumerate(self.injections):
            cx, who = self.centre(injection["to"]), f"the injected signal {plain_length(injection['label'])!r}"
            top = y + h / 2 + units(16.0) if below else y - h / 2 - units(16.0) - grouped
            fig.arrow(cx, top, cx, y + r if below else y - r, "ink", "inkf")
            base = top + units(3.0) + size("small") * 0.8 if below else top - units(5.0)
            half = widest(injection["label"]) / 2
            walls = [x for loop in facing for x in (loop["sx"], loop["tx"])]
            low = max([self.left] + [x + units(5.0) for x in walls if x < cx])
            high = min([self.right] + [x - units(5.0) for x in walls if x > cx])
            if high - low < 2 * half:
                raise ValueError(f"Block diagram: the name of {who} is longer than the room between the returns beside it; shorten it")
            mid = min(max(cx, low + half), high - half)
            fig.text(mid, base, injection["label"], "s", "middle", raw=True)
            self.mark("line", ("injection", index), who, cx, top, cx, y + r if below else y - r)
            self.mark_name(("injection", index), f"the name of {who}", mid, base, injection["label"], "middle")
            deepest = max(deepest, base + size("small") * 0.4) if below else deepest
        # Feedback paths below.
        drop = h / 2 + units(18.0)
        via_drop = h + units(16.0)
        levels = sorted({loop["level"] for loop in self.loops if loop["level"] > 0})
        has_via = {level: any(loop["via"] for loop in self.loops if loop["level"] == level) for level in sorted({loop["level"] for loop in self.loops})}
        has_name = {level: any(loop["label"] for loop in self.loops if loop["level"] == level) for level in has_via}
        offsets = {}
        if 0 in has_via:  # a local return runs above the line, above the name of a group and above a signal injected under it
            offsets[0] = y - (via_drop if has_via[0] else drop) - grouped - stand_off
        uprights = sorted([x for loop in self.loops if loop["level"] == 0 for x in (loop["sx"], loop["tx"])] + [self.centre(i["to"]) for i in self.injections])
        for group in self.groups:
            x0, x1 = group["first"]["x0"] - units(8.0), group["last"]["x0"] + group["last"]["w"] + units(8.0)
            top = y - h / 2 - units(8.0)
            fig.rect(x0, top, x1 - x0, h + units(16.0), "sec dash o", units(6.0))
            self.mark_outline(group, x0, top, x1, top + h + units(16.0))
            start, long = x0 + units(2.0), text_width(group["label"], "small")
            for x in uprights:  # the name begins beyond a line that comes down through its place, while it still ends above its outline
                if start - units(4.0) < x < start + long + units(4.0) and x + units(5.0) + long <= x1:
                    start = x + units(5.0)
            fig.text(start, top - units(6.0), group["label"], "s secf", raw=True)
            self.mark_name(("group", id(group)), f"the name of the group {plain_length(group['label'])!r}", start, top - units(6.0), group["label"])
            highest = min(highest, top - units(6.0) - size("small"))
        # Each level has a lane of its own, as far under the one before as that one's blocks and name, and its own blocks, need.
        for k, level in enumerate(levels):
            if k == 0:
                offsets[level] = y + (via_drop if has_via[level] else drop) + (stand_off if below else 0.0)
                continue
            before = levels[k - 1]
            as_before = (h / 2 - units(6.0) if has_via[before] else 0.0) + (via_drop if has_via[level] else units(22.0))
            least = (h / 2 if has_via[before] else 0.0) + (units(22.0) if has_name[before] else 0.0) + (h / 2 if has_via[level] else 0.0)
            offsets[level] = offsets[before] + max(as_before, least)
        for index, loop in enumerate(self.loops):
            who, owner = self.return_name(loop), ("return", index)
            tx, sx = loop["tx"], loop["sx"]
            start = y + h / 2 if self.ring else y
            fy = offsets[loop["level"]]
            up = loop["level"] == 0
            if not self.ring:
                fig.node(tx, y, "inkf")
            reach = r if loop["to"]["kind"] == "sum" else h / 2
            for piece in ((tx, start, tx, fy), (tx, fy, sx, fy), (sx, fy, sx, y - reach if up else y + reach)):
                self.mark("line", owner, who, *piece)
            via = loop["via"]
            if not via:
                fig.polyline([(tx, start), (tx, fy), (sx, fy)], "ink")
            else:
                widths = [self.block_text_width({"title": title, "sub": sub}) for title, sub in via]
                widths = [max(widths)] * len(widths)
                span = tx - sx
                if sum(widths) + units(24.0) * (len(via) + 1) > span:
                    raise ValueError(f"Block diagram: the blocks of a feedback path do not fit under the forward path: {who} has {len(via)} on its way back "
                                     "and room for fewer between its take-off point and its junction; shorten their texts, drop a block or let the return "
                                     "reach round more of the path")
                gap = (span - sum(widths)) / (len(via) + 1)
                fig.polyline([(tx, start), (tx, fy)], "ink")
                x = tx
                for (title, sub), w in zip(via, widths):
                    fig.arrow(x, fy, x - gap, fy, "ink", "inkf")
                    self.draw_block(x - gap - w, fy, w, {"title": title, "sub": sub})
                    self.mark("box", owner, f"the block {plain_length(title)!r} of {who}", x - gap - w, fy - h / 2, x - gap, fy + h / 2)
                    x -= gap + w
                fig.line(x, fy, sx, fy, "ink")
            fig.arrow(sx, fy, sx, y - reach if up else y + reach, "ink", "inkf")
            for inner in loop["stems"]:
                fig.node(tx, offsets[inner["level"]], "inkf")
            half = widest(loop["label"]) / 2 if loop["label"] else 0.0
            if 2 * half > self.right - self.left:
                raise ValueError(f"Block diagram: the name of {who} is wider than the figure; shorten it")
            if up:
                top = fy - (h / 2 if via else 0.0)
                if loop["label"]:
                    mid = min(max((sx + tx) / 2, self.left + half), self.right - half)
                    fig.text(mid, top - units(5.0), loop["label"], "s secf", "middle", raw=True)
                    self.mark_name(owner, f"the name of {who}", mid, top - units(5.0), loop["label"], "middle")
                    top -= units(5.0) + size("small")
                highest = min(highest, top)
                continue
            bottom = fy + (h / 2 if via else 0.0)
            if loop["label"]:
                label_y = bottom + size("small") * 1.3
                mid = (sx + tx) / 2
                mid = min(max(mid, self.left + half), self.right - half)
                fig.text(mid, label_y, loop["label"], "s secf", "middle", raw=True)
                self.mark_name(owner, f"the name of {who}", mid, label_y, loop["label"], "middle")
                bottom = label_y + size("small") * 0.4
            deepest = max(deepest, bottom)
        fig.see(highest, max(deepest, y + h / 2))
        self.check_marks()
        if fig.fixed and max(deepest, y + h / 2) > fig.height:
            raise ValueError(f"Block diagram: a frame of an interactive figure has a fixed canvas of {n(fig.height)} units, and this diagram reaches "
                             f"{n(max(deepest, y + h / 2))}; give the frames more height, or the returns fewer blocks and names")
        summit = min(mark[4] for mark in self.marks)
        if summit < -size("small") * 0.5:  # the room between the title and the drawing area takes half a line and no more
            raise ValueError(f"Block diagram: the diagram reaches {n(-summit)} units above its drawing area, into the title; "
                             f"give it y={n(-(-(y - summit) // 1))} or more")
        if self.lower is not None:
            self.lower.draw()
            self.draw_links()
