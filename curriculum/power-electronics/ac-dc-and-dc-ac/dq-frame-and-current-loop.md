# The dq frame and the current loop

> Module: `pe.control` · Feedback and digital control, on the inverter of *Three-phase inverter and modulation* · Level: undergraduate · Suggested time: 50 minutes · Lab: `labs/power-electronics/inverter_dq_current_loop.py`

In the inverter module the bridge voltage was set by hand. A real inverter regulates its current, and it does so on two constant quantities instead of three sinusoids.

## What you will be able to do

- Transform three-phase quantities to dq and back, and compute power from them.
- Write the current plant per axis and say what the cross-coupling terms are.
- Design a PI current controller for a chosen crossover and explain what limits it.

## The key picture

![Top: the three sinusoidal phase currents. Bottom: the same currents in the dq frame are two constants, 20.4 A and minus 9.9 A](../../../assets/power-electronics/three-phase-inverter/l5-abc-to-dq.svg)

*Figure 1. The currents of the 10 kW point in abc and in dq coordinates.*

## From three phases to two constants

![A fixed alpha-beta frame and a rotated dq frame; the voltage vector lies on d, the current vector lags it and is projected on d and q](../../../assets/power-electronics/three-phase-inverter/l5-vector-diagram.svg)

*Figure 2. The dq frame rotates with the source voltage vector.*

The first lesson on the inverter placed three quantities that add up to zero in a plane, with $$x_\alpha = (2x_a - x_b - x_c)/3$$ and $$x_\beta = (x_b - x_c)/\sqrt 3$$. A balanced set of peak value $$X$$ is then a vector of length $$X$$ rotating at $$\omega$$. Now look at it from axes that rotate with it, at the angle $$\theta = \omega t$$:

$$
x_d = x_\alpha\cos\theta + x_\beta\sin\theta, \qquad x_q = -x_\alpha\sin\theta + x_\beta\cos\theta
$$

With d on the source voltage vector, $$v_d = E$$ (the peak phase voltage) and $$v_q = 0$$. A current lagging by $$\varphi$$ becomes $$i_d = \hat I\cos\varphi$$ and $$i_q = -\hat I\sin\varphi$$. Power follows as

$$
P = \tfrac32\,(v_d i_d + v_q i_q), \qquad Q = \tfrac32\,(v_q i_d - v_d i_q)
$$

With the current counted out of the bridge, these are the powers delivered to the source; $$Q$$ is positive when the current lags. So $$i_d$$ sets the active and $$i_q$$ the reactive power.

The factor 3/2 belongs to this amplitude-invariant scaling. The power-invariant scaling has no such factor and gives values $$\sqrt{3/2}$$ times larger; the two must never be mixed.

## The plant and the loop

![Block diagram: current error into a PI controller, feed-forward added, a delay block, then the plant one over R plus s L, with the current fed back](../../../assets/power-electronics/three-phase-inverter/l5-loop-block-diagram.svg)

*Figure 3. One axis of the current loop.*

Per phase the inductor obeys $$L\,di/dt = u - R\,i - v$$, with $$u$$ the bridge and $$v$$ the source voltage. Because the dq axes rotate, differentiating adds a term from the other axis:

$$
L\frac{di_d}{dt} = u_d - R\,i_d - v_d + \omega L\,i_q, \qquad
L\frac{di_q}{dt} = u_q - R\,i_q - v_q - \omega L\,i_d
$$

The controller adds $$v_d - \omega L\,i_q$$ (and $$v_q + \omega L\,i_d$$) to its output, which cancels these known terms. What is left per axis is the first-order plant $$1/(R + sL)$$. A PI controller with

$$
K_p = \omega_c L, \qquad K_i = \omega_c R
$$

places its zero on the plant pole. The loop gain becomes $$\omega_c/s$$: crossover at $$\omega_c$$ with 90° of phase margin, before delay is counted.

## The step response

![Simulated step of the d-axis current reference from 18.4 A to 20.4 A, and the disturbance it causes on the q axis with and without decoupling](../../../assets/power-electronics/three-phase-inverter/l5-step-response.svg)

*Figure 4. A 10 % step with the crossover at a twentieth of the switching frequency. On the AIPE website the crossover frequency can be changed.*

The new voltage is applied one period after the step, and the controller sees the first changed current sample one period later still. Then it rises in about 0.3 ms.

The q axis is barely disturbed, because the feed-forward removes the coupling. Without it the PI must reject the coupling itself. Because its zero sits on the plant pole, that error decays only with $$L/R$$ = 125 ms, far beyond the 3 ms shown.

## What limits the bandwidth

![Phase margin of the sampled loop against crossover frequency: 63 degrees at a twentieth of the switching frequency, 35 degrees at a tenth, zero near a sixth](../../../assets/power-electronics/three-phase-inverter/l5-phase-margin.svg)

*Figure 5. Phase margin against crossover frequency.*

A digital controller samples once per switching period $$T_{sw}$$, computes for one period and holds its output for one more. On average the voltage acts $$1.5\,T_{sw}$$ late. A delay costs phase in proportion to frequency:

