# Multilevel inverters: NPC, flying capacitor and cascaded H-bridge

> Module: `pe.inverters` · Inverters and filters, lesson 3 · Level: undergraduate · Suggested time: 50 minutes · Lab: `labs/power-electronics/multilevel_inverter.py`

A two-level leg can only choose between the two rails of its DC link. Give it a third level in between, and every step it takes is half as high.

## What you will be able to do

- Say what a third output level does to the voltage a switch blocks and to the harmonics of the output.
- Name the three ways to build a multilevel leg and what each needs.
- Explain what must be kept in balance, and why.

## The key picture

![A circuit: a leg of four switches in series across a DC link of two capacitors, with two diodes from the midpoint of the link to the points between the outer and the inner switches](../../../assets/power-electronics/rectifiers-and-inverters/n2-leg.svg)

*Figure 1. A three-level leg of the neutral-point-clamped kind.*

The DC link is split into two halves by two capacitors; their midpoint is also called the neutral point. With the two upper switches on, the output is at the top of the link; with the two lower ones, at the bottom; with the two inner ones, at the midpoint, through one of the diodes. Each switch then blocks only one half of the link voltage.

A leg with $$N$$ levels on a link $$V_{dc}$$ asks its switches to block

$$
V_{block} = \frac{V_{dc}}{N-1}
$$

## More steps, smaller steps

![Two panels over one period: the line voltage of the two-level bridge, with pulses between zero and the full link voltage, and that of the three-level bridge, a staircase of five levels with pulses half as high](../../../assets/power-electronics/rectifiers-and-inverters/n2-waveform.svg)

*Figure 2. Line voltage of the two-level and of the three-level bridge.*

Between two legs of $$N$$ levels the line voltage has $$2N-1$$ levels. The three-level bridge switches between neighbouring levels only, so that its line voltage follows the sine in a staircase. The steps are half as high, and so is the voltage that every edge puts on the insulation of a machine or a cable.

## Smaller harmonics

![Two line spectra on the same scale: tall lines for the two-level bridge and much shorter ones for the three-level bridge, both in groups at the multiples of the switching frequency](../../../assets/power-electronics/rectifiers-and-inverters/n2-spectra.svg)

*Figure 3. Harmonics of the phase voltage at the same link voltage and carrier frequency.*

Smaller steps mean smaller harmonics. They lie where they lay before, around the multiples of the switching frequency, but the filter of [the lesson before](output-filters-l-lc-lcl.md) has less to do. The same inductor carries less ripple, or a smaller inductor carries the same.

## It depends on the modulation index

![Two curves of weighted distortion against the modulation index: the two-level bridge falls slowly, the three-level bridge starts above it, crosses and ends at less than half](../../../assets/power-electronics/rectifiers-and-inverters/n2-modulation.svg)

*Figure 4. Weighted distortion of the line voltage. On the AIPE website the modulation index can be changed.*

The weighted distortion divides every harmonic by its order, as an inductor does, and so measures the ripple current. At a high modulation index the reference of a leg spends most of its time far from zero, and the leg switches between the midpoint and one rail: this is where the third level pays.

At a low modulation index the three-level line voltage uses only three of its five levels. The gain shrinks, and at the lowest step of Figure 4 it is gone.

## The price: a midpoint to balance

![A curve that swings three times around zero within one output period: the current into the midpoint of the DC link](../../../assets/power-electronics/rectifiers-and-inverters/n2-midpoint.svg)

*Figure 5. Current into the midpoint of the link, averaged over each carrier period.*

Whenever a leg is at the midpoint, its phase current flows into or out of the midpoint. Over an output period these currents cancel, but not at every instant: what remains swings at three times the output frequency and moves the two half voltages against each other, one up while the other goes down. The capacitors must be large enough for that, and a control must keep the average of the two halves equal.

Every multilevel circuit has such a duty. A flying-capacitor leg makes its middle level with a capacitor that floats with the switches and must be held at half the link voltage. A cascaded H-bridge puts full bridges in series, each on a DC source of its own that must be isolated from the others.

## Worked example

The inverter of the earlier lessons on its link of 800 V, with a three-level leg in place of the two-level one. The carrier frequency is the same, so that each switch of the three-level leg switches about half as often. Same inductor of 2.5 mH; the link capacitors are assumed.

1. A switch blocks 400 V instead of 800 V.
2. Largest harmonic of the phase voltage: 44 V instead of 118 V.
3. Ripple current: 0.33 A RMS instead of 0.74 A. An inductor of 1.1 mH would give the old ripple.
4. Midpoint current: 7.8 A RMS at 150 Hz.
5. With 1000 μF in each half of the link, the lab computes that each half voltage swings by 11.7 V, peak to peak. The midpoint sees the two capacitors in parallel.

These are calculations on ideal switches without a balancing control, not a measurement; they describe no product.

## Try it

```sh
python labs/power-electronics/multilevel_inverter.py
python labs/power-electronics/multilevel_inverter.py --power-factor 0.5
python labs/power-electronics/multilevel_inverter.py --link-capacitance 470e-6
```

The script needs only Python and uses no AIPE tool. It finds every switching instant of the three-level leg, and checks the midpoint current from those instants against the one built from the duty cycles.

Predict first: the same power is delivered at a power factor of 0.5. Does the midpoint current rise or fall?

## Check yourself

1. A five-level leg stands on a link of 6 kV. What must each switch block?
2. How many levels does the line voltage of two such legs have?
3. A three-level bridge runs at an output frequency of 60 Hz. At which frequency does its midpoint current swing?
4. A two-level bridge needs 4 mH for its ripple. A three-level bridge at the same link voltage and switching frequency has 0.45 of its weighted distortion. Which inductance gives the same ripple?
5. Why does the third level bring nothing at a low modulation index?

<details><summary>Answers</summary>

1. 6 kV/4 = 1.5 kV.
2. 2 × 5 − 1 = 9.
3. At three times the output frequency: 180 Hz.
4. 0.45 × 4 mH = 1.8 mH.
5. The references stay close to zero, so every leg rests at the midpoint for most of the time, and the line voltage never reaches its two outer levels. Its pulses are half as high as those of the two-level bridge but last twice as long. They hold the same volt-seconds, so the ripple current gains nothing.

</details>

## Where AIPE uses this

[AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/three-phase-inverter.md) models the two-level inverter that this lesson compares with; release v0.6.0 has no multilevel circuit and was read for this lesson, not run. No AIPE tool computes a three-level leg, a midpoint current or a balancing control today. The lab of this lesson uses the carrier and the operating point of the earlier inverter lessons and no AIPE tool.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- A. Nabae, I. Takahashi and H. Akagi, "A new neutral-point-clamped PWM inverter", IEEE Transactions on Industry Applications, vol. IA-17, 1981.
- D. G. Holmes and T. A. Lipo, *Pulse Width Modulation for Power Converters: Principles and Practice*, Wiley-IEEE Press, 2003: carrier-based modulation of multilevel inverters.
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Output filters: L, LC and LCL](output-filters-l-lc-lcl.md). Next: [Estimating conduction and switching loss](../losses-and-thermal/conduction-and-switching-loss-estimation.md).
