# Vectors, matrices and state space

> Module: `f.linear-algebra` · Linear algebra and state space, lesson 1 · Level: undergraduate · Suggested time: 55 minutes · Lab: `labs/foundations/state_space.py`

A circuit with two storage elements needs two numbers to say where it is. This lesson writes those numbers as one vector and the circuit as one matrix, and reads from the matrix where the circuit comes to rest and how it gets there.

## What you will be able to do

- Write a circuit's two storage laws as $$\mathrm{d}x/\mathrm{d}t = Ax + Bu$$ and say what each entry means.
- Find the resting point of the state from two equations with two unknowns.
- Read the eigenvalues of a 2×2 matrix as a decay rate and a ringing frequency, or as two time constants.

## The key picture

![A plane with the inductor current to the right and the capacitor voltage upwards: a curve starts at the origin, swings out to the right and up, and winds inwards in ever smaller loops to the point where it comes to rest](../../../assets/foundations/state-space/v1-trajectory.svg)

*Figure 1. The circuit of the previous lesson after its step to 12 V: 150 μH, 100 μF and a load of 4.8 Ω.*

## The state is a vector

![Two curves over time, the inductor current above and the capacitor voltage below, both ringing and settling; a dotted vertical line marks one instant on both](../../../assets/foundations/state-space/v1-components.svg)

*Figure 2. The two curves behind Figure 1; the marked instant is the marked point there.*

A vector is a list of numbers that belong together. Here it holds the inductor current $$i$$, in amperes, and the capacitor voltage $$v$$, in volts:

$$
x = \begin{pmatrix} i \\ v \end{pmatrix}
$$

These two are the state of the circuit: the quantities that cannot jump and that hold its energy. Know them now, and the source voltage from now on, and the future is fixed.

At the first voltage peak, 0.388 ms, the state is the point (4.17 A, 20.0 V) of Figure 1; time only moves it along its path.

## A matrix turns the state into its rate of change

![The plane of current and voltage covered with a grid of arrows that turn around the resting point; the path of the state runs along the arrows, and one arrow is marked](../../../assets/foundations/state-space/v1-field.svg)

*Figure 3. The rate of change on a grid of states, and the path that follows it.*

The two storage laws of the previous lesson are $$L\,\mathrm{d}i/\mathrm{d}t = u - v$$ and $$C\,\mathrm{d}v/\mathrm{d}t = i - v/R$$, with $$u$$ the source voltage. Divided by $$L$$ and by $$C$$, and stacked:

$$
\frac{\mathrm{d}}{\mathrm{d}t}\begin{pmatrix} i \\ v \end{pmatrix}
$$

$$
{} = \begin{pmatrix} 0 & -1/L \\ 1/C & -1/(RC) \end{pmatrix}\begin{pmatrix} i \\ v \end{pmatrix}
$$

$$
{} + \begin{pmatrix} 1/L \\ 0 \end{pmatrix} u
$$

In short, $$\mathrm{d}x/\mathrm{d}t = Ax + Bu$$. The block $$A$$ is a matrix: a rule that turns one vector into another. To multiply, take a row, multiply its two entries by $$i$$ and by $$v$$, and add; each row gives one component.

With time in milliseconds, each volt on the capacitor takes 6.67 A/ms from the slope of the current; each ampere adds 10 V/ms to the slope of the voltage, and each volt takes 2.08 V/ms from it through the load. The zero: no series resistance.

Try the state (5 A, 6 V). The first row gives 0·5 − 6.67·6 = −40.0 A/ms and the second 10·5 − 2.08·6 = 37.5 V/ms. Adding $$Bu$$, 80 A/ms in the first row, gives the arrow marked in Figure 3: 40.0 A/ms and 37.5 V/ms.

## Where the state comes to rest

![Two straight lines in the plane of current and voltage, one horizontal and one sloping up from the origin; they cross at the resting point](../../../assets/foundations/state-space/v1-rest.svg)

*Figure 4. On each line one of the two rates is zero.*

At rest nothing changes, $$\mathrm{d}x/\mathrm{d}t = 0$$, so

$$
A x = -B u
$$

That is two equations with two unknowns. By substitution: the first row gives $$v = u$$ = 12 V, and the second then gives $$i = v/R$$ = 2.5 A. In Figure 4 each equation is a line; they cross at the resting point.

