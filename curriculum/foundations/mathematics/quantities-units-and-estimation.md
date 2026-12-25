# Quantities, units and engineering estimation

> Module: `f.quantities` · Quantities, units and algebra, lesson 1 · Level: beginner · Suggested time: 40 minutes · Lab: `labs/foundations/quantities_estimation.py`

Every result in this course is a number with a unit, and most mistakes are mistakes of a unit or of a factor of a thousand. This lesson carries units and prefixes through a calculation, and estimates before it computes.

## What you will be able to do

- Carry SI units and prefixes through a calculation, and use the units to check a formula.
- Estimate a result before computing it, and give it only the digits its inputs support.
- Keep the books of power and energy: input, output, loss and heat.

## The key picture

![A scale of powers of ten from a millionth to a million with a dot for each quantity of the course: periods, capacitance and inductance far to the left, currents, voltages and powers in the middle, frequencies and kilowatts to the right](../../../assets/foundations/quantities-and-measurement/q1-scale.svg)

*Figure 1. The quantities of the two running examples of this course. The small converter is a circuit that turns 24 V into 12 V for a load that draws 2.5 A. It switches at 100 kHz, so one period, one over the frequency, lasts 10 μs. The inverter turns a DC voltage into AC and delivers 10 kW. Both are built in later lessons, which explain the other names in this figure; here they only lend their numbers.*

## A quantity is a number times a unit

![Six rows, one for each derived unit: the watt as volt times ampere, the ohm as volt per ampere, the joule as watt times second, the coulomb as ampere times second, the farad as coulomb per volt and the henry as volt times second per ampere, each with the numbers of the small converter](../../../assets/foundations/quantities-and-measurement/q1-units.svg)

*Figure 2. Six derived units with the numbers of the small converter. Its load takes 2.5 A at 12 V, which makes it a resistance of 4.8 Ω. Its capacitor of 100 μF holds a charge of 1.2 mC at 12 V. Across its inductor of 150 μH, 12 V for 5 μs change the current by 0.4 A.*

Write 12 V and you have written a number and a unit. Three units of this course are SI base units: the second (s), the ampere (A) and the kelvin (K), for time, current and temperature. The metre and the kilogram come in only through mechanics. The rest are derived units, each defined by others:

- hertz (Hz), frequency: per second
- coulomb (C), charge: ampere times second
- joule (J), energy; watt (W), power: joules per second
- volt (V), voltage: watts per ampere
- ohm (Ω), resistance: volts per ampere
- farad (F), capacitance: coulombs per volt
- weber (Wb), magnetic flux: volts times seconds
- tesla (T), flux density: webers per square metre
- henry (H), inductance: webers per ampere

$$
\mathrm{W} = \mathrm{V\,A}, \qquad \mathrm{J} = \mathrm{W\,s}, \qquad \Omega = \frac{\mathrm{V}}{\mathrm{A}}, \qquad \mathrm{F} = \frac{\mathrm{C}}{\mathrm{V}}, \qquad \mathrm{H} = \frac{\mathrm{V\,s}}{\mathrm{A}}
$$

## Prefixes are powers of ten

![A scale of powers of ten with the prefixes pico, nano, micro, milli, kilo and mega at every third power, and below it two results that move three powers of ten when one prefix is misread](../../../assets/foundations/quantities-and-measurement/q1-prefixes.svg)

*Figure 3. The prefixes of this course, and what two slips cost. The energy of a capacitor $$C$$ at a voltage $$V$$ is $$\tfrac12 C V^2$$, as a later lesson shows.*

A prefix stands for a power of ten: μ for $$10^{-6}$$, m for $$10^{-3}$$, k for $$10^{3}$$; n is $$10^{-9}$$ and M is $$10^{6}$$. To convert, write the power out: 150 μH is $$150 \times 10^{-6}$$ H.

The costly slips are between neighbours on the scale of Figure 3. Read 100 μF as 100 mF and the energy of the capacitor at 12 V becomes 7.2 J instead of 7.2 mJ; read 100 kHz as 100 MHz and the period becomes 10 ns instead of 10 μs. Each is a factor of 1000, and the arithmetic gives no warning.

