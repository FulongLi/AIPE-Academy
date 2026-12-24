# Loss budget and the efficiency curve

> Module: `pe.losses` · Switching losses and efficiency, lesson 2 of 2 · Level: undergraduate · Suggested time: 45 minutes · Lab: `labs/power-electronics/loss_budget.py`

Six switch positions are not the whole inverter. This lesson adds up every loss, sorts the sum by how it follows the load, and reads the efficiency curve from that.

## What you will be able to do

- Build the loss budget of a converter part by part.
- Sort losses into constant, proportional and square-law parts and find the load of best efficiency.
- Compute a weighted efficiency and say what a design change does to it.

## The key picture

![Loss of the 10 kW inverter by part at rated power: the switches lose 60.6 W of 95.7 W, the inductors 25.5 W, control and auxiliary supply 8 W](../../../assets/power-electronics/losses-and-thermal/t2-budget.svg)

*Figure 1. Loss budget of the 10 kW inverter at rated power.*

## Three kinds of loss

![Loss against load as three stacked parts: a constant 22.3 W, a part in proportion to the load and a part that grows with its square](../../../assets/power-electronics/losses-and-thermal/t2-three-kinds.svg)

*Figure 2. The same budget against load, sorted by how each part follows the load.*

Sorted by cause, a budget is a long list. Sorted by how each part follows the load $$x$$, the share of rated power, it has three terms:

$$
P_{loss}(x) = a + b\,x + c\,x^2
$$

Constant are the control supply, the gate drivers, the core loss and the switching loss that remains at no current. Proportional are voltage drops with a threshold and the part of the switching energy that grows with the current. Every resistance gives a square-law part: channels, windings, capacitors.

## The efficiency curve

![Efficiency against load: a steep rise at light load, a flat maximum of 99.15 percent at 60 percent load and a slow fall to 99.05 percent at rated power](../../../assets/power-electronics/losses-and-thermal/t2-efficiency-curve.svg)

*Figure 3. Efficiency of the inverter against load.*

Efficiency compares the loss with the power delivered:

$$
\eta = \frac{P_{out}}{P_{out} + P_{loss}}
$$

At light load the constant loss is divided by a small output and the efficiency collapses. At heavy load the square-law part takes over and the curve bends down gently. Between them lies a flat maximum.

## Where the peak lies

![Loss as a percentage of the output power against load: the constant part falls, the square-law part rises, and they cross at 60 percent load where the total is smallest](../../../assets/power-electronics/losses-and-thermal/t2-peak-condition.svg)

*Figure 4. Loss relative to output power, part by part.*

Relative to the output, the loss is $$a/x + b + c\,x$$. It is smallest where the falling term equals the rising one:

$$
x_{peak} = \sqrt{a/c}
$$

The proportional part $$b$$ lowers the whole curve and does not move the peak. A designer moves the peak by trading constant loss against resistance.

## One number for many loads

![Six bars for the load points of the European weighting, with the efficiency at each point; the weighted sum is 98.85 percent](../../../assets/power-electronics/losses-and-thermal/t2-weighted.svg)

*Figure 5. Weights of the European efficiency and the efficiency at each load point.*

A converter that spends its life at part load is poorly described by its efficiency at rated power. A weighted efficiency adds the efficiencies at several loads $$x_k$$ with weights $$g_k$$ that describe the use:

$$
\eta_w = \sum_k g_k\,\eta(x_k)
$$

The European weighting for solar inverters puts 48 % of the weight at half load and 20 % at full load. Another application needs other weights; the method stays.

## Design choices move the curve

![Three efficiency curves: this design, the same with twice the switching frequency, which lies lower everywhere, and with two devices in parallel, which is better at high load and worse at light load](../../../assets/power-electronics/losses-and-thermal/t2-variants.svg)

*Figure 6. Efficiency for three variants of the inverter.*

Twice the switching frequency adds switching loss at every load and lowers the whole curve. Two devices in parallel per position halve the resistance, but twice the output capacitance is switched. That is less square-law loss and more constant loss, and the peak moves to a higher load.

