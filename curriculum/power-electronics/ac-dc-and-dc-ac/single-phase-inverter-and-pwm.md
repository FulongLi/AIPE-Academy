# Single-phase half- and full-bridge inverter

> Module: `pe.inverters` · Inverters and filters, lesson 1 · Level: undergraduate · Suggested time: 45 minutes · Lab: `labs/power-electronics/single_phase_inverter.py`

One leg of the three-phase bridge is already an inverter. A second leg on the same DC link makes a better one, if the two are switched the right way.

## What you will be able to do

- Say what a half bridge and a full bridge can put out, and what their switches must block.
- Explain bipolar and unipolar PWM of a full bridge.
- Compare the spectra of the two, and the ripple current they drive through the same inductor.

## The key picture

![Two circuits: a half bridge with one leg and a split DC link, and a full bridge with two legs on one DC link, each with an inductor in series with the load](../../../assets/power-electronics/rectifiers-and-inverters/v2-bridges.svg)

*Figure 1. Half bridge and full bridge, each with an inductor in series with the load.*

A half bridge is one leg: its output is the top or the bottom of the DC link, measured against the midpoint of the link. With a link of $$V_{dc}$$ that is plus or minus half of it. A full bridge puts the load between two legs, so that the whole link voltage appears across it, in either direction, or zero when the outputs of both legs are at the same rail.

For the same output voltage the full bridge needs half the link voltage of the half bridge, and its switches block half as much.

## Bipolar and unipolar PWM

![Three panels over four carrier periods: a triangular carrier with a reference and its inverse; the bipolar output, which jumps between plus and minus once per carrier period; the unipolar output, with two pulses between zero and plus per carrier period](../../../assets/power-electronics/rectifiers-and-inverters/v2-waveforms.svg)

*Figure 2. Reference, carrier and output voltage of the full bridge near the crest of the reference.*

Each leg is switched by comparing a reference with a triangular carrier, as in [Sine-triangle PWM](sine-triangle-pwm.md). With bipolar PWM the second leg does the opposite of the first, and the output jumps between $$+V_{dc}$$ and $$-V_{dc}$$. With unipolar PWM the second leg follows the inverted reference on the same carrier.

The two legs then switch at different instants. Between them both are at the same rail and the output is zero. Either way the fundamental has the peak

$$
\hat{V}_1 = M\,V_{dc}
$$

with the modulation index $$M$$. One leg alone gives $$M\,V_{dc}/2$$ against the midpoint of the link, and the full bridge takes the difference of two legs.

## Where the harmonics go

![Two line spectra: with bipolar PWM a tall line at the switching frequency and further groups at its multiples; with unipolar PWM nothing at the switching frequency and a smaller first group at twice that frequency](../../../assets/power-electronics/rectifiers-and-inverters/v2-spectra.svg)

*Figure 3. Harmonics of the output voltage with bipolar and with unipolar PWM.*

With bipolar PWM the output is the voltage of one leg, doubled, and its harmonics sit around the switching frequency. With unipolar PWM the harmonics that both legs have in common cancel in the difference. Those around the switching frequency are among them.

The first group that remains lies at twice the switching frequency, although no switch works faster than before.

## Ripple in the inductor

![Two curves of ripple current against the modulation index: a high, nearly level one for bipolar PWM and a much lower one for unipolar PWM, each with a marker](../../../assets/power-electronics/rectifiers-and-inverters/v2-ripple.svg)

*Figure 4. Largest peak-to-peak ripple current in the inductor. On the AIPE website the modulation index can be changed.*

An inductor $$L$$ turns a voltage harmonic of frequency $$f_n$$ and peak $$\hat{V}_n$$ into a current of

$$
\hat{I}_n = \frac{\hat{V}_n}{2\pi\,f_n\,L}
$$

All harmonics together give a ripple whose largest peak-to-peak value is $$V_{dc}/(2\,L\,f_{sw})$$ with bipolar PWM, and $$V_{dc}/(8\,L\,f_{sw})$$ with unipolar PWM once $$M$$ is above one half. Unipolar PWM gains twice: its voltage steps are half as high, and they come twice as often.

