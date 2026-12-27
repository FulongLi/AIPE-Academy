# The battery as a circuit: open-circuit voltage, resistance and state of charge

> Module: `re.batteries` · Battery technologies and management, lesson 1 · Level: undergraduate · Suggested time: 50 minutes · Lab: `labs/renewable-energy/re_battery_model.py`

A converter does not see chemistry. It sees a voltage that sags under load and recovers at rest, and a charge that cannot be measured directly. A small circuit describes the first, and it shows why the second is hard.

## What you will be able to do

- Describe a cell by its open-circuit voltage against state of charge, a series resistance and one RC pair, and say what each stands for.
- Compute the terminal voltage through a current pulse, read the three parameters back from it, and compute heat and efficiency at a current.
- Estimate the state of charge by counting charge, explain why that drifts, and correct it at rest with the open-circuit voltage.

## The key picture

![A circuit: a voltage source for the open-circuit voltage, a series resistor, a second resistor with a capacitor in parallel, and the two terminals with the terminal voltage marked between them](../../../assets/renewable-energy/energy-storage/re07-circuit.svg)

*Figure 1. The equivalent circuit of the battery of the plant.*

The source is the open-circuit voltage $$v_{oc}$$, the voltage of the cell at rest, which depends on the state of charge $$s$$: the share of the capacity $$Q$$ that is in the cell. The resistance $$R_0$$ stands for everything that answers at once, conductors and electrolyte. The pair of $$R_1$$ and $$C_1$$ stands for the slower processes at the electrodes. With the current $$i$$ counted positive on discharge and $$v_1$$ the voltage of the pair:

$$
v = v_{oc}(s) - i\,R_0 - v_1, \qquad R_1 C_1\,\frac{dv_1}{dt} = i\,R_1 - v_1
$$

The battery of the plant has 128 such cells in series, so the pack has 128 times the voltages and the resistances of one cell. Every parameter is assumed, and the open-circuit voltage is a typical shape with assumed numbers.

## A pulse shows the parameters

![A plot of pack voltage against time: level at rest, a drop at once when the current begins, a slow sag that flattens, a jump back when the current stops and a slow recovery](../../../assets/renewable-energy/energy-storage/re07-pulse.svg)

*Figure 2. The pack voltage through a current pulse and the rest after it.*

When a current is switched on, the voltage drops at once by $$i R_0$$. Then the pair charges, as the RC circuit of [Capacitors, inductors and RC/RL transients](../../foundations/circuits/capacitors-inductors-and-rc-rl-transients.md) does, and the voltage sags by a further $$i R_1$$ with the time constant $$\tau = R_1 C_1$$. After two time constants 86 % of that sag is there.

Read backwards, the pulse is a measurement. The step at once gives $$R_0$$, the sag gives $$R_1$$, and the time to 63 % of the sag gives $$\tau$$. What is still missing after a long rest is the open-circuit voltage of the charge that was taken out.

## Open-circuit voltage against state of charge

![Three parallel curves of pack voltage against state of charge, steep below 10 per cent, nearly flat up to 90 per cent and steep again: the open-circuit voltage, the voltage on discharge below it and the voltage on charge above it](../../../assets/renewable-energy/energy-storage/re07-ocv.svg)

*Figure 3. Pack voltage at rest, on discharge and on charge. On the AIPE website the state of charge can be changed.*

The curve of this kind of cell is steep at both ends and nearly flat between. That is welcome to the converter, which sees almost one voltage over the window from 10 % to 90 %. Under current the whole curve shifts by the drop across the resistances, down on discharge and up on charge.

Near the top, the voltage on charge leaves the range the pack may see. That is why a charge cannot keep its current to the end.

## Knowing the state of charge

![Two plots: a straight line of the error of counted state of charge against time for the sensor offset of the design, and six bars of the error for the voltage error of the design, small at both ends of the curve and large in the middle](../../../assets/renewable-energy/energy-storage/re07-soc.svg)

