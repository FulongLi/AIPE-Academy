# The induction machine: slip and the equivalent circuit

> Module: `md.induction-machines` · Induction machines, lesson 1 · Level: undergraduate · Suggested time: 45 minutes · Lab: `labs/machines-and-drives/md_induction_circuit.py`

Nothing is connected to the rotor of an induction machine: the turning field of the stator induces its currents. This lesson shows why that needs a small difference in speed, the slip, and reads current, torque and efficiency from a circuit with one element that depends on it.

## What you will be able to do

- Explain how the turning field induces the rotor currents and why torque needs slip.
- Build the per-phase equivalent circuit as a transformer whose secondary resistance depends on slip, and compute current, power factor, torque and efficiency at a slip.
- Follow the power from the terminals to the shaft, and read a nameplate against the circuit.

## The key picture

![A circuit: an AC source feeds two lines; a resistor for the core loss lies across them; a resistor and an inductor follow in series; an inductor for the magnetising current lies across the lines; and a second inductor leads to a highlighted resistor, the rotor resistance divided by the slip, that closes the circuit](../../../assets/machines-and-drives/dc-and-ac-machines/md08-circuit.svg)

*Figure 1. The per-phase equivalent circuit of the induction machine of the course drive.*

The machine is that of the course drive (`labs/machines-and-drives/drive_design.py`): 7.5 kW, 400 V, 50 Hz, 4 poles, in star. All its parameters are representative and assumed; they describe no product.

The circuit shows one phase of the star equivalent: with the line-to-line voltage $$V$$, the source is $$V_\varphi = V/\sqrt{3}$$, 230.9 V. It follows [The power transformer: tests, losses and regulation](../machine-fundamentals/transformer-tests-losses-and-regulation.md): the stator is the primary and the rotor the secondary, referred to the stator. Unlike there, the course design places the core-loss resistance $$R_c$$ at the terminals and the magnetising reactance behind the stator branch: a simplification that makes the core loss the same 160 W at every slip.

Two things differ: the air gap makes the magnetising reactance small, 33.9 Ω, so its current is large, and the rotor resistance is divided by the slip $$s$$.

## Torque needs slip

![A stator ring with three windings seen along the shaft, and inside it a rotor with eight bars. A thick arrow through the centre is the field; a long curved arrow outside shows it turning, a shorter one inside shows the rotor turning the same way. Bars in front of the field arrow carry a dot, bars behind it a cross](../../../assets/machines-and-drives/dc-and-ac-machines/md08-slip.svg)

*Figure 2. Stator and rotor of the course machine at its rated point, seen along the shaft. The stator conductors are drawn for the field only, the magnetising part of the stator current; the rotor bars show the induced currents.*

The stator makes a field that turns at the synchronous speed $$n_s = 60\,f/p$$, here 1500 rpm ([Windings and the rotating field](../machine-fundamentals/windings-mmf-and-the-rotating-field.md)). The rotor is a cage of bars, short-circuited at both ends. A field that passes a bar induces a voltage, the voltage drives a current, and the force on it drags the rotor after the field.

If the rotor turned as fast as the field, nothing would pass its bars: no voltage, no current, no torque. So it runs a little slower, at the speed $$n$$. The slip is that difference as a share of the synchronous speed; it sets the frequency $$f_r$$ of the rotor currents:

$$
s = \frac{n_s - n}{n_s}, \qquad f_r = s\,f
$$

At the rated point the rotor turns at 1457 rpm: the field passes it at 43 rpm, a slip of 2.84 %, and the rotor currents alternate at 1.42 Hz.

## A transformer whose secondary turns

![A circuit of the rotor branch: from two terminals at the air gap, an inductor and a resistor in series, the rotor resistance, lead to a highlighted resistor that closes the circuit and stands for the mechanical power](../../../assets/machines-and-drives/dc-and-ac-machines/md08-split.svg)

*Figure 3. The rotor branch at the rated slip, with its resistance split in two.*

