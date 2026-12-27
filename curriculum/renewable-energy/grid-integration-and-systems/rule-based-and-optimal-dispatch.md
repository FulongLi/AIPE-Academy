# Energy management: a rule, and something better than a rule

> Module: `re.energy-management` · Energy management, lesson 1 · Level: undergraduate · Suggested time: 50 minutes · Lab: `labs/renewable-energy/re_dispatch.py`

The battery of the plant was run by a rule that looks only at the present moment. A tariff makes some hours dearer than others, and a rule that cannot look ahead spends its charge on the cheap ones. This lesson puts a price on that, and then searches for the schedule that does best.

## What you will be able to do

- State the dispatch problem: what is decided, what constrains it and what it costs.
- Apply a rule and compute the cost of the day under a tariff.
- Pose a small optimisation with the tariff in view, solve it by a search in plain Python, and say what a forecast adds and what a wrong one costs.

## The key picture

![A plot of the state of charge over the day with two curves and a band over the peak hours: under the rule the battery is back at half charge an hour into the band, under the best schedule it falls through the whole band](../../../assets/renewable-energy/grid-integration-and-systems/re14-schedules.svg)

*Figure 1. The state of charge through the day, under the rule and under the best schedule.*

Both curves begin and end at the same state of charge, and both stay inside the same window. They differ in when the charge is spent. The rule spends it in the night and at the first deficit after the sun; the best schedule holds it for the band, the hours in which energy from the network is dear.

## The dispatch problem

![Two plots over the day: above, the price of imported energy, higher in a band of four hours in the evening, with the lower price of export as a dashed line; below, the net power of the plant, positive at midday and most negative inside the band](../../../assets/renewable-energy/grid-integration-and-systems/re14-problem.svg)

*Figure 2. What is known in advance: the tariff and the net power of the day.*

Dispatch is the choice of the battery power for every step of the day. Here a step is a quarter of an hour, so there are 96 decisions. They are constrained by the window of the state of charge, the current of the battery, the rating of the inverter, and the state of charge at the end, which is to be that of midnight.

What they cost is the bill of the day. With the price $$c_k$$ of import in step $$k$$, the price $$c_{exp}$$ paid for export and the length $$\Delta t$$ of a step:

$$
C = \sum_k \left( p_{imp,k}\,c_k - p_{exp,k}\,c_{exp} \right) \Delta t
$$

The tariff is made up, in no currency. Every other parameter is assumed, and the day is synthetic.

## The rule and what it costs

![Three horizontal bars of the cost of the day: without a battery, with the rule, and with the best schedule, each shorter than the one before](../../../assets/renewable-energy/grid-integration-and-systems/re14-cost.svg)

*Figure 3. The cost of the day for three ways of running the plant.*

The rule of [A hybrid plant: array, turbine and battery on one DC bus](pv-storage-hybrid-system.md) charges from the surplus and discharges into the deficit. It never looks at the price, and still it lowers the bill: energy that would have been sold at the low export price replaces energy that would have been bought.

Its weakness is its timing. Of the energy it discharges, only 6.8 kWh fall into the peak hours.

## A search through the day

![A plot of the state of charge over the day with the band of the peak hours: the curve of the rule and the curve of the best schedule for one usable capacity of the battery](../../../assets/renewable-energy/grid-integration-and-systems/re14-capacity.svg)

*Figure 4. The rule and the best schedule for one usable capacity of the battery. On the AIPE website the capacity can be changed.*

The search works backwards. Put the state of charge on a grid of levels, here 81 of them. For the last step the cost of every level is known: only the one that ends at the state of charge of midnight is allowed. For every earlier step $$k$$ and level $$s$$, the cheapest way to the end is then the cheapest choice of the next level $$s'$$:

$$
J_k(s) = \min_{s'} \bigl[ c_k(s, s')
$$

