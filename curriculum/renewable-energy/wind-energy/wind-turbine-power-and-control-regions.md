# Wind turbines: the power in the wind and the power curve

> Module: `re.wind` · Wind energy, lesson 1 · Level: undergraduate · Suggested time: 50 minutes · Lab: `labs/renewable-energy/re_wind_turbine.py`

The power of the wind goes with the cube of its speed, so a turbine lives between too little and far too much. Its power curve is the answer to both: take all it can in light wind, and let the surplus go in strong wind.

## What you will be able to do

- Compute the power of the wind through a rotor and the share a turbine can take, with its limit.
- Explain the tip-speed ratio, why a variable rotor speed keeps the power coefficient at its best, and what controls the turbine in each region of its power curve.
- Compute the energy of a year from a distribution of wind speeds, and the capacity factor.

## The key picture

![Two plots: the power curve of the turbine against wind speed, zero below cut-in, rising with the cube to rated power, level up to cut-out; and the power coefficient against tip-speed ratio with one maximum; a dot marks the operating point in each](../../../assets/renewable-energy/wind-energy/re09-curve.svg)

*Figure 1. The power curve of the turbine and the curve of its power coefficient, with the operating point. On the AIPE website the wind speed can be changed.*

The power curve has three parts. Below the cut-in speed the wind is not worth the trouble and the turbine stands. From there to the rated wind speed the turbine takes all it can.

Above it the generator and its converter are at their rating, and the turbine holds that power up to the cut-out speed, where it stops for its own safety.

The turbine is that of the course plant, and every parameter is assumed. The curve of the power coefficient is a typical shape with assumed numbers.

## The power in the wind

![Four curves against wind speed that rise with its cube, each a fixed share of the one above: the power of the wind through the rotor, the limit of an ideal rotor, the power at the shaft and the power at the DC bus](../../../assets/renewable-energy/wind-energy/re09-wind.svg)

*Figure 2. From the power of the wind through the rotor to the power at the DC bus.*

Air of density $$\rho$$ that crosses the area $$A$$ swept by the rotor at the speed $$v$$ carries the power

$$
P_{wind} = \tfrac{1}{2}\,\rho\,A\,v^3
$$

A rotor cannot take all of it, because air that had given up all its motion would stand behind the rotor and block the way. The share it takes is the power coefficient $$c_p$$. For an ideal rotor it is at most 59.3 %; the rotor of the plant reaches 0.42, which is 71 % of that limit. Behind the shaft, generator and rectifier pass on their efficiency $$\eta$$:

$$
P = \eta\,c_p\,P_{wind}
$$

## The tip-speed ratio

![Two curves of power against wind speed below rated: a rotor of variable speed, and below it a rotor held at its rated speed; they meet at the rated wind speed](../../../assets/renewable-energy/wind-energy/re09-speed.svg)

*Figure 3. Power at the DC bus with a variable rotor speed and with the rotor held at one speed.*

A blade works well only if it meets the air at the right angle, and that angle is set by how fast the blade tip moves against the wind. With the angular speed $$\omega$$ of the rotor and its radius $$R$$, the tip-speed ratio is

$$
\lambda = \frac{\omega\,R}{v}
$$

The power coefficient has its maximum at one value of $$\lambda$$, as the lower plot of Figure 1 shows. A rotor that holds one speed has that value at one wind only.

A rotor that speeds up with the wind keeps it at every wind, and that is what the converter behind the generator is for: its torque sets the speed. Over the year of the site, the rotor held at its rated speed would deliver 84.7 % of the energy.

## Three regions

![Two plots against wind speed: the rotor speed, rising in a straight line from cut-in to the rated wind speed and level from there; and the power coefficient, level up to the rated wind speed and falling beyond it](../../../assets/renewable-energy/wind-energy/re09-regions.svg)

*Figure 4. Rotor speed and power coefficient against wind speed.*

Between cut-in and rated wind the generator torque is the control. It lets the rotor speed follow the wind, so that $$\lambda$$ stays at its best value and $$c_p$$ at its maximum. At the rated wind speed the power has reached what the generator may carry.

