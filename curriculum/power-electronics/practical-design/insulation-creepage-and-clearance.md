# Insulation, creepage and clearance

> Module: `pe.practical` · Practical design · Level: undergraduate · Suggested time: 45 minutes · Lab: `labs/power-electronics/practice_insulation.py`

The isolated gate driver of the inverter holds the whole DC-link voltage across a few millimetres of board and plastic. This lesson shows which two distances that gap must keep, what sets them, and how to check a layout against distances that are given. It prepares for a design review and for the laboratory and replaces neither, and it is not compliance guidance: the distances a product needs are read from the applicable safety standard, in full, with a qualified reviewer, and its insulation is proven by dielectric tests.

## What you will be able to do

- Say what clearance and creepage guard against, and which inputs push each of them up.
- Measure both distances on a board with grooves, ribs, slots and an isolator.
- Check a layout against given distances and state the margin.

## The key picture

![Cross-section of a board with two copper conductors and a groove between them: a straight line through the air joins the conductors, and a longer line follows the surface down into the groove and up again](../../../assets/power-electronics/prototype-and-measurement/p6-two-distances.svg)

*Figure 1. Clearance and creepage between two conductors over a groove; a model drawing to scale.*

Clearance $$d_{cl}$$ is the shortest path through the air between two conductors, in metres. Creepage $$d_{cr}$$ is the shortest path between them along the surface of the insulation, and it is never the shorter one.

## Two threats, two distances

![A rectangular voltage that jumps between zero and 800 V with a small peak at each rising edge, a dashed line at the working voltage, and one narrow spike that rises to 3 kV](../../../assets/power-electronics/prototype-and-measurement/p6-voltages.svg)

*Figure 2. Voltage across the barrier of the high-side driver: steady working voltage, repetitive peak and an assumed transient. A model sketch, time not to scale.*

Air insulates until the field ionises it, and then it breaks down within microseconds. One short peak is enough, so clearance is set by the highest voltage $$\hat{U}$$ that can ever appear, a transient from outside included.

A surface fails slowly: dirt and moisture make it slightly conductive, small discharges char it, and over months a conducting track grows. This tracking is driven by the voltage that is always there, so creepage is set by the long-term working voltage.

The barrier of the [high-side driver](high-side-driving-and-isolation.md) carries the DC link of 800 V, and every turn-off adds a peak of 842 V. The transient of 3.0 kV is assumed, taken from no standard.

## Why the distances are so large

![Three bars of electric field: about 3 kV/mm at which air breaks down, 0.50 kV/mm for the transient across the given clearance of the barrier, and 0.24 kV/mm for the peak across the given clearance of the DC link](../../../assets/power-electronics/prototype-and-measurement/p6-field.svg)

*Figure 3. Uniform field at the given clearances against the round figure for air; a calculation.*

Between flat plates at sea level, dry air breaks down at roughly 3 kV/mm. Two flat conductors a distance $$d_{cl}$$ apart see the uniform field

$$
E = \frac{\hat{U}}{d_{cl}}
$$

in volts per metre. With the clearances given in this lesson, $$E$$ is 0.50 kV/mm across the barrier and 0.24 kV/mm across the DC link.

A sharp copper edge concentrates the field far above this average, and thinner air at altitude breaks down earlier, as Paschen's law describes. A clearance is never computed from the round figure.

Clearance grows with the transients the supply can deliver (its overvoltage category) and with altitude. Creepage grows with the working voltage, with the dirt of the environment (its pollution degree) and with a material that tracks easily (its material group, found from the comparative tracking index).

Reinforced insulation, which alone protects a person, asks more of both than basic insulation. IEC 60664-1 defines these terms.

## Grooves and ribs

![Four cross-sections of two conductors 5 mm apart: on a plain surface and over a narrow groove both paths are straight, over a wide groove the surface path dips into the groove, and over a rib both paths climb](../../../assets/power-electronics/prototype-and-measurement/p6-sections.svg)

*Figure 4. Four surfaces between the same two conductors, 5.0 mm apart; model drawings to scale.*

Where the copper cannot move apart, the surface can be made longer. A groove of depth $$h$$ between conductors a spacing $$s$$ apart gives

$$
d_{cr} = s + 2h
$$

but only if it is wide enough. Dirt bridges a narrow groove, so its path is counted straight across. The least width that counts is taken here as 1.5 mm, assumed, taken from no standard.

A rib bonded to the board without a gap lengthens both paths, because the air path must pass over its top. What a conformal coating is credited with is for the standard to decide.

## A slot must outrun the copper

![Plan view of two copper pads with a slot milled through the board between them: the clearance crosses the slot in a straight line, and the creepage path runs from the corner of one pad round one end of the slot to the corner of the other pad](../../../assets/power-electronics/prototype-and-measurement/p6-slot.svg)

*Figure 5. The DC-link pads with a slot 12 mm long; a model drawing to scale. On the AIPE website the length of the slot can be changed.*

On a board the usual groove is a slot milled through. The air path crosses it unchanged; the surface path has no bottom to follow and must go round one end.