At standstill the rotor is the short-circuited secondary of a transformer. At the slip $$s$$ the field passes it $$s$$ times as fast, so the induced voltage and the rotor leakage reactance both shrink by the factor $$s$$. With the standstill voltage $$E$$, the resistance $$R_r'$$ and the leakage reactance $$X_{lr}'$$, referred to the stator, the rotor current is

$$
I_r' = \frac{s\,E}{R_r' + j\,s\,X_{lr}'}
$$

$$
{} = \frac{E}{R_r'/s + j\,X_{lr}'}
$$

The second form is a circuit at the stator frequency; only its resistance depends on the slip.

Split it: $$R_r'/s = R_r' + R_r'\,(1-s)/s$$. The first part, 0.50 Ω, is the copper of the rotor. The power in the second, 17.1 Ω at the rated slip, is no heat: it leaves through the shaft.

## From the terminals to the shaft

![Lines of text with slip, speed, current and efficiency. Three bars on one scale show the power at the terminals, across the air gap and at the shaft, each a little shorter than the one before. Four short bars on a second scale show the core loss, the copper losses of stator and rotor, and friction and windage](../../../assets/machines-and-drives/dc-and-ac-machines/md08-flow.svg)

*Figure 4. The power on its way and the four losses, at the rated slip. On the AIPE website the slip can be changed.*

The core loss and the stator copper loss stay in the stator. The rest crosses the air gap, $$P_\text{ag} = 3\,I_r'^2\,R_r'/s$$, and the split of the resistance divides it:

$$
P_\text{Cu,r} = s\,P_\text{ag}
$$

$$
P_\text{mech} = (1 - s)\,P_\text{ag}
$$

$$
T = \frac{P_\text{ag}}{\omega_s}
$$

The slip is the share of the air-gap power that heats the rotor, so machines are built for a small slip. Friction and windage take a last part of $$P_\text{mech}$$. The air-gap torque $$T$$ is the air-gap power over the synchronous angular speed $$\omega_s = 2\pi n_s/60$$.

## Current, power factor and efficiency at a slip

![Two plots against the slip. Above, the stator current starts at about half its rated value and grows almost in a straight line. Below, the power factor climbs steeply and flattens, and the efficiency rises quickly, peaks a little below the rated slip and falls slowly beyond it](../../../assets/machines-and-drives/dc-and-ac-machines/md08-curves.svg)

*Figure 5. Stator current, power factor and efficiency of the course machine against the slip.*

Solving the circuit at a slip gives the stator current $$I_s$$, its angle $$\varphi$$ behind the voltage, and the input $$P_\text{in} = \sqrt{3}\,V I_s \cos\varphi$$. At a slip of 1 % the machine draws 8.1 A at a power factor of only 0.569: most of it magnetises the air gap. Up to the rated slip the air-gap torque grows nearly with the slip: 18.5 N m at 1 %, 35.9 N m at 2 %.

Beyond the rated slip the copper losses grow fast: at 5 % the machine draws 22.3 A and the efficiency falls from its best, 90.6 %, to 87.2 %.

## Reading a nameplate against the circuit

![An axis of speed with marks at the synchronous speeds of a 50 Hz supply for two, four and six poles, and a dot just below the mark for four poles. A second axis enlarges that neighbourhood and shows the small gap between the dot and the mark](../../../assets/machines-and-drives/dc-and-ac-machines/md08-speeds.svg)

*Figure 6. The speed of the assumed nameplate among the synchronous speeds of a 50 Hz supply.*

A nameplate of this machine would carry the rated point of the circuit, rounded. The lines are assumed.

| Line | Assumed value |
| --- | --- |
| Shaft power | 7.5 kW |
| Supply | 400 V, 50 Hz |
| Speed | 1457 rpm |
| Current | 14.3 A |
| Power factor | 0.840 |

The speed lies just below 1500 rpm: 4 poles, and a slip of 43 rpm in 1500 rpm, 2.87 %. The input $$\sqrt{3}\,V I_s \cos\varphi$$ is 8.32 kW, so the efficiency is 90.1 %. The circuit has 2.84 %, 8.31 kW and 90.2 %: the lines are rounded.

