# Transient thermal design

> Module: `pe.thermal` · Thermal management, lesson 2 of 3 · Level: undergraduate · Suggested time: 45 minutes · Lab: `labs/power-electronics/thermal_transient.py`

The chain of resistances gives the mean junction temperature. The junction itself is small and follows the loss within milliseconds, so it swings around that mean, and in an overload it rises well above it.

## What you will be able to do

- Read a thermal impedance curve and a Foster network.
- Estimate the swing of the junction temperature under a periodic loss.
- Check an overload and a standstill against the junction limit.

## The key picture

![Over one 50 Hz period: the loss of one position pulses up to 34 W, and the junction temperature swings between 119.0 and 122.6 degrees Celsius around a mean of 120.3](../../../assets/power-electronics/losses-and-thermal/t4-ripple.svg)

*Figure 1. Loss of one position and its junction temperature over one output period.*

## Thermal impedance

![Thermal impedance against time on logarithmic axes: junction to case reaches 0.20 kelvin per watt after 10 milliseconds and 0.5 in the end; junction to ambient keeps rising for minutes to 7.95](../../../assets/power-electronics/losses-and-thermal/t4-impedance.svg)

*Figure 2. Temperature rise per watt against the time since a power step.*

Every part of the heat path stores heat as well as conducting it. After a step of power $$P$$ the junction therefore rises gradually,

$$
\Delta T_j(t) = P\,Z_{th}(t)
$$

and the thermal impedance $$Z_{th}(t)$$ ends at the thermal resistance. For a pulse of ten milliseconds the junction sees less than half of its junction-to-case resistance, and nothing of the heat sink.

## A network that reproduces the curve

![A chain of four blocks, each a thermal resistance with a heat capacity across it, with time constants from 0.4 milliseconds to 300 milliseconds](../../../assets/power-electronics/losses-and-thermal/t4-foster.svg)

*Figure 3. Junction to case as four pairs of resistance and time constant.*

A datasheet gives $$Z_{th}$$ as a curve, or as a few pairs of resistance $$R_k$$ and time constant $$\tau_k$$:

$$
Z_{th}(t) = \sum_k R_k\left(1 - e^{-t/\tau_k}\right)
$$

This Foster form is a fit. Its pairs reproduce the junction temperature, but they are not layers of the device, and its inner nodes have no physical temperature.

The case with its pad and the heat sink follow here as further, slower pairs. That is an approximation: it lets them warm from the first instant, so a rise over seconds to minutes comes out too fast.

## Ripple at the output frequency

![Peak-to-peak junction temperature against output frequency: 15.4 kelvin at 0.5 Hz, 8.9 at 5 Hz, 3.6 at 50 Hz and 1.8 at 200 Hz](../../../assets/power-electronics/losses-and-thermal/t4-ripple-frequency.svg)

*Figure 4. Swing of the junction temperature against output frequency at the same loss.*

In an inverter the loss of each position pulses once per output period, as in Figure 1. Fast stages of the network follow the pulse and slow ones see only its mean. The lower the output frequency, the more stages follow and the larger the swing.

The swing counts twice. Its peak, not the mean, is what the temperature limit applies to. Its size, repeated many millions of times, wears out bond wires and solder layers, the more so the larger it is.

## Standstill

![Loss of the six devices with the currents frozen at the worst angle: one device loses 23.2 W, the others between 3.7 and 14.6 W, against 10.1 W each when the output rotates](../../../assets/power-electronics/losses-and-thermal/t4-standstill.svg)

*Figure 5. Loss of the six devices at standstill, at the angle that loads one device most.*

A drive that holds torque at zero speed freezes the currents, at almost no output voltage. One device then carries the peak current all the time, and the averaging over the period is gone. The heat sink sees about the same total, so the extra rise falls on the resistances of that one device.

Drives are derated at low output frequency for this reason; here the margin of the design covers it.

## Overload

![Mean and peak junction temperature against time during an overload of 125 percent on a logarithmic time axis: the peak is at 129.6 degrees after 10 seconds and reaches the design limit of 150 degrees after 159 seconds](../../../assets/power-electronics/losses-and-thermal/t4-overload.svg)

*Figure 6. Junction temperature after a step from rated load to 125 %.*

A short overload is a step of loss on top of a steady state. An extra loss $$\Delta P$$ raises the junction by