The general way uses the inverse matrix $$A^{-1}$$, which undoes $$A$$: $$x = -A^{-1}Bu$$. For a 2×2 matrix with the rows $$(a, b)$$ and $$(c, d)$$:

$$
A^{-1} = \frac{1}{ad - bc}\begin{pmatrix} d & -b \\ -c & a \end{pmatrix}
$$

The number $$ad - bc$$ is the determinant. If it is zero the two lines are parallel: no single resting point.

## Eigenvalues: decay and ringing

![Left, the complex plane with two dots, one above and one below the real axis, on a dashed half circle; right, the path of the state spiralling into its resting point](../../../assets/foundations/state-space/v1-eigenvalues.svg)

*Figure 5. The two eigenvalues and the path of the state for a load of 4.8 Ω; on the AIPE website the load can be changed.*

Measure the state from its resting point, and $$Bu$$ drops out. Is there a state that moves along itself, $$x(t) = x_0\,e^{\lambda t}$$? Its rate is $$\lambda x$$, so it needs $$Ax = \lambda x$$.

Such a $$\lambda$$ is an eigenvalue of $$A$$. Written out, $$Ax = \lambda x$$ is $$(a - \lambda)i + bv = 0$$ and $$ci + (d - \lambda)v = 0$$. A state other than zero solves both only if their determinant is zero:

$$
\lambda^2 - (a + d)\,\lambda + (ad - bc) = 0
$$

The sum $$a + d$$ is the trace. Here they are a complex pair, and a complex $$e^{\lambda t}$$ is an arrow that turns while it shrinks:

$$
\lambda = -\zeta\omega_0 \pm \mathrm{j}\,\omega_\mathrm{d}
$$

The real part is the decay rate of the envelope and the imaginary part the ringing frequency $$\omega_\mathrm{d}$$ of the previous lesson, with its $$\zeta$$ and $$\omega_0$$. The determinant is $$\omega_0^2$$, so the pair lies on a circle of radius $$\omega_0$$. With a complex $$\lambda$$ no real state does that: the real path, the sum of the two complex ones, spirals.

A smaller load resistance moves the pair along that circle until, at 0.61 Ω, the two meet on the real axis. Below that they are real: two straight directions, two time constants $$-1/\lambda$$, no ringing. They return in [transfer functions and Bode plots](../signals/transfer-functions-and-bode-plots.md): the poles of this circuit's transfer function are the eigenvalues of $$A$$.

## Stepping the model

![Three ringing curves of the capacitor voltage over time: the exact one, one stepped with a short step that lies almost on it, and one stepped with a long step that swings too far](../../../assets/foundations/state-space/v1-stepping.svg)

*Figure 6. The model stepped every 5 μs and every 20 μs, against the exact curve.*

Take the model at its word, as with the first-order equation: compute the rate, move along it for a short time $$\Delta t$$, and repeat.

$$
x_{k+1} = x_k + \Delta t\,(A x_k + B u)
$$

Steps of 5 μs put the first peak at 20.5 V instead of 20.0 V, steps of 20 μs at 22.4 V. Beyond 31 μs the stepped ringing even grows; [Numerical integration of circuit equations](../computation/numerical-integration-of-circuit-equations.md) shows how to choose the step.

A switching converter has one matrix $$A$$ for each position of its switch; averaging the two over a period is how converters are modelled.

## Worked example

The circuit of the previous lesson: 150 μH, 100 μF, 4.8 Ω and a step to 12 V. Time is in milliseconds, which keeps the entries readable.

$$
\frac{\mathrm{d}}{\mathrm{d}t}\begin{pmatrix} i \\ v \end{pmatrix} = \begin{pmatrix} 0 & -6.67 \\ 10 & -2.08 \end{pmatrix}\begin{pmatrix} i \\ v \end{pmatrix}
$$

$$
{} + \begin{pmatrix} 6.67 \\ 0 \end{pmatrix} u
$$

1. Entries: $$-1/L$$ = −6.67 A/(V·ms), $$1/C$$ = 10 V/(A·ms), $$-1/(RC)$$ = −2.08 /ms; in $$B$$, $$1/L$$ = 6.67 A/(V·ms).
2. Input: the first row of $$Bu$$ is 80 A/ms.
3. Resting point: $$v = u$$ = 12 V and $$i = v/R$$ = 2.5 A.
4. Trace: $$a + d$$ = −2.08 /ms. Determinant: $$ad - bc$$ = 66.67 /ms²; its square root is $$\omega_0$$ = 8.165 rad/ms.
5. With the inverse: $$i = -d \cdot 80/(ad - bc)$$ = 2.5 A and $$v = c \cdot 80/(ad - bc)$$ = 12 V.
6. Eigenvalues: real part −1.04 /ms, the trace divided by 2; imaginary part $$\pm\sqrt{66.67 - 1.04^2}$$ = ±8.10 rad/ms.
7. Envelope: time constant 1/(1.04 /ms) = 0.96 ms. Ringing: 8.10 rad/ms is 1289 Hz.