## Worked example

The course machine at its rated point; every value is assumed.

1. Speed: the field turns at 1500 rpm; at a slip of 2.84 % the rotor turns at 1457 rpm.
2. Input: 14.3 A at a power factor of 0.840: 8314 W.
3. Stator: 160 W in the core and 357 W in the copper stay; 7797 W cross the air gap.
4. Rotor: the copper loss is $$s\,P_\text{ag}$$ = 222 W; friction and windage take 75 W.
5. Torque: 49.6 N m in the air gap, 49.1 N m at the shaft, with 7500 W.
6. Efficiency: 7500 W of 8314 W, 90.2 %.

A calculation with assumed, constant parameters, not a measurement; the lab carries more digits.

## Try it

```sh
python labs/machines-and-drives/md_induction_circuit.py
python labs/machines-and-drives/md_induction_circuit.py --slip 0.05
```

The script needs only Python; `rated`, `operation` and `nameplate` hold this lesson's values.

Predict first: at a slip of 5 %, which share of the air-gap power heats the rotor, and is the efficiency above or below the rated one?

## Check yourself

1. A machine with six poles on a 50 Hz supply runs at 970 rpm. What are its slip and the frequency of its rotor currents?
2. At a slip of 3 %, 20 kW cross the air gap of a machine. How much heats the rotor, and how much becomes mechanical power?
3. A load drives the rotor to exactly the synchronous speed. What are the rotor current and the torque, and what does the stator still draw?
4. A rotor resistance of 0.4 Ω, referred to the stator, stands in the circuit at a slip of 2 %. Which resistance does the rotor branch show, and how does it split?
5. An assumed nameplate reads 11 kW, 400 V, 50 Hz, 1460 rpm, 21 A, power factor 0.85. Find the poles, the slip, the input power and the efficiency.

<details><summary>Answers</summary>

1. Six poles are 3 pole pairs: $$n_s$$ = 60 × 50 Hz / 3 = 1000 rpm. The slip is 30 rpm of 1000 rpm, 3 %, and $$f_r$$ = 0.03 × 50 Hz = 1.5 Hz.
2. The rotor copper loss is $$s\,P_\text{ag}$$ = 0.03 × 20 kW = 600 W. The mechanical power is the rest, 19.4 kW.
3. Nothing passes the bars, so the rotor current and the torque are zero: $$R_r'/s$$ is infinite and the rotor branch is open. The stator still draws the magnetising current and the current of the core loss.
4. $$R_r'/s$$ = 0.4 Ω / 0.02 = 20 Ω. Of it, 0.4 Ω is the copper of the rotor and 19.6 Ω stands for the mechanical power.
5. The speed lies just below 1500 rpm: 4 poles. The slip is 40 rpm of 1500 rpm, 2.67 %. $$P_\text{in}$$ = √3 × 400 V × 21 A × 0.85 = 12.37 kW, and the efficiency is 11 kW / 12.37 kW = 88.9 %.

</details>

## Where AIPE uses this

[The torque-speed curve, starting and the two tests](induction-machine-torque-speed-and-starting.md) takes this circuit over the whole range of slip and measures its elements. No AIPE tool is needed for this lesson.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- A. E. Fitzgerald, C. Kingsley and S. D. Umans, *Electric Machinery*, 6th edition, McGraw-Hill, 2003: the chapter on polyphase induction machines.
- S. J. Chapman, *Electric Machinery Fundamentals*, 5th edition, McGraw-Hill, 2012: the chapter on induction motors.

This lesson builds on [Windings and the rotating field](../machine-fundamentals/windings-mmf-and-the-rotating-field.md) and [The power transformer: tests, losses and regulation](../machine-fundamentals/transformer-tests-losses-and-regulation.md). Previous: [The DC drive: a current loop inside a speed loop](../drives-and-control/dc-drive-with-cascaded-control.md). Next: [The torque-speed curve, starting and the two tests](induction-machine-torque-speed-and-starting.md).
