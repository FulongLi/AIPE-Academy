# Pre-charge and converter protection

> Module: `pe.practical` · Practical design, lesson 5 of 6 · Level: undergraduate · Suggested time: 50 minutes · Lab: `labs/power-electronics/practice_protection.py`

A DC link has to be charged before it can be used, and a converter has to stop itself before a fault destroys it. This lesson sizes the pre-charge of the 10 kW, 800 V inverter and sets its three converter-level protections.

## What you will be able to do

- Size a pre-charge resistor from peak current, charging time and absorbed energy.
- Set overcurrent, overvoltage and overtemperature thresholds between normal operation and the hardware's limit.
- Compute what a detection delay adds to the value actually reached.

## The key picture

![Capacitor voltage and current against a logarithmic time axis: switched on directly, the voltage overshoots to about 1210 volts and the current swings to about 4100 amperes; through the pre-charge resistor the voltage rises smoothly over tens of milliseconds and the current is too small to see](../../../assets/power-electronics/prototype-and-measurement/p5-precharge.svg)

*Figure 1. Switching 800 V onto the empty DC-link capacitor, directly and through a pre-charge resistor; a model result.*

An empty capacitor is a short circuit at first: only source and cable limit the current, which peaks at 4118 A with an assumed 10 μH and 60 mΩ. Their inductance then drives the voltage past the source, to 1213 V here and towards 1600 V without damping. The devices block 1200 V.

A resistor removes both. Everything below is a model with **assumed** values describing no product; it prepares for the laboratory and does not replace it (see the [bring-up plan](from-schematic-to-prototype.md)).

## The arrangement and its sequence

![Circuit on one line: a DC source with its cable inductance, a fuse and the main contactor lead to the DC-link capacitor, the bleeder resistor across it and the inverter; a branch with the pre-charge relay and the pre-charge resistor in series lies around the main contactor](../../../assets/power-electronics/prototype-and-measurement/p5-arrangement.svg)

*Figure 2. The pre-charge branch around the main contactor; the circuit of the model.*

The pre-charge relay closes first and charges the capacitance $$C$$, in F, through the resistance $$R$$, in Ω, from the source voltage $$V$$, in V. Voltage $$v_C$$ and current $$i$$ of the capacitor follow the time constant $$\tau$$, in s:

$$
v_C(t) = V\left(1 - e^{-t/\tau}\right), \qquad i(t) = \frac{V}{R}\,e^{-t/\tau}, \qquad \tau = RC
$$

At a set share of $$V$$, here 95 %, the main contactor closes and the relay opens. The remaining 40 V meet only the cable: a last surge of 206 A.

After switch-off a bleeder, a 68 kΩ discharge resistor, brings the link below 40 V in 95.7 s; both values are assumed, taken from no standard.

## The resistor absorbs what the capacitor stores

![Three lines against the pre-charge resistance on logarithmic axes: the peak current falls, the time to the closing threshold rises, and the energy in the resistor is a horizontal line at about 150 joules](../../../assets/power-electronics/prototype-and-measurement/p5-energy.svg)

*Figure 3. Peak current, charging time and resistor energy against the pre-charge resistance; on the AIPE website the resistance can be changed.*

Over the whole charge the resistor takes the energy $$E_R$$, in J:

$$
E_R = \int_0^\infty R\,i^2\,dt = \tfrac{1}{2}\,C V^2
$$

The resistance has dropped out. Charging a capacitor from a fixed voltage loses exactly the energy that ends up stored, here 150.4 J.

So $$R$$ sets only the peak current $$V/R$$ and the time: choose it from the current the relay allows and the wait you accept. Choose the pulse rating from $$\tfrac{1}{2}CV^2$$ and the attempts in a row: three are 451 J.

## A fault during pre-charge

![Energy in the pre-charge resistor against time: a healthy pre-charge levels off near 150 joules; with a shorted link the energy rises as a straight line, reaches about 1350 joules at the time-out and would cross the pulse rating of 2000 joules after about 147 milliseconds](../../../assets/power-electronics/prototype-and-measurement/p5-timeout.svg)

*Figure 4. Energy in the pre-charge resistor, healthy and with a shorted link; a model result.*

If the link is shorted, the capacitor never charges, and the resistor carries the whole voltage while the relay is closed, at the power $$P$$, in W:

$$
P = \frac{V^2}{R}
$$

That is 13.6 kW in a part sized for one pulse. The controller therefore gives up at a time-out, here 1.5 times the expected 66.2 ms. The resistor has then taken 1352 J of its assumed 2000 J.

## Overcurrent: the delay costs current

![Phase current against time after a fault: it rises as a straight line through the threshold; with a comparator the line ends at about 45 amperes, below the limit of 60 amperes, with a sampled trip only at about 106 amperes](../../../assets/power-electronics/prototype-and-measurement/p5-overcurrent.svg)

*Figure 5. Phase current after an output fault, with a fast and a slow trip; a model result.*

A protection is three decisions: where to detect, which threshold, which action how fast. The threshold $$I_{trip}$$, in A, lies between the largest normal reading, 31.8 A at 1.25 times rated load with ripple and 5 % sensor error, and an assumed 60 A that inductor and device tolerate.

With one output shorted to a DC rail, the whole voltage lies across one inductance $$L$$, in H, and drives the current up, also during the delay $$t_d$$, in s:

$$
i_{peak} = I_{trip} + \frac{V}{L}\,t_d
$$

The 2.5 mH phase inductor gives 0.32 A/μs. Set at 40 A, the trip comes by 42.1 A. A comparator acting within 8 μs then stops at 44.7 A; the sampled control, two periods or 199 μs late, at 105.8 A.

