# Output filters: L, LC and LCL

> Module: `pe.inverters` · Inverters and filters, lesson 2 · Level: undergraduate · Suggested time: 50 minutes · Lab: `labs/power-electronics/inverter_output_filter.py`

An inverter does not make a sine. It makes pulses whose average is a sine, and a filter must keep the rest away from the grid or the load.

## What you will be able to do

- Say where the harmonics of an inverter voltage lie and what an inductor does to them.
- Size an LCL filter step by step and find its resonance frequency.
- Explain what a damping resistor does to the resonance, to the attenuation and to the loss.

## The key picture

![Three circuits: three filters, one phase each, between a source of pulsed voltage and the grid or a load: an inductor; an inductor with a capacitor; an inductor, a capacitor with a small series resistor, and a second inductor](../../../assets/power-electronics/rectifiers-and-inverters/f2-filters.svg)

*Figure 1. The three filters of this lesson, one phase each; the bridge is drawn as a source of pulsed voltage.*

Towards a grid, which is a voltage of its own, the simplest filter is an inductor: it turns the difference of two voltages into a current. Towards a load that needs a voltage, a capacitor across the load is added, and inductor and capacitor form an LC filter. The LCL filter puts that capacitor between two inductors and is the usual choice towards a grid.

## What must be filtered

![A line spectrum with three groups of lines, near 10, 20 and 30 kilohertz, and nothing between them](../../../assets/power-electronics/rectifiers-and-inverters/f2-harmonics.svg)

*Figure 2. Harmonics of the phase voltage of the three-phase bridge of the earlier lessons.*

The voltage of the bridge holds its fundamental and, far above it, groups of harmonics around the multiples of the switching frequency. Between the fundamental and the first group there is nothing. A filter therefore has room: it must pass the fundamental and stop everything from the first group upwards.

## One inductor, or three elements

![Two falling curves on logarithmic axes: a straight dashed line for the inductor and a solid line for the LCL filter, which has a hump at its resonance and then falls far more steeply; a dotted line marks the switching frequency](../../../assets/power-electronics/rectifiers-and-inverters/f2-response.svg)

*Figure 3. Grid current per volt of bridge voltage against frequency.*

An inductor $$L$$ lets a voltage of angular frequency $$\omega$$ drive the current $$1/(\omega L)$$ per volt. Ten times the frequency gives a tenth of the current. In the LCL filter the capacitor $$C$$ offers the harmonics a path that is easier than the grid-side inductor, and far above the resonance, without a damping resistor, the grid current per volt falls as

$$
\left\lvert\frac{I_g}{V}\right\rvert \approx \frac{1}{\omega^3\,L_1\,L_2\,C}
$$

with the converter-side inductor $$L_1$$ and the grid-side inductor $$L_2$$. Ten times the frequency now gives a thousandth. In between lies the resonance, where the capacitor and the two inductors exchange energy and the current per volt has a peak:

$$
f_{res} = \frac{1}{2\pi}\sqrt{\frac{L_1 + L_2}{L_1\,L_2\,C}}
$$

## Sizing in steps

![Three bars of the ripple of the grid current as a share of the fundamental: the inductor of the earlier lessons, a plain inductor with the total inductance of the LCL filter, and the LCL filter, which is far lower](../../../assets/power-electronics/rectifiers-and-inverters/f2-compare.svg)

*Figure 4. Ripple of the grid current with three filters.*

The converter-side inductor is chosen first, for the ripple current the switches may carry. The capacitor comes next: it draws reactive current at the grid frequency all the time, and a few per cent of the rated power is the usual allowance. The grid-side inductor then sets the attenuation.

Figure 4 shows the result for the worked example. Its middle bar is a plain inductor with the total inductance of the LCL filter: the capacitor does the work, not the added inductance.

The resonance that results must stay well above the grid frequency, where the control acts, and well below the switching frequency, where the harmonics begin. A common band is from ten times the grid frequency to half the switching frequency.

## Damping the resonance

