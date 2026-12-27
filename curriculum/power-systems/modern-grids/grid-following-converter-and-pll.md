# The grid-following converter and its PLL

> Module: `ps.grid-converters` · Grid-connected converters, lesson 1 of 4 · Level: undergraduate · Suggested time: 55 minutes · Lab: `labs/power-systems/ps_pll.py`

Most converters on a grid make no voltage of their own: they measure the voltage they find and push a current into it. This lesson shows how such a converter finds the angle of the grid, how it sets active and reactive power, and what it does when that angle jumps.

## What you will be able to do

- Explain how a phase-locked loop finds the grid angle by driving the q-axis voltage to zero, and tune it for a bandwidth.
- Set the d- and q-axis current references for a wanted P and Q and state the limit the current rating sets.
- Follow a phase jump of the grid through the loop, say what the converter injects meanwhile, and say why this converter needs a grid that others form.

## The key picture

![A block diagram from left to right: the wanted active and reactive power become current references on the d and q axes; the current loop makes the bridge inject those currents into the grid at bus 4; a phase-locked loop measures the voltage there and returns its angle to the current loop](../../../assets/power-systems/modern-grids/ps14-converter.svg)

*Figure 1. The control of the converter at bus 4: power references become current references, and a phase-locked loop supplies the angle of the axes.*

The converter at bus 4 of the course network is the three-phase inverter of the power-electronics course, rated for 10 kW at a power factor of 0.9. [The dq frame and the current loop](../../power-electronics/ac-dc-and-dc-ac/dq-frame-and-current-loop.md) gave it a current loop on two rotating axes, d and q, and took the angle $$\theta$$ of those axes as known.

In a network nobody hands the converter that angle: a phase-locked loop (PLL) finds it from the voltage at the terminals. The converter is then a current source laid on a voltage it measures, hence grid-following.

All parameters are representative and assumed; every result is a model result, not a measurement.

## How the PLL finds the angle

![A block diagram of a feedback loop: the angle of the grid voltage minus the estimated angle appears as the q-axis voltage over the nominal voltage; a PI controller turns it into a frequency correction, the nominal frequency is added, and an integrator gives the estimated angle, which is fed back](../../../assets/power-systems/modern-grids/ps14-loop.svg)

*Figure 2. The phase-locked loop: the q-axis voltage is its error signal.*

The PLL transforms the measured voltage to dq with its own estimate $$\theta$$ of the angle, in rad. Let the grid voltage have the angle $$\theta_g$$ and the peak phase value $$V$$, in V. On the estimated axes it is

$$
v_d = V\cos(\theta_g - \theta), \qquad v_q = V\sin(\theta_g - \theta)
$$

With the estimate right, $$v_q$$ is zero and the d axis lies on the voltage. With the estimate behind, $$v_q$$ is positive; for a small error it is $$V$$ times the error.

A PI controller with the gains $$K_p$$ and $$K_i$$ turns $$v_q$$, divided by the nominal $$V$$, into a frequency correction $$\Delta\omega$$, in rad/s. Added to the nominal frequency $$\omega_0$$ and integrated, it is the angle.

The loop is of second order, with a natural frequency $$\omega_n$$, in rad/s, and a damping ratio $$\zeta$$:

$$
K_p = 2\zeta\omega_n, \qquad K_i = \omega_n^2
$$

The design sets $$\omega_n$$ to $$2\pi$$ times 20 Hz and calls that the bandwidth of its PLL; the −3 dB frequency of the closed loop is higher, 41.2 Hz. $$\zeta$$ = 0.707 is assumed. Read as in [Feedback, loop gain and stability margins](../../foundations/signals/feedback-loop-gain-and-stability-margins.md), the loop has a phase margin of 65.5°.

## Current references and the current limit

![A plane with the d-axis current to the right and the q-axis current upwards. A circle about the origin is the limit of the rated current. A dot on the d axis is the reference for the active power; a dashed vertical line through it reaches the circle above and below, which is the q-axis current that is left](../../../assets/power-systems/modern-grids/ps14-circle.svg)

*Figure 3. The current references in the plane of the two axes, inside the circle of the rated current.*

With the d axis on the voltage, the converter injects

$$
P = \tfrac32\,v_d\,i_d, \qquad Q = -\tfrac32\,v_d\,i_q
$$

The currents $$i_d$$ and $$i_q$$ are peak values of the phase current, in A. $$P$$ is in W; $$Q$$, in var, is positive when the converter supplies reactive power. The references for a wanted $$P^*$$ and $$Q^*$$ follow by division:

$$
i_d^* = \frac{P^*}{\tfrac32\,v_d}, \qquad i_q^* = -\frac{Q^*}{\tfrac32\,v_d}
$$

The switches carry only so much current, so the references must stay inside a circle whose radius is the peak $$\hat I_r$$ of the rated current, in A:

$$
i_d^2 + i_q^2 \le \hat I_r^2
$$

What the d axis uses for active power, the q axis no longer has. At a lower voltage the same power needs more current, so less is left.

## A phase jump through the loop

![A plot of the estimated angle against time after the grid angle jumps by 20 degrees: the estimate rises from zero, overshoots the new angle and settles on it; a dot marks where it stays within 2 per cent of the jump](../../../assets/power-systems/modern-grids/ps14-jump.svg)

