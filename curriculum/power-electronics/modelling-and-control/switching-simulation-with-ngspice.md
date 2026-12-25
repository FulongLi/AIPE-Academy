# Switching simulation with ngspice

> Module: `pe.simulation` · Simulation, lesson 1 · Level: undergraduate · Suggested time: 50 minutes · Lab: `labs/power-electronics/simulation_netlist.py`

The [balances](../dc-dc-conversion/switching-cells-and-steady-state-balance.md) give the steady state of a converter in a few lines. A simulator gives every instant, but only of the circuit you wrote, for as long as you let it run and at the step you allowed; this lesson is about reading such a result.

## What you will be able to do

- Write an open-loop buck converter as a netlist for ngspice.
- Decide whether a transient run is in steady state and whether its time step is fine enough.
- Compare the simulated result with the analytical model and explain the difference.

## The key picture

![Two curves over eight milliseconds: the output voltage rises from zero, overshoots to nearly 20 V and rings down to about 12 V; the inductor current rises above 10 A, swings below zero and settles near 2.5 A](../../../assets/power-electronics/simulation/s1-startup.svg)

*Figure 1. Start-up of the 24 V to 12 V converter from an empty inductor and capacitor, computed by the lab's own solver.*

A transient simulation starts somewhere, here at zero. Inductor and capacitor ring: the output overshoots to 19.73 V and the inductor current to 10.43 A. The steady state of the balances is only the right-hand end of this picture.

## A netlist is the circuit, line by line

![Above, the gate pulse as a rectangle between zero and 1 V with a dashed threshold in the middle; below, the switch-node voltage as a rectangle between zero and 24 V that is high exactly while the gate pulse is high](../../../assets/power-electronics/simulation/s1-gate.svg)

*Figure 2. The gate pulse of the netlist and the switch-node voltage it produces, from the lab's solver.*

ngspice is an open-source circuit simulator that reads a text file, the netlist. Each line is one element: its name, its nodes, its value. Node `0` is the reference.

```text
* Open-loop buck converter, 24 V in, duty cycle 0.5, ideal switches
* AIPE Academy, lesson 'Switching simulation with ngspice'
Vin   in  0   DC 24
* gate pulse: low, high, delay, rise, fall, width, period
Vg    g   0   PULSE(0 1 0 20n 20n 4.98u 10u)
Vhi   hi  0   DC 1
* a switch: its two nodes, the two nodes of its control voltage, its model
S1    in  sw  g   0   ideal
S2    sw  0   hi  g   ideal
.model ideal SW(VT=0.5 VH=0 RON=20m ROFF=1Meg)
* a source of 0 V reads the inductor current as i(Vil)
Vil   sw  lx  DC 0
L1    lx  out 150u IC=0
C1    out 0   100u IC=0
Rload out 0   4.8
* print step, stop time, start of saving, largest step; UIC: start from the IC values
.tran 50n 20m 0 50n UIC
* the last period, and the one before it
.meas tran vout_mean AVG v(out)  FROM=19.99m TO=20m
.meas tran vout_prev AVG v(out)  FROM=19.98m TO=19.99m
.meas tran vout_pp   PP  v(out)  FROM=19.99m TO=20m
.meas tran il_mean   AVG i(Vil)  FROM=19.99m TO=20m
.meas tran il_pp     PP  i(Vil)  FROM=19.99m TO=20m
.end
```

The first letter says what an element is: `V` a voltage source, `S` a voltage-controlled switch. `PULSE` makes the gate signal, and `.model` says what a switch is: 20 mΩ while its control voltage is above the threshold and 1 MΩ below, both assumed. `S2` has its control nodes the other way round, so it is closed exactly while `S1` is open.

`S2` stands where the diode of a buck converter would be, so the inductor current may reverse, and the capacitor has no series resistance. Each `.meas` line reads one value of one period.

## Is it steady state?

