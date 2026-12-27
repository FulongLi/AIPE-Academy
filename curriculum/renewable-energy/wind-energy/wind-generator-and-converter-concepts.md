# Wind generators and their converters

> Module: `re.wind` · Wind energy, lesson 2 · Level: undergraduate · Suggested time: 50 minutes · Lab: `labs/renewable-energy/re_wind_generators.py`

A rotor wants to turn with the wind, slowly in a breeze and fast in a gale. The network wants one frequency. What stands between the two decides how much of the wind is used and how much power electronics is paid for.

## What you will be able to do

- Compare a fixed-speed induction generator, a doubly-fed generator and a generator behind a full converter by speed range and converter rating.
- Explain why the converter of a doubly-fed generator carries the slip power only, and compute its rating for a speed range.
- Follow the power of the course turbine through generator, active rectifier, DC bus and inverter, and say which stage controls the rotor speed and which the DC bus.

## The key picture

![Three single-line diagrams on one network bus: a turbine and generator straight on the network; a generator whose stator goes to the network and whose rotor winding, a circle inside the generator, leads through two converters to the network; a generator behind two converters](../../../assets/renewable-energy/wind-energy/re10-concepts.svg)

*Figure 1. Three generator concepts: fixed speed, doubly fed, full converter.*

On the left an induction generator sits straight on the network. Its speed is tied to the frequency and moves only by its slip. On the right every watt passes two converters, a rectifier and an inverter with a DC bus between them, and the speed is free.

The doubly-fed generator in the middle is the compromise. Its stator is on the network like the first.

Its rotor winding is brought out through slip rings and fed by a converter. Of the two bridges of that converter, the one on the machine sets the rotor currents and with them the torque, and so the speed; the one on the network holds their DC link.

The picture leaves out the gearbox of the first two concepts and the transformer; speeds are those of the turbine rotor. Every parameter is assumed.

## What the converter buys

![A plot of rotor speed against wind speed for the three concepts: a level line for fixed speed, a rising straight line that levels off for the full converter, and for the doubly-fed generator the same line cut off at a lowest speed](../../../assets/renewable-energy/wind-energy/re10-range.svg)

*Figure 2. Rotor speed against wind speed for the three concepts.*

A rotor takes the most from the wind at one tip-speed ratio, so its speed should rise with the wind, as [Wind turbines: the power in the wind and the power curve](wind-turbine-power-and-control-regions.md) showed. The full converter lets it.

The fixed-speed machine holds one speed, within a slip of 2.8 %, the rated slip of the induction machine of the drives lessons. It is taken here as the rated speed of the turbine.

The doubly-fed generator follows the wind inside a band, here 30 % either side of its synchronous speed. The top of the band is the rated speed of the turbine.

## Slip power

![A plot against wind speed of the turbine power, the stator power and the rotor power of a doubly-fed generator: the rotor power is below zero at low wind, crosses zero at synchronous speed and is positive above](../../../assets/renewable-energy/wind-energy/re10-split.svg)

*Figure 3. How the power of a doubly-fed generator divides between stator and rotor. On the AIPE website the wind speed can be changed.*

The slip $$s$$ is the distance of the speed $$n$$ below the synchronous speed $$n_s$$, as a share of it: $$s = 1 - n/n_s$$, positive below and negative above. In an induction machine the power crossing the air gap divides by the slip, as in [The induction machine: slip and the equivalent circuit](../../machines-and-drives/dc-and-ac-machines/induction-machine-slip-and-equivalent-circuit.md): with the stator power $$P_s$$, the rotor circuit carries

$$
P_r = -s\,P_s, \qquad P = P_s + P_r = (1 - s)\,P_s
$$

Losses in the machine are left out here, and $$P$$ is the electrical power of the course turbine at that wind. Above synchronous speed the slip is negative and the rotor circuit delivers power to the network beside the stator. Below it the rotor circuit takes power from the network, and the stator carries more than the turbine gives.

At 8 m/s the slip is 4.7 %: the stator carries 2.07 kW and the rotor circuit takes 0.10 kW. At the top of the band the slip is −30 %, and of the 5 kW the stator gives 3.85 kW and the rotor circuit 1.15 kW.

## A quarter of the converter

![Six horizontal bars in two groups: the active power through the converter for the three concepts, none, about a quarter and all of the rating; and the energy of a year, which is lowest for fixed speed and nearly equal for the other two](../../../assets/renewable-energy/wind-energy/re10-rating.svg)

