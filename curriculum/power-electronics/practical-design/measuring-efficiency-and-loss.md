# Measuring efficiency and loss

> Module: `pe.practical` · Practical design, lesson 4 of 6 · Level: undergraduate · Suggested time: 45 minutes · Lab: `labs/power-electronics/practice_efficiency.py`

A good converter loses about one per cent of the power it carries, and that one per cent is what its designer wants to know. This lesson shows why two power readings cannot give it, and how the loss is measured as heat instead.

## What you will be able to do

- Say why an efficiency near 99 % cannot be found from input and output power alone.
- State the uncertainty of a loss measured as a difference and as heat.
- Choose between the difference and the heat.

## The key picture

![Two long bars of almost equal length, input and output power, with the loss as a sliver between their ends; below, the ends magnified, each with an uncertainty interval about as wide as the gap between them](../../../assets/power-electronics/prototype-and-measurement/p4-difference.svg)

*Figure 1. Input power, output power and their difference, to scale and magnified; a model of a measurement.*

The [loss budget](../losses-and-thermal/loss-breakdown-and-efficiency-curves.md) of the 10 kW inverter predicts a loss of 95.7 W, an efficiency of 99.05 %. The obvious check reads the input power $$P_{in}$$ and the output power $$P_{out}$$, both in W, and subtracts. Each reading is uncertain by a share of itself; the loss inherits both uncertainties whole.

This is a model of a measurement: the instruments are **assumed**, describe no product, and nothing was measured. The lesson prepares for the laboratory and does not replace it.

## The uncertainty of a difference

![Relative uncertainty of the loss against efficiency on logarithmic axes: a rising straight line for two readings of 0.5 percent each, with the inverter marked on it near 99 percent at 74 percent of the loss, and a dashed line near 2 percent for the loss measured as heat](../../../assets/power-electronics/prototype-and-measurement/p4-instrument.svg)

*Figure 2. Uncertainty of the loss, as a share of the loss, against efficiency; on the AIPE website the uncertainty of the instrument can be changed.*

The standard uncertainty $$u(x)$$ of a reading $$x$$ is the standard deviation of the values it could reasonably have. Where two readings err independently, the squares of their uncertainties add:

$$
u(P_{loss}) = \sqrt{u(P_{in})^2 + u(P_{out})^2}
$$

With the same relative uncertainty $$u_r$$ for both and the efficiency $$\eta = P_{out}/P_{in}$$:

$$
\frac{u(P_{loss})}{P_{loss}} = u_r\,\frac{\sqrt{1 + \eta^2}}{1 - \eta}
$$

Two readings good to 0.5 % give the inverter's loss to 71.0 W, 74 % of it; a precise instrument of 0.1 % still leaves 14.2 W, or 15 %. An interval of two standard uncertainties, which holds the true value in about 95 % of cases, is wider still.

An error that both readings share cancels in the difference, so the two channels are calibrated against each other.

## What a power reading is made of

