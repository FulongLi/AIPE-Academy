# Numerical integration of circuit equations

> Module: `f.computation` · Computation and numerics, lesson 2 · Level: beginner · Suggested time: 55 minutes · Lab: `labs/foundations/numerical_integration.py`

A circuit equation gives the slope of a voltage or a current, and a program can follow that slope in small steps. How small the steps must be, and how to tell whether the answer can be trusted, is the subject of this lesson.

## What you will be able to do

- Step a circuit equation forward with a fixed step, by forward Euler and by the midpoint rule.
- Predict how the error changes when the step is halved, and recognise a step that is too long.
- Check a stepped result by halving the step, against a closed form and with an energy balance.

## The key picture

![The exact exponential rise of a capacitor voltage and three chains of straight pieces with a coarse, a medium and a fine step, which lie closer to the exact curve the shorter the step](../../../assets/foundations/computation/p2-steps.svg)

*Figure 1. A source of 12 V switched on to 4.8 Ω in series with 100 μF: the exact curve and three stepped ones.*

## One step of forward Euler

![The exact curve and two straight steps that start along its slope and end above it, with the two errors marked by dashed lines](../../../assets/foundations/computation/p2-one-step.svg)

*Figure 2. The first two steps of 0.24 ms, and how far each lands from the curve.*

The capacitor voltage $$v$$ of Figure 1 obeys the equation of the RC step, with the source voltage $$V$$ and the time constant $$\tau = RC$$, here 0.48 ms:

$$
\frac{\mathrm{d}v}{\mathrm{d}t} = \frac{V - v}{\tau}
$$

[Rates, areas and first-order equations](../mathematics/rates-areas-and-first-order-equations.md) stepped such an equation. That rule is forward Euler: take the slope at the value $$v_n$$ now and keep it for a whole step $$\Delta t$$.

$$
v_{n+1} = v_n + \Delta t\,\frac{V - v_n}{\tau}
$$

The true slope changes during the step, so the step lands beside the curve: in Figure 2 by 1.28 V. The next step starts from the wrong place: after two steps the error is 1.41 V.

One step errs by about $$\Delta t^2$$ and a given time needs $$1/\Delta t$$ steps, so the total error is proportional to the step.

## A better step for the same idea

![Two straight lines on logarithmic axes: the error of forward Euler rises with the step along a slope of one, the error of the midpoint rule lies below it and rises along a slope of two](../../../assets/foundations/computation/p2-order.svg)

*Figure 3. The error at the end of one time constant against the step, for both rules.*

The midpoint rule goes half a step along the slope now, takes the slope it finds there, and uses that slope for the whole step:

$$
v_{n+1} = v_n + \Delta t\,\frac{V - v_{n+1/2}}{\tau}, \qquad v_{n+1/2} = v_n + \frac{\Delta t}{2}\,\frac{V - v_n}{\tau}
$$

On the logarithmic axes of Figure 3 the error of forward Euler follows a line of slope 1.02, and that of the midpoint rule a line of slope 2.04. They are close to 1 and 2; the excess comes from the coarsest steps.

That exponent is the order of a method: with order $$p$$ the error is proportional to $$\Delta t^{p}$$, so halving the step divides the error by $$2^{p}$$.

## When stepping explodes

![The exact curve rising to its end value and a chain of straight pieces by forward Euler that runs slightly above it and settles at the same value](../../../assets/foundations/computation/p2-stability.svg)

*Figure 4. Forward Euler with a step of 0.24 ms, which is 0.5 time constants; on the AIPE website the step can be changed.*

Write the distance to the end value as $$d_n = v_n - V$$. One step of forward Euler multiplies it by a fixed factor:

$$
d_{n+1} = \left(1 - \frac{\Delta t}{\tau}\right) d_n
$$

For a short step the factor lies just below 1. With a step longer than $$\tau$$ it is negative: the numbers jump from one side of the end value to the other, and still close in while the step stays below $$2\tau$$. Beyond $$2\tau$$, here 0.96 ms, the factor exceeds 1 in size and every step lands further away.

A resistor and a capacitor cannot swing: the swing belongs to the method, the first thing to suspect when a simulation oscillates from step to step.

The limit $$2\tau$$ belongs to this one equation and this rule. A circuit that can swing has its own, usually shorter limit: on the small converter's loaded filter, forward Euler is stable only below 31.25 μs.

## Two time scales

![Above, the inductor current of the converter over five milliseconds: a damped swing whose switching ripple shows only as the thickness of the line. Below, the last three switching periods stretched: a triangle wave](../../../assets/foundations/computation/p2-time-scales.svg)

*Figure 5. The inductor current of the small converter from rest, stepped by the midpoint rule, at two magnifications; the ideal switches conduct both ways, so the current can go negative.*

The small converter switches every 10 μs, while its filter has a natural period of 770 μs. The step must resolve the switching, and the run must last until the filter has settled.

The lab steps the converter through 5 ms with 100 steps in every switching period: 50000 steps. The filter alone, with 100 steps in each of its own periods, would need 650.

A circuit is called stiff when its fastest time constant has long died away and still dictates the step. Implicit methods, which circuit simulators use, stay stable with long steps on it; they do not make a long step accurate, and a converter's switching still has to be resolved. This course does not treat implicit methods yet.

