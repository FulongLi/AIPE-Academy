# The power-flow problem and the bus admittance matrix

> Module: `ps.power-flow` · Power flow, lesson 1 of 2 · Level: undergraduate · Suggested time: 55 minutes · Lab: `labs/power-systems/ps_admittance.py`

A network has to be solved for all its bus voltages at once, and what is known about it is mostly power, not current. This lesson writes that problem down for the course network and solves it in a way that can be followed by hand.

## What you will be able to do

- Build the bus admittance matrix of a small network from its branches.
- Classify the buses as slack, PV and PQ, count unknowns against equations, and write the power balance of a bus.
- Explain why the equations are not linear, solve a small case by repeated substitution and watch it converge.

## The key picture

![The course network from top to bottom, with the admittance of the transformer and of the two cables written beside them, and below it a grid of four rows and four columns of complex numbers: the bus admittance matrix, with zeros where no branch joins two buses](../../../assets/power-systems/network-analysis/ps05-matrix.svg)

*Figure 1. The course network and its bus admittance matrix, per unit on 100 kVA.*

The course network of [the first lesson](../ac-power-networks/per-unit-network-and-single-line-diagram.md) has four buses and three branches. All its parameters are representative and assumed, and what is computed from it is a model result, not a measurement.

Let $$V_k$$ be the complex voltage of bus $$k$$ and $$I_k$$ the current injected into the network at that bus, both in per unit. Kirchhoff's current law gives one line for every bus, and the lines together are a matrix, as in [Vectors, matrices and state space](../../foundations/mathematics/vectors-matrices-and-state-space.md):

$$
I_k = \sum_m Y_{k,m}\,V_m
$$

The numbers $$Y_{k,m}$$, in per unit, form the bus admittance matrix. Three branches fill ten of its sixteen places, and the rest are zero.

## One branch, four entries

![A branch between the bar of bus 2 and the bar of bus 3 with an arrow for its current, a grid of two rows and two columns with its admittance on the diagonal and the negative admittance beside it, and four small grids of squares that show which places each branch writes into](../../../assets/power-systems/network-analysis/ps05-branch.svg)

*Figure 2. What cable A adds to the matrix, and the places the three branches write into.*

A branch with the series impedance $$z$$ has the admittance $$y = 1/z$$, both in per unit. Here the transformer is 0.01 + j0.03873 pu, cable A 0.08 + j0.02 pu and cable B 0.04 + j0.01 pu.

Write $$y_{k,m}$$ for the admittance of the branch between bus $$k$$ and bus $$m$$, zero where there is none. The branch carries the current $$y_{k,m}\,(V_k - V_m)$$ out of bus $$k$$ and into bus $$m$$. So it adds its admittance to the two diagonal entries and subtracts it from the two entries beside them:

$$
Y_{k,k} = \sum_{m \neq k} y_{k,m}
$$

$$
Y_{k,m} = -\,y_{k,m}
$$

## What is given at each bus

![Two tables with a row for each bus and the columns active power, reactive power, voltage magnitude and angle: numbers where a quantity is given, rings where the equations must find it; in the second table bus 2 has become a PV bus](../../../assets/power-systems/network-analysis/ps05-bus-types.svg)

*Figure 3. Given and unknown quantities of the four buses, with the generator set off and on.*

Every bus has four quantities: the injected active power $$P$$ and reactive power $$Q$$, the voltage magnitude $$\lvert V \rvert$$, all in per unit, and the angle $$\theta$$ of the voltage. Two are given, and the kind of bus says which.

- **Slack bus:** magnitude and angle are given. It sets the reference of the angles and supplies what the rest needs, losses included. Here it is bus 1, at 1 pu.
- **PQ bus:** both powers are given. Bus 3 has the load, 0.4 + j0.1937 pu drawn; bus 4 has the converter, which injects 0.1 pu; bus 2 has nothing connected.
- **PV bus:** active power and magnitude are given, as at a generator with a voltage regulator. Bus 2 becomes one when the generator set runs: it injects 0.3 pu and holds 1 pu.

In the base case three PQ buses leave six unknowns, and their given powers are six equations. With the generator set on there are five of each. The powers of the slack bus and the reactive power of the generator follow once the voltages are known.

## The power balance of a bus

![A plot of the current of the load at bus 3 against its voltage: for constant power the curve falls as the voltage rises, while the dashed line of a constant impedance rises; a dot marks the solution of the power flow](../../../assets/power-systems/network-analysis/ps05-balance.svg)

*Figure 4. The current of a constant-power load against its voltage, beside that of a constant impedance.*

The power injected at bus $$k$$ is its voltage times the conjugate of its current, written with a star:

$$
S_k = P_k + jQ_k
$$

$$
{} = V_k \left( \sum_m Y_{k,m}\,V_m \right)^{*}
$$

This is the power balance of the bus. With given currents the lines would be linear. But power is given, and the current $$I_k = (S_k / V_k)^{*}$$ depends on the voltage that is sought.

So unknown voltages multiply each other, and twice the load does not give twice the voltage loss. The load of bus 3 draws 0.444 pu of current at 1 pu and 0.467 pu at 0.951 pu, where it settles.

## Repeated substitution

