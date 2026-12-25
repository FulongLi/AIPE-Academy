# Current and voltage sensing

> Module: `pe.practical` · Practical design · Level: undergraduate · Suggested time: 50 minutes · Lab: `labs/power-electronics/practice_sensing.py`

A controller regulates what its sensors report, and a protection trips on it; neither knows the real current. This lesson sizes the four usual sensors for the inverter of the course and says what each of them reports wrongly.

## What you will be able to do

- Choose a shunt, a current transformer or a Hall sensor for a current, and a divider for a voltage.
- Compute the signal, loss and error of each.
- Say which band each passes and what its delay costs a loop.

## The key picture

![A circuit: a DC-link capacitor between two rails, a divider of two resistors beside it with its tap led out, a leg of two switches, and three resistors that mark places for a current sensor: in the phase output, below the lower switch and in the lower rail](../../../assets/power-electronics/prototype-and-measurement/p3-places.svg)

*Figure 1. Three places for a current sensor in one leg of the inverter, and the divider on the DC link.*

In the phase output (1) a sensor sees the phase current but rides on a node that jumps by the DC-link voltage. Below the lower switch (2) or in the DC link (3) it sits near the controller's potential but sees that current only part of the time.

All numbers are model values of assumed parts that describe no product. The lesson prepares for the laboratory and does not replace it.

## The shunt: signal against loss, and an inductance

![The phase current as a triangle wave near 22 A over two switching periods, the reading of a shunt that steps away from it at every switching instant, and the filtered reading that lies on the current](../../../assets/power-electronics/prototype-and-measurement/p3-shunt.svg)

*Figure 2. Phase current and the reading of a shunt of 1 mΩ with 5 nH; a model, not a measurement. On the AIPE website the resistance of the shunt can be changed.*

A shunt is a small resistance $$R$$ (Ω) in the current $$i$$ (A), connected by four terminals (Kelvin) so that no copper adds to it. More resistance means more signal and more loss: 1 mΩ gives 23.8 mV at the peak and 0.26 W at the rated 16.1 A.

Its series inductance $$L_s$$ (H), assumed 5 nH, adds to its voltage $$v$$ (V):

$$
v = R\,i + L_s\,\frac{di}{dt}
$$

Above $$R/(2\pi L_s)$$ = 31.8 kHz the second term is the larger: the reading steps by up to 1.1 A at every switching instant. In terms of the complex frequency $$s$$, an RC low-pass $$1/(1 + sR_fC_f)$$ cancels the factor $$1 + sL_s/R$$ of the reading when

$$
R_f C_f = \frac{L_s}{R}
$$

In the phase output the shunt jumps 800 V at 40.2 kV/μs, and an assumed rejection of 80 dB leaves 80 mV, more than the signal. The amplifier therefore floats behind an isolation barrier, like the driver of [High-side driving, bootstrap and isolation](high-side-driving-and-isolation.md).

## The current transformer: no direct current

![A current that steps to 22.7 A and stays; the reading of the transformer starts at the full value, falls along an exponential and collapses to zero when the core saturates after 0.28 ms](../../../assets/power-electronics/prototype-and-measurement/p3-transformer.svg)

*Figure 3. What a current transformer reports of a step of direct current; a model of an assumed core, not a measurement.*

The conductor is the primary turn; $$N$$ secondary turns drive $$i/N$$ through a burden resistor $$R_b$$ (Ω). An assumed 100 turns and 10 Ω give 0.1 V/A, isolated.

A constant current changes no flux and induces nothing: $$i/N$$ moves from the burden into the magnetising inductance $$L_m$$ (H, seen from the secondary). That is a high-pass with time constant $$\tau$$ (s) and corner $$f_{low}$$ (Hz):

$$
\tau = \frac{L_m}{R_b}, \qquad f_{low} = \frac{R_b}{2\pi L_m}
$$

With an assumed 20 mH the corner is 79.6 Hz: of the 50 Hz phase current the transformer reports 53.2 %.

The flux is limited: $$\int v\,dt = N A B_{sat}$$, with core area $$A$$ (m²) and saturation flux density $$B_{sat}$$ (T). A step of 22.7 A saturates the assumed core after 0.28 ms; switch-current pulses suit it, because every off-time resets the core.

## The Hall sensor: offset and delay

![Above, two parallel lines through the zero crossing of the phase current, 0.25 A apart. Below, the phase lost at the crossover of the current loop falling as the bandwidth of the sensor rises, 0.58 degrees at 50 kHz, with a dashed line at 27.1 degrees](../../../assets/power-electronics/prototype-and-measurement/p3-hall.svg)

*Figure 4. Offset and delay of a Hall sensor; a model of an assumed sensor, not a measurement.*

A Hall sensor measures the field of the current in a core gap: isolated, and passing direct current. Its closed-loop kind nulls the field with a winding and is faster.

Either has an offset, assumed 0.5 % of 50 A full scale: 0.25 A that do not flow. A current loop holds the reading on its reference, so the inverter feeds 0.25 A of direct current into the grid.

As one pole at its bandwidth $$f_b$$ (Hz), the sensor delays by $$t_d = 1/(2\pi f_b)$$ and takes from a loop crossing at $$f_c$$ (Hz)

$$
\Delta\varphi = \arctan\frac{f_c}{f_b} \approx 360^\circ \cdot f_c\,t_d
$$

The loop of [The dq frame and the current loop](../ac-dc-and-dc-ac/dq-frame-and-current-loop.md) crosses at 505 Hz with 62.9°. An assumed 50 kHz takes 0.58° of it; that loop's sampling delay costs 27.1°.

