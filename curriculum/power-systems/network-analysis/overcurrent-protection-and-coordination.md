# Overcurrent protection: seeing a fault and clearing it in order

> Module: `ps.protection` · Protection and relaying, lesson 1 of 1 · Level: undergraduate · Suggested time: 55 minutes · Lab: `labs/power-systems/ps_protection.py`

A fault must be switched off quickly, and only the faulted part should lose its supply. This lesson sets two overcurrent relays of the course network so that the nearer one clears a fault and the other waits as its backup.

## What you will be able to do

- State what protection has to do and name its parts: instrument transformer, relay, breaker, fuse.
- Choose a pick-up current between the largest load current and the smallest fault current, and grade two inverse-time relays in series with a time margin.
- Explain why a fault fed by converters can stay below the pick-up current, and name what is used instead.

## The key picture

![A single-line diagram from top to bottom: grid, bus 1, a breaker, the transformer T1, a current transformer with a relay that trips the breaker of the incomer of bus 2, then bus 2; from bus 2 cable A leaves through a second current transformer, relay and breaker to bus 3, where a fuse stands in front of the load; cable B leads to the converter](../../../assets/power-systems/network-analysis/ps10-parts.svg)

*Figure 1. The protection of the course network: two relays in series, each with its current transformer and its breaker, and a fuse at the load.*

Protection must notice every fault, switch off the faulted part and nothing else, before the current does damage.

An instrument transformer, here a current transformer, gives a small copy of the current in the line. A relay compares that copy with its settings, and a circuit breaker interrupts the current when the relay trips it. A fuse is all three in one part: cheap and fast, but it cannot be set and melts once.

The network and every setting are representative and assumed: they describe no real site and follow no standard. Every result is a model result, not a measurement.

## A pick-up current between load and fault

![Two rows on a logarithmic scale of current, one for each relay: a bar of load currents on the left, a mark at the pick-up current, and a bar of fault currents far to the right](../../../assets/power-systems/network-analysis/ps10-window.svg)

*Figure 2. Load currents, pick-up current and fault currents of the two relays, as RMS phase currents at 400 V.*

An overcurrent relay starts when the RMS current $$I$$ in its line exceeds its pick-up current $$I_p$$, both in A. It must stay quiet at the largest load current $$I_{load}$$ and start at the smallest fault current $$I_{fault}$$:

$$
I_{load} < I_p < I_{fault}
$$

Cable A carries at most 64.2 A, its load at nominal voltage, and the incomer of bus 2 at most the rated current of T1, 144.3 A. The pick-up currents are 100 A and 180 A.

The smallest fault current is not the three-phase one. At bus 3, [Unbalanced faults](unbalanced-faults.md) found 0.76 kA for one phase to earth, against the 1.31 kA of [three-phase faults](symmetrical-fault-currents.md); at bus 2 the three-phase fault gives 3.22 kA.

## A relay that waits less for a larger current

![Two falling curves of operating time against the multiple of the pick-up current on logarithmic scales; the lower curve has the same shape as the upper one](../../../assets/power-systems/network-analysis/ps10-law.svg)

*Figure 3. The assumed relay law for two time settings.*

A current above the pick-up current does not say where the fault is. An inverse-time relay therefore waits before it trips, and waits less the larger the current. The design assumes one law for both relays, taken from no standard:

$$
t = TMS \cdot \frac{A}{M^{B} - 1}, \qquad M = \frac{I}{I_p}
$$

Here $$t$$ is the operating time in s, $$M$$ the current as a multiple of the pick-up current, $$A$$ = 10 s and $$B$$ = 1. The time setting $$TMS$$, a number without unit, scales every time alike. At or below $$M$$ = 1 the relay never operates.

## Two relays in series

![Two falling curves of operating time against fault current on logarithmic scales, the curve of the incomer relay above that of the relay of cable A; a dashed line marks one fault current and a dot on each curve the two operating times](../../../assets/power-systems/network-analysis/ps10-grading.svg)

*Figure 4. Operating times of the two relays against the fault current that both carry. On the AIPE website the fault current can be changed.*

With the grid alone, a fault on cable A sends the same current through both relays; the generator set at bus 2 or the converter's 19.2 A would add to the relay of cable A only. The relay of cable A must trip first; the incomer relay is its backup and waits longer by a grading margin, here an assumed 0.3 s. It covers the breaker's time and the errors of both relays.

The design holds no time setting for cable A. This lesson asks its relay to clear a three-phase fault at bus 3 after one margin, leaving room for the fuse below.

## Where the margin is smallest

![Two falling curves of the margin against the fault current, with a dashed line at the margin asked for: the lower curve crosses below the line at large currents, the upper one stays above it](../../../assets/power-systems/network-analysis/ps10-margin.svg)

*Figure 5. The margin between the two relays over the fault currents of cable A, for two settings of the incomer relay.*