*Figure 4. Converter power and the energy of a year for the three concepts.*

So the rotor converter passes at most 23 % of the rating as active power, where the full converter passes all of it. A common rule sizes it at the slip range times the rating, about 30 % here, which leaves room for the reactive current it also carries.

The band costs little: over the wind of the site the doubly-fed generator takes 99.0 % of the energy of the full converter. The fixed-speed machine, held at the rated speed, takes 84.7 %; a lower fixed speed would suit this site better. All three are given the same losses.

The price is elsewhere: a fault on the network reaches the stator directly, and the rotor winding needs its slip rings. The full converter separates machine and network completely.

## The course turbine, stage by stage

![Three horizontal bars of the power of the course turbine: at the shaft, at the DC bus and on the AC side, each a little shorter than the one before](../../../assets/renewable-energy/wind-energy/re10-stages.svg)

*Figure 5. The power of the course turbine at one wind speed, from the shaft to the AC side.*

The turbine of the course plant is of the third kind: a permanent-magnet generator behind an active rectifier on the 800 V bus. The rectifier is a three-phase bridge like that of [From DC to three-phase AC: the two-level bridge](../../power-electronics/ac-dc-and-dc-ac/two-level-inverter-switching-states.md), run the other way.

The rectifier sets the current and with it the torque of the generator, as in [Force, torque and back-EMF: one coil in a field](../../machines-and-drives/machine-fundamentals/force-torque-and-back-emf.md), and through the torque the speed of the turbine. The inverter holds the voltage of the DC bus by passing on what arrives.

## Worked example

The turbine of the course plant and a doubly-fed generator of the same rating. Every value is assumed.

1. The course turbine delivers 5 kW through its generator and active rectifier onto the 800 V bus. Its converters pass all of it.
2. A doubly-fed generator with a speed range of 30 % either side runs at a slip of −30 % at the top.
3. The stator then gives 5 kW / 1.30 = 3.85 kW, and the rotor circuit 1.15 kW.
4. That is 23 % of the rating, about a quarter.
5. At 8 m/s the course turbine has 2.19 kW at the shaft, 1.97 kW at the DC bus and 1.95 kW on the AC side.

These are results of a model with assumed parameters, not a measurement.

## Try it

```sh
python labs/renewable-energy/re_wind_generators.py
python labs/renewable-energy/re_wind_generators.py --wind-speed 6
```

The script needs only Python. It takes the turbine from `plant_design.py` and the induction machine from `drive_design.py`.

Predict first: at 6 m/s, does the stator of the doubly-fed generator carry more or less than the turbine delivers?

## Check yourself

1. A doubly-fed generator runs at a slip of −0.2 and its stator delivers 800 kW. What does the rotor circuit carry, and in which direction?
2. What is the total power of the machine of question 1?
3. The same machine runs at a slip of +0.1 with 500 kW at the stator. What reaches the network in all?
4. A speed range of 20 % either side is enough for a site. Which share of the rating does the rotor converter pass at the top of the range?
5. Why can the converter of the course turbine not be smaller than the turbine?

<details><summary>Answers</summary>

1. 0.2 × 800 kW = 160 kW, out of the rotor to the network.
2. 800 kW + 160 kW = 960 kW.
3. The rotor circuit takes 50 kW, so 450 kW reach the network.
4. 0.2 / 1.2 = 16.7 %.
5. Its generator has no other path to the network: every watt passes the rectifier and the inverter.

</details>

## Where AIPE uses this

No AIPE tool models a wind generator yet; the lab is the reference for these numbers. The turbine stands once in [`plant_design.py`](../../../labs/renewable-energy/plant_design.py), and the induction machine is that of the lessons on machines and drives.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- MIT 6.685 — Electric Machines (Fall 2013), https://ocw.mit.edu/courses/6-685-electric-machines-fall-2013/
- MIT 22.081J — Introduction to Sustainable Energy (Fall 2010), https://ocw.mit.edu/courses/22-081j-introduction-to-sustainable-energy-fall-2010/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above courses. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Wind turbines: the power in the wind and the power curve](wind-turbine-power-and-control-regions.md). Next: [Voltage rise and hosting capacity: how much a feeder can take](../grid-integration-and-systems/hosting-capacity-and-voltage-rise.md).
