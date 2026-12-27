# Probing switching waveforms

> Module: `pe.practical` · Practical design · Level: undergraduate · Suggested time: 50 minutes · Lab: `labs/power-electronics/practice_probing.py`

A probe is part of the circuit it touches and part of the picture it shows. This lesson works out, on one edge of the inverter leg, what a measuring chain hides and what it adds; it prepares for the laboratory and does not replace it.

## What you will be able to do

- Choose the bandwidth of the measuring chain for an edge and its ringing.
- Recognise ringing added by a probe's ground lead and estimate its frequency.
- Choose reference point and probe for a voltage riding on a switch node.

## The key picture

![Schematic of one half-bridge leg with a passive probe across the lower device: the tip at the switch node, the input capacitance of the probe and the ground lead, drawn as an inductance, form a highlighted loop back to the source of the lower device; the reference conductor runs on into the instrument, where it is tied to protective earth, so the negative rail is earthed too](../../../assets/power-electronics/prototype-and-measurement/p2-arrangement.svg)

*Figure 1. A passive probe on the lower device of one leg: its input capacitance, the loop its ground lead closes, and the earth that its reference brings to the negative rail; a schematic of the model.*

No figure here is a measurement: each passes the turn-off computed in the lesson on [gate-drive requirements](gate-drive-requirements.md) through a model of a measurement. Every probe figure is **assumed** and describes no product.

First check that the probe is rated for the voltage and that the negative rail may be earthed: the ground lead ties it to protective earth through the instrument. Otherwise use a differential or isolated probe. Safety instruction comes from the laboratory.

## Bandwidth: what the chain hides

![The turn-off edge from the circuit model, rising to a peak above 840 V and ringing, and the same edge behind a first-order low-pass of 50 MHz: the rise looks the same, the peak is lower and the ringing is less than half as large](../../../assets/power-electronics/prototype-and-measurement/p2-bandwidth.svg)

*Figure 2. The turn-off edge from the circuit model and what a measuring chain of 50 MHz displays; a calculation. On the AIPE website the bandwidth of the chain can be changed.*

Take probe and instrument each as a first-order low-pass of bandwidth $$B$$, in Hz, with time constant $$\tau = 1/(2\pi B)$$, in s. Its step response $$1 - e^{-t/\tau}$$ takes $$\tau \ln 9$$ from 10 % to 90 %:

$$
t_r = \frac{\ln 9}{2\pi B} \approx \frac{0.35}{B}
$$

So an edge of rise time $$t_r$$, in s, has content up to about $$0.35/t_r$$. Rise times of stages in a row add roughly as squares:

$$
t_{r,shown}
$$

$$
{} \approx \sqrt{t_{r,true}^2 + t_{r,probe}^2 + t_{r,inst}^2}
$$

The edge here takes 32.0 ns and needs only 10.9 MHz, but it rings at 109 MHz. In the model a chain of 50 MHz shows the rise as 32.5 ns, a little less than the rule, but only 42 % of the ringing.

A single pole shows a sine wave of frequency $$f$$, in Hz, with the share $$1/\sqrt{1 + (f/B)^2}$$. Showing this ringing to within 5 % takes 332 MHz.

## The ground lead: what the probe adds

![Top of the turn-off edge: the model curve peaks near 842 V and rings; the curve displayed with a long ground lead peaks near 850 V and rings more strongly; the curve displayed with a spring tip lies on the model curve](../../../assets/power-electronics/prototype-and-measurement/p2-ground-lead.svg)

*Figure 3. Top of the edge as the model gives it and as an assumed passive probe displays it, with a long ground lead and with a spring tip; a calculation.*

The ground lead closes a loop with the tip. Its inductance $$L_g$$, in H, resonates with the input capacitance $$C_p$$ of the probe, in F, at

$$
f_g = \frac{1}{2\pi\sqrt{L_g\,C_p}}
$$

For a circular loop of radius $$R$$, of wire of radius $$a$$, both in m, with the magnetic constant $$\mu_0$$, in H/m,

$$
L_g \approx \mu_0 R \left( \ln\frac{8R}{a} - 2 \right)
$$

A real lead is no thin circle: trust it to a few tens of per cent.

