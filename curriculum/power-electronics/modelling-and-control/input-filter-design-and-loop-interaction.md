# Input filter design and its interaction with the control loop

> Module: `pe.control` · Feedback and digital control, lesson 3 · Level: undergraduate · Suggested time: 60 minutes · Lab: `labs/power-electronics/control_input_filter.py`

Almost every converter has an L-C filter at its input, and a filter that is harmless on its own can make a well-designed voltage loop oscillate. This lesson shows why, and how a damping branch cures it.

## What you will be able to do

- Say why a regulated converter looks like a negative resistance at its input, and up to which frequency it does.
- Predict from three impedances what an input filter does to the loop gain.
- Damp the filter with a resistor and a capacitor, and check the result in time.

## The key picture

![Impedance magnitudes against frequency on logarithmic axes: the output impedance of the bare filter has a very sharp peak of about 200 ohms near 5 kHz, far above a horizontal line at 19 ohms and above a curve that dips to about 1.4 ohms near 1.3 kHz and rises again; the damped filter has only a low hump of about 1 ohm](../../../assets/power-electronics/modelling-and-control/k3-impedances.svg)

*Figure 1. The output impedance of the filter, bare and damped, against the two input impedances of the converter. On the AIPE website the damping resistance can be changed.*

The converter is the one of this course, with the type-3 loop of [Voltage-mode control and compensator design](voltage-mode-control-and-compensator-design.md), which crosses at 10 kHz. Between source and converter sits one filter section, assumed and describing no product: an inductance $$L_f$$ of 47 μH and a capacitance $$C_f$$ of 22 μF, whose series resistance $$r_f$$ of 0.01 Ω is the only loss. Why a filter is there belongs to [Conducted EMI and filter design](../practical-design/conducted-emi-and-filter-design.md).

Seen from the converter, with the source shorted, the filter shows its output impedance $$Z_o(s)$$ (Ω). It peaks at the corner frequency $$f_f = 1/(2\pi\sqrt{L_f C_f})$$, here 4.95 kHz.

## Constant power is a negative resistance

![Input current against input voltage: the curve of constant power falls from left to right; its tangent at 24 V and 1.25 A falls too, while a dashed line through the same point, an ordinary resistor, rises](../../../assets/power-electronics/modelling-and-control/k3-constant-power.svg)

*Figure 2. Input current against input voltage at constant power, with the tangent at the operating point.*

The loop holds the output, so the load draws the same power $$P$$ (W) whatever the input voltage $$V_{in}$$ (V) does. The input current $$I_{in}$$ (A) is then $$P/V_{in}$$: one volt more and it falls from 1.25 A to 1.20 A. For small changes the port acts like the slope of that curve:

$$
r_{in} = \frac{dV_{in}}{dI_{in}} = -\frac{V_{in}^2}{P} = -\frac{R}{D^2}
$$

With the load resistance $$R$$ (Ω) and the duty cycle $$D$$ of this converter that is −19.2 Ω, called $$Z_N$$ below. A resistor damps a resonance; a negative resistance feeds it.

## The loop decides up to which frequency

![Above, three impedance magnitudes against frequency: the closed-loop input impedance lies on the horizontal line at 19 ohms up to a few kilohertz and then rises towards the constant-duty impedance. Below, its angle: minus 180 degrees at low frequency, about minus 100 degrees at 10 kHz. Dots from a time simulation lie on the curves except at 20 kHz](../../../assets/power-electronics/modelling-and-control/k3-input-impedance.svg)

*Figure 3. The input impedance with the loop closed, between its two limits. The dots are a time simulation of the switched circuit with a sine of 0.5 V on the input voltage.*

With the duty cycle held constant the converter is a passive circuit, the inductor and the load seen through the switch: $$Z_D(s)$$ (Ω). With the output held perfectly it is the negative resistance $$Z_N = -R/D^2$$. The loop gain $$T(s)$$ decides how much of each the source sees:

$$
\frac{1}{Z_{in}(s)} = \frac{1}{Z_N}\,\frac{T(s)}{1+T(s)}
$$

