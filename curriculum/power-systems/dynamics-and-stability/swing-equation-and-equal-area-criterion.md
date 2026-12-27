# The swing equation and the equal-area criterion

> Module: `ps.stability` · Power system stability and dynamics, lesson 1 of 2 · Level: undergraduate · Suggested time: 60 minutes · Lab: `labs/power-systems/ps_swing.py`

A short circuit near a generator takes its electrical load away for a moment, and the rotor runs ahead of the grid. This lesson finds how long the fault may last before the machine falls out of step: once with two areas, and once by stepping the motion in time.

## What you will be able to do

- Write the swing equation of one machine against a stiff grid and say what each term stands for.
- Find the steady power angle, the frequency of small swings about it, and the critical clearing angle and time of a fault with the equal-area criterion.
- Simulate the swing step by step and compare it with the criterion.

## The key picture

![A circuit from top to bottom: an AC voltage source, the voltage behind the transient reactance; the transient reactance of the generator set; bus 2, from which an open switch that stands for the fault leads to earth; the reactance of the transformer T1; bus 1; the reactance of the grid; and a second AC voltage source, the stiff grid](../../../assets/power-systems/dynamics-and-stability/ps11-system.svg)

*Figure 1. The generator set G, the transformer T1 and the grid as the classical model of a stability study.*

The machine is the generator set G of [The synchronous generator in the network](../machines-and-transformers/synchronous-generator-in-the-network.md). During a swing it is a voltage $$E'$$ of constant magnitude behind its transient reactance $$x_d'$$, and the angle of $$E'$$ is the angle of the rotor. The grid is stiff: a source $$V$$ of fixed magnitude and frequency behind the reactances of T1 and of the grid.

All resistance is neglected, and the cables, the load and the converter are left out. On the common base of 100 kVA the three reactances are 0.4167 pu, 0.0387 pu and 0.005 pu, together $$x$$ = 0.4604 pu. Every parameter is representative and assumed, not a measurement.

Before the fault G delivers 48 kW at a power factor of 0.8 lagging at bus 2, held at its nominal 1 pu. That current, 0.48 − j0.36 pu, through the reactance on either side of bus 2 gives $$E'$$ = 1.167 pu and $$V$$ = 0.984 pu (RMS). With the power angle $$\delta$$, in rad, by which $$E'$$ leads $$V$$, the electrical power $$P_e$$ in per unit is:

$$
P_e = \frac{E' V}{x}\sin\delta
$$

## The swing equation

![Half a sine wave of electrical power against the power angle from 0 to 180 degrees and a dashed horizontal line of mechanical power; they cross at a small angle, the steady angle, and at a large one, the angle of no return; the region between the two is shaded blue and the regions outside orange](../../../assets/power-systems/dynamics-and-stability/ps11-balance.svg)

*Figure 2. Electrical and mechanical power of G against the power angle.*

The prime mover turns the rotor with the torque $$T_m$$ and the stator holds it back with $$T_e$$, both in N·m: with the moment of inertia $$J$$, in kg·m², and the speed $$\omega_m$$, in rad/s, $$J\,d\omega_m/dt = T_m - T_e$$. The speed stays close to synchronous speed, so multiplying by it turns the torques into powers.

Divide by the base power and use the inertia constant $$H$$ of the generator lesson, in s, on the common base:

$$
\frac{2H}{\omega_0}\,\frac{d^2\delta}{dt^2} = P_m - P_e
$$

The left side is inertia times the acceleration of the angle, with $$\omega_0 = 2\pi \times 50$$ rad/s, the synchronous electrical speed; the angle is electrical, $$p$$ times the mechanical one for $$p$$ pole pairs, and $$H$$ absorbs $$p$$. $$P_m$$ is the mechanical power, constant here at 0.48 pu, and $$P_e$$ the electrical power. G holds 60 kJ, so $$H$$ is 0.6 s on 100 kVA.

The two powers balance at two angles. At 11.1° a push either way is pulled back; at 168.9°, the angle of no return, the rotor runs away.

## Small swings about the steady angle

![A cosine-shaped curve of the power angle against time that swings about a dashed line, the steady angle, without dying out; dots of the linear formula lie on the curve](../../../assets/power-systems/dynamics-and-stability/ps11-small-swing.svg)

*Figure 3. The power angle after a start a few degrees above the steady angle, without a fault.*

Near the steady angle $$\delta_0$$ the curve of Figure 2 is a straight line with the slope $$P_{max}\cos\delta_0$$, where $$P_{max} = E'V/x$$. The swing equation is then that of a mass on a spring, with the frequency $$f_n$$, in Hz:

$$
f_n = \frac{1}{2\pi}\sqrt{\frac{\omega_0 P_{max}\cos\delta_0}{2H}}
$$

For G that is 4.03 Hz, a period of 0.248 s. The model has no damping, so the swing of Figure 3 never dies out.

## A fault and the two areas

![The half sine wave of electrical power and the dashed line of mechanical power; an orange rectangle under the dashed line from the steady angle to the critical clearing angle, and a blue area of the same size between the sine wave and the dashed line from there to the angle of no return](../../../assets/power-systems/dynamics-and-stability/ps11-critical.svg)

*Figure 4. The accelerating and the braking area at the critical clearing angle.*

A three-phase fault at the head of a feeder, next to bus 2, takes the voltage there to zero, and G can deliver no power. The whole mechanical power accelerates the rotor until the feeder's breaker removes the fault at the angle $$\delta_c$$; after that the network is as before.

Multiply the swing equation by the speed of the angle and integrate: the kinetic energy gained is the area between $$P_m$$ and $$P_e$$ over the angle. The rotor stops where the braking area equals the accelerating area, and it must stop before the angle of no return, $$\pi - \delta_0$$. At the limit:

$$
P_m(\delta_c - \delta_0)
$$

$$
{} = \int_{\delta_c}^{\pi - \delta_0} (P_{max}\sin\delta - P_m)\,d\delta
$$

It gives the critical clearing angle $$\delta_{cr}$$. During the fault the acceleration is constant, so the angle grows with the square of the time, up to the critical clearing time $$t_{cr}$$, in s:

$$
\cos\delta_{cr} = (\pi - 2\delta_0)\sin\delta_0 - \cos\delta_0
$$

$$
t_{cr} = \sqrt{\frac{4H(\delta_{cr} - \delta_0)}{\omega_0 P_m}}
$$

For G at 48 kW $$t_{cr}$$ is 0.171 s, but the incomer relay of [Overcurrent protection](../network-analysis/overcurrent-protection-and-coordination.md) needs 0.223 s for a fault at bus 2. With those settings the set falls out of step: time-graded overcurrent protection is too slow for it.

## Stepping the swing in time

![Two plots: above, the power-angle curve with an orange accelerating area up to the clearing angle and a blue braking area of the same size beyond it; below, the power angle against time, which rises during the fault, turns back and then swings without dying out](../../../assets/power-systems/dynamics-and-stability/ps11-clearing.svg)

*Figure 5. The two areas and the swing for a fault cleared after 0.150 s. On the AIPE website the clearing time can be changed.*

The criterion says whether the rotor comes back, not how it moves. For that the lab steps the swing equation with the midpoint rule of [Numerical integration of circuit equations](../../foundations/computation/numerical-integration-of-circuit-equations.md), in steps of 1 ms.

Cleared after 0.150 s, at 92.1°, the rotor swings on to 112.0° and back, as the areas say. Cleared too late, the angle passes 168.9° and the machine is out of step.

## Worked example

G against the grid through T1, a three-phase fault at bus 2; per unit, every value assumed.

1. Before the fault G delivers 48 kW at a power factor of 0.8 lagging with bus 2 held at 1 pu: $$E'$$ = 1.167 pu, and the stiff source follows as $$V$$ = 0.984 pu, not 1 pu, with 0.4604 pu between.
2. The largest power is $$E'V/x$$ = 2.496 pu. The mechanical power is 0.48 pu, so the steady angle is 11.1°.
3. Small swings about it have a frequency of 4.03 Hz.
4. The angle of no return is 168.9°.
5. The equal areas give a critical clearing angle of 116.8°; each area is 0.886 pu·rad.
6. With $$H$$ = 0.6 s the fault may last 0.171 s at most.
7. Stepped in time with 1 ms, the swing is stable for 0.171 s and lost for 0.172 s.

Model results from assumed data, not a measurement.

## Try it

```sh
python labs/power-systems/ps_swing.py
python labs/power-systems/ps_swing.py --clearing-time 0.16 --no-sweep
python labs/power-systems/ps_swing.py --power 24e3 --no-sweep
python labs/power-systems/ps_swing.py --inertia-constant 2.0 --no-sweep
```

The script needs only Python.

Predict first: the third command halves the power. Does the critical clearing time double? The last command is a variation: a heavier rotor.

## Check yourself

1. G delivers 24 kW at the same power factor. Find the steady angle, the critical clearing angle and the critical clearing time.
2. The fault is cleared after 0.100 s. Find the angle at that instant and say whether the swing is stable.
3. A flywheel raises the inertia constant of G from 1.0 s to 2.0 s on its own rating. What happens to the critical clearing angle, the critical clearing time and the frequency of small swings?
4. Why is the electrical power zero during a fault at bus 2, and how would the critical clearing time change for a fault further away, behind an impedance?
5. The stepped swing of Figure 5 does not die out. What is missing from the model, and does it change the critical clearing time much?

<details><summary>Answers</summary>

1. The current is 0.24 − j0.18 pu, so $$E'$$ = 1.080 pu, $$V$$ = 0.992 pu and $$P_{max}$$ = 2.327 pu. Then $$\sin\delta_0 = 0.24/2.327$$: the steady angle is 5.9°, the critical clearing angle 133.8° and the critical clearing time 0.267 s.
2. During the fault the angle accelerates with $$\omega_0 P_m/(2H)$$, which is 7200°/s². After 0.100 s it has grown by 36.0°, to 47.1°. That is well below 116.8°, so the swing is stable. Equal areas with the turning angle $$\delta_m$$ as the unknown, $$P_m(\delta_m - \delta_0)$$ $${} = P_{max}(\cos\delta_c - \cos\delta_m)$$ with $$\delta_c$$ = 47.1°, put the turning point at 58.6°.
3. The critical clearing angle depends on the steady angle only and stays at 116.8°. The critical clearing time grows with $$\sqrt{H}$$, to 0.242 s, and the frequency of small swings falls with it, to 2.85 Hz.
4. The fault holds bus 2 at zero voltage, and no power passes a point without voltage. Behind an impedance some voltage remains, G still delivers part of its power, the accelerating area grows more slowly and the fault may last longer.
5. Damping: the losses and the damper windings of a real machine. The criterion is about the first swing, which is over before damping has done much, so the critical clearing time changes little; later swings do die out.

</details>

## Where AIPE uses this

No AIPE tool studies the stability of a machine yet. The network is the course network in `labs/power-systems/network_design.py`.

## Sources

Further reading; nothing below is reproduced here.

- MIT 6.691 — Seminar in Electric Power Systems (Spring 2006), https://ocw.mit.edu/courses/6-691-seminar-in-electric-power-systems-spring-2006/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Overcurrent protection: seeing a fault and clearing it in order](../network-analysis/overcurrent-protection-and-coordination.md). Next: [Voltage stability: how much power a feeder can deliver](voltage-stability-and-the-pv-curve.md).