A shoot-through rises far faster and belongs to the gate driver: see [Dead time, Miller turn-on and protection](dead-time-miller-turn-on-and-protection.md). Sensors: [Current and voltage sensing](current-and-voltage-sensing.md).

## Overvoltage: the ladder up to the device

![Seven voltage levels on one axis: nominal link voltage 800 volts, highest normal voltage 840, overvoltage threshold 880, link when the bridge stops about 894, peak at the device about 935, design limit 960 and blocking voltage 1200](../../../assets/power-electronics/prototype-and-measurement/p5-voltage-ladder.svg)

*Figure 6. The voltage levels from the nominal DC link to the blocking voltage of the device; a model result.*

The link rises when power flows back into it and nothing takes it out. An energy $$E$$, in J, lifts it from $$V_1$$ to $$V_2$$:

$$
\tfrac{1}{2}\,C\left(V_2^2 - V_1^2\right) = E
$$

With the rated 10 kW flowing back, the link climbs at 26.6 V/ms and reaches the 880 V threshold after 3.2 ms. The action is to stop switching, or to burn the energy in a braking chopper.

With 1 % of sensing error and 210 μs of detection, both assumed, the bridge stops at 893.8 V. The turn-off overshoot of 41.6 V comes on top: 935.4 V at the device, under its design limit of 960 V.

## Overtemperature: the sensor is not at the junction

![Temperatures against time after an overload step: the peak of the junction temperature jumps within a second and climbs towards its design limit of 150 degrees, while the heat sink and the sensor on it rise slowly; the sensor reaches the warning level after about 72 seconds and the trip level after about 136 seconds](../../../assets/power-electronics/prototype-and-measurement/p5-temperature.svg)

*Figure 7. Junction, heat sink and sensor after an overload step; a model result.*

The sensor sits on the heat sink. The junction is hotter by loss times the resistance between them, 7.6 K at rated load, and reacts within a second where the sink needs minutes. The sensor's trip level is the junction limit less that drop less a margin of 10 K: 132.4 °C.

The margin covers what the sensor cannot see: at 1.25 times rated load the drop grows and the sensor lags. When it trips after 135.9 s, the junction averages 144.6 °C and its ripple peaks at 148.0 °C. A warning 8 K lower, after 71.8 s, lets the control reduce the load first.

## Worked example

**Assumed**: 470 μF charged to 800 V through 47 Ω, and every threshold, delay and rating.

1. Energy: ½ × 470 μF × (800 V)² = 150.4 J, stored and lost.
2. Pre-charge: 800 V / 47 Ω = 17.0 A at first; the contactor closes after 66.2 ms.
3. Overcurrent: threshold 40 A, latest trip 42.1 A; 8 μs later 44.7 A.
4. Overvoltage: threshold 880 V; bridge stops at 893.8 V; plus 41.6 V of overshoot: 935.4 V.
5. Overtemperature: sensor trip 132.4 °C; junction peak 148.0 °C.

Model results, not a measurement and not compliance guidance: the safety rules for a product decide its real values.

## Try it

```sh
python labs/power-electronics/practice_protection.py
python labs/power-electronics/practice_protection.py --resistance 100
python labs/power-electronics/practice_protection.py --close-share 0.8
python labs/power-electronics/practice_protection.py --trip-current 55
```

The script needs only Python. No AIPE tool sizes a pre-charge circuit, so it compares its closed forms with its own numerical integration and says under `cross_check` what it skipped. Predict first: how does 100 Ω change the resistor's energy?

## Check yourself

1. A capacitor of 1000 μF is charged to 400 V through 100 Ω. What are the peak current, the time constant and the energy lost in the resistor?
2. Why does a smaller pre-charge resistance not reduce the energy the resistor must absorb?
3. After a fault the current rises at 0.5 A/μs. The trip level is 50 A and the delay 12 μs. Which current is reached, and which delay keeps it below 60 A?
4. For 2 ms, 5 kW flow back into a link of 1000 μF at 600 V. What is the link voltage afterwards?
5. A device loses 20 W, the resistance from junction to sink is 0.6 K/W, the junction limit is 150 °C and the margin 15 K. What is the trip level of a sensor on the heat sink, and what is the margin for?

<details><summary>Answers</summary>

1. 400 V / 100 Ω = 4 A; 100 Ω × 1000 μF = 0.1 s; ½ × 1000 μF × (400 V)² = 80 J.
2. The resistor loses ½CV² whatever its value: a smaller resistance carries a larger current for a shorter time. Only the peak current and the time change.
3. 50 A + 0.5 A/μs × 12 μs = 56 A. The delay may be (60 A − 50 A) / 0.5 A/μs = 20 μs.
4. The energy is 5 kW × 2 ms = 10 J, so V₂ = √((600 V)² + 2 × 10 J / 1000 μF) = 616.4 V.
5. The drop is 20 W × 0.6 K/W = 12 K, so the level is 150 °C − 15 K − 12 K = 123 °C. The margin covers the larger drop in an overload, the lag and error of the sensor, and the temperature ripple of the junction.

</details>

## Where AIPE uses this

No AIPE tool sizes a pre-charge circuit or computes protection thresholds yet; [AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/dab-control.md) lists thresholds and a pre-charge interlock as stated assumptions.

The tools provide what a threshold is set against: [AIPE Thermal Design](https://github.com/AIPE-Labs/AIPE-Thermal-Design/blob/v0.3.2/docs/models.md) computes junction and sink temperatures.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- N. Mohan, T. M. Undeland and W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 3rd edition, Wiley, 2003: the chapters on gate and base drive circuits (overcurrent protection) and on component temperature control.

Previous lesson: [Measuring efficiency and loss](measuring-efficiency-and-loss.md). Next: [Insulation, creepage and clearance](insulation-creepage-and-clearance.md).