*Figure 4. Above: the drift of counted charge. Below: what an error of the voltage costs, piece by piece of the curve.*

No instrument reads the state of charge. It is counted from the current, starting at a known value $$s_0$$:

$$
s(t) = s_0 - \frac{1}{Q}\int_0^t i\,dt
$$

An integral keeps every error it is given. The current sensor of the plant is assumed to read 0.1 A off. On a 50 Ah cell that moves the count by 0.2 % every hour and by 4.8 % in a day.

The correction is the open-circuit voltage: at rest the voltage says where on the curve the cell is. But the curve is flat.

With the 5 mV of error assumed for a cell voltage, the reading is off by 3.0 % of state of charge between 20 % and 50 %, and by 5.0 % between 50 % and 80 %. Only at the two ends of the curve is it small: 0.17 % above 90 %. And the cell must have rested until the pair is empty.

## Heat and efficiency

![Two curves against the current: the heat in the pack, a parabola, and the efficiency on discharge, a straight falling line](../../../assets/renewable-energy/energy-storage/re07-heat.svg)

*Figure 5. Heat in the pack and efficiency on discharge against the current.*

In steady state both resistances carry the current, and the heat is

$$
P_{heat} = i^2\,(R_0 + R_1)
$$

The power delivered is the open-circuit power less that heat, so the efficiency on discharge is $$1 - i\,(R_0 + R_1)/v_{oc}$$. Twice the current is four times the heat, which is why a store is kinder to itself at low power.

## Worked example

The battery of the course plant at half charge. Every value is assumed.

1. At 50 % a cell rests at 3.30 V, so the 128 cells rest at 422.4 V.
2. A discharge of 25 A takes 9.6 V at once, across 384 mΩ, and 6.4 V more across 256 mΩ with a time constant of 30 s. After a minute 5.5 V of that are there.
3. Settled, the pack stands at 406.4 V and turns 400 W into heat: an efficiency of 96.2 %.

These are results of a model with assumed parameters, not a measurement.

## Try it

```sh
python labs/renewable-energy/re_battery_model.py
python labs/renewable-energy/re_battery_model.py --soc 0.9
python labs/renewable-energy/re_battery_model.py --current 10
```

The script needs only Python. It takes the cells and the pack from `plant_design.py`.

Predict first: the same pulse is applied at 90 % instead of 50 %. Do the two voltage steps change?

## Check yourself

1. A cell rests at 3.30 V and has a series resistance of 3 mΩ. What is its voltage at the moment 20 A begin to flow out?
2. Its RC pair has a resistance of 2 mΩ. What is the voltage once the pair has settled, if the state of charge has hardly moved?
3. A current sensor reads 0.2 A too much. By how much is the counted state of charge of a 50 Ah cell off after 10 hours?
4. Where the curve rises by 1 mV for every per cent, the voltage at rest is read 2 mV too high. How large is the error of the state of charge?
5. Why must a cell rest before its voltage is used to correct the state of charge?

<details><summary>Answers</summary>

1. 3.30 V − 20 A × 0.003 Ω = 3.24 V.
2. 3.24 V − 20 A × 0.002 Ω = 3.20 V.
3. 0.2 A × 10 h = 2 Ah, which is 4 % of 50 Ah.
4. 2 %.
5. Under current, and for a while after it, the terminal voltage differs from the open-circuit voltage by the drops across the resistances and by the voltage of the pair. Only when the pair is empty does the terminal show the open-circuit voltage.

</details>

## Where AIPE uses this

No AIPE tool holds a battery model yet; the lab is the reference for these numbers. The parameters of the cell stand once in `plant_design.py`, and the later lessons on charging and on the plant as a whole compute with the same cell.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- MIT 10.626 — Electrochemical Energy Systems (Spring 2014), https://ocw.mit.edu/courses/10-626-electrochemical-energy-systems-spring-2014/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Storage: energy, power and how often](storage-technologies-and-sizing.md). Next: [Battery management: limits, balancing and charging](battery-management-and-charging.md).
