# Frequency control: inertia, droop and bringing the frequency back

> Module: `ps.grid-control` · Grid operation and control, lesson 1 of 1 · Level: undergraduate · Suggested time: 55 minutes · Lab: `labs/power-systems/ps_frequency.py`

When a load is switched on, nothing tells the generator at once; the frequency does, by falling. This lesson computes how fast it falls, where it comes to rest, and what brings it back.

## What you will be able to do

- Explain why frequency shows the balance of generation and load, and compute the first rate of change of frequency from the inertia
- Compute the steady frequency deviation from the droop, say how two units with droop share a step, and simulate a load step with inertia, droop and a governor lag
- Tell primary, secondary and tertiary control apart by what each does and how fast

## The key picture

![A curve of frequency against time: level at 50 hertz until the load step, then a steep fall along a straight line, a lowest point after less than half a second, and a decaying swing that settles on a dashed line a little below 50 hertz](../../../assets/power-systems/dynamics-and-stability/ps13-step.svg)

*Figure 1. The frequency of the island after a load step: a first slope, a lowest point and a steady value.*

The breaker at bus 1 of the course network is open, and the generator set G feeds the island alone. All parameters are representative and assumed, and every result here is a model result, not a measurement.

Three numbers describe the curve. The inertia sets the first slope, the droop sets the steady value, and the lowest point between them needs a simulation.

## Frequency shows the balance of power

![Two curves of power against time: the load jumps at time zero and stays; the mechanical power rises late, crosses the load, overshoots and settles on it; the area between the two up to the crossing is shaded](../../../assets/power-systems/dynamics-and-stability/ps13-balance.svg)

*Figure 2. Load and mechanical power after the step; the shaded energy comes out of the rotor.*

The frequency of a synchronous generator is the speed of its rotor. [The swing equation and the equal-area criterion](swing-equation-and-equal-area-criterion.md) derived how a power imbalance accelerates the rotor. For one unit alone, written for the frequency $$f$$, in Hz, and linearised about 50 Hz:

$$
\frac{2 H S_r}{f_0}\,\frac{df}{dt} = P_m - P_L
$$

$$H$$ is the inertia constant in s and $$S_r$$ the rating in VA, both from [the generator lesson](../machines-and-transformers/synchronous-generator-in-the-network.md); $$f_0$$ is the nominal frequency in Hz, $$P_m$$ the mechanical power of the prime mover and $$P_L$$ the load, in W. The frequency holds still only while generation equals load, so it shows the balance, everywhere in the island at once.

Just after a load step $$\Delta P$$, in W, the prime mover has not moved. The missing power comes out of the kinetic energy $$H S_r$$ of the rotor, and the frequency starts to fall at

$$
\frac{df}{dt} = -\frac{\Delta P\,f_0}{2 H S_r}
$$

## Droop: power in exchange for frequency

![A straight line of frequency against power that falls from left to right, with two points marked on it: before the step at 50 hertz and after the step at a lower frequency and a higher power](../../../assets/power-systems/dynamics-and-stability/ps13-droop.svg)

*Figure 3. The droop characteristic of the generator set, with its operating points before and after the step.*

The governor measures the speed and opens the fuel supply as the speed falls. With a droop $$R$$, in per unit, the unit gives its whole rated power $$P_r$$, in W, for a fall of $$R f_0$$. Its gain $$K$$, in W/Hz, and the steady deviation $$\Delta f$$, in Hz, follow:

$$
K = \frac{P_r}{R\,f_0}, \qquad \Delta f = -\frac{\Delta P}{K}
$$

The deviation stays. Droop is proportional control, and [Feedback, loop gain and stability margins](../../foundations/signals/feedback-loop-gain-and-stability-margins.md) showed that only an integrator leaves no error.

Two units on one island see one frequency, so each moves along its own line by the same $$\Delta f$$. Unit $$i$$ takes

$$
\Delta P_i = \Delta P\,\frac{K_i}{K_1 + K_2}
$$

Units share a step in proportion to rating over droop; with equal droops, in proportion to their ratings.

## The loop that is simulated

![A block diagram: the power set-point enters a summing junction, a block for the governor lag gives the mechanical power, the load is subtracted at a second junction, a block for the inertia gives the frequency deviation, which returns through a block for the droop to the first junction](../../../assets/power-systems/dynamics-and-stability/ps13-loop.svg)

*Figure 4. The model of the lab: inertia in the forward path, droop in the feedback, and a governor that answers late.*

The lab takes governor and prime mover, which answer late, as one first-order lag with time constant $$T$$, in s, behind the set-point $$P_{set}$$, in W:

$$
T\,\frac{dP_m}{dt} = P_{set} - K\,(f - f_0) - P_m
$$

This equation and the first one are integrated by the fourth-order Runge-Kutta method with a fixed step of 1 ms. The load is taken not to change with the frequency: the model has no load damping.

The lab checks the simulation against the two closed forms and the exact solution of this linear model. The frequency is lowest at the moment the mechanical power meets the load, as Figure 2 shows.

## What the inertia changes

