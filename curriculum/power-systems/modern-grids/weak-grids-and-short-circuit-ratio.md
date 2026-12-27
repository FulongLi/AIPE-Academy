# Weak grids and the short-circuit ratio

> Module: `ps.grid-converters` · Grid-connected converters, lesson 3 of 4 · Level: undergraduate · Suggested time: 55 minutes · Lab: `labs/power-systems/ps_weak_grid.py`

At bus 4 the current of the course's converter hardly moves the voltage it measures. Behind a large grid impedance it does, and this lesson finds what follows for its voltage, its power and its PLL.

## What you will be able to do

- Compute the short-circuit ratio of a connection and turn it into a grid impedance on the converter's own base.
- Show how the voltage at the connection point answers the converter's own P and Q as the ratio falls, and find the power limit.
- Explain how the grid impedance enters the loop of the PLL and why a fast PLL on a weak grid loses stability, and name the remedies.

## The key picture

![A circuit from top to bottom: a stiff source of 1 per unit feeds the connection point through the grid reactance; at the connection point the converter stands as a current source, and the voltage there is lower than that of the source.](../../../assets/power-systems/modern-grids/ps16-connection.svg)

*Figure 1. The weak connection of the design: the converter as a current source behind a pure reactance to a stiff source, shown for a short-circuit ratio of 1.5.*

The short-circuit ratio compares the short-circuit power $$S_k$$ at the connection point, from [Three-phase faults and the short-circuit level](../network-analysis/symmetrical-fault-currents.md), with the rating $$S_r$$ of the converter, both in VA:

$$
\mathrm{SCR} = \frac{S_k}{S_r}, \qquad x = \frac{1}{\mathrm{SCR}}
$$

$$x$$ is the grid impedance in pu on the converter's own base: its rating of 11.11 kVA at 400 V, a base impedance of 14.4 Ω. Bus 4, with 1.362 MVA, has a ratio of 123. The design's weak connection has ratios from 20 down to 1.5.

All parameters are representative and assumed; every result is a model result, not a measurement.

## The voltage gives way as the power rises

![A plot of the voltage at the connection point against the injected power, one curve for each short-circuit ratio: each starts at the source voltage, falls as the power rises and turns back at its limit; the curve for the weakest connection turns back first, left of the line that marks the rating.](../../../assets/power-systems/modern-grids/ps16-voltage.svg)

*Figure 2. Voltage at the connection point against the power injected at unity power factor, shown for a short-circuit ratio of 1.5. On the AIPE website the short-circuit ratio can be changed.*

The source has the voltage $$E$$ and the connection point $$v$$, both in pu of nominal. The converter injects the active power $$p$$, in pu of its rating, at unity power factor. Its current $$p/v$$ is in phase with $$v$$, so the voltage across the reactance stands at right angles to $$v$$:

$$
E^2 = v^2 + \left(\frac{x\,p}{v}\right)^2
$$

This is the equation of [Voltage stability: how much power a feeder can deliver](../dynamics-and-stability/voltage-stability-and-the-pv-curve.md), and it has a solution only up to

$$
p_{max} = \frac{E^2}{2x}, \qquad v = \frac{E}{\sqrt 2}
$$

With $$E$$ = 1 the limit is half the short-circuit ratio, reached at 0.707 pu.

A grid-following converter sets a current, not a power. With the active current $$i_d$$, in pu of rated current, laid on the voltage it measures, that voltage leads the source by the angle $$\delta_0$$:

$$
\sin\delta_0 = \frac{x\,i_d}{E}
$$

$$
v = E\cos\delta_0
$$

$$
p = v\,i_d
$$

## Reactive power moves the limit

![A plot with three curves of the voltage against the injected power at a short-circuit ratio of 1.5: without reactive power the curve turns back before the power of the design; with reactive power supplied the curves start higher and turn back further right, and one passes through nominal voltage at the power of the design.](../../../assets/power-systems/modern-grids/ps16-reactive.svg)

*Figure 3. The same curve at a short-circuit ratio of 1.5 for three values of the reactive power the converter supplies at the connection point. With all 4.84 kvar at 10 kW the voltage would be 1.10 pu, outside the design's assumed voltage band.*