Above it the blades take over. They are turned about their own axis, pitched, so that they take less from the wind: the rotor speed is held, the power stays at its rating, and the power coefficient falls as the wind grows.

## A year of wind

![Two plots against wind speed: the hours of the year at each wind speed, a hump near five metres per second with a long tail, and the energy the turbine delivers from each wind speed, a hump between nine and ten metres per second](../../../assets/renewable-energy/wind-energy/re09-year.svg)

*Figure 5. The wind of a year at the site, and where the energy of the year comes from.*

What a turbine delivers in a year depends on how often each wind blows. With the density $$f(v)$$ of the wind speed, the mean power is

$$
\bar P = \int_0^\infty P(v)\,f(v)\,dv
$$

and the capacity factor is $$\bar P$$ over the rated power. The cube makes the windy hours count far more than their number.

At the site of the plant the turbine is at rated power for 7.4 % of the time and takes 28 % of its energy there. The mean power is 1.6 times the power at the mean wind speed. The distribution used here is assumed, not measured: wind speeds spread about their mean in the shape that is usual for wind, with a shape factor of 2.

## Worked example

The turbine of the course plant. Every value is assumed.

1. The rotor of 4.6 m sweeps 16.62 m². A wind of 8 m/s carries 5.2 kW through it.
2. With a power coefficient of 0.42 the shaft takes 2.19 kW, and generator and rectifier pass on 90 % of it: 1.97 kW at the DC bus, at 233 rpm.
3. The rated power of 5 kW is reached at 10.9 m/s and 317 rpm, and held up to 20 m/s.
4. At a mean wind speed of 6 m/s the mean power is 1.33 kW: a capacity factor of 26.6 % and 11.6 MWh in a year.

These are calculations on an assumed turbine and an assumed distribution of wind, not a measurement.

## Try it

```sh
python labs/renewable-energy/re_wind_turbine.py
python labs/renewable-energy/re_wind_turbine.py --wind-speed 6
python labs/renewable-energy/re_wind_turbine.py --wind-speed 14
```

The script needs only Python. It takes the rotor, the speeds and the wind of the site from `plant_design.py`.

Predict first: the wind is 14 m/s instead of 8 m/s. Which of rotor speed, power and power coefficient have changed, and in which direction?

## Check yourself

1. The diameter of a rotor is doubled. By which factor does the power of the wind through it grow?
2. The wind rises from 5 m/s to 6 m/s. By which factor does its power grow?
3. A rotor with a radius of 2.3 m is to work at a tip-speed ratio of 7 in a wind of 6 m/s. How fast must it turn?
4. Why does a turbine not keep its power coefficient at the maximum above the rated wind speed?
5. A turbine rated 5 kW delivers 11.6 MWh in a year. What is its capacity factor?

<details><summary>Answers</summary>

1. By 4: the swept area goes with the square of the diameter.
2. By 1.2 × 1.2 × 1.2 = 1.73.
3. $$\omega = \lambda v/R$$ = 7 × 6 m/s/2.3 m = 18.3 rad/s, which is 174 rpm.
4. The power would go on rising with the cube of the wind speed, beyond what generator, converter and the structure are built for. The surplus must be left in the wind.
5. 11.6 MWh/(5 kW × 8760 h) = 26.5 %. The worked example has 26.6 % because it does not round the energy first.

</details>

## Where AIPE uses this

No AIPE tool models a wind turbine yet; the lab is the reference for these numbers. The power curve is the function `wind_power` of `plant_design.py`, which every later lesson of the course uses for the turbine of the plant.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- MIT 22.081J — Introduction to Sustainable Energy (Fall 2010), https://ocw.mit.edu/courses/22-081j-introduction-to-sustainable-energy-fall-2010/
- MIT 8.21 — The Physics of Energy (Fall 2009), https://ocw.mit.edu/courses/8-21-the-physics-of-energy-fall-2009/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above courses. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Battery management: limits, balancing and charging](../energy-storage/battery-management-and-charging.md). Next: [Voltage rise and hosting capacity: how much a feeder can take](../grid-integration-and-systems/hosting-capacity-and-voltage-rise.md).
