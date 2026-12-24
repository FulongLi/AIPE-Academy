# Thermal networks and heat-sink selection

> Module: `pe.thermal` · Thermal management, lesson 1 of 3 · Level: undergraduate · Suggested time: 45 minutes · Lab: `labs/power-electronics/thermal_chain.py`

Loss leaves the device as heat, and the path it takes decides how hot the junction runs. This lesson reads that path as a circuit and chooses the heat sink.

## What you will be able to do

- Compute junction, case and sink temperature from a chain of thermal resistances.
- Account for several devices that share one heat sink.
- Choose the largest heat-sink resistance that keeps the junction within its limit.

## The key picture

![Four temperatures along the heat path: junction 120.3, case 115.3, heat sink 112.8 and ambient 40 degrees Celsius, below the design limit of 150 and the device limit of 175 degrees](../../../assets/power-electronics/losses-and-thermal/t3-ladder.svg)

*Figure 1. Temperatures along the heat path of one device at rated power.*

## Heat flow as a circuit

![A heat path drawn as a circuit: the loss as a source, three thermal resistances in series from junction to case, case to sink and sink to ambient, and the ambient temperature as the reference](../../../assets/power-electronics/losses-and-thermal/t3-analogy.svg)

*Figure 2. The heat path of one device on its own heat sink, as a circuit.*

In steady state the temperature difference across a part of the path is proportional to the heat that flows through it, $$\Delta T = R_{th}\,P$$. The thermal resistance $$R_{th}$$, in kelvin per watt, plays the part of an electrical resistance, and resistances in series add:

$$
T_j = T_a + P\,(R_{th(j-c)} + R_{th(c-s)} + R_{th(s-a)})
$$

Junction to case belongs to the device and is given in its datasheet. Case to sink is the interface, and sink to ambient is the heat sink with its airflow.

## Several devices on one sink

![Six devices in a row, each with its own path to one common heat sink at 112.8 degrees, and a single resistance of 1.2 kelvin per watt from the sink to the ambient](../../../assets/power-electronics/losses-and-thermal/t3-shared-sink.svg)

*Figure 3. The six devices of the inverter on one heat sink.*

The six devices of the inverter sit on one heat sink. The sink carries the sum of their losses, and its temperature is common to all:

$$
T_s = T_a + R_{th(s-a)} \sum_k P_k
$$

Each junction then sits above the sink by its own loss times the sum of its own two resistances. Reading the sink resistance against the loss of one device is the usual mistake here: with six equal devices it counts six times.

## Choosing the heat sink

![Junction temperature against heat-sink resistance: a straight line that reaches the design limit of 150 degrees at 1.69 kelvin per watt; the chosen 1.2 kelvin per watt gives 120.3 degrees](../../../assets/power-electronics/losses-and-thermal/t3-sink-selection.svg)

*Figure 4. Junction temperature against the resistance from sink to ambient.*

The design runs backwards. The junction limit $$T_{j,max}$$ chosen for the design, the ambient temperature and the loss are given. The unknown is the largest sink resistance that still holds the limit with $$N$$ equal devices:

$$
R_{th(s-a)} \le \frac{T_{j,max} - T_a - P\,(R_{th(j-c)} + R_{th(c-s)})}{N\,P}
$$

A design limit below the absolute limit of the device leaves room for what the calculation omits: uneven sharing, an ageing interface, a hot spot on the sink. A catalogue resistance holds for a stated airflow or, in free convection, for a stated temperature rise.

## The interface

![Two stacked bars of the temperature rise: 72.8 kelvin across the heat sink, 2.5 across an insulating pad or 1.0 across grease, and 5.1 from case to junction](../../../assets/power-electronics/losses-and-thermal/t3-interface.svg)

*Figure 5. Where the temperature rise occurs, with an insulating pad and with grease alone.*

Between case and sink the heat crosses a thin layer: grease, or an insulating pad where the case is live. In this design it matters little, because the heat sink takes 91 % of the rise.

That changes when a large, well-cooled sink serves a small package. Junction to case and the interface then dominate, and no heat sink can make up for them.

## The ambient is part of the design

![Junction temperature against ambient temperature: a straight line with slope one, at 120.3 degrees for 40 degrees ambient and at the design limit of 150 degrees for 69.7 degrees ambient](../../../assets/power-electronics/losses-and-thermal/t3-ambient.svg)

*Figure 6. Junction temperature against ambient temperature at the same loss.*