With the reactive power $$q$$ at the connection point, in pu of the rating and positive when supplied, the equation and its limit become

$$
E^2 = \left(v - \frac{x\,q}{v}\right)^2 + \left(\frac{x\,p}{v}\right)^2
$$

$$
p_{max} = \sqrt{\frac{E^4}{4x^2} + \frac{E^2 q}{x}}
$$

Supplying reactive power lifts the voltage and moves the limit out. At a ratio of 1.5 the limit rises from 0.75 pu to 1.01 pu with 0.3 pu of reactive power, for which $$v$$ = 1 at the design's 10 kW, 0.9 pu; the current is then 0.949 pu.

With all the rating leaves beside 10 kW, 4.84 kvar or 0.436 pu, the limit is 1.10 pu. Both are limits of the network equation, not powers this converter can give: the currents there, 1.25 pu and 1.33 pu, exceed its assumed 1.2 pu.

## The grid reactance inside the PLL's loop

![A block diagram of the PLL: the angle of the source minus the angle of the PLL passes a gain that is the cosine of the steady angle; a PI controller turns the q-axis voltage into a frequency correction and an integrator turns that into the angle, which is fed back. A second path returns the frequency correction through the grid inductance to the q-axis voltage with a plus sign.](../../../assets/power-systems/modern-grids/ps16-loop.svg)

*Figure 4. The loop of the PLL for small changes, with the grid inductance in it: less gain, and a second path with a plus sign. As the previous lesson defined them, $$K_p$$ and $$K_i$$ act on the q-axis voltage divided by the nominal peak phase voltage $$V$$, 326.6 V.*

In [The grid-following converter and its PLL](grid-following-converter-and-pll.md) the converter's current did not move the voltage. Here the PLL measures the source voltage plus the voltage across the grid inductance $$L$$, in H.

The model: an ideal current source whose current $$i_d$$, in A peak, lies on the d axis of the PLL, and a measurement without filter or delay. That current turns with the PLL's axes, at $$\omega_0 + \Delta\omega$$, and the inductance answers on the q axis:

$$
v_q = E\sin(\theta_g - \theta)
$$

$$
{} + (\omega_0 + \Delta\omega)\,L\,i_d
$$

$$E$$ is here the peak phase voltage of the source, in V, $$\theta_g$$ its angle and $$\theta$$ that of the PLL. In steady state $$v_q$$ is zero, which gives the $$\delta_0$$ from above. For small changes

$$
\Delta v_q = E\cos\delta_0\,(\Delta\theta_g - \Delta\theta)
$$

$$
{} + L\,i_d\,\Delta\omega
$$

The loop gain is scaled by $$\cos\delta_0$$, and the PLL's own frequency correction returns into its error with a plus sign.

## A fast PLL uses up its proportional path

![A plot of straight lines that start at one and fall as the natural frequency of the PLL rises, one for each short-circuit ratio; the weaker the connection, the steeper the line. At the natural frequency of the design every line is well above zero; the line of the weakest connection crosses zero first.](../../../assets/power-systems/modern-grids/ps16-margin.svg)

*Figure 5. The leading coefficient of the loop, which is what remains of the proportional path, against the natural frequency of the PLL, with 0.9 pu of active current. The design calls this natural frequency the bandwidth, and so does the lab's `--bandwidth`.*

Through the proportional gain $$K_p$$ the second path closes on itself at once. With $$E$$ equal to the nominal $$V$$, the loop has the characteristic polynomial

$$
\left(1 - \frac{K_p L\,i_d}{V}\right)s^2
$$

$$
{} + \left(K_p\cos\delta_0 - \frac{K_i L\,i_d}{V}\right)s
$$

$$
{} + K_i\cos\delta_0
$$

The loop is stable while all three coefficients are positive. In per unit $$L\,i_d/V$$ is $$x\,i_d/\omega_0$$, with $$\omega_0$$ = 314.2 rad/s. The leading coefficient reaches zero first only while $$\cos\delta_0$$ exceeds $$1/(4\zeta^2)$$, 0.5 here, as at every ratio of the design. Since $$K_p = 2\zeta\omega_n$$ it does so at the natural frequency

$$
f_n = \frac{f_0}{2\zeta\,x\,i_d}
$$