*Figure 4. The estimated angle after the grid voltage jumps ahead by 20°. On the AIPE website the natural frequency of the PLL can be changed.*

When a line trips, the angle of the voltage at a bus jumps. The PLL sees a q-axis voltage at once and raises its frequency. With the design's 20 Hz the estimate overshoots to 24.2° and stays within 2 % of the jump after 38.9 ms.

A faster PLL settles sooner: after 7.8 ms at 100 Hz, against 155.8 ms at 5 Hz. The overshoot is the same, because it depends on $$\zeta$$ alone.

Speed has a price: the PLL of 100 Hz reports a frequency 49.4 Hz off for a moment, although the grid's frequency never changed. These are numbers of the linearised loop: with the sine of the error the angle differs by 0.09° at most and the 49.4 Hz becomes 48.4 Hz.

## What the converter injects meanwhile

![Two curves against time: at the jump the active power drops a little below its reference and the reactive power steps up from zero; both return as the PLL catches up, the reactive power passing through zero to a small negative value on the way](../../../assets/power-systems/modern-grids/ps14-injection.svg)

*Figure 5. Active and reactive power after the jump, with the PLL of 20 Hz.*

The current loop is much faster than the PLL, so the currents sit on the estimated axes all the time. While the estimate is behind by the error $$\varepsilon = \theta_g - \theta$$, the grid sees the references, computed with the nominal $$v_d$$ as in the lab, turned by that angle:

$$
P + jQ = (P^* + jQ^*)\,e^{j\varepsilon}
$$

Just after the jump of 20° the reference of 10 kW gives 9.40 kW and 3.42 kvar. The current keeps its size; only its angle against the true voltage is wrong.

The input of Figure 2, $$\theta_g$$, belongs to a voltage the converter does not make. Another source must hold that voltage and its frequency: a synchronous machine, or a converter that forms a grid. Alone on an island a grid-following converter has nothing to follow.

## Worked example

The inverter of the course at bus 4, at nominal voltage; every value is assumed.

1. The d-axis voltage is the peak of the phase voltage of the 400 V network: 326.6 V.
2. For 10 kW the d-axis reference is 20.4 A (peak).
3. The rating of 11.11 kVA is a rated current of 22.7 A peak: the radius of the circle.
4. The circle leaves 9.9 A for the q axis: 4.84 kvar, supplied or absorbed.
5. The PLL of 20 Hz has $$\omega_n$$ = 125.7 rad/s. With $$\zeta$$ = 0.707 its gains are $$K_p$$ = 177.7 rad/s and $$K_i$$ = 15791 rad/s², for the q-axis voltage divided by its nominal 326.6 V.
6. Per volt of q-axis voltage that is 0.544 rad/(s·V) and 48.4 rad/(s²·V).

Model results from assumed data, not a measurement.

## Try it

```sh
python labs/power-systems/ps_pll.py
python labs/power-systems/ps_pll.py --bandwidth 5
python labs/power-systems/ps_pll.py --reactive 4000 --no-sweep
```

The script needs only Python. It checks its Runge-Kutta integration (steps of 50 µs) against the closed-form solution.

Predict first: the third command asks for 4 kvar beside the 10 kW. Just after the jump, is it more or less?

## Check yourself

1. A PLL is to have a natural frequency of 10 Hz and a damping ratio of 0.707. Find its two gains, for the normalised voltage and per volt at 326.6 V.
2. The converter is to supply 3 kvar while it injects 10 kW. Find the two current references. Does the rating allow them?
3. The voltage at bus 4 falls to 0.9 pu and the converter still injects 10 kW. How much current is left for the q axis?
4. The converter injects 10 kW and no reactive power. The grid angle jumps back by 10°. What does the converter inject just after the jump?
5. Why can a grid-following converter not supply an island on its own?

<details><summary>Answers</summary>

1. $$\omega_n = 2\pi \times 10$$ = 62.8 rad/s. $$K_p$$ = 88.8 rad/s and $$K_i$$ = 3948 rad/s²; per volt, 0.272 rad/(s·V) and 12.1 rad/(s²·V).
2. $$i_d^*$$ = 20.4 A and $$i_q^*$$ = −6.1 A, together 21.3 A: inside the circle of 22.7 A.
3. The d-axis voltage is 293.9 V, so 10 kW need 22.7 A, the whole rated current: nothing is left.
4. The error is −10°: $$P$$ = 9.85 kW and $$Q$$ = −1.74 kvar. The converter absorbs reactive power for a moment.
5. Its PLL needs a voltage to measure, and its control fixes current, not voltage or frequency. With no other source, nothing holds the voltage or sets the frequency.

</details>

## Where AIPE uses this

No AIPE tool designs a PLL or the control of a grid-following converter yet. `labs/power-systems/network_design.py` holds the converter and the bandwidth of its PLL.

## Sources

This lesson was developed from the lessons it builds on; no external source is reproduced or needed to follow it.

Previous: [Frequency control: inertia, droop and bringing the frequency back](../dynamics-and-stability/frequency-control-and-droop.md). Next: [Grid codes, reactive support and fault ride-through](grid-codes-and-fault-ride-through.md).
