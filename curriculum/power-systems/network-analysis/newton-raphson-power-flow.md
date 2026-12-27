# Newton-Raphson power flow: voltages, flows and losses

> Module: `ps.power-flow` · Power flow, lesson 2 of 2 · Level: undergraduate · Suggested time: 60 minutes · Lab: `labs/power-systems/ps_power_flow.py`

The previous lesson solved the power-flow equations by repeated substitution, slowly. This lesson solves them by the Newton-Raphson method in a few steps, and then reads the answer: voltages, flows and losses.

## What you will be able to do

- Explain one Newton step: mismatch, Jacobian matrix, correction.
- Solve the four-bus network with the lab, read bus voltages, branch flows and losses, and check the solution by the power balance of every bus.
- Predict how a tap, the converter's injection or a generator holding its voltage moves the result, and confirm it by solving again.

## The key picture

![A single-line diagram of the course network with the result of the power flow written on it: the power the grid supplies at bus 1, the voltage of each of the four buses in per unit, and the current and the loss of each cable](../../../assets/power-systems/network-analysis/ps06-solution.svg)

*Figure 1. The base case of the course network, solved: voltages, currents and losses.*

A power flow starts from the voltage of the slack bus, bus 1, and the power every other bus draws or injects. It ends with the voltage of every bus. The rest follows from the voltages: branch flows, losses, and what the slack bus must supply.

Here the load at bus 3 draws 40 kW at a power factor of 0.9 lagging, and the converter at bus 4 injects 10 kW, the rating of the course's inverter. Voltages are in per unit of the nominal line-to-line voltage, on a base of 100 kVA. Every parameter is assumed: a model result, not a measurement.

## One Newton step

![A loop of blocks: the given powers enter a summing point where the computed powers are subtracted; the mismatch goes to a block that solves the equations of the Jacobian matrix, the correction is added to the voltages, and a return path computes the powers again](../../../assets/power-systems/network-analysis/ps06-step.svg)

*Figure 2. The loop of the iteration: mismatch, Jacobian matrix, correction.*

The [previous lesson](power-flow-problem-and-bus-admittance.md) built the bus admittance matrix, with elements $$G_{km} + jB_{km}$$ in pu. With it, a guess of the voltages gives the power bus $$k$$ injects. $$V_k$$ is the voltage magnitude in pu, and $$\theta_{km}$$ the angle of bus $$k$$ minus that of bus $$m$$, in rad:

$$
P_k = V_k \sum_m V_m \bigl( G_{km}\cos\theta_{km}
$$

$$
{} + B_{km}\sin\theta_{km} \bigr)
$$

$$
Q_k = V_k \sum_m V_m \bigl( G_{km}\sin\theta_{km}
$$

$$
{} - B_{km}\cos\theta_{km} \bigr)
$$

The mismatch is the given power minus the computed power: $$\Delta P_k$$ and $$\Delta Q_k$$, in pu. The Jacobian matrix $$J$$ holds the partial derivatives of every $$P_k$$ and $$Q_k$$ by every unknown angle and magnitude: how the powers move when the voltages move a little. One step solves linear equations for the correction $$\Delta x$$ and adds it to the unknowns $$x$$:

$$
J\,\Delta x = \begin{bmatrix} \Delta P \\ \Delta Q \end{bmatrix}, \qquad x \leftarrow x + \Delta x
$$

A PQ bus has two unknowns and two equations. A PV bus has a given magnitude, so it keeps only its angle and its equation for $$P$$.

## Few steps where substitution took dozens

![Two falling curves on a logarithmic scale against the number of rounds: the mismatch of the Newton-Raphson method drops ever more steeply and reaches rounding error after four iterations, that of repeated substitution falls along a nearly straight line with small ripples for more than sixty sweeps](../../../assets/power-systems/network-analysis/ps06-convergence.svg)

*Figure 3. Largest mismatch against the number of rounds, for both methods.*

Start flat: every bus at nominal voltage and angle zero. The largest mismatch is then the load itself, 0.400 pu. After one step it is 0.0186 pu, after two 0.00005 pu, and after 4 iterations only rounding error is left.

Each step roughly squares the error, because the linear model is better the closer the guess. Repeated substitution removes a similar share per sweep and needs 63 sweeps here.

## The balance that checks a solution

![Four horizontal bars of active power: what enters bus 2 from the transformer and from cable B equals what leaves it into cable A, and what the grid and the converter feed into the network equals the load plus the losses](../../../assets/power-systems/network-analysis/ps06-balance.svg)

*Figure 4. Active power into and out of bus 2, and into and out of the network.*

A solver can stop at a wrong answer, so check it another way. Compute the flow at each end of every branch from the voltages there, then add up at every bus: what enters must leave. At bus 2, 31.79 kW arrive from T1 and 9.96 kW from cable B, and 41.75 kW leave into cable A.

For the network, the grid's 31.93 kW and the converter's 10 kW cover the load and a loss of 1.93 kW. A branch loses the difference between its two ends: cable A 1.75 kW, T1 0.14 kW, cable B 0.04 kW. The grid also supplies 20.38 kvar: the load's 19.37 kvar plus what the reactances take.

## More load, less voltage

![Two plots against the load at bus 3: above, the voltages of the four buses, of which bus 3 falls steeply and crosses the dashed lower edge of the band; below, the loss of the network rising along a curve that bends upwards](../../../assets/power-systems/network-analysis/ps06-load.svg)