The design's PLL of 20 Hz, with $$K_p$$ = 177.7 rad/s and $$\zeta$$ = 0.707, stays stable at every ratio. The model has no filter, delay or current loop, and its closed loop's own frequency runs away before that point: the real boundary lies lower and is not computed here.

Three remedies follow: a slower PLL has a smaller $$K_p$$, and voltage support raises $$v$$, so the same power needs less $$i_d$$. A converter that makes its own voltage needs no PLL: [Grid-forming converters: droop and virtual inertia](grid-forming-converters.md).

## Worked example

The weak connection, source at 1 pu; powers in pu of the converter's rating, voltages in pu of nominal.

1. Bus 4: the short-circuit power over the rating gives a short-circuit ratio of 123.
2. At a ratio of 1.5 the reactance is 0.667 pu; on the converter's base impedance that is 9.6 Ω.
3. At unity power factor the limit is half the ratio: 1.5 pu, 1.0 pu and 0.75 pu at ratios of 3, 2 and 1.5. The last is 8.33 kW, less than the rating.
4. At a ratio of 1.5 the design's active current of 0.9 pu leaves 0.800 pu of voltage and delivers 8.00 kW.
5. There $$x\,i_d$$ = 0.6 and $$\cos\delta_0$$ is 0.800. The design's PLL has $$K_p\,x\,i_d/\omega_0$$ = 0.339: the leading coefficient is 0.661, positive.
6. A variation: in this model that coefficient reaches zero at a natural frequency of 58.9 Hz; the real boundary lies lower.

Model results from assumed data, not a measurement.

## Try it

```sh
python labs/power-systems/ps_weak_grid.py
python labs/power-systems/ps_weak_grid.py --bandwidth 60
python labs/power-systems/ps_weak_grid.py --power 5000
```

The script needs only Python.

Predict first: the third command halves the active current. Which ratio had, at the full current, the leading coefficient that 1.5 has now?

## Check yourself

1. A converter of 2 MVA connects where the short-circuit power is 8 MVA. Find the short-circuit ratio, the grid impedance on the converter's base and the power limit at unity power factor.
2. At a ratio of 2 the converter injects its rated current, 1 pu, as active current. Find the voltage at the connection point and the power.
3. At a ratio of 3 the converter is to deliver 0.9 pu at nominal voltage. How much reactive power must it supply?
4. At a ratio of 2 with 0.9 pu of active current, find the leading coefficient of the polynomial for the design's PLL, and the natural frequency at which it reaches zero in this model.
5. Name three remedies for a PLL that loses stability on a weak grid, and say what each changes.

<details><summary>Answers</summary>

1. The ratio is 4, so $$x$$ = 0.25 pu. The limit is half the ratio, 2 pu: 4 MW.
2. $$\sin\delta_0$$ = 0.5, so $$v$$ = 0.866 pu and $$p$$ = 0.866 pu: 9.62 kW of the 11.11 kVA.
3. With $$v$$ = 1 the equation gives $$(1 - xq)^2 = 1 - (xp)^2$$. With $$x$$ = 1/3 pu, $$xp$$ = 0.3 and $$q$$ = 0.1382 pu: 1.54 kvar.
4. $$K_p\,x\,i_d/\omega_0$$ = 177.7 × 0.5 × 0.9 / 314.2 = 0.255, so the coefficient is 0.745. It reaches zero at 50 / (2 × 0.707 × 0.45) = 78.6 Hz. That is a result of the model without filter, delay or current loop, whose closed loop's own frequency runs away before that point: the real boundary lies lower and is not computed here.
5. A slower PLL: a smaller $$K_p$$ weakens the feedback through the inductance. Voltage support: at a higher voltage the same power needs less active current. Grid-forming control: the converter makes its own voltage and needs no PLL.

</details>

## Where AIPE uses this

No AIPE tool computes a short-circuit ratio or the stability of a PLL yet. `labs/power-systems/network_design.py` holds the design.

## Sources

This lesson was developed from the lessons it builds on; no external source is reproduced or needed to follow it.

Previous: [Grid codes, reactive support and fault ride-through](grid-codes-and-fault-ride-through.md). Next: [Grid-forming converters: droop and virtual inertia](grid-forming-converters.md).