![Two plots against the number of rounds from 0 to 10: above, the voltage magnitudes of buses 2, 3 and 4 move from 1 per unit towards dashed lines at their solution, bus 4 after rising first; below, on a logarithmic scale, the distance to the solution falls steadily](../../../assets/power-systems/network-analysis/ps05-rounds.svg)

*Figure 5. Bus voltages and their distance to the solution after each round. On the AIPE website the number of rounds can be changed.*

Solve line $$k$$ for $$V_k$$ and take the current from the voltage known so far:

$$
V_k \leftarrow \frac{1}{Y_{k,k}} \left[ \left( \frac{S_k}{V_k} \right)^{*} - \sum_{m \neq k} Y_{k,m}\,V_m \right]
$$

Start with every voltage at 1 pu. Go through buses 2, 3 and 4 with the newest values: that is one round. Repeat until a round changes nothing.

The figure is drawn after 2 rounds, where the worked example stops. The largest distance of a bus voltage to its solution starts at 0.0488 pu and is 0.0005 pu after ten rounds; the lab stops after 63, when successive rounds agree (tolerance in the figure's note). The method is slow, which is why [Newton-Raphson power flow: voltages, flows and losses](newton-raphson-power-flow.md) replaces it.

## Worked example

The course network in the base case, bus 1 held at 1 pu; every value is assumed.

1. Admittances, $$y = 1/z$$: the transformer $$y_T$$ = 6.25 − j24.21 pu, cable A $$y_A$$ = 11.76 − j2.94 pu, cable B $$y_B$$ = 23.53 − j5.88 pu.
2. Row 2 of the matrix: −6.25 + j24.21 pu, the sum 41.54 − j33.03 pu on the diagonal, −11.76 + j2.94 pu and −23.53 + j5.88 pu. Row 3 holds only −11.76 + j2.94 pu and, on the diagonal, 11.76 − j2.94 pu.
3. Bus 3 hangs on cable A alone, so its line reads $$V_3 = V_2 + z_A (S_3/V_3)^{*}$$, with $$S_3$$ the negative of the load. Bus 2 injects nothing, so its line is an admittance-weighted mean: $$V_2 = (y_T V_1 + y_A V_3 + y_B V_4)$$ $${}/(y_T + y_A + y_B)$$.
4. Round 1. Bus 2 stays at 1 pu. At bus 3 the load of 0.4 + j0.1937 pu draws 0.4 − j0.1937 pu of current; its drop across 0.08 + j0.02 pu is subtracted from $$V_2$$: $$V_3$$ = 0.9641 + j0.0075 pu.
5. Bus 4 the same way, with 0.1 pu injected: $$V_4$$ = 1.0040 + j0.0010 pu.
6. Round 2. Bus 2, from the three voltages around it: 0.9933 − j0.0007 pu.
7. Bus 3, its current now from the $$V_3$$ of round 1: 0.9560 + j0.0068 pu, a magnitude of 0.956 pu. The solution is 0.951 pu.

Model results from assumed data, not a measurement.

## Try it

```sh
python labs/power-systems/ps_admittance.py
python labs/power-systems/ps_admittance.py --load-power 80e3
```

The script needs only Python. It compares its matrix and its hand formulas with the shared solver `labs/power-systems/ps_network.py`.

Predict first: the second command is a variation with twice the load at bus 3. Does bus 3 lose twice as much voltage?

## Check yourself

1. A cable of 0.02 + j0.01 pu joins two buses. What does it add to the bus admittance matrix?
2. Write row 4 of the matrix of the course network. Why is its third entry zero?
3. A network has ten buses: one slack bus, three PV buses and six PQ buses. How many unknowns and how many equations does its power flow have?
4. Carry round 2 of the worked example on to bus 4.
5. With 80 kW at bus 3 the lab gives 0.895 pu there. Compare the loss of voltage magnitude with that at 40 kW. What does the comparison show?

<details><summary>Answers</summary>

1. $$y = 1/(0.02 + j0.01)$$ = 40 − j20 pu on the two diagonal entries, and −40 + j20 pu on the two beside them.
2. 0, −23.53 + j5.88 pu, 0 and 23.53 − j5.88 pu. No branch joins bus 3 and bus 4.
3. Nine angles and six magnitudes: 15 unknowns. Active power at nine buses and reactive power at six: 15 equations.
4. $$V_4 = V_2 + z_B (S_4/V_4)^{*}$$, with the $$V_4$$ of round 1 on the right: 0.9973 + j0.0003 pu.
5. The loss is 0.105 pu against 0.049 pu, 2.15 times as much for twice the load. A linear circuit would give exactly twice.

</details>

## Where AIPE uses this

No AIPE tool solves a power flow yet. `labs/power-systems/network_design.py` holds the course network, and `labs/power-systems/ps_network.py` solves it for the labs.

## Sources

Further reading; nothing below is reproduced here.

- MIT 6.061 — Introduction to Electric Power Systems (Spring 2011), https://ocw.mit.edu/courses/6-061-introduction-to-electric-power-systems-spring-2011/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [The synchronous generator in the network: a voltage behind a reactance](../machines-and-transformers/synchronous-generator-in-the-network.md). Next: [Newton-Raphson power flow: voltages, flows and losses](newton-raphson-power-flow.md).