A loop 15 cm round, of wire of 0.5 mm radius, has 118 nH and resonates with 10 pF at 146 MHz, close to the [circuit's ringing](switching-loops-and-pcb-layout.md), which the probe therefore enlarges. A spring tip of 7.0 nH resonates at 601 MHz.

To tell the two apart, change the lead: ringing that moves with it is the probe's.

## The reference point

![Displayed gate voltage of the upper switch, which in truth stays at minus 4 V while the switch node rises: a differential probe shows a bump of about 4 V during the edge, the difference of two channels ends about 8 V too high and above the threshold, an optically isolated probe stays on the true value](../../../assets/power-electronics/prototype-and-measurement/p2-reference.svg)

*Figure 4. What three ways of measuring display for a gate voltage that does not move, while the switch node rises; models with assumed rejection, not measurements.*

The upper gate is referred to the switch node, which jumps by the DC-link voltage. An earthed reference lead clipped there would short the node to earth; never remove the instrument's earth instead.

A differential probe lets a share of the common voltage $$v_{cm}$$, in V, into its reading; its common-mode rejection ratio $$\mathrm{CMRR}$$ is the factor by which that share is reduced. Above a corner frequency $$f_c$$, in Hz, the rejection falls from its low-frequency value $$\mathrm{CMRR}_0$$ and the error $$e$$, in V, follows the slope of the node:

$$
e \approx \frac{1}{2\pi f_c\,\mathrm{CMRR}_0}\,\frac{\mathrm{d}v_{cm}}{\mathrm{d}t}
$$

With an assumed 80 dB up to 100 kHz and the 25.6 V/ns of this edge at its steepest, a gate that does not move shows a bump of 4.1 V. Two channels matched to 1 % and subtracted leave 8.0 V; an assumed optically isolated probe leaves 1.1 mV.

Test: connect both inputs to one point; what remains is the probe's error.

## Voltage and current at the same instant

![Error of the switching energy against the delay of the current channel from minus 5 to 5 ns: the turn-off energy rises by about 5 % per nanosecond, the turn-on energy falls by a little less, their sum hardly changes](../../../assets/power-electronics/prototype-and-measurement/p2-skew.svg)

*Figure 5. Error of the switching energy found from voltage times current, against the delay of the current channel; calculated from the circuit model.*

Switching energy is the integral of $$v\,i$$ at the terminals over an edge, and voltage and current arrive with different delays. The current changes while the voltage is near the DC-link voltage $$V_{dc}$$, so a delay $$\delta$$, in s, of the current channel shifts the energy by about

$$
\Delta E \approx V_{dc}\,I_L\,\delta
$$

with the load current $$I_L$$, in A: 18.1 μJ per nanosecond here, too much at turn-off and too little at turn-on.

In the model the turn-off energy reads +5.0 % per nanosecond, the turn-on energy −3.6 % and their sum −0.6 %. So remove the delay first, and judge a loss by the sum. At the terminals a turn-off also counts the energy stored in the output capacitance: 314 μJ, where the channel dissipates 268 μJ.

[Double-Pulse Testing](https://aipel.co.uk/resources/blog/double-pulse-testing/) on the AIPE website goes deeper; [Measuring efficiency and loss](measuring-efficiency-and-loss.md) continues.

## Worked example

One leg turns off the peak load current; every probe figure is **assumed**.

1. The edge rises in 32.0 ns and rings at 109 MHz.
2. A chain of 50 MHz displays a peak of 818.8 V; the model has 841.6 V.
3. A ground-lead loop 15 cm round, of wire of 0.5 mm radius, has 118 nH and resonates with the probe's 10 pF at 146 MHz. Behind 40 Ω of damping the display peaks at 850.1 V.
4. A spring tip resonates far above the ringing; the display follows the model.
5. At the upper gate the differential probe adds a bump of 4.1 V.
6. With the current channel one nanosecond late, the turn-off energy at the terminals, 314 μJ, reads +5.0 %.

Models of a measurement on a modelled edge, not a measurement.

## Try it

```sh
python labs/power-electronics/practice_probing.py
python labs/power-electronics/practice_probing.py --bandwidth 20e6
python labs/power-electronics/practice_probing.py --lead-loop 0.05 --no-sweep
```

The script needs only Python. It checks its filters, loop formula and energies against independent calculations and stops if one fails. No AIPE tool models a probe, so it skips no comparison.

Predict first: the second command narrows the chain to 20 MHz. Which suffers more, the displayed rise time or the overshoot?

## Check yourself

1. An edge rises in 5 ns. Up to what frequency does it have content, and what does a chain of 100 MHz display as its rise time?
2. A ground lead of 100 nH hangs on a probe of 12 pF. Where does it resonate?
3. The ringing on a display moves from 150 MHz to 400 MHz when the ground lead is shortened. Whose ringing is it?
4. A differential probe rejects 60 dB at the frequency of interest and rides on 800 V. How large is its error?
5. The current channel is 2 ns late at 600 V and 30 A. Estimate the error of each switching energy.

<details><summary>Answers</summary>

1. $$0.35/5\ \mathrm{ns}$$ = 70 MHz. The chain itself rises in 3.5 ns, so it displays √(5² + 3.5²) ns = 6.1 ns.
2. $$1/(2\pi\sqrt{100\ \mathrm{nH} \times 12\ \mathrm{pF}})$$ = 145.3 MHz.
3. The probe's. Ringing of the circuit does not depend on the ground lead; at most it shifts a little with the capacitance of the probe.
4. 60 dB is a factor of 1000: 800 V/1000 = 0.8 V, on a signal of some 20 V.
5. 600 V × 30 A × 2 ns = 36 μJ: too much at turn-off, too little at turn-on, and nearly nothing in the sum.

</details>

## Where AIPE uses this

No AIPE tool models a probe, removes a delay between channels or measures anything. The AIPE Semiconductor Database defines a [measurement package](https://github.com/AIPE-Labs/AIPE-Semiconductor-Database/blob/v3.6.0/docs/measurement.md) that records the probes, bandwidth and deskew of a switching measurement. Its [limitations](https://github.com/AIPE-Labs/AIPE-Semiconductor-Database/blob/v3.6.0/docs/limitations.md) state that it holds no laboratory measurement and supplies no deskew or energy-integration algorithm.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- H. W. Johnson and M. Graham, *High-Speed Digital Design: A Handbook of Black Magic*, Prentice Hall, 1993: rise time and bandwidth, and the ground loop of a probe.
- H. W. Ott, *Electromagnetic Compatibility Engineering*, Wiley, 2009: common-mode voltages and loops that pick up fields.
- N. Mohan, T. M. Undeland and W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 3rd edition, Wiley, 2003: the switching waveforms that are measured here.

Previous: [Current and voltage sensing](current-and-voltage-sensing.md). Next: [Measuring efficiency and loss](measuring-efficiency-and-loss.md).