Whether the change pays depends on where the converter works. The weighted efficiency decides.

## Worked example

The 10 kW inverter at rated power, with the switch loss of the lesson before at 150 °C. Winding resistance (20 mΩ per phase), capacitor resistance (10 mΩ), core loss and auxiliary power are **assumed**.

1. Switches: 6 × 10.10 W = 60.6 W, of which 43.2 W conduction, 17.1 W switching and 0.33 W dead time.
2. Inductors: 15.5 W in the windings and 10.0 W in the cores. DC-link capacitor: 0.86 W. Gate drivers: 0.76 W. Control and auxiliary supply: 8.0 W.
3. Total: 95.7 W. Efficiency: 10 000/(10 000 + 95.7) = 99.05 %. The switches take 63 % of the loss.
4. Sorted by load: $$a$$ = 22.3 W, $$b$$ = 10.8 W and $$c$$ = 62.6 W at rated power.
5. Peak: √(22.3/62.6) = 0.60, so at 60 % load, with 99.15 %. Constant and square-law loss are both 22.3 W there.
6. Weighted: 0.03 × 95.60 + 0.06 × 97.66 + 0.13 × 98.67 + 0.10 × 98.97 + 0.48 × 99.14 + 0.20 × 99.05 = 98.85 %.
7. Twice the switching frequency: 113.2 W at rated power, 98.88 %, weighted 98.61 %. Two devices in parallel: 76.1 W, 99.24 %, peak at 81 % load, weighted 98.85 %, the same as before.

Model results with assumed figures, not measurements. An efficiency near 99 % is also hard to measure: an error of 0.1 % in each power reading is a tenth of the loss.

## Try it

```sh
python labs/power-electronics/loss_budget.py
python labs/power-electronics/loss_budget.py --load 0.5
python labs/power-electronics/loss_budget.py --f-sw 20100
python labs/power-electronics/loss_budget.py --parallel 2
```

The script needs only Python. Predict first: at half load, which parts of the budget stay exactly as they are?

## Check yourself

1. A converter has a constant loss of 30 W and a square-law loss of 120 W at rated power, and no proportional part. At which load is its efficiency best?
2. The converter of question 1 is rated 5 kW. What is its efficiency at that load?
3. A change lowers the proportional part $$b$$ and nothing else. What happens to the load of best efficiency?
4. A use is described by a weight of 0.7 at 30 % load, where the efficiency is 96 %, and 0.3 at full load, where it is 98 %. What is the weighted efficiency?
5. Two devices in parallel per position: which of $$a$$, $$b$$ and $$c$$ rise, and which fall?

<details><summary>Answers</summary>

1. √(30/120) = 0.5: at half load.
2. Loss 30 W + 120 W × 0.25 = 60 W at 2500 W output: 2500/2560 = 97.66 %.
3. It stays where it is. The curve is higher at every load.
4. 0.7 × 96 % + 0.3 × 98 % = 96.6 %.
5. $$c$$ falls, because the resistance halves. $$a$$ rises, because twice the capacitance and twice the gate charge are switched. $$b$$ stays about the same, since the two devices share the current.

</details>

## Where AIPE uses this

[AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/component-stress.md) computes the currents each part carries at an operating point, and the [AIPE Semiconductor Database](https://github.com/AIPE-Labs/AIPE-Semiconductor-Database/blob/v3.6.0/docs/loss-evaluation.md) turns those of the switches into loss, as in the lesson before. No AIPE tool assembles the whole budget with magnetic parts, capacitors and auxiliaries yet. This lab does it with two assumed constants; a model of core loss belongs to the magnetics module, which is planned.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- R. W. Erickson and D. Maksimović, *Fundamentals of Power Electronics*, 3rd edition, Springer, 2020: the chapters on steady-state equivalent circuits, losses and efficiency.
- N. Mohan, T. M. Undeland and W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 3rd edition, Wiley, 2003: losses of semiconductors and passive components.
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Estimating conduction and switching loss](conduction-and-switching-loss-estimation.md). Next module: [Thermal networks and heat-sink selection](thermal-networks-and-heatsink-selection.md).
