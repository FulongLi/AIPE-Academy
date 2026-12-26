# Diode rectifiers, single- and three-phase

> Module: `pe.rectifiers` · Rectifiers and power factor correction, lesson 1 · Level: undergraduate · Suggested time: 50 minutes · Lab: `labs/power-electronics/rectifier_diode.py`

Most converters start at the grid, and the first thing behind the plug is a bridge of diodes. It is the simplest converter there is, and it treats the grid badly.

## What you will be able to do

- Find the DC voltage and its ripple behind a single-phase bridge with a capacitor, and behind a three-phase bridge with an inductor.
- Describe the line current of both, and name its harmonics.
- Compute the power factor of a current that is not sinusoidal.

## The key picture

![Two circuits: a single-phase diode bridge with a capacitor and a load, and a three-phase diode bridge with an inductor and a load](../../../assets/power-electronics/rectifiers-and-inverters/r2-circuits.svg)

*Figure 1. The two rectifiers of this lesson: four diodes with a capacitor, and six diodes with an inductor.*

A diode conducts when the voltage across it is positive. In a bridge, the line with the highest voltage is therefore connected to the positive output and the line with the lowest voltage to the negative one. The output is the rectified line voltage, and nothing can be controlled.

What the line current looks like is decided by what stands behind the bridge: a capacitor, which holds the voltage, or an inductor, which holds the current.

## A capacitor: the current comes in pulses

![Two panels over one line period: the capacitor voltage follows the rectified source voltage near each crest and falls slowly in between; the line current is one short tall pulse before each crest](../../../assets/power-electronics/rectifiers-and-inverters/r2-single.svg)

*Figure 2. Single-phase bridge with a capacitor and a load of constant power. On the AIPE website the capacitor can be changed.*

The capacitor is charged to the peak of the line voltage, $$\hat{V} = \sqrt{2}\,V$$, where $$V$$ is its RMS value. While the source is below the capacitor voltage, all diodes block and the load discharges the capacitor. A load of power $$P$$ lowers its voltage by about

$$
\Delta V \approx \frac{P}{2\,f\,C\,\hat{V}}
$$

in a half period of the line frequency $$f$$, which is 50 Hz in this lesson. Only near the next crest does the source exceed the capacitor voltage again. In that short time the capacitor takes back all the charge it gave, so the current is a tall pulse.

A larger capacitor gives less ripple, a shorter pulse and a higher peak.

## What the pulse does to the grid

![Eight bars for the odd harmonics from the first to the fifteenth: the fundamental and, almost as tall, the third, then slowly falling](../../../assets/power-electronics/rectifiers-and-inverters/r2-harmonics.svg)

*Figure 3. Harmonics of the line current of Figure 2.*

A periodic current is a sum of harmonics, as [Periodic waveforms: average, RMS and harmonics](../../foundations/circuits/periodic-waveforms-average-rms-and-harmonics.md) showed. With a sinusoidal voltage only the fundamental carries power. The harmonics add to the RMS value, and so to the heating of every wire and transformer, without delivering anything.

The power factor says how much of the current is useful:

$$
\lambda = \frac{P}{V\,I} = \frac{I_1}{I}\,\cos\varphi_1
$$

Here $$I$$ is the RMS value of the current, $$I_1$$ that of its fundamental and $$\varphi_1$$ the angle between the fundamental and the voltage.

## An inductor: the current comes in blocks

![Two panels over one period: three phase voltages with the six-pulse DC voltage above them, and the current of one line as a positive block, a pause and a negative block](../../../assets/power-electronics/rectifiers-and-inverters/r2-three.svg)

*Figure 4. Three-phase bridge with an inductor that keeps the DC current constant.*

Six diodes on three lines connect, at every instant, the highest line to the positive output and the lowest to the negative. The output follows the crests of the line-to-line voltages. With their RMS value $$V_{LL}$$ its average is

$$
V_d = \frac{3\sqrt{2}}{\pi}\,V_{LL}
$$