$$
\text{PM} \approx 90^\circ - 360^\circ \cdot f_c \cdot 1.5\,T_{sw}
$$

The delay, not the inductor, limits the bandwidth. A crossover near $$f_{sw}/20$$ leaves about 60° of margin; $$f_{sw}/10$$ is the aggressive end. The other limit is voltage: the controller can only ask for what the modulator of the inverter lessons can deliver.

## Worked example

The operating point of the inverter lessons, with an **assumed** winding resistance of 20 mΩ per phase.

1. dq values: $$v_d$$ = 326.6 V, $$i_d$$ = 20.41 A, $$i_q$$ = −9.89 A.
2. Check: $$P = \tfrac32 v_d i_d$$ returns the power of the operating point.
3. Bridge voltage: $$u_d$$ = 334.8 V and $$u_q$$ = 15.8 V, so $$M$$ = 0.838, as in the lesson on sine-triangle PWM plus the small resistive drop.
4. Crossover at $$f_{sw}/20$$ = 502.5 Hz: $$K_p = 2\pi f_c L$$ = 7.89 V/A, and $$K_i = 2\pi f_c R$$, which cancels the time constant of the winding.
5. Phase margin: the delay estimate gives 63.0°, and the sampled loop that the lab evaluates 62.9°.

The simulated 10 % step of the current reference overshoots by 2.2 %. At $$f_{sw}/10$$ the margin is 35.0° and the overshoot 49 %. At $$f_{sw}/6$$ the loop is unstable.

Margins of an averaged model: no switching circuit was in the loop and nothing was measured.

## Try it

```sh
python labs/power-electronics/inverter_dq_current_loop.py
python labs/power-electronics/inverter_dq_current_loop.py --crossover-hz 1005
python labs/power-electronics/inverter_dq_current_loop.py --trace
```

Standard-library Python. With AIPE Electrical Design installed the script compares gains and margins with that package's design function; otherwise it says that this part was skipped. Predict first: what does doubling the crossover do to $$K_p$$ and to the phase margin?

## Check yourself

1. With the amplitude-invariant transform, a 400 V (line-to-line RMS) grid gives which $$v_d$$? And with the power-invariant one?
2. $$v_d$$ = 326.6 V, $$i_d$$ = 10 A, $$i_q$$ = +5 A. Find $$P$$ and $$Q$$. Is the current leading or lagging?
3. Where do the terms $$\pm\omega L\,i$$ come from? Is there an extra component in the circuit?
4. $$L$$ = 1 mH, $$R$$ = 10 mΩ, $$f_{sw}$$ = 20 kHz, crossover at $$f_{sw}/20$$. Find $$K_p$$, $$K_i$$ and the estimated phase margin.
5. Someone doubles $$K_p$$ to make the loop faster. What happens to the phase margin?

<details><summary>Answers</summary>

1. Amplitude-invariant: the peak phase voltage, √2 × 400/√3 = 326.6 V. Power-invariant: √(3/2) × 326.6 = 400 V.
2. $$P$$ = 1.5 × 326.6 × 10 = 4.90 kW. $$Q$$ = −1.5 × 326.6 × 5 = −2.45 kvar. Positive $$i_q$$ means the current leads.
3. From differentiating in a rotating frame. No component is added; in the stationary frame the same inductor shows no such term.
4. $$\omega_c$$ = 2π × 1000 = 6283 rad/s. $$K_p$$ = 6.28 V/A, $$K_i$$ = 62.8 V/(A·s). PM ≈ 90° − 360° × 1000 × 1.5/20 000 = 63°.
5. The crossover doubles to $$f_{sw}/10$$ and the margin falls from about 63° to about 36° by the estimate (35° in the sampled loop).

</details>

## Where AIPE uses this

The control baseline of [AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/three-phase-inverter.md) designs this loop with `aipe-electrical inverter-control design`: the same plant, the same PI rule, one sample of computation delay. The lab reproduces its gains and margins. The website article [Three-Phase dq Modelling](https://aipel.co.uk/resources/blog/three-phase-dq-modelling/) uses the same conventions and adds the phase-locked loop that supplies the angle.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- S. Buso and P. Mattavelli, *Digital Control in Power Electronics*, 2nd edition, Morgan & Claypool, 2015: sampling, delay and current control.
- R. Teodorescu, M. Liserre and P. Rodríguez, *Grid Converters for Photovoltaic and Wind Power Systems*, Wiley-IEEE Press, 2011.
- MIT 6.302 — Feedback Systems (Spring 2007), https://ocw.mit.edu/courses/6-302-feedback-systems-spring-2007/
- MIT 6.685 — Electric Machines (Fall 2013), https://ocw.mit.edu/courses/6-685-electric-machines-fall-2013/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above courses. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

The operating point comes from [Sine-triangle PWM](sine-triangle-pwm.md). Previous: [Digital control: sampling, delay and discrete compensators](../modelling-and-control/digital-control-sampling-and-delay.md). Next: [From schematic to prototype: a bring-up plan](../practical-design/from-schematic-to-prototype.md).