A slot no longer than the copper it separates therefore gains nothing: the path runs straight past its end. Beyond the copper, with $$a$$ the strip of board between pad and slot, $$e$$ the length by which the slot outruns the pad at each end and $$w$$ the width of the slot, all in metres:

$$
d_{cr} = 2\sqrt{a^2 + e^2} + w
$$

## The isolator's own body

![Two plan views of an isolator's footprint with a row of pads at each side: with the board under the body free of copper both paths run from row to row, and with a trace under the body both paths start at the tip of the trace and are shorter](../../../assets/power-electronics/prototype-and-measurement/p6-isolator.svg)

*Figure 6. The same isolator with the board under it kept clear, and with a trace 3.2 mm under its body; model drawings to scale.*

An isolator bridges the barrier with its own body. The barrier is then as good as the shorter of two paths: the one on the board between the pad rows and the one over the package, which its maker states. A slot cannot rescue a package that is too narrow.

The board under the body must stay free of copper: in Figure 6 one careless trace shortens both distances from 10.5 mm to 7.3 mm.

## Worked example

The barrier of the high-side driver and the DC-link pads. Every distance is **assumed, taken from no standard**; the packages describe no product.

1. The barrier carries 800 V, with a peak of 842 V at every turn-off. Given for it: clearance 6.0 mm, creepage 10.0 mm.
2. A narrow package, pad rows 6.5 mm apart: the clearance is kept, the creepage is 3.5 mm short.
3. A wide package, rows 10.5 mm apart: both distances are kept.
4. The same package with the trace under it: creepage 7.3 mm, 2.7 mm short.
5. DC-link pads 5.0 mm apart, given 3.5 mm and 7.5 mm: the creepage is 2.5 mm short.
6. A slot 2 mm wide and 12 mm long between them: creepage 8.7 mm, a margin of 1.2 mm.

Distances on a model geometry against assumed values: not a measurement and not compliance guidance. A product's distances come from its standard and its reviewer.

## Try it

```sh
python labs/power-electronics/practice_insulation.py
python labs/power-electronics/practice_insulation.py --slot-length 0.008
python labs/power-electronics/practice_insulation.py --slot-width 0.001
```

The script needs only Python and uses no AIPE tool. It checks the paths it finds against closed-form results; it has no optional part and skips nothing. Predict first: with a slot only 1 mm wide, what is the creepage between the DC-link pads?

## Check yourself

1. Which voltage sets the clearance and which the creepage, and why are they not the same voltage?
2. Two conductors are 4 mm apart. A groove 2 mm wide and 1.5 mm deep lies between them and counts. Find clearance and creepage.
3. The groove of question 2 is made 0.5 mm wide, and a groove counts from 1.5 mm. Find the creepage.
4. Two pads face each other 5 mm apart. A slot 1.6 mm wide lies midway between them and outruns the pads by 4 mm at each end. Find clearance and creepage.
5. An isolator states 8 mm over its body; the board gives 9 mm between its pad rows; 8.5 mm of creepage are asked for. Does a slot under the body help?

<details><summary>Answers</summary>

1. The clearance is set by the highest peak, because air breaks down at once. The creepage is set by the long-term working voltage, because tracking needs time.
2. Clearance 4 mm, straight over the groove. Creepage 4 mm + 2 × 1.5 mm = 7 mm.
3. The groove is too narrow to count: the creepage is 4 mm, like the clearance.
4. Clearance 5 mm. With $$a$$ = (5 − 1.6)/2 mm = 1.7 mm: creepage 2 × √(1.7² + 4²) mm + 1.6 mm = 10.3 mm.
5. No. The slot lengthens the path on the board, but the path over the package stays 8 mm, which is 0.5 mm short. A wider package is needed.

</details>

## Where AIPE uses this

The [AIPE PCB Agent](https://github.com/AIPE-Labs/AIPE-PCB-Agent/blob/v0.4.1/docs/scope-and-limits.md) turns a table of insulation distances into design rules for its boards. Its statement of limits says that the values are inputs marked to be reviewed, that creepage is enforced as a copper-to-copper distance, and that slots, coating, the laminate's tracking index and package creepage are not evaluated.

The [AIPE CAD Agent](https://github.com/AIPE-Labs/AIPE-CAD-Agent/blob/v0.3.0/docs/outputs-and-checks.md) checks clearance through the air against values its caller supplies; it traces no surface path. No AIPE tool traces a creepage path round a slot, and none decides which distances a product needs.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- E. Kuffel, W. S. Zaengl and J. Kuffel, *High Voltage Engineering: Fundamentals*, 2nd edition, Newnes, 2000: the chapter on electrical breakdown in gases, for Paschen's law and the effect of non-uniform fields.
- IEC 60664-1, *Insulation coordination for equipment within low-voltage supply systems – Part 1: Principles, requirements and tests*: the standard that defines the terms used here. It is named for orientation only; none of its tables or values is used in this lesson, and a design reads it in its current edition together with its product standard.

Previous lesson: Pre-charge and converter protection (planned). This lesson builds on [High-side driving, bootstrap and isolation](high-side-driving-and-isolation.md) and closes the module.