$$
{} + \frac{1}{Z_D(s)}\,\frac{1}{1+T(s)}
$$

At 500 Hz, where the loop gain is large, the switched circuit shows 19.2 Ω at −173.7°. At the crossover the formula gives 36.9 Ω at −101.2°: the negative resistance fades as the loop lets go. At 20 kHz the switched circuit gives 75.4 Ω against the formula's 63.7 Ω: the averaged model holds only well below the switching frequency.

## What the filter does to the loop gain

![Above, the magnitude of the loop gain for three cases, falling through one near 10 kHz; with the bare filter it has a sharp notch and peak near 5 kHz. Below, the phase: without filter and with the damped filter about 66 degrees above minus 180 degrees at the crossover; with the bare filter it falls by 360 degrees near 5 kHz](../../../assets/power-electronics/modelling-and-control/k3-loop-gain.svg)

*Figure 4. The loop gain without filter, with the bare filter and with the damped filter.*

With a filter the input voltage moves whenever the duty cycle changes the input current. Putting $$v_{in} = -Z_o\,i_{in}$$ into the averaged equations of the converter multiplies the loop gain by a factor:

$$
T_f(s) = T(s)\,\frac{1 + Z_o(s)/Z_N}{1 + Z_o(s)/Z_D(s)}
$$

Where $$\lvert Z_o \rvert$$ lies far below both $$\lvert Z_N \rvert$$ and $$\lvert Z_D \rvert$$ the factor is one and the loop does not notice the filter. This is the design rule: sufficient, not necessary.

The bare filter peaks at 213.6 Ω, where $$\lvert Z_D \rvert$$ is 17.4 Ω. The loop gain rises by up to 21.8 dB and its phase falls by a whole turn. No margin describes that: the closed loop has an unstable pair of roots, an oscillation at 4.85 kHz that doubles every 1.49 ms.

## Damping the filter

![A circuit: a voltage source, a series inductor along the top line, then two branches to the return line, the filter capacitor with its series resistance and, highlighted, a resistor in series with a capacitor; at the right the converter as a block, with a grey arrow pointing back into the filter](../../../assets/power-electronics/modelling-and-control/k3-damped-filter.svg)

*Figure 5. The damping branch, highlighted: a resistor in series with a capacitor, across the filter capacitor. The arrow marks the output impedance of the filter.*

A resistor $$R_d$$ (Ω) across the filter capacitor would damp the resonance, but the input voltage would heat it all the time. In series with a capacitor $$C_d$$ (F) it carries no direct current. $$C_d$$ is several times $$C_f$$, so that near the corner the branch is mostly its resistor, and $$R_d$$ lies somewhat below the characteristic resistance $$\sqrt{L_f/C_f}$$, here 1.46 Ω.

With 100 μF and 0.8 Ω, both assumed, the peak is 1.16 Ω at 2.65 kHz. Too little resistance joins the two capacitors and a new peak rises (5.76 Ω at 0.1 Ω); too much disconnects the branch (124.8 Ω at 300 Ω, unstable again). At 0.1 Ω the peak lies on $$\lvert Z_D \rvert$$ and the loop still holds: the rule errs on the safe side.

The loop gain now falls by at most 2.6 dB, at 1.44 kHz: near the converter's own resonance, where $$\lvert Z_D \rvert$$ dips to 1.39 Ω and the loop has gain to spare. The phase margin is 68.0° against 66.2° without filter.

## The proof in time

![The deviation of the output voltage against time for three milliseconds after a load step: with the damped filter a dip of about 60 mV and a clean return to zero; with the bare filter an oscillation near 5 kHz that keeps growing to almost 100 mV](../../../assets/power-electronics/modelling-and-control/k3-load-step.svg)

*Figure 6. The output voltage after the load current steps from 2.5 A to 3 A, with the bare and with the damped filter (averaged circuit).*

With the bare filter the step starts an oscillation that grows as the root at 3 A predicts: 4.83 kHz, doubling every 1.00 ms. With the damped filter the switched circuit dips by 62.0 mV (62.8 mV in the averaged circuit of Figure 6) and stays within 5 mV of its reference after 450 μs; without any filter the dip is 60.5 mV.