$$
\Delta T_j(t) = \Delta P\,Z_{th(j-a)}(t)
$$

where the impedance to ambient includes the heat sink, loaded by all its devices. The heat sink, with a time constant of minutes, buys time: an overload that would be too hot in steady state can be allowed for seconds.

## Worked example

One position of the 10 kW inverter on the cooling path of the lesson before, with the loss taken at 150 °C. The Foster pairs and the time constants of the case-to-sink stage (2 s) and the heat sink (150 s) are **assumed**.

1. Loss over one period, in 144 steps: mean 10.105 W, peak 34.0 W.
2. Impedance from junction to case: 0.069 K/W after 1 ms, 0.203 K/W after 10 ms, 0.396 K/W after 100 ms, 0.5 K/W in the end.
3. At 50 Hz the junction swings between 118.98 °C and 122.62 °C, 3.65 K peak to peak, around the mean of 120.34 °C.
4. At 5 Hz, with the same loss waveform, the swing is 8.9 K and the peak 126.1 °C. At 0.5 Hz it is 15.4 K and 130.8 °C.
5. Standstill, with each device of a leg on for half of the time: the most loaded device loses 23.2 W, 2.3 times the mean, and the sink carries 61.1 W. The junction of that device reaches 130.8 °C, 10.5 K above the rotating mean. The design limit would be reached at 112 % load.
6. Overload of 125 % for 10 s: 4.82 W more per device. The mean junction temperature has risen by 3.1 K after 1 s and by 5.8 K after 10 s, to 126.2 °C; the peak of the ripple lies 3.4 K higher, at 129.6 °C. The peak crosses the design limit after 159 s, the mean after 209 s. If the overload lasted, the mean would reach 158.6 °C, and more with the loss corrected for temperature.

Model results with assumed figures, not measurements. The loss is not corrected for temperature here.

## Try it

```sh
python labs/power-electronics/thermal_transient.py
python labs/power-electronics/thermal_transient.py --f-out 5
python labs/power-electronics/thermal_transient.py --overload-time 60
```

The script needs only Python; with the optional AIPE tools installed it also compares its ripple with theirs. Predict first: after 60 s instead of 10 s, is the rise six times as large?

## Check yourself

1. The thermal impedance of a device is 0.15 K/W at 10 ms. A single pulse of 200 W lasts 10 ms and starts from 80 °C. What is the junction temperature at its end?
2. A Foster network has one pair, 0.4 K/W and 50 ms. What is its impedance after 50 ms?
3. The output frequency falls from 50 Hz to 2 Hz at the same loss. What happens to the mean and to the peak of the junction temperature?
4. At standstill one junction is much hotter, yet the heat sink is hardly warmer. Why?
5. A heat sink has 1.0 K/W and a time constant of 200 s. By how much has it warmed 20 s after a step of 50 W?

<details><summary>Answers</summary>

1. 80 °C + 200 W × 0.15 K/W = 110 °C.
2. 0.4 K/W × (1 − 1/e) = 0.25 K/W.
3. The mean stays, because the mean loss is the same. The peak rises, because slower stages of the network now follow the pulse.
4. The six devices together lose about what they lose when the output rotates. Only the distribution changes, and the sink sees the sum.
5. 50 W × 1.0 K/W × (1 − e^(−0.1)) = 4.8 K.

</details>

## Where AIPE uses this

[AIPE Thermal Design](https://github.com/AIPE-Labs/AIPE-Thermal-Design/blob/v0.3.2/docs/models.md) computes the junction ripple over a repetition period from a loss profile and a Foster or Cauer impedance. With it installed, the lab hands it the same loss profile and network and prints both results; the ripple of the junction against the case agrees to rounding error.

The standstill case and the overload step are computed by the lab alone and were not compared with a tool.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- N. Mohan, T. M. Undeland and W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 3rd edition, Wiley, 2003: transient thermal impedance in the chapter on component temperature control.
- J. G. Kassakian, D. J. Perreault, G. C. Verghese and M. F. Schlecht, *Principles of Power Electronics*, 2nd edition, Cambridge University Press, 2023: the chapter on thermal modelling and heat sinking.
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Thermal networks and heat-sink selection](thermal-networks-and-heatsink-selection.md). Next: [Electro-thermal iteration](electro-thermal-iteration.md).