![A straight line that falls on a logarithmic scale from about 1 V at the start to less than a nanovolt after 20 milliseconds, crossing a dashed tolerance line at one microvolt after about 12 milliseconds; a vertical line marks the end of the simulated time](../../../assets/power-electronics/simulation/s1-settling.svg)

*Figure 3. Largest change of the period mean of the output voltage, against time. On the AIPE website the simulated time can be changed.*

In steady state every period repeats the one before. So compare the mean output of the last period with that of the period before, as two of the `.meas` lines do.

How long to wait is set by the filter, not by the switching. With $$R_s$$ the resistance in series with the inductor (Ω), here the closed switch, the ring of inductance $$L$$ (H), capacitance $$C$$ (F) and load $$R$$ (Ω) decays with the time constant

$$
\tau = \frac{2\,L\,C}{L/R + R_s\,C}
$$

Here $$\tau$$ is 0.90 ms; the filter resonates at 1.30 kHz with a Q of 3.69. One trap: at a crest of the ring the mean hardly changes for a few periods, so judge by the largest change over half a ring.

## The time step

![Six points against the time step on a logarithmic axis: three lie on a dashed line near 12 V, three lie below it, the lowest near 9.6 V at a step of two microseconds, all inside a band that widens with the step](../../../assets/power-electronics/simulation/s1-step.svg)

*Figure 4. Mean output in steady state against the time step of the lab's solver.*

The lab's solver has a fixed step $$h$$ (s) and moves a switch at the first step after the gate crosses its threshold. If the on-time is not a whole number of steps, it is wrong by up to one step, and the mean output $$V_{out}$$ (V) is off by at most

$$
\lvert \Delta V_{out} \rvert \le V_{in}\,\frac{h}{T}
$$

with $$V_{in}$$ the input voltage (V) and $$T$$ the period (s). At 400 ns the on-time shrinks to 4.80 μs and the output reads 11.472 V. A coarser step that happens to fit the on-time gives the right mean again.

ngspice also puts time points at the corners of the pulse and shortens its step when a switch changes, so it is less exposed. The rule holds for every solver: repeat the run with a smaller step and see that the result stays.

## Compare with the analytical model

![A line that falls from 12 V at no resistance to about 11.76 V at 100 milliohms, with five simulated points on it; the point at 20 milliohms is marked, a little below the dashed line of the ideal switches](../../../assets/power-electronics/simulation/s1-resistance.svg)

*Figure 5. Simulated and predicted mean output against the on-resistance of the switches.*

A settled result that does not move with the step should agree with the balances, or the difference needs a reason. Here the simulation gives 11.950 V, not 12 V. One closed switch is always in series with the inductor, so the mean switch-node voltage, duty cycle $$D$$ times $$V_{in}$$, is shared between $$R_s$$ and the load:

$$
V_{out} = D\,V_{in}\,\frac{R}{R + R_s}
$$

This predicts the simulated value to every digit shown. The ripples hardly change: the inductor sees almost the same voltages in both states.

## What this simulation does not tell

![Above, the gate pulse falling from 1 V to zero between two dots; below, the switch-node voltage at about 24 V for four dots and at about zero for the next five, with nothing in between](../../../assets/power-electronics/simulation/s1-edge.svg)

*Figure 6. The solver's steps around the instant at which the upper switch opens.*

The switch of this netlist is a resistance that changes its value in no time. So the simulation shows conduction loss, 0.12 W here, and nothing else of a real device: no switching loss, no ringing, no dead time, no reverse recovery. An efficiency read from it would be far too good; those effects need device models and parasitic elements, which [Conduction and switching behaviour](../devices-and-components/conduction-and-switching-behaviour.md) and the gate-driving lessons treat.

## Worked example

The converter of the netlist, with its assumed switch resistances, step and stop time, which describe no product.