## Three checks before trusting a simulation

![Three pairs of bars on a logarithmic axis, one pair for each check; in every pair the bar of the fine step is far shorter than the bar of the coarse step](../../../assets/foundations/computation/p2-checks.svg)

*Figure 6. What each check leaves over for the filter with its load after a step of 12 V, stepped by the midpoint rule with a coarse and a fine step.*

A stepped result carries no warning when it is wrong. Three checks help; the first and third are always available.

Halve the step and run again: if the answer moves by more than you can accept, the step was too long. Compare with a closed form wherever one exists. Add up a conserved quantity: the energy from the source must equal the energy stored plus the resistor's heat.

In Figure 6 all three residuals shrink with the finer step. The energy residual is far smaller than the error of the voltage: it finds a wrong equation, it does not measure accuracy.

## Worked example

The RC step of Figure 1: 12 V and $$\tau$$ = 0.48 ms. The exact voltage at $$t = \tau$$ is 7.59 V.

1. Forward Euler with $$\Delta t = \tau/10$$ arrives at 7.82 V, an error of +0.230 V.
2. Forward Euler with $$\Delta t = \tau/20$$ arrives at 7.70 V, an error of +0.113 V. The step was halved, and the error fell by the factor 2.04, close to 2.
3. The midpoint rule with $$\Delta t = \tau/10$$ has an error of −0.008 V.
4. Stability: forward Euler on this equation is no longer stable beyond $$\Delta t = 2\tau$$ = 0.96 ms.
5. On the filter with its load the limit of forward Euler is 31.25 μs. The lab finds both limits by trying.

A calculation on ideal elements, not a measurement.

## Try it

```sh
python labs/foundations/numerical_integration.py
python labs/foundations/numerical_integration.py --steps-per-period 20
python labs/foundations/numerical_integration.py --resistance 48
```

The script needs only Python; the lesson's numbers stand in `at_one_time_constant`, `convergence`, `stability`, `two_time_scales` and `trust`.

Predict first: does the ripple in `last_period` change much with the 20 steps of the second command?

The third command makes the load ten times lighter: 5 ms is then too short for the filter to settle, and the last period is not yet the steady state.

## Check yourself

1. An inductor of 150 μH settles through 2.4 Ω. What is the longest step for which forward Euler is stable?
2. A first-order method has an error of 40 mV with a step of 10 μs. What error do you expect with 2.5 μs, and what would a second-order method give?
3. The capacitor of Figure 1 is at 6 V. Where does one step of forward Euler of 0.12 ms take it?
4. A stepped voltage lies above its expected value after one step, below it after the next, and further off each time. What do you do first?
5. A simulated converter without losses, in steady state, delivers 31 W to its load and takes 30 W from its source. Halving the step changes nothing. What does that tell you?

<details><summary>Answers</summary>

1. $$\tau = L/R$$ = 150 μH/2.4 Ω = 62.5 μs. The limit is $$2\tau$$ = 125 μs.
2. The step is divided by 4. First order: 40 mV/4 = 10 mV. Second order: 40 mV/16 = 2.5 mV.
3. The slope is (12 V − 6 V)/0.48 ms = 12.5 V/ms. Times 0.12 ms that is 1.5 V, so the next value is 7.5 V.
4. Shorten the step. A swing from one step to the next that grows is the mark of a step beyond the stability limit of the method, not of the circuit.
5. The energy balance fails and the step is not the cause, so the equations or the bookkeeping are wrong: a sign, a missing term, or an average taken over the wrong interval. Averaged over a period in steady state, a circuit without losses cannot deliver more than it takes.

</details>

## Where AIPE uses this

The simulation lab [`labs/power-electronics/buck_switching.py`](../../../labs/power-electronics/buck_switching.py) of [Buck converter fundamentals](../../power-electronics/dc-dc-conversion/buck-converter-fundamentals.md) steps a buck converter in time. Its documentation names its method, a fixed-step, explicit, first-order rule of the Euler family, and it refuses a step above 0.5 times its stability limit. Like every lab it follows the [lab contract](../../../docs/curriculum-guide.md) modelled on [`labs/buck_open.py`](../../../labs/buck_open.py).

[Vectors, matrices and state space](../mathematics/vectors-matrices-and-state-space.md) steps this filter again, as a model with two states.

The labs of the [inverter lessons](../../power-electronics/ac-dc-and-dc-ac/sine-triangle-pwm.md) also compare their numbers with an AIPE tool when it is installed. No AIPE tool is needed for this lesson.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- U. M. Ascher and L. R. Petzold, *Computer Methods for Ordinary Differential Equations and Differential-Algebraic Equations*, SIAM, 1998: the chapters on basic methods and on stiffness.
- W. H. Press, S. A. Teukolsky, W. T. Vetterling and B. P. Flannery, *Numerical Recipes: The Art of Scientific Computing*, 3rd edition, Cambridge University Press, 2007: the chapter on the integration of ordinary differential equations.
- MIT 18.03SC — Differential Equations (Fall 2011), https://ocw.mit.edu/courses/18-03sc-differential-equations-fall-2011/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Python for engineering calculations](python-for-engineering-calculations.md). Next: [Electric and magnetic fields, flux and induction](../electromagnetism/fields-flux-and-induction.md).