The price lies in the average of the two output terminals, measured against the DC link. Bipolar PWM holds it still, because the terminals are always at opposite rails. Unipolar PWM makes it jump at the switching frequency, which matters where the DC side has a large capacitance to earth.

## What the switches see

![Three pairs of bars for the half bridge and for the full bridge with bipolar and with unipolar PWM: the voltage a switch blocks and the step of the output voltage](../../../assets/power-electronics/rectifiers-and-inverters/v2-compare.svg)

*Figure 5. Blocking voltage and output step of the three ways to make the same output.*

Every switch of a leg blocks the link voltage of that leg. The half bridge therefore asks for switches of the full link voltage and for a link with a midpoint, whose two capacitors carry the load current. The full bridge takes twice the switches at half the voltage.

## Worked example

A full bridge on a link of 400 V makes 231 V RMS at 50 Hz and switches at 10.05 kHz. That is the phase voltage of the three-phase inverter of the earlier lessons, and the inductor is their 2.5 mH. The values are assumed; ideal switches, no dead time.

1. Modulation index: 0.82, for a fundamental with a peak of 327 V. The three-phase lessons need slightly more, because there the bridge also supplies the voltage across the inductor.
2. Bipolar PWM: the output steps by 800 V, and its largest harmonic is 320 V.
3. Unipolar PWM: the largest harmonic is 122 V, in a pair at 20.05 kHz and 20.15 kHz.
4. Ripple current, peak to peak: 7.96 A with bipolar PWM and 1.99 A with unipolar PWM.

These are calculations on ideal switches, not a measurement; they describe no product.

## Try it

```sh
python labs/power-electronics/single_phase_inverter.py
python labs/power-electronics/single_phase_inverter.py --pulses 51
python labs/power-electronics/single_phase_inverter.py --v-out 150
```

The script needs only Python and uses no AIPE tool. It finds every switching instant, and checks its carrier harmonic against the closed form with a Bessel function.

Predict first: the carrier has 51 periods per output period instead of 201. Where does the first group of harmonics of unipolar PWM lie now, and what happens to the ripple current?

## Check yourself

1. A full bridge stands on a link of 350 V. What is the largest RMS value of a sinusoidal output it can make with this modulation?
2. Which link voltage does a half bridge need for the same output?
3. A full bridge switches at 16 kHz with unipolar PWM. Around which frequency does its first group of harmonics lie?
4. A harmonic of 100 V peak at 32 kHz meets an inductor of 1 mH. What current does it drive?
5. Why do the harmonics around the switching frequency vanish with unipolar PWM?

<details><summary>Answers</summary>

1. At a modulation index of one the peak equals the link voltage: 350 V/1.414 = 247 V.
2. Twice as much: 700 V.
3. Around twice the switching frequency: 32 kHz.
4. 100 V/(6.283 × 32 kHz × 1 mH) = 0.50 A peak.
5. Both legs use the same carrier, and their references are equal and opposite. The harmonics around the switching frequency come out the same in both legs, so they cancel in the difference of the two leg voltages, which is the output.

</details>

## Where AIPE uses this

[AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/three-phase-inverter.md) models the three-phase two-level inverter with sine-triangle PWM, and the earlier inverter lessons compare their labs with it. Release v0.6.0 has no single-phase bridge and no unipolar PWM; it was read for this lesson and not run. The lab of this lesson takes its switching instants from the same shared code as those lessons and uses no AIPE tool.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- N. Mohan, T. M. Undeland and W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 3rd edition, Wiley, 2003: the chapter on switch-mode DC-AC inverters.
- D. G. Holmes and T. A. Lipo, *Pulse Width Modulation for Power Converters: Principles and Practice*, Wiley-IEEE Press, 2003: modulation of single-phase bridges.
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [What the switches and the DC link carry](inverter-device-and-dc-link-currents.md). Next: [Output filters: L, LC and LCL](output-filters-l-lc-lcl.md).