*Figure 5. Bus voltages and loss against the load at bus 3. On the AIPE website the load can be changed.*

A load from 5 kW to 60 kW at the same power factor is a variation of the design, which has 40 kW. Bus 3 falls almost along a straight line, as the rule $$r p + x q$$ of [Lines and cables](../ac-power-networks/lines-and-cables.md) predicts. At 40 kW it stands at 0.951 pu, just inside the assumed band of 5 % either side of nominal; at 45 kW it is outside, at 0.945 pu.

The loss grows faster than the load: 1.93 kW at 40 kW, 4.60 kW at 60 kW. Cable A then carries 104.1 A of its assumed rating of 200 A: the voltage limits the load long before the current does.

## Tap, converter, generator: solve again

![Four rows of three dots on a voltage scale with the two edges of the band dashed: the base case, one tap step down with all dots moved to the right, the converter without injection with hardly any change, and the generator set on with bus 2 at exactly one per unit](../../../assets/power-systems/network-analysis/ps06-cases.svg)

*Figure 6. The base case and three changed cases, each solved again.*

One [tap step](../machines-and-transformers/three-phase-transformer-connections.md) down on the 11 kV winding of T1 (2.5 % of its turns, an ideal ratio in front of T1's impedance) raises every low-voltage bus by about the step: bus 3 goes to 0.978 pu. The loss falls a little: the same power needs less current.

Without the converter's 10 kW the grid supplies 41.97 kW, and bus 3 moves only to 0.950 pu: the converter is small against this network.

With the generator set on at 30 kW, bus 2 becomes a PV bus: the [excitation](../machines-and-transformers/synchronous-generator-in-the-network.md) holds it at 1.000 pu. For that the set supplies 20.26 kvar. The grid is left with the losses, 1.75 kW, and bus 3 rises to 0.963 pu.

## Worked example

The base case, bus 1 as the slack bus at nominal voltage; every value is assumed.

1. Given: the load at bus 3 draws 40 kW at a power factor of 0.9 lagging; the converter at bus 4 injects 10 kW.
2. Solve with the lab: 4 iterations.
3. Voltages: bus 2 at 0.989 pu, bus 3 at 0.951 pu, bus 4 at 0.993 pu. Bus 3 is just inside the band of 5 %.
4. Slack bus: the grid supplies 31.93 kW and 20.38 kvar.
5. Balance: 31.93 kW and 10 kW enter, 40 kW is used, so 1.93 kW is lost.
6. Generator set on at 30 kW: bus 2 holds 1.000 pu, bus 3 rises to 0.963 pu, the grid supplies 1.75 kW.

Model results from assumed data, not a measurement.

## Try it

```sh
python labs/power-systems/ps_power_flow.py
python labs/power-systems/ps_power_flow.py --tap -1 --no-sweep
python labs/power-systems/ps_power_flow.py --generator 30e3 --no-sweep
```

The script needs only Python. It compares every bus voltage with the solver by substitution in `labs/power-systems/ps_network.py` and checks the power balance of every bus and of the network.

Predict first: the third command holds bus 2 at 1.000 pu. Will the grid still supply reactive power?

## Check yourself

1. How many unknowns does a Newton step solve for in the base case, and how many with the generator set on?
2. Cable A carries 67.44 A and has 0.128 Ω per phase. Find its loss and compare it with the difference of the flows at its two ends.
3. The lab prints 0.9512 pu for bus 3. What is that in volts, line-to-line, and how far above the lower edge of the band?
4. The converter also injects 5 kvar (`--converter-reactive 5e3`). Which way does bus 4 move, and why so little?
5. At which step of Figure 5 does bus 3 leave the band, and how heavily is cable A loaded there?

<details><summary>Answers</summary>

1. Six: the angle and the magnitude of buses 2, 3 and 4. With the generator set on, five: the magnitude of bus 2 is given and its equation for $$Q$$ is dropped. Its reactive power, 20.26 kvar, is read from the solution afterwards.
2. $$3 \times 67.44^2 \times 0.128$$ W = 1.75 kW. Cable A takes 41.75 kW at bus 2 and delivers 40.00 kW at bus 3: the same 1.75 kW.
3. $$0.9512 \times 400$$ V = 380.5 V. The lower edge is $$0.95 \times 400$$ V = 380.0 V, so bus 3 is 0.5 V above it.
4. Up, from 0.9930 pu to 0.9955 pu. Reactive power moves the voltage through the reactance of the path, and from bus 1 to bus 4 that is only 0.0487 pu: $$x q$$ = $$0.0487 \times 0.05$$ = 0.0024 pu. The grid then supplies 15.31 kvar instead of 20.38 kvar.
5. At 45 kW, where bus 3 stands at 0.945 pu. Cable A carries 76.4 A there, 38 % of its 200 A: the voltage is the limit, not the current.

</details>

## Where AIPE uses this

No AIPE tool solves a power flow yet. The network is the running design of Power Systems, held in `labs/power-systems/network_design.py`.

## Sources

Further reading; nothing below is reproduced here.

- MIT 6.061 — Introduction to Electric Power Systems (Spring 2011), https://ocw.mit.edu/courses/6-061-introduction-to-electric-power-systems-spring-2011/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [The power-flow problem and the bus admittance matrix](power-flow-problem-and-bus-admittance.md). Next: [Three-phase faults and the short-circuit level](symmetrical-fault-currents.md).