Every kelvin of ambient temperature appears at the junction, as long as the loss stays the same. Ambient here means the air that reaches the heat sink inside the enclosure, not the room. A rating is therefore always a rating at a stated ambient temperature.

## Worked example

Six of the representative devices on one heat sink, each losing 10.105 W, the loss at 150 °C of the lesson on [loss estimation](conduction-and-switching-loss-estimation.md). The thermal resistances and the ambient temperature of 40 °C are **assumed**.

1. Heat sink: 40 °C + 1.2 K/W × 60.6 W = 112.8 °C, which is itself a limit for touch and for parts mounted nearby.
2. Case: 0.25 K/W × 10.105 W = 2.53 K more, 115.3 °C. Junction: 0.5 K/W × 10.105 W = 5.05 K more, 120.3 °C.
3. Seen from one device: 0.5 + 0.25 + 6 × 1.2 = 7.95 K/W, and 40 °C + 7.95 K/W × 10.105 W = 120.3 °C.
4. Largest sink resistance for 150 °C: (150 − 40 − 10.105 × 0.75)/(6 × 10.105) = 1.69 K/W. For the device limit of 175 °C, with the loss at 175 °C, 10.85 W: 1.95 K/W. With the chosen 1.2 K/W the junction stays 29.7 K below the design limit.
5. Grease alone, 0.10 K/W, instead of the pad: the junction is 1.5 K cooler, 118.8 °C.
6. Ambient: the design limit is reached at 69.7 °C.
7. A cheaper sink of 1.8 K/W: 156.7 °C, 6.7 K above the design limit, and more in reality, because the loss was taken at 150 °C.

Model results with assumed figures, not measurements. Steady state, no heat spreading in the sink and no other heat path; the temperatures are means over the output period. The loss was taken at 150 °C whatever the junction temperature, which the lesson on the [electro-thermal loop](electro-thermal-iteration.md) corrects.

## Try it

```sh
python labs/power-electronics/thermal_chain.py
python labs/power-electronics/thermal_chain.py --r-sa 1.8
python labs/power-electronics/thermal_chain.py --t-ambient 60 --r-cs 0.1
```

The script needs only Python; with the optional AIPE tools installed it also compares its junction temperature with theirs. Predict first: with 1.8 K/W, how much hotter is the heat sink than with 1.2 K/W?

## Check yourself

1. A device loses 20 W. Junction to case is 0.8 K/W, case to sink 0.2 K/W, sink to ambient 2.0 K/W, and the ambient is at 30 °C. What is the junction temperature?
2. Four such devices share that heat sink. What is the junction temperature now?
3. For the four devices, what is the largest sink resistance that keeps the junction at 125 °C?
4. The ambient rises from 30 °C to 50 °C at unchanged loss. What happens to the junction temperature?
5. In question 2, which resistance should be attacked first, and why?

<details><summary>Answers</summary>

1. 30 °C + 20 W × 3.0 K/W = 90 °C.
2. Sink: 30 °C + 2.0 K/W × 80 W = 190 °C. Junction: 20 W × 1.0 K/W more, 210 °C. Far too hot.
3. (125 − 30 − 20 × 1.0)/(4 × 20) = 0.9375, so 0.93 K/W at most.
4. It rises by 20 K as well.
5. The heat sink. It carries 80 W through 2.0 K/W, which is 160 K of the 180 K rise; the device and the interface together account for 20 K.

</details>

## Where AIPE uses this

[AIPE Thermal Design](https://github.com/AIPE-Labs/AIPE-Thermal-Design/blob/v0.3.2/docs/models.md) computes this network for any number of switch positions on shared sinks. With it installed, the lab hands it the same six devices and resistances and prints both junction temperatures; they agree to within rounding.

The tool also estimates the resistance of a plate-fin heat sink from its geometry and airflow, which this lesson takes as a given number. Those results are correlation estimates with a stated range of validity, not flow simulations and not measurements.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- N. Mohan, T. M. Undeland and W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 3rd edition, Wiley, 2003: the chapter on component temperature control and heat sinks.
- J. G. Kassakian, D. J. Perreault, G. C. Verghese and M. F. Schlecht, *Principles of Power Electronics*, 2nd edition, Cambridge University Press, 2023: the chapter on thermal modelling and heat sinking.
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous module: [Loss budget and the efficiency curve](loss-breakdown-and-efficiency-curves.md). Next: [Transient thermal design](transient-thermal-design.md).