and its ripple has six times the line frequency, 300 Hz here. With an inductor behind the bridge, each line carries the DC current for a third of the period in each direction. Such blocks hold no third harmonic; their fifth is 20 % and their seventh 14 % of the fundamental.

## Three rectifiers compared

![Three bars: the power factor of the single-phase bridge with a capacitor, of the single-phase bridge with an inductor and of the three-phase bridge with an inductor](../../../assets/power-electronics/rectifiers-and-inverters/r2-factor.svg)

*Figure 5. Power factor of the three rectifiers.*

The blocks of the three-phase bridge lie in phase with the voltage and are close to a sine in their RMS value. The pulses of the capacitor-fed bridge are far from it. A single-phase bridge with an inductor draws a rectangular current and lies between the two.

Standards limit the harmonics an appliance may draw, and a bridge with a capacitor alone does not meet them above a small power.

The DC voltage of a diode bridge is also tied to the line voltage. The three-phase inverter of the next module needs 800 V, more than the 540 V a bridge makes from the same grid.

## Worked example

A single-phase bridge on 230 V with 1000 μF and a load of constant power of 1 kW, and a three-phase bridge on 400 V with an inductor and 10 kW. The values are assumed; ideal diodes, a source without impedance.

1. Single-phase: the capacitor is charged to 325 V and the ripple is 28 V. The estimate above gives slightly more, because the discharge ends before the half period does.
2. The lab finds that the diodes conduct for 1.4 ms in each half period, and the current peaks at 45 A.
3. The line current is 9.8 A RMS where a sinusoidal current would be 4.3 A. The power factor is 0.44.
4. Three-phase: the average DC voltage is 540 V and the DC current 18.5 A.
5. Its power factor is 0.955.

These are calculations on ideal elements, not a measurement; they describe no product. The inductance of a real source widens the pulse and lowers its peak.

## Try it

```sh
python labs/power-electronics/rectifier_diode.py
python labs/power-electronics/rectifier_diode.py --capacitance 470e-6
python labs/power-electronics/rectifier_diode.py --power 500
```

The script needs only Python and uses no AIPE tool. It checks that the energy drawn from the source in a half period is the energy the load takes.

Predict first: the capacitor is 470 μF instead of 1000 μF. What happens to the ripple, to the peak of the current and to the power factor?

## Check yourself

1. A single-phase bridge with a large capacitor is connected to a 120 V line. To which voltage is the capacitor charged?
2. It feeds 300 W at 60 Hz from 1500 μF. Estimate the ripple.
3. A load draws 500 W from 230 V with a line current of 4.0 A RMS. What is its power factor?
4. A three-phase bridge with an inductor is connected to a 480 V grid. What is its average DC voltage?
5. Why does the line current of the three-phase bridge hold no third harmonic?

<details><summary>Answers</summary>

1. To the peak: 1.414 × 120 V = 170 V.
2. 300 W/(2 × 60 Hz × 1500 μF × 170 V) = 9.8 V.
3. 500 W/(230 V × 4.0 A) = 0.54.
4. 1.35 × 480 V = 648 V.
5. The three line currents have the same shape, shifted by a third of the period. Their third harmonics would be in phase and would have to return through a fourth wire, which a bridge does not have: the three currents add to zero at every instant.

</details>

## Where AIPE uses this

No AIPE tool computes a diode rectifier today. [AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/tree/v0.6.0) was read at release v0.6.0 for this lesson and not run: it holds a dual active bridge, the three-phase two-level inverter and the sizing of five DC-DC stages, and no rectifier. The lab of this lesson uses no AIPE tool.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- N. Mohan, T. M. Undeland and W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 3rd edition, Wiley, 2003: the chapter on line-frequency diode rectifiers.
- R. W. Erickson and D. Maksimović, *Fundamentals of Power Electronics*, 3rd edition, Springer, 2020: the chapters on power and harmonics in nonsinusoidal systems and on line-commutated rectifiers.
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Switching simulation with ngspice](../modelling-and-control/switching-simulation-with-ngspice.md). Next: [Power factor correction with a boost rectifier](power-factor-correction-boost-rectifier.md).