![Two parallel rising lines of power error against the delay between the voltage and current channels: the filter inductor with a power factor near zero lies about fifty times above the inverter's AC side with a power factor of 0.9](../../../assets/power-electronics/prototype-and-measurement/p4-phase.svg)

*Figure 3. Error of a power reading against the delay between its two channels at 50 Hz; a calculation.*

A power reading multiplies voltage, current and the power factor $$\cos\varphi$$. The two channels' gains each contribute: an assumed 0.3 % and 0.4 % make the 0.5 % above. A delay $$t_d$$, in s, between the channels shifts $$\varphi$$ by $$\omega t_d$$, with $$\omega$$ the angular frequency in rad/s:

$$
\frac{\Delta P}{P} = -\tan\varphi\;\omega\,t_d
$$

An assumed 10 μs is only 0.18° at 50 Hz. On the AC side, at a power factor of 0.9, it misreads 0.15 % of the power: 15.2 W, or 16 % of the loss sought. On a filter inductor, whose power factor is 0.042, it misreads the loss by 7.5 %.

At the switching frequency of 10.05 kHz the same delay is 36.2°. The ripple carries only 0.12 W of loss in the model, but the instrument must still follow the switched voltage.

## Measure the heat instead

![A straight line through the origin of the heat sink's temperature rise against the loss it carries; dashed lines lead from a rise of 72.8 kelvin to a loss of 60.6 watts](../../../assets/power-electronics/prototype-and-measurement/p4-heat.svg)

*Figure 4. The heat sink as a calibrated thermometer of loss; a model of a measurement.*

All loss becomes heat. Heat flowing through a known thermal resistance $$R_{th}$$, in K/W, raises the temperature across it by $$\Delta T$$, in K:

$$
P_{loss} = \frac{\Delta T}{R_{th}}
$$

The inverter's heat sink has 1.2 K/W, so a rise of 72.8 K above ambient means 60.6 W, the budget's loss of the six switch positions with their junctions at 150 °C. With the resistance known to 2 % and each temperature to 0.5 K, both assumed, that is good to 1.3 W: 2.2 % of the loss, whatever power passes through.

The resistance is found by substitution: a DC heater on the same sink, whose 60.6 W an ordinary instrument reads to 0.3 W. The articles on [thermal-resistance measurement](https://aipel.co.uk/resources/blog/steady-state-thermal-resistance/) and [junction-temperature measurement](https://aipel.co.uk/resources/blog/junction-temperature-measurement/) go deeper.

## The price is time

![A curve of the heat sink's temperature rise against time that climbs steeply and flattens towards 72.8 kelvin, marked at multiples of its time constant of 150 seconds with the loss a reading at that time would report, from 38.3 watts to 60.2 watts](../../../assets/power-electronics/prototype-and-measurement/p4-waiting.svg)

*Figure 5. Rise of the heat sink after the loss is switched on, and what an early reading would report; a model.*

A heat sink stores heat, so its rise follows a step of loss with a time constant $$\tau$$, in s:

$$
\Delta T(t) = \Delta T_{\infty}\left(1 - e^{-t/\tau}\right)
$$

Here $$\tau$$ is 150 s. A reading after 300 s reports 52.4 W; only after 750 s is it within 0.7 % of the final value. Load and ambient must hold still that long.

Heat leaving through leads, board or air is not counted; calibration with the heater finds such leaks.

## The whole loss, and the efficiency

![Three intervals on an axis of loss in watts, all centred on 95.7 watts: two ordinary power readings give plus or minus 71.0 watts, two precise readings plus or minus 14.2 watts, and the heat carried by a coolant plus or minus 2.0 watts](../../../assets/power-electronics/prototype-and-measurement/p4-compare.svg)

*Figure 6. The inverter's loss by three methods, each with its standard uncertainty; a model of three measurements.*

A calorimeter encloses the whole converter and carries all its heat away in a coolant of mass flow $$\dot m$$, in kg/s, and heat capacity $$c_p$$, in J/(kg·K):

$$
P_{loss} = \dot m\,c_p\,\Delta T
$$

Assumed: water of 4180 J/(kg·K), flow known to 1 %, each temperature to 0.05 K, heat leak to 1 W. The loss is then known to 2.1 %, and the efficiency follows from it and one power reading, whose uncertainty hardly matters:

$$
\eta = 1 - \frac{P_{loss}}{P_{in}}
$$

Held at 2.1 %, the calorimeter beats even the precise instrument above an efficiency of 93.5 %; with more loss to measure it does better still.

## Worked example

The inverter at rated load, with ordinary instruments of 0.5 % for each power reading (**assumed**).

1. Readings: 10095.7 W in and 10000.0 W out, so the loss is 95.7 W.
2. Uncertainty of the loss: √((50.5 W)² + (50.0 W)²) = 71.0 W.
3. Check: a seeded simulation of such readings scatters by 70.9 W. The normal distribution expects a negative loss in 8.9 % of them, and the run agrees.
4. As heat: 5 g/s of water through a calorimeter warm by 4.58 K, and the loss is known to 2.0 W.
5. Efficiency: 0.9905 ± 0.0070 from the two readings, and 0.9905 ± 0.0002 from the heat and the input power.

Model results with assumed instruments, not a measurement.

## Try it

```sh
python labs/power-electronics/practice_efficiency.py
python labs/power-electronics/practice_efficiency.py --u-power 0.001
python labs/power-electronics/practice_efficiency.py --correlation 0.9
python labs/power-electronics/practice_efficiency.py --delay 1e-6
```

The script needs only Python. No AIPE tool computes a measurement uncertainty, so it checks its formula against its own seeded Monte-Carlo run and says under `cross_check` what it skipped. Predict first: with the two readings' errors correlated by a coefficient of 0.9, is the uncertainty of the loss still 71.0 W, larger, or smaller?

## Check yourself

1. A 2 kW converter has an efficiency of 96 %. Each power is read to 0.2 %, independently. What is the loss, and what is its standard uncertainty?
2. Both power readings of a converter are too high by the same 0.5 %. How wrong is the loss computed from them, and what follows for the instruments?
3. The voltage and current channels differ in delay by 2 μs. By how much is a 50 Hz power misread at a power factor of 0.5?
4. A heat sink of 0.8 K/W, known to 3 %, rises by 40 K, read to 0.5 K. What loss does it carry, and how well is that known?
5. A heat sink is read two time constants after a loss of 50 W is switched on. What loss does the reading report?

<details><summary>Answers</summary>

1. Input 2000 W / 0.96 = 2083.3 W, loss 83.3 W. Uncertainty 0.002 × √(2083.3² + 2000²) W = 5.8 W, which is 6.9 % of the loss.
2. The loss is also too high by 0.5 % of itself, a negligible error. A shared error cancels, so matching the two channels matters more than their absolute accuracy.
3. tan φ = 1.732 and ω t = 2π × 50 Hz × 2 μs = 0.000628 rad, so the error is 0.11 % of the power.
4. 40 K / 0.8 K/W = 50 W. Relative uncertainty √(0.03² + (0.5/40)²) = 3.25 %, that is 1.6 W.
5. 1 − e⁻² = 86.5 % of the final rise, so the reading reports 43.2 W.

</details>

## Where AIPE uses this

No AIPE tool measures, or computes the uncertainty of a measurement. Three tools give what a measurement would be compared with: [AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/component-stress.md) the currents of each part, the [AIPE Semiconductor Database](https://github.com/AIPE-Labs/AIPE-Semiconductor-Database/blob/v3.6.0/docs/loss-evaluation.md) the calculated loss of the switches, and [AIPE Thermal Design](https://github.com/AIPE-Labs/AIPE-Thermal-Design/blob/v0.3.2/docs/models.md) the sink and junction temperatures.

The Semiconductor Database also defines a [record format for measurements](https://github.com/AIPE-Labs/AIPE-Semiconductor-Database/blob/v3.6.0/docs/measurement.md) and states that no laboratory measurement backs any loss yet.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- Joint Committee for Guides in Metrology, *Evaluation of measurement data — Guide to the expression of uncertainty in measurement*, JCGM 100:2008: standard uncertainty, the law of propagation and coverage factors.
- J. R. Taylor, *An Introduction to Error Analysis*, 2nd edition, University Science Books, 1997: the chapter on the propagation of uncertainties.
- R. W. Erickson and D. Maksimović, *Fundamentals of Power Electronics*, 3rd edition, Springer, 2020: the chapter on steady-state equivalent circuits, losses and efficiency.

Previous: [Probing switching waveforms](probing-switching-waveforms.md); this lesson builds on [Loss budget and the efficiency curve](../losses-and-thermal/loss-breakdown-and-efficiency-curves.md). Next: [Pre-charge and converter protection](precharge-and-converter-protection.md).