![The response of the LCL filter over the dashed line of the inductor, for one value of the damping resistor: a hump at the resonance and a steep fall above it](../../../assets/power-electronics/rectifiers-and-inverters/f2-damping.svg)

*Figure 5. Response of the LCL filter with a resistor in series with each capacitor. On the AIPE website the resistor can be changed.*

At its resonance an LCL filter without loss lets any small disturbance drive a large current. A resistor $$R_d$$ in series with the capacitor limits that. A common starting value is a third of the reactance of the capacitor at the resonance:

$$
R_d \approx \frac{1}{3\,\omega_{res}\,C}
$$

The resistor costs twice. It carries the capacitor current and turns part of it into heat, and it makes the capacitor a worse path for the harmonics, so that more of them reach the grid. Damping by control, without a resistor, is the alternative.

## Worked example

The inverter of the earlier lessons on a grid of 400 V, switching at 10.05 kHz, with a phase current of 16.0 A RMS. The filter values are assumed and describe no product.

1. The inductor of 2.5 mH alone: a ripple of 0.74 A RMS in the grid current, 4.6 % of the fundamental.
2. Converter-side inductor of 1.5 mH: a ripple of 1.24 A RMS in the bridge.
3. Capacitor of 10 μF: its reactive power is 5.0 % of the rated power.
4. Grid-side inductor of 0.5 mH: the resonance lies at 2.6 kHz.
5. Damping resistor of 2.0 Ω: the three resistors together lose 13.2 W, and the ripple of the grid current is 0.56 %.

These are calculations on ideal elements, not a measurement. The inductance of the grid itself moves the resonance, and the control interacts with it.

## Try it

```sh
python labs/power-electronics/inverter_output_filter.py
python labs/power-electronics/inverter_output_filter.py --damping 0
python labs/power-electronics/inverter_output_filter.py --l-grid 0.2e-3
```

The script needs only Python and uses no AIPE tool. It takes the harmonics from the exact switching instants of the inverter lessons, and checks the filter against its limits at low and at high frequency.

Predict first: the damping resistor is removed. Does the ripple of the grid current at the switching frequency rise or fall, and what is lost?

## Check yourself

1. An inductor of 2 mH meets a harmonic of 50 V RMS at 10 kHz. What current flows?
2. An LCL filter has 1 mH, 20 μF and 1 mH. Where is its resonance?
3. An inverter switches at 8 kHz on a 50 Hz grid. Does that resonance lie in the usual band?
4. Give a starting value for the damping resistor of this filter.
5. Why does the damping resistor let more ripple through at the switching frequency?

<details><summary>Answers</summary>

1. 50 V/(6.283 × 10 kHz × 2 mH) = 0.40 A.
2. The square root of 2 mH/(1 mH × 1 mH × 20 μF) is 10000 rad/s, which is 1.59 kHz.
3. The band runs from 500 Hz to 4 kHz, so 1.59 kHz lies inside it.
4. The reactance of 20 μF at 10000 rad/s is 5.0 Ω, and a third of that is 1.7 Ω.
5. Above the resonance the capacitor is the path that takes the harmonics away from the grid. A resistor in series raises the impedance of that path, and at high frequency the branch is a resistor and no longer a capacitor.

</details>

## Where AIPE uses this

[AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/three-phase-inverter.md) models the inverter of this lesson with one inductor per phase and computes its current ripple; its documentation states that release v0.6.0 has no LCL filter. It was read for this lesson and not run. No AIPE tool sizes an output filter or checks a harmonic limit today, and the lab of this lesson uses none.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- M. Liserre, F. Blaabjerg and S. Hansen, "Design and control of an LCL-filter-based three-phase active rectifier", IEEE Transactions on Industry Applications, vol. 41, 2005.
- D. G. Holmes and T. A. Lipo, *Pulse Width Modulation for Power Converters: Principles and Practice*, Wiley-IEEE Press, 2003.
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Single-phase half- and full-bridge inverter](single-phase-inverter-and-pwm.md). Next: [Multilevel inverters: NPC, flying capacitor and cascaded H-bridge](multilevel-inverters.md).
