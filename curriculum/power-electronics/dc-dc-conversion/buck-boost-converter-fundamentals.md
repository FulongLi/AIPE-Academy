# Buck-boost converter fundamentals

> Module: `pe.boost` · Boost and buck-boost converters, lesson 2 · Level: undergraduate · Suggested time: 45 minutes · Lab: `labs/power-electronics/buck_boost_converter.py`

The buck converter can only lower a voltage and the boost converter can only raise it. Move the three parts once more, and one converter does both, at a price.

## What you will be able to do

- Derive the output voltage of the buck-boost converter from the volt-second balance of its inductor.
- Find the inductor current and what the switch and the diode must block.
- Compare it with the buck and the boost converter and say what its wider range costs.

## The key picture

![A circuit: a voltage source, a transistor in the upper line, an inductor from the switch node down to the common line, a diode that points back towards the switch node, and a capacitor and a load across the output](../../../assets/power-electronics/buck-boost/u1-circuit.svg)

*Figure 1. The buck-boost converter. The output is negative against the common line.*

The same three parts as before, in the third possible order: the switch at the input, the diode at the output and the inductor between the switch node and the common line. While the switch is on, the input charges the inductor and the diode blocks. When it turns off, the inductor current goes on through the diode and pulls the output below the common line.

The inductor is never connected to the input and the output at once. All the energy rests in it on the way, as in no other of the three converters.

## The two balances

![The inductor current over two periods: a rising piece while the switch is on and a falling piece while the diode conducts](../../../assets/power-electronics/buck-boost/u1-waveforms.svg)

*Figure 2. Inductor current at the load current of the lesson. On the AIPE website the duty cycle can be changed.*

In the steady state the inductor voltage averages to zero, as [Switching cells and the two balances](switching-cells-and-steady-state-balance.md) showed. It is the input voltage $$V_{in}$$ for the duty cycle $$D$$ and the output voltage, taken as a magnitude $$V_{out}$$, against it for the rest:

$$
V_{in}\,D = V_{out}\,(1-D) \quad\Rightarrow\quad V_{out} = V_{in}\,\frac{D}{1-D}
$$

The capacitor receives the inductor current only while the diode conducts. With the load current $$I_{out}$$, the inductance $$L$$ and the switching frequency $$f_{sw}$$, the charge balance and the ripple give

$$
I_L = \frac{I_{out}}{1-D}, \qquad \Delta I_L = \frac{V_{in}\,D}{L\,f_{sw}}
$$

## Below and above the input

![Three curves against the duty cycle: a straight line for the buck converter, a curve from one upwards for the boost converter, and a curve from zero through one upwards for the buck-boost converter](../../../assets/power-electronics/buck-boost/u1-ratio.svg)

*Figure 3. Output voltage over input voltage of the three converters, ideal.*

At a duty cycle of one half the output equals the input. Below it the converter lowers the voltage, above it the converter raises it, and nothing changes in between. This is what a battery needs whose voltage passes that of its load while it discharges.

## What it costs

![Three pairs of bars for the buck and the buck-boost converter doing the same task: inductor current, blocking voltage and RMS current of the switch, each larger for the buck-boost converter](../../../assets/power-electronics/buck-boost/u1-compare.svg)

*Figure 4. The same task done by a buck converter and by a buck-boost converter.*

Switch and diode each block the input and the output voltage together:

$$
V_{sw} = V_D = V_{in} + V_{out}
$$

A buck converter that makes the same output carries the load current in its inductor and blocks the input voltage only. The buck-boost converter needs a larger inductor current and devices for a higher voltage. Its input and its output current are both pulsed, so both sides need a capacitor that takes the ripple.

## The price of a high ratio

![A curve that starts at one and rises ever more steeply with the duty cycle, with a marker at the design point](../../../assets/power-electronics/buck-boost/u1-price.svg)

*Figure 5. Inductor current over load current, and blocking voltage over input voltage, against the duty cycle.*

Both ratios of Figure 5 are $$1/(1-D)$$. Near a duty cycle of one they grow without bound, and with them the loss in every part. A real converter therefore stops gaining voltage well before that, as [The DC equivalent circuit and efficiency](steady-state-equivalent-circuit-and-efficiency.md) showed for the boost converter.

## Worked example

The cell of the earlier lessons as a buck-boost converter: 24 V in, 12 V out as a magnitude, 150 μH, 100 μF, 100 kHz and a load of 2.5 A. The values describe no product.

1. Duty cycle: 0.33.
2. Inductor current: 3.75 A on average with a ripple of 0.53 A, so it peaks at 4.02 A.
3. Switch and diode block 36 V.
4. Output ripple: 83 mV.
5. The buck converter does the same with a duty cycle of 0.50, 2.5 A in the inductor and 24 V across its devices.
6. Below a load of 0.18 A the inductor current rests at zero for part of the period.

These are calculations on ideal elements, not a measurement.

## Try it

```sh
python labs/power-electronics/buck_boost_converter.py
python labs/power-electronics/buck_boost_converter.py --v-out 48
python labs/power-electronics/buck_boost_converter.py --load-current 0.1
```

The script needs only Python and uses no AIPE tool. A test steps the circuit through time and compares the output voltage and the peak current with the formulas.

Predict first: the output is 48 V instead of 12 V. What happens to the duty cycle, to the inductor current and to the voltage the devices block?

## Check yourself

1. A buck-boost converter makes 15 V from 5 V. What is its duty cycle?
2. It delivers 1 A. What is its average inductor current?
3. What do its switch and its diode block?
4. Which duty cycle makes the output equal to the input?
5. Why is the inductor of a buck-boost converter larger than that of a buck converter for the same output?

<details><summary>Answers</summary>

1. 15 V/(5 V + 15 V) = 0.75.
2. 1 A/(1 − 0.75) = 4 A.
3. 5 V + 15 V = 20 V.
4. One half.
5. The inductor feeds the output only while the diode conducts, so it must carry more than the load current to deliver it on average. It must also store all the energy of each period, where the inductor of a buck converter passes part of it straight on.

</details>

## Where AIPE uses this

[AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/tree/v0.6.0) was read at release v0.6.0 for this lesson and not run. As read there, its sizing of DC-DC stages in continuous conduction covers the buck-boost converter beside the buck, the boost, the SEPIC and the Cuk converter. The lab uses no AIPE tool.

On the AIPE website, [Buck–Boost Converter: From Zero to Everything](https://aipel.co.uk/resources/blog/buck-boost-converter-from-zero-to-everything/) treats the same converter at length.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- R. W. Erickson and D. Maksimović, *Fundamentals of Power Electronics*, 3rd edition, Springer, 2020: the chapters on steady-state converter analysis and on converter circuits.
- N. Mohan, T. M. Undeland and W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 3rd edition, Wiley, 2003: the chapter on DC-DC switch-mode converters.
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Boost converter fundamentals](boost-converter-fundamentals.md). Next on the AIPE website: [Buck–Boost Converter: From Zero to Everything](https://aipel.co.uk/resources/blog/buck-boost-converter-from-zero-to-everything/).