![The frequency after the same load step for one inertia constant: a straight first slope from 50 hertz, a lowest point marked on the curve, and a dashed line at the steady value](../../../assets/power-systems/dynamics-and-stability/ps13-inertia.svg)

*Figure 5. The same load step with another inertia constant. On the AIPE website the inertia constant can be changed.*

The inertia constant is varied here from 0.5 s to 6 s; the design has 1.0 s. With 0.5 s the frequency starts at −8.33 Hz/s and reaches 48.58 Hz. With 6 s it starts at −0.69 Hz/s, is lowest after 1.41 s at 49.49 Hz and then settles at 49.58 Hz.

The steady value is the same in every case: inertia gives the governor time, and it does none of the governor's work. The model has no protection and no limits; a real set would trip long before some of these deviations.

## Three kinds of control

![The block diagram of the simulated loop with a second loop round it: the frequency deviation also returns through an integral, named secondary, to a junction in front of the first, where it is subtracted from the power set-point](../../../assets/power-systems/dynamics-and-stability/ps13-levels.svg)

*Figure 6. Secondary control is a slow integral round the primary loop; tertiary control sets what enters from the left.*

Primary control is what was simulated: the governor of every unit, acting by itself and fastest. It stops the fall and shares the step, and it leaves a deviation.

Secondary control is slower and usually central. It integrates the deviation and shifts the set-points until the frequency is nominal again, which frees the units for the next step. The design holds no gain for it, so it is drawn and not simulated.

Tertiary control is the slowest: an operator or a schedule decides which units should carry the load, by cost and by reserve, and moves the set-points to match. A grid code states how fast and how far each kind must act; this lesson uses none of its numbers.

## Worked example

The generator set G alone on the island; every value is assumed.

1. The set: 60 kVA, an inertia constant of 1.0 s, 48 kW rated, a droop of 4 %, a governor lag of 0.5 s, at 50 Hz. It carries 30 kW and the load steps up by 10 kW.
2. First rate, from 10 kW × 50 Hz over 2 × 1.0 s × 60 kVA: −4.17 Hz/s.
3. Droop gain: 4 % of 50 Hz is 2 Hz, and 48 kW over 2 Hz is 24 kW/Hz.
4. Steady deviation, 10 kW over 24 kW/Hz: −0.42 Hz. The frequency settles at 49.58 Hz.
5. Simulation: the frequency is lowest 0.41 s after the step, at 48.97 Hz.
6. Until then the rotor has given up 2.48 kJ of its 60 kJ, by the linearised equation.

Model results from assumed data, not a measurement.

## Try it

```sh
python labs/power-systems/ps_frequency.py
python labs/power-systems/ps_frequency.py --inertia-constant 4 --no-sweep
python labs/power-systems/ps_frequency.py --governor-lag 1.0 --no-sweep
```

The script needs only Python. It refuses a step that would take the set beyond its rated power.

Predict first: the third command doubles the governor lag. Which of the three numbers of Figure 1 change?

## Check yourself

1. The load step is 6 kW instead of 10 kW. Find the first rate of change of frequency and the steady deviation.
2. The droop is set to 5 % instead of 4 %. What is the steady deviation after the step of 10 kW, and what happens to the first rate?
3. A second unit runs beside G: suppose 30 kW rated with a droop of 3 %. How do the two share the step of 10 kW, and what is the steady deviation?
4. The inertia constant is 2.0 s instead of 1.0 s. Which of the three numbers of Figure 1 change, and to what?
5. After the step the frequency rests at 49.58 Hz. Which kind of control brings it back to 50 Hz, and what does that do to the line of Figure 3?

<details><summary>Answers</summary>

1. $$-6 \times 50/(2 \times 1.0 \times 60)$$ = −2.50 Hz/s, and 6 kW over 24 kW/Hz gives −0.25 Hz.
2. The gain is 48 kW over 2.5 Hz, 19.2 kW/Hz, so the deviation is −0.52 Hz. The first rate stays −4.17 Hz/s: the droop has not acted yet.
3. The second unit has 30 kW over 1.5 Hz, 20 kW/Hz, beside the 24 kW/Hz of G. G takes 5.45 kW and the second unit 4.55 kW, and the deviation is −0.227 Hz.
4. The first rate halves to −2.08 Hz/s and the lowest point rises to 49.23 Hz, reached after 0.63 s. The steady value stays 49.58 Hz.
5. Secondary control. It raises the set-point by the 10 kW of the step, which lifts the whole line by 0.42 Hz, so that it passes through 40 kW at 50 Hz.

</details>

## Where AIPE uses this

No AIPE tool simulates frequency control yet. The generator set, its inertia constant, droop and governor lag are part of the running design of Power Systems in `labs/power-systems/network_design.py`, and the lab of this lesson takes them from there.

## Sources

Further reading; nothing below is reproduced here.

- MIT 6.691 — Seminar in Electric Power Systems (Spring 2006), https://ocw.mit.edu/courses/6-691-seminar-in-electric-power-systems-spring-2006/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Voltage stability: how much power a feeder can deliver](voltage-stability-and-the-pv-curve.md). Next: [The grid-following converter and its PLL](../modern-grids/grid-following-converter-and-pll.md).