## Units check a formula

![Three formulas with their units written as fractions of volts, amperes and seconds: for resistance times capacitance and for inductance over resistance everything cancels except seconds, for resistance over inductance one over seconds is left](../../../assets/foundations/quantities-and-measurement/q1-check.svg)

*Figure 4. The units of three formulas, written out in volts, amperes and seconds. The first two are time constants; a later lesson shows what they time.*

Put the units into a formula before the numbers. A resistance $$R$$ times a capacitance $$C$$ comes out in seconds:

$$
\Omega \cdot \mathrm{F} = \frac{\mathrm{V}}{\mathrm{A}} \cdot \frac{\mathrm{A\,s}}{\mathrm{V}} = \mathrm{s}
$$

So $$RC$$ is a time, called a time constant: 480 μs for 4.8 Ω and 100 μF. An inductance $$L$$ divided by a resistance is one as well, 31.25 μs for 150 μH.

Remembered upside down, as $$R/L$$, the units would be 1/s: no time, so the formula is wrong. The check finds a wrong formula, not a wrong factor of 2.

## Power is energy per time

![Two bars: the input power as a long part for the output power and a short part at its end for the loss, and below it the loss alone on a finer scale](../../../assets/foundations/quantities-and-measurement/q1-efficiency.svg)

*Figure 5. Input power, output power and loss of the 10 kW inverter at an efficiency of 98 % (assumed, describes no product); on the AIPE website the efficiency can be changed.*

Power is energy per time. One watt for one second is a joule; one watt for one hour is a watt-hour, 3600 J, and a kilowatt-hour (kWh) is 1000 of those.

What a converter takes in, it delivers or loses, and the loss becomes heat. The efficiency $$\eta$$ is the output power $$P_\mathrm{out}$$ over the input power $$P_\mathrm{in}$$:

$$
\eta = \frac{P_\mathrm{out}}{P_\mathrm{in}}, \qquad P_\mathrm{loss} = P_\mathrm{in} - P_\mathrm{out}
$$

At 98 % the inverter takes in 10.20 kW and loses 204 W, 0.20 kWh of heat every hour. At 90 % it would lose 1111 W. The first is a matter for a heat sink, the second usually for a fan as well, which is why later lessons budget every loss.

## How many digits a result deserves

![Three horizontal bars around a dashed line at the nominal value: the two time constants can lie from about a quarter below to a third above it, the energy of the capacitor a fifth either way](../../../assets/foundations/quantities-and-measurement/q1-tolerance.svg)

*Figure 6. Three results when the resistor is off by up to 10 % and the inductor and the capacitor by up to 20 % (assumed, describes no product).*

With a resistor of ±10 % and a capacitor of ±20 % the factors multiply, 0.9 × 0.8 and 1.1 × 1.2, and the time constant of 480 μs lies between 346 μs and 634 μs. Even its first digit is uncertain: two digits are the most it deserves.

Round at the end, never on the way. At 95 % (assumed) the small converter takes in 31.58 W, 1.32 A at 24 V, to deliver 30 W: a loss of 1.58 W. Round the input to 32 W first and the loss becomes 2 W, 27 % too much.

This course prints three or four digits so that you can check your result against the lab's.

## Estimate first

![Four dots close to one on a scale from a tenth to a thousand, inside a band from a third to three, and a fifth dot far to the right at a thousand for a misread prefix](../../../assets/foundations/quantities-and-measurement/q1-estimate.svg)

*Figure 7. Four estimates made with one digit per input, each divided by its exact value.*

Before the exact calculation, round every input to one digit and compute. The energy in an inductor $$L$$ that carries a current $$I$$ is $$\tfrac12 L I^2$$, as a later lesson shows: with 200 μH and 3 A that is 900 μJ, and exactly, with 150 μH and 2.5 A, 469 μJ.

The estimate is 1.92 times the exact value, which is good enough: such an estimate usually lands within a factor of 3, and it is there to catch the factor of 1000. When the two differ by much more than that, suspect a mistake, most often a prefix.

## Worked example