A calculation on ideal elements, not a measurement.

## Try it

```sh
python labs/foundations/state_space.py
python labs/foundations/state_space.py --resistance 0.5
```

The script needs only Python; the numbers stand in `matrices`, `example_product`, `resting_point`, `eigen` and `stepping`.

It stops with an error if a check fails. Predict first: with 0.5 Ω, which of the two time constants outlasts the other?

## Check yourself

1. A matrix has the rows (2, 1) and (0, 3). What does it make of the vector (4, 5)?
2. Find the determinant and the inverse of that matrix, and check the inverse on the result of question 1.
3. Find the eigenvalues of that matrix. Would a state that obeys $$\mathrm{d}x/\mathrm{d}t = Ax$$ with it come to rest?
4. The load of this lesson's circuit is taken away. What becomes of the matrix, of its trace and of its eigenvalues, and what does the path of the state look like?
5. The load is 1.2 Ω. Find the trace, the determinant, the eigenvalues, the time constant of the envelope and the ringing frequency.

<details><summary>Answers</summary>

1. First row: 2·4 + 1·5 = 13. Second row: 0·4 + 3·5 = 15. The result is (13, 15).
2. The determinant is 2·3 − 1·0 = 6. The inverse has the rows (3, −1)/6 and (0, 2)/6. Applied to (13, 15): (3·13 − 15)/6 = 4 and 2·15/6 = 5, the vector of question 1.
3. The trace is 5 and the determinant 6, so $$\lambda^2 - 5\lambda + 6 = 0$$, with the solutions 2 and 3. Both are positive, so $$e^{\lambda t}$$ grows: the state runs away instead of coming to rest.
4. Without a load nothing is drawn from the capacitor, so the entry $$-1/(RC)$$ becomes 0 and with it the trace. The determinant stays 66.67 /ms², so $$\lambda^2 = -66.67$$ /ms² and the eigenvalues are ±j8.165 rad/ms, with no real part. Nothing decays: the state circles its resting point, 0 A and 12 V, for ever, at the natural frequency.
5. $$-1/(RC)$$ = −8.33 /ms, which is also the trace; the determinant does not depend on the load and stays 66.67 /ms². The eigenvalues have the real part −4.17 /ms and the imaginary part $$\pm\sqrt{66.67 - 4.17^2}$$ = ±7.02 rad/ms. The time constant of the envelope is 1/(4.17 /ms) = 0.24 ms and the ringing frequency 7.02 rad/ms ÷ 2π = 1.12 kHz.

</details>

## Where AIPE uses this

[The dq frame and the current loop](../../power-electronics/ac-dc-and-dc-ac/dq-frame-and-current-loop.md) turns a pair of currents into rotating axes with two equations: the two rows of a 2×2 matrix. The lab `labs/power-electronics/buck_switching.py` integrates the two state equations of a buck converter one switching interval at a time. Averaging is left to [Averaging and the small-signal model of the buck converter](../../power-electronics/modelling-and-control/averaging-and-the-buck-small-signal-model.md).

No AIPE tool is needed for this lesson.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- G. Strang, *Introduction to Linear Algebra*, 5th edition, Wellesley-Cambridge Press, 2016: the chapters on solving linear equations, on determinants and on eigenvalues and eigenvectors.
- K. Ogata, *Modern Control Engineering*, 5th edition, Prentice Hall, 2010: the chapter on the analysis of control systems in state space.
- R. W. Erickson and D. Maksimović, *Fundamentals of Power Electronics*, 3rd edition, Springer, 2020: the section on state-space averaging.
- MIT 18.06SC — Linear Algebra (Fall 2011), https://ocw.mit.edu/courses/18-06sc-linear-algebra-fall-2011/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Magnetic circuits, inductance and saturation](../electromagnetism/magnetic-circuits-and-inductance.md). Next: [Transfer functions and Bode plots](../signals/transfer-functions-and-bode-plots.md).