With this law and these settings both curves fall as the current grows, and so does their distance: the margin is a difference of terms in $$1/(M - 1)$$. Settings that keep the margin for the fault at bus 3 leave only 0.107 s for a fault just behind the relay of cable A, at 3.22 kA.

The rule: check the margin at the largest fault current both relays carry, and grade there. The price is time at the far end: the incomer relay then waits 1.12 s for the fault at bus 3.

## When a converter feeds the fault

![Five dots on a logarithmic scale of current: the fault fed by the converter alone lies just right of the converter's rated current, and both lie in a shaded band below the two pick-up currents; the smallest fault fed by the grid lies far to the right](../../../assets/power-systems/network-analysis/ps10-island.svg)

*Figure 6. A fault fed by the converter alone, beside the converter's rated current, the pick-up currents and the smallest fault fed by the grid.*

All of this rests on a fault current many times the load current. A converter does not give that: its control limits the current to protect the switches, here to an assumed 1.2 times the rated current: 19.2 A against 16.0 A at full load.

Open the breaker at bus 1 and let the converter feed the island alone. A fault on cable A then draws those 19.2 A, far below both pick-up currents, and neither relay operates.

Such a network is protected by other signs of a fault. Voltage-based protection acts on the collapse of the voltage, directional protection on the direction of the fault power. Differential protection compares the currents at the two ends of an element, which needs communication.

## Worked example

The two relays with the assumed law; fault currents are RMS values at 400 V, fed by the grid.

1. Pick-up currents: 100 A for cable A, 180 A for the incomer. The smallest fault current, 0.765 kA for one phase to earth at bus 3, is above both.
2. Three-phase fault at bus 3: 1.309 kA. The relay of cable A is to operate after 0.3 s there, so the law gives a time setting of 0.363.
3. The incomer relay is to operate after 0.6 s: its time setting is 0.376.
4. Check at 3.218 kA, the fault at bus 2: the margin is 0.107 s, too short. At the earth fault it is 0.61 s.
5. Graded at 3.218 kA instead, the incomer relay needs 0.703 and operates after 1.12 s for the fault at bus 3.
6. Island, converter alone: 19.2 A. Neither relay operates.

Whether the generator set stays in step that long is answered in [The swing equation and the equal-area criterion](../dynamics-and-stability/swing-equation-and-equal-area-criterion.md).

Model results from assumed data, not a measurement.

## Try it

```sh
python labs/power-systems/ps_protection.py
python labs/power-systems/ps_protection.py --feeder-time 0.2
python labs/power-systems/ps_protection.py --cable-a-length 800 --no-sweep
```

The script needs only Python.

Predict first: the third command makes cable A twice as long, a variation of the design, and grades at bus 3 again. Does the margin for a fault at bus 2 grow or shrink?

## Check yourself

1. A relay of the assumed law has a pick-up current of 100 A and a time setting of 0.5. After what time does it operate at 600 A?
2. By what factor does the pick-up current of the relay of cable A exceed the largest load current, and by what factor does the smallest fault current exceed that pick-up current?
3. With the time settings 0.363 and 0.376, when does each relay operate for the fault of 3.218 kA, and what is the margin?
4. The relay of cable A is to operate after 0.2 s for the three-phase fault at bus 3. Find both time settings for a margin of 0.3 s there.
5. Why does neither relay operate in the island fed by the converter alone, and what can protect such a network?

<details><summary>Answers</summary>

1. $$M$$ = 6, so $$t = 0.5 \times 10/(6 - 1)$$ = 1.0 s.
2. $$100/64.2$$ = 1.56 and $$764.6/100$$ = 7.6, with the earth-fault current of 764.6 A.
3. $$M$$ is 32.18 and 17.88. The relay of cable A operates after 0.116 s and the incomer relay after 0.223 s: a margin of 0.107 s.
4. At 1.309 kA, $$M$$ is 13.09 and 7.27. The settings are $$0.2 \times 12.09/10$$ = 0.242 and $$0.5 \times 6.27/10$$ = 0.314.
5. The converter limits its current to 19.2 A, which is 1.2 times its rated 16.0 A and 0.19 of the lower pick-up current. Protection that acts on the voltage, on the direction of the fault power or on the difference of the currents at two ends does not need a large current.

</details>

## Where AIPE uses this

No AIPE tool sets or grades relays yet. `labs/power-systems/network_design.py` holds the settings.

## Sources

Further reading; nothing below is reproduced here.

- MIT 6.061 — Introduction to Electric Power Systems (Spring 2011), https://ocw.mit.edu/courses/6-061-introduction-to-electric-power-systems-spring-2011/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Unbalanced faults: one phase to earth, two phases, two phases to earth](unbalanced-faults.md). Next: [The swing equation and the equal-area criterion](../dynamics-and-stability/swing-equation-and-equal-area-criterion.md).