How long does the small converter run its 30 W load from a battery of 24 V and 10 Ah (assumed, describes no product) at an efficiency of 0.95?

1. Estimate, one digit per input: 20 V × 10 Ah = 200 Wh, and 200 Wh / 30 W = 6.7 h.
2. Units: volts times ampere-hours are watt-hours. 24 V × 10 Ah = 240 Wh, or 864 kJ at 3600 J per watt-hour.
3. Input power: $$P_\mathrm{in} = P_\mathrm{out}/\eta$$ = 30 W / 0.95 = 31.58 W; the loss is 1.58 W.
4. Running time: 240 Wh / 31.58 W = 7.60 h.
5. Check: the estimate is 0.88 times the exact value.

A calculation on stated and assumed figures, not a measurement.

## Try it

```sh
python labs/foundations/quantities_estimation.py
python labs/foundations/quantities_estimation.py --efficiency 0.9
python labs/foundations/quantities_estimation.py --battery-capacity 20
```

The script needs only Python. It prints every quantity as a value and a unit in SI units without prefixes, so 150 μH appears as 0.00015 H; the battery also in Ah, Wh and hours.

Predict first: at an efficiency of 0.9 instead of 0.95, does the loss double, or more?

## Check yourself

1. Write 4.7 nF and 2.2 MΩ with powers of ten. What is their product, and in which unit?
2. Someone writes the energy of a capacitor as $$\tfrac12 C V$$. Show from the units that this cannot be an energy.
3. A source of 12 V ±5 % feeds a resistor of 4.8 Ω ±10 %. Between which values does the current lie, and how many digits does 2.5 A deserve?
4. A charger of 45 W runs for 7.5 hours. Estimate its energy with one digit per input, in kWh. Then compute it exactly, in kWh and in joules.
5. An inverter delivers 10 kW at an efficiency of 97 % (assumed). What are its input power and its loss, and how much heat is that in 8 hours?

<details><summary>Answers</summary>

1. $$4.7 \times 10^{-9}$$ F and $$2.2 \times 10^{6}$$ Ω. The product is $$10.34 \times 10^{-3}$$, and Ω · F = s: 10.34 ms.
2. F · V = (C/V) · V = C, a charge. An energy needs one more volt: C · V = A · s · V = W · s = J, so the formula must be $$\tfrac12 C V^2$$.
3. Lowest: 11.4 V / 5.28 Ω = 2.16 A. Highest: 12.6 V / 4.32 Ω = 2.92 A. The second digit is uncertain: two digits at most.
4. Estimate: 50 W × 8 h = 400 Wh = 0.4 kWh. Exactly: 45 W × 7.5 h = 337.5 Wh = 0.34 kWh, and 337.5 Wh × 3600 J/Wh = 1.215 MJ. The estimate is 1.19 times the exact value.
5. $$P_\mathrm{in}$$ = 10 kW / 0.97 = 10.31 kW. The loss is 309 W, and 309 W × 8 h = 2.47 kWh of heat.

</details>

## Where AIPE uses this

Every lab of this course prints each quantity as a value and a unit in SI units, as section 4 of [`docs/curriculum-guide.md`](../../../docs/curriculum-guide.md) asks; [`labs/buck_open.py`](../../../labs/buck_open.py) is the pattern. [Loss budget and the efficiency curve](../../power-electronics/losses-and-thermal/loss-breakdown-and-efficiency-curves.md) keeps the books of the section on power: it adds up every loss of the 10 kW inverter and reads the efficiency curve from the sum. No AIPE tool is needed for this lesson.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- Bureau International des Poids et Mesures, *The International System of Units (SI)*, 9th edition, 2019: the definitions of the units and the list of prefixes.
- P. Horowitz and W. Hill, *The Art of Electronics*, 3rd edition, Cambridge University Press, 2015: the first chapter, for voltage, current, power and the habit of estimating.
- S. Mahajan, *Street-Fighting Mathematics*, MIT Press, 2010: the chapter on dimensions.

This is the first lesson of the course. Next: [DC circuit fundamentals: voltage, current, power and the circuit laws](../circuits/dc-circuit-fundamentals.md).
