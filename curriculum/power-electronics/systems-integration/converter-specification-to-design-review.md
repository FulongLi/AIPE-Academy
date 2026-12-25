# From specification to design review

> Module: `pe.applications` · Systems and applications, lesson 1 · Level: undergraduate · Suggested time: 50 minutes · Lab: `labs/power-electronics/design_review.py`

An application asks for a converter that is efficient, reliable and compact, not for a junction temperature. This lesson turns such words into rows that can be checked, then checks the inverter of this course against them.

## What you will be able to do

- Turn an application requirement into specification rows: a quantity, a limit, a condition and a way to verify it.
- Review a design against those rows: margin, verdict and the class of evidence behind each.
- Find the tightest margin, recompute it at a worst case, and say what the review did not cover.

## The key picture

![Ten horizontal bars, one for each row of the review, each showing a design value as a share of its limit. The turn-off voltage peak at the top uses most of its limit and is marked; the short-circuit time at the bottom uses least](../../../assets/power-electronics/design-review/a1-review.svg)

*Figure 1. The design review of the course's inverter at an ambient of 40 °C, the tightest row at the top at 40 °C. The overload row takes its loss at a junction of 150 °C; the steady row solves loss and temperature together. On the AIPE website the ambient temperature can be changed.*

## A requirement becomes a row

![A curve of efficiency against load that rises steeply at light load and is nearly flat above half load, with a dashed line for the required efficiency; the range of light loads in which the curve lies below the line is shaded](../../../assets/power-electronics/design-review/a1-condition.svg)

*Figure 2. Efficiency over the load against an assumed requirement of 98.8 %.*

The application is assumed: feed 10 kW into a 400 V three-phase source from an 800 V DC link, in a cabinet at 40 °C, and be efficient, reliable and compact. None of the three adjectives can be checked.

A specification row has four parts: a quantity with its unit, a limit, the condition under which the limit holds, and how it will be verified: by analysis, by simulation or by measurement. "Efficient" becomes an efficiency of at least 98.8 %, at rated power, by analysis now and by measurement later.

Figure 2 shows why the condition belongs to the row. The same limit is met at rated power and missed below 23 % of it: a row without its condition has no verdict. "Compact" never became a quantity here, so it is not yet a requirement.

## Margins rank the risks

![Three pairs of horizontal bars, nominal and worst case. For the turn-off voltage peak and the modulation index the worst-case bar is a little longer than the nominal one; for the junction temperature it passes the limit](../../../assets/power-electronics/design-review/a1-corner.svg)

*Figure 3. Three rows at their nominal condition and at the worst case of this lesson.*

A row compares a design value $$x$$ with its limit $$x_{lim}$$. The margin is what is left, in the unit of the quantity and as a share of the limit:

$$
m = x_{lim} - x, \qquad m_r = \frac{x_{lim} - x}{x_{lim} - x_0}
$$

The reference $$x_0$$ is zero, except for a temperature, which is counted from the ambient. The row is met while $$m \ge 0$$, and the smallest $$m_r$$ is where the review spends its time. In Figure 1 that is the voltage peak at turn-off.

A margin at nominal conditions is the best case. The worst case here is assumed: the DC link within 5 % of 800 V, the ambient up to 55 °C, the on-resistance at its maximum of 1.3 times the typical value. Of the three rows in Figure 3, the one with the widest nominal margin is the one that fails.

## What moves the tightest margin

![Four horizontal bars, one for each input of the circuit model, spanning the margin of the turn-off voltage peak when that input is lowered and raised. The bar of the DC-link voltage is many times longer than the other three](../../../assets/power-electronics/design-review/a1-sensitivity.svg)

*Figure 4. The margin of the voltage peak with each input moved by 10 % either way.*

A sensitivity study moves one input at a time by the same step. Here the DC-link voltage dominates, because the peak is the link voltage plus a small overshoot.

Equal steps are not equal ignorance. The link voltage is known to a few per cent, while the loop inductance of 20 nH is assumed and could be far off. The review asks for evidence where the uncertainty is.

## Evidence, findings and what was left out

![Three horizontal bars that count the rows of the review by class of evidence: analysis and simulation share the rows equally, and the bar for measurement is empty](../../../assets/power-electronics/design-review/a1-evidence.svg)

*Figure 5. The rows of the review by the class of their evidence.*

Each row names its evidence: analytical (a formula), simulated (a circuit model stepped in time) or measured. Here the third class is empty in every row, because nothing in this course is measured. A review on paper can show that a design will not work; it cannot show that one does.

A finding has five parts: requirement, evidence, gap, action, owner. For the junction row the gap is that the requirement names no ambient range, the action is to state one and then lower the sink resistance, and the owner is the system engineer. An open item is closed by evidence.

The review also lists what it left out:

- EMC ([Conducted EMI and filter design](../practical-design/conducted-emi-and-filter-design.md)), and insulation distances ([Insulation, creepage and clearance](../practical-design/insulation-creepage-and-clearance.md));
- protection thresholds ([Pre-charge and converter protection](../practical-design/precharge-and-converter-protection.md)): the worst case here is normal operation, not a fault;
- synchronisation with the grid, beyond the [current loop](../ac-dc-and-dc-ac/dq-frame-and-current-loop.md);
- pulsed-current ratings, mechanics, cost and lifetime.

A tool or an AI assistant can compute the rows. A person decides what is acceptable, and signs. The rows are then closed on hardware: see [From schematic to prototype](../practical-design/from-schematic-to-prototype.md) and [Measuring efficiency and loss](../practical-design/measuring-efficiency-and-loss.md).

## Worked example

The inverter of this course at its rated operating point. Limits marked assumed describe no product and are taken from no standard.

1. Tightest row: the turn-off voltage peak, simulated at 842 V against the limit of 960 V that the gate-drive lessons set. The margin is 118 V, or 12.3 %.
2. Loss, taken with the junction at 150 °C: 95.7 W against the 121.5 W that the assumed 98.8 % allows.
3. Junction, with loss and temperature solved together: 113.2 °C, which is 36.8 K below the design limit of 150 °C.
4. The worst case, with the ambient at 55 °C and the largest on-resistance: 153.5 °C, above the limit. With the DC link at its upper tolerance the voltage peak is 882 V.
5. Sensitivity: a DC link 10 % higher leaves a margin of 38.5 V.
6. Evidence: five rows are analytical, five simulated, none measured.

Calculated and simulated values, not a measurement: the review prepares for the laboratory and does not replace it.

## Try it

```sh
python labs/power-electronics/design_review.py
python labs/power-electronics/design_review.py --t-ambient-max 70
python labs/power-electronics/design_review.py --dc-link-tolerance 0.1 --efficiency-min 0.99
```

The script needs only Python and the labs of the earlier lessons beside it, which it calls. It compares itself with no AIPE tool, because none reviews this inverter, and says so under `aipe`. Predict first: if the required efficiency is raised to 99 %, which row becomes the tightest?

## Check yourself

1. A requirement reads "the converter shall be quiet". What does it need to become a specification row?
2. A capacitor rated for 15 A RMS carries 12 A. What is the margin, in amperes and as a share of the limit?
3. A junction is at 125 °C with a limit of 150 °C in an ambient of 50 °C. What is the margin in kelvin, and as a share of the allowed rise?
4. A row has a relative margin of a third at nominal conditions. Why may it still be the row that fails?
5. All rows of a review are met. What may the review claim, and what not?

<details><summary>Answers</summary>

1. A quantity with a unit, such as a sound pressure level in dB(A) at a stated distance; a limit; a condition, such as rated power with the fan at full speed; and a verification, here a measurement.
2. 15 A − 12 A = 3 A, and 3 A/15 A = 20 %.
3. 150 °C − 125 °C = 25 K. The allowed rise is 150 °C − 50 °C = 100 K, so the margin is 25 %.
4. The margin holds at nominal conditions only. In this lesson the junction row has 33.4 % at nominal conditions and is not met at the worst case, where the ambient is hotter and the on-resistance larger.
5. That the calculated values meet their limits under the stated conditions and assumptions. Not that the converter works: nothing was measured, and what was left out was not looked at.

</details>

## Where AIPE uses this

[AIPE Workflows](https://github.com/AIPE-Labs/AIPE-Workflows/blob/v0.5.1/README.md) runs this chain for one design, a 10 kW dual active bridge. Its [example specification](https://github.com/AIPE-Labs/AIPE-Workflows/blob/v0.5.1/examples/dab-10kw/specification.yaml) states each constraint with its basis, the tasks produce evidence, and a gate ledger records which classes of evidence exist, from analytical to hardware qualification. The record is the Engineering State of [AIPE Core](https://github.com/AIPE-Labs/AIPE-Core/blob/v0.2.3/README.md).

The engine never asserts the review, experimental and hardware gates: they stay "not run" until a person and a laboratory fill them. No AIPE workflow covers this inverter.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- N. Mohan, T. M. Undeland and W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 3rd edition, Wiley, 2003: the part on practical converter design considerations.
- NASA, *NASA Systems Engineering Handbook*, NASA/SP-2016-6105 Rev 2, 2016: the sections on requirements definition, verification and technical reviews.
- On the AIPE website, [From Mission Profile to Lifetime](https://aipel.co.uk/resources/blog/mission-profile-lifetime-estimation/) treats the lifetime question this review leaves out, and [Double-Pulse Testing](https://aipel.co.uk/resources/blog/double-pulse-testing/) the measurement that would close the tightest row.

Previous written lesson: [The dq frame and the current loop](../ac-dc-and-dc-ac/dq-frame-and-current-loop.md). This lesson closes the taught course; its numbers come from the lessons that end with [Electro-thermal iteration](../losses-and-thermal/electro-thermal-iteration.md).