## The divider: tolerance, loading and a corner

![Two panels against the resistance of the upper string from 100 kilohms to 100 megohms: the loss of the divider falls, the error caused by the current into the following stage rises, and a dashed line marks the error of the resistor tolerance](../../../assets/power-electronics/prototype-and-measurement/p3-divider.svg)

*Figure 5. Loss and loading error of the DC-link divider against its resistance; a calculation on assumed parts, not a measurement.*

A divider has the ratio $$k = R_b/(R_t + R_b)$$, with the upper string $$R_t$$ and the lower resistor $$R_b$$ (Ω). Here 1000 V fill an assumed converter range of 3.3 V. A string of 2 MΩ, five resistors of at most an assumed 200 V each, loses 0.32 W at 800 V.

A larger string wastes less, but the current into the following stage, assumed 100 nA, flows through $$k R_t$$ and shifts the reading by 0.2 V. The tolerance acts whatever the resistance:

$$
\frac{\Delta k}{k} = (1 - k)\left(\frac{\Delta R_b}{R_b} - \frac{\Delta R_t}{R_t}\right)
$$

Resistors of 1 % give 15.9 V in the worst case and 8.7 V as a root sum of squares. An assumed 10 nF at the tap makes a low-pass at 2.4 kHz: less noise, more delay. It does not isolate.

## Choosing, and the converter behind

![Four bars on a logarithmic frequency axis from direct current to 10 MHz: shunt, Hall sensor and divider start at direct current, the current transformer starts at 79.6 Hz; each bar carries its error and its loss](../../../assets/power-electronics/prototype-and-measurement/p3-comparison.svg)

*Figure 6. Band, error before calibration, loss and isolation of the four sensors; computed from assumed parts, not measured.*

For the phase current the choice is the shunt with an isolated amplifier, 1.4 % before calibration, or the Hall sensor, 2.1 %. The current transformer is out.

With an assumed 12 bits, one count of the converter is 24.4 mA of a ±50 A range and 0.24 V of the 1000 V. Sampled where the carrier turns, the ripple of Figure 2 is read at its average.

## Worked example

All sensor figures are **assumed** and describe no product.

1. Shunt of 1 mΩ: 23.8 mV at the peak, 0.26 W, corner 31.8 kHz; a 5 μs RC filter removes the steps.
2. Current transformer: corner 79.6 Hz, so 53.2 % of the phase current; direct current saturates it after 0.28 ms.
3. Hall sensor: 0.25 A of direct current in the output; 0.58° off the loop's 62.9°.
4. Divider of 2 MΩ: 0.32 W; tolerance up to 15.9 V, loading 0.2 V.

Model values of assumed parts, not a measurement: calibration against a reference finds the real errors.

## Try it

```sh
python labs/power-electronics/practice_sensing.py
python labs/power-electronics/practice_sensing.py --shunt-resistance 0.5e-3
python labs/power-electronics/practice_sensing.py --divider-top 20e6 --tolerance 0.001
```

The script needs only Python and skips nothing: it uses no AIPE tool and no simulator. It checks that the filtered shunt reading returns the current of the inverter lab. Predict first: halve the shunt to 0.5 mΩ; what happens to signal, loss and corner?

## Check yourself

1. A shunt of 2 mΩ carries 10 A RMS with a peak of 14.1 A. What is the signal at the peak, and what is the loss?
2. That shunt has 4 nH. Which time constant must an RC filter have to cancel the inductance, and where is the corner?
3. Why can a current transformer not report the inductor current of the 24 V buck cell, and what would it report?
4. A Hall sensor with a bandwidth of 20 kHz sits in a loop that crosses at 2 kHz. How much phase does it take?
5. A divider of 990 kΩ and 10 kΩ uses resistors of 1 %. What is its ratio, and what is the worst-case error at 400 V?

<details><summary>Answers</summary>

1. 2 mΩ × 14.1 A = 28.2 mV. Loss: (10 A)² × 2 mΩ = 0.2 W.
2. $$L_s/R$$ = 4 nH/2 mΩ = 2 μs. Corner: $$R/(2\pi L_s)$$ = 79.6 kHz.
3. The average of 2.5 A is a direct current, which no flux change reports. It would show only the ripple of 0.4 A peak to peak, centred on zero.
4. $$\arctan(2/20)$$ = 5.7°.
5. $$k$$ = 10/1000 = 0.01. Worst case: (1 − 0.01) × (1 % + 1 %) = 1.98 %, which is 7.9 V at 400 V.

</details>

## Where AIPE uses this

No AIPE tool selects or sizes a sensor today. [AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/three-phase-inverter.md) designs this current loop on an averaged plant with one sample of delay and no sensor model. [AIPE PCB Agent](https://github.com/AIPE-Labs/AIPE-PCB-Agent/blob/v0.4.1/docs/pcb-design-rules.md) has a layout rule for Kelvin sensing and computes no error.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- P. Horowitz and W. Hill, *The Art of Electronics*, 3rd edition, Cambridge University Press, 2015: the chapters on precision circuits and on difference amplifiers, for error budgets and common-mode rejection.
- S. Buso and P. Mattavelli, *Digital Control in Power Electronics*, 2nd edition, Morgan & Claypool, 2015: the acquisition and sampling of the currents of a converter.

In this module the lesson follows *From schematic to prototype: a bring-up plan* and precedes *Probing switching waveforms*; both are planned and not yet written. Previous written lesson of the module: [Dead time, Miller turn-on and protection](dead-time-miller-turn-on-and-protection.md).