1. Balances with ideal switches: 12 V and 2.5 A, ripples of 0.4 A and 5 mV.
2. Balance with the on-resistance: $$V_{out}$$ = 11.950 V, 49.8 mV lower.
3. Solver, last period: 11.950 V and 2.490 A, ripples of 0.400 A and 5.00 mV.
4. Steady state: the time constant is 0.90 ms; the change per period stays below the assumed 1 μV after 12.48 ms, or 13.8 time constants.
5. Time step: at 400 ns the output reads 11.472 V, because the grid shortens the on-time.

A simulation of ideal elements, not a measurement.

## Try it

```sh
python labs/power-electronics/simulation_netlist.py
python labs/power-electronics/simulation_netlist.py --netlist
python labs/power-electronics/simulation_netlist.py --time-step 400e-9 --no-ngspice
```

The script needs only Python. Where `ngspice` is on the path, it runs the netlist and reports the differences from its own solver; otherwise it says what it skipped and why. It also compares its ideal balances with `labs/power-electronics/switching_cell.py` and `labs/buck_open.py`.

While this lesson was written, ngspice 42 ran this netlist; its mean output, mean inductor current and both ripples of the last period agreed with the lab's solver within 0.1 %. The lesson's numbers and figures still come from the lab's solver, and the lab and its tests run without ngspice.

Predict first: with `--on-resistance 0.05`, how far below 12 V does the output settle?

## Check yourself

1. In the netlist, which nodes does `L1` connect, and what is the source `Vil` for?
2. A filter rings with a time constant of 2 ms. How long must a run be for the ring to fall to a millionth of its start?
3. A fixed-step solver uses 250 ns on a converter that switches at 200 kHz from 48 V. What is the largest error of the mean output that the step can cause?
4. A buck converter has 48 V in, a duty cycle of 0.25, a load of 6 Ω and switches of 0.06 Ω. What is its mean output?
5. A simulation with ideal switches reports an efficiency of 99.6 %. Why is that not the efficiency of the converter?

<details><summary>Answers</summary>

1. `lx` and `out`. `Vil` is a source of 0 V between `sw` and `lx`: it changes nothing in the circuit, and the simulator reports the current through a voltage source, here the inductor current.
2. A millionth is $$e^{-13.8}$$, so 13.8 time constants: 13.8 × 2 ms = 27.6 ms.
3. The period is 5 μs, so the step is 0.05 of it: 0.05 × 48 V = 2.4 V.
4. 0.25 × 48 V = 12 V, times 6/(6 + 0.06): 11.881 V.
5. The only loss in it is conduction in the on-resistance. Switching loss, dead-time conduction, the winding and core loss of the inductor and the gate drive are not in the circuit, so they are not in the result.

</details>

## Where AIPE uses this

[AIPE Simulation Skills](https://github.com/AIPE-Labs/AIPE-Simulation-Skills/blob/v0.3.1/pe-ngspice-switching-validation/SKILL.md) holds a written procedure for validating a switching simulation with ngspice, with a small open-loop buck netlist of other values. [AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/dab-simulation-models.md) has an ngspice runner and a cross-check against its analytical models, for the circuits it generates: the dual active bridge and the three-phase inverter. Neither holds this converter's netlist, so the lab writes its own and checks it against its own solver.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- *Ngspice User's Manual*, the ngspice project: the chapters on circuit description, independent sources, switches, transient analysis and the `.meas` statement.
- R. W. Erickson and D. Maksimović, *Fundamentals of Power Electronics*, 3rd edition, Springer, 2020: the chapter on steady-state converter analysis, for the balances the simulation is compared with.

This lesson builds on [Predict and check an ideal buck converter](../../03-converters/buck-open-lab.md). Previous written lesson in the teaching order: [Dead time, Miller turn-on and protection](../practical-design/dead-time-miller-turn-on-and-protection.md); the lessons on layout and magnetics between them are planned. Next: Diode rectifiers, single- and three-phase (planned). Next written lesson: [From DC to three-phase AC: the two-level bridge](../ac-dc-and-dc-ac/two-level-inverter-switching-states.md).