## Worked example

The converter and the loop of Figure 1; every filter value is assumed.

1. Input port: −19.2 Ω.
2. Filter of 47 μH and 22 μF: corner 4.95 kHz.
3. Bare filter: peak 213.6 Ω. Unstable: a root at 4.85 kHz that doubles every 1.49 ms.
4. Damping branch of 100 μF and 0.8 Ω: peak 1.16 Ω, margin 68.0° against 66.2° without filter.
5. Load step to 3 A: the bare filter's oscillation doubles every 1.00 ms; with damping the dip is 62.0 mV.

Results of a model and a simulation with ideal elements, not a measurement. The filter is sized for no attenuation, and nothing here is EMC guidance.

## Try it

```sh
python labs/power-electronics/control_input_filter.py
python labs/power-electronics/control_input_filter.py --damping-resistance 0.2
python labs/power-electronics/control_input_filter.py --filter-capacitance 220e-6
```

The script needs only Python. It checks its formulas against a direct solution of the averaged circuit and its verdicts against time simulations; with `--no-simulation` it says what it skipped. Predict first: with a filter capacitor of 220 μF, does the peak of the bare filter rise or fall?

## Check yourself

1. A regulated converter draws 60 W from 48 V. What is its incremental input resistance, and what does it become when the input falls to 36 V?
2. Why does the rule compare the filter's impedance with $$Z_D$$ as well, and not only with the negative resistance?
3. With a damping resistance of 30 Ω the filter peaks at 26.3 Ω, above 19.2 Ω, and the lab still finds the loop stable. Does that contradict the rule?
4. How much power does the damping resistor dissipate in steady state, and why must $$C_d$$ be larger than $$C_f$$?
5. After the load step the converter delivers 3 A. What is the negative resistance now, and why does the bare filter's oscillation grow faster than at 2.5 A?

<details><summary>Answers</summary>

1. −48²/60 = −38.4 Ω. At 36 V it is −36²/60 = −21.6 Ω: a low input voltage is the hard case, because the negative resistance is smallest in magnitude there.
2. $$Z_D$$ stands in the denominator of the factor. Near the converter's resonance it falls to 1.39 Ω, far below 19.2 Ω, so a filter can change the loop gain there long before it comes near the negative resistance.
3. No. The rule is sufficient, not necessary: it keeps the filter away from both impedances without asking how large the loop gain is. At the corner the loop gain is only 2.27 and the port is 26.2 Ω at −130.6°, no longer a pure negative resistance.
4. None from the direct voltage, which the capacitor blocks; only the alternating current through the branch heats it. A small $$C_d$$ would have a large impedance at the corner and keep the resistor out of the circuit: here 100 μF has 0.32 Ω at 4.95 kHz, below the 0.8 Ω; a $$C_d$$ equal to $$C_f$$ would have 1.46 Ω.
5. −16.0 Ω, since the load resistance is 4.0 Ω. A negative resistance of smaller magnitude feeds the resonance more: the lab's root doubles every 1.00 ms at 3 A against 1.49 ms at 2.5 A.

</details>

## Where AIPE uses this

No AIPE tool compares the impedance of an input filter with the input impedance of a converter today, so this lab stands on its own. The buck model of [AIPE PCB Agent](https://github.com/AIPE-Labs/AIPE-PCB-Agent/blob/v0.4.1/automation/simulation/buck_stage.py) includes an L-C input filter in the circuit whose switched waveforms it computes; it states no impedance and analyses no stability.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- R. W. Erickson and D. Maksimović, *Fundamentals of Power Electronics*, 3rd edition, Springer, 2020: the chapter on input filter design.
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Current-mode control](current-mode-control.md). Next: [Cascaded loops, limits and anti-windup](cascaded-loops-limits-and-anti-windup.md). This lesson builds on [Voltage-mode control and compensator design](voltage-mode-control-and-compensator-design.md).