$$
{} + J_{k+1}(s') \bigr]
$$

Here $$c_k(s, s')$$ is the bill of that one step. A few lines of [Python for engineering calculations](../../foundations/computation/python-for-engineering-calculations.md) fill the table from the end to the beginning, and the schedule is read off from the beginning to the end.

The best schedule discharges 16.3 kWh in the peak hours. After them it takes 8.7 kWh at the DC bus from the network at the low price, to end the day where it began. For that the inverter must work backwards, as a rectifier, which the rule never asked of it.

That last charge is forced by the condition on the end of the day, not earned. Energy bought at the low price to be used in hours of the same price only loses the round trip.

The price of the peak hours matters less than one might think. With a peak price of 0.15, the price of the other hours, the search saves 0.03 over the rule; at 0.60 the schedule is the same as at 0.30 and saves 4.13. The schedule changes only between 0.15 and 0.20.

## What a forecast is worth

![Three horizontal bars of the cost of the day with a cloud: the rule, the plan made for a clear day, and the plan made for the cloud, each shorter than the one before](../../../assets/renewable-energy/grid-integration-and-systems/re14-forecast.svg)

*Figure 5. The day with its cloud, run in three ways.*

The search knew the whole day in advance. A real plant has a forecast instead, and the forecast can be wrong. On the day with the cloud, the plan made for a clear day costs 7.29 and the plan made for the cloud 6.84.

The first number belongs to one plan of many: on the clear day several schedules cost the same, the search returns the one that moves the battery least, and another of them would fare a little better under the cloud.

The rule needs no forecast at all, and on that day it costs 8.16. So even a plan built on the wrong day beats it here. That is not a law: a forecast that is wrong about the evening, where the money is, can cost more than it saves.

## Worked example

The synthetic day of the course plant under the made-up tariff. Every value is assumed.

1. Import costs 0.30 per kWh from 17 h to 21 h and 0.15 otherwise. Export earns 0.05.
2. Without a battery the day costs 10.40.
3. With the rule it costs 7.85.
4. The best schedule that ends the day at half charge costs 6.53: the search saves 1.32 over the rule.
5. It does so by discharging 16.3 kWh in the peak hours, where the rule discharges 6.8 kWh.
6. Had the day been planned as clear and brought the cloud, the wrong forecast would have cost 0.45.

These are results of a model with assumed parameters, not a measurement.

## Try it

```sh
python labs/renewable-energy/re_dispatch.py
python labs/renewable-energy/re_dispatch.py --peak-price 0.60
python labs/renewable-energy/re_dispatch.py --peak-price 0.15
```

The script needs only Python. It takes the plant, the day and the tariff from `plant_design.py`.

Predict first: the peak price is lowered until it equals the price of the other hours. Does the best schedule still charge from the network?

## Check yourself

1. In one hour a site imports 3 kWh at 0.30 per kWh; in another it exports 2 kWh at 0.05. What do the two hours cost together?
2. A battery returns 90 % of the energy it is charged with. Energy is bought at 0.15 per kWh to be used later. What does a kWh that comes back out cost?
3. With the numbers of question 2, above which price of the later hour does charging from the network pay?
4. A search has 96 steps and 81 levels, and tries every next level from every level. How many single-step bills does it compute at most?
5. Why must the search run backwards from the end of the day?

<details><summary>Answers</summary>

1. 3 × 0.30 − 2 × 0.05 = 0.80.
2. 0.15 / 0.9 = 0.167 per kWh.
3. Above 0.167 per kWh.
4. 96 × 81 × 81 = 629 856. The current limit of the battery rules most of them out.
5. Whether a choice is good depends on what can still follow it. At the end nothing follows, so the cost there is known; each earlier step then needs only the step after it.

</details>

## Where AIPE uses this

No AIPE tool schedules a battery yet; the lab is the reference for these numbers. It builds on the lab of the previous lesson, and the plant and the tariff stand once in [`plant_design.py`](../../../labs/renewable-energy/plant_design.py).

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- MIT 15.031J — Energy Decisions, Markets, and Policies (Spring 2012), https://ocw.mit.edu/courses/15-031j-energy-decisions-markets-and-policies-spring-2012/
- MIT 6.061 — Introduction to Electric Power Systems (Spring 2011), https://ocw.mit.edu/courses/6-061-introduction-to-electric-power-systems-spring-2011/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above courses. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [A hybrid plant: array, turbine and battery on one DC bus](pv-storage-hybrid-system.md). Next: [A design study: sizing array, battery and inverter for a site](renewable-system-design-study.md).
