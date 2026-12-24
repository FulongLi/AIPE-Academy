# MOSFET 与 IGBT 的导通和开关行为

> 模块：`pe.devices` · 功率半导体器件，第 3 课（共 3 课）· 难度：本科 · 建议用时：50 分钟 · 实验：`labs/power-electronics/device_switching.py`

在两种状态之间，开关有几十纳秒的时间同时承受电流和电压。本课跟踪一次开通和一次关断，求出每次动作消耗的能量。

## 学完能做什么

- 根据栅极电荷和负载电流，解释硬开关开通和关断过程中各事件的先后顺序。
- 用数据手册的数值估算开关时间和开关能量，并指出估算错在哪里。
- 算清输出电容的能量，这部分损耗靠任何栅极驱动都消除不了。

## 核心图

![一次开通过程中栅极电压、漏极电流和漏极电压随时间的变化：先是延迟，然后电流在满电压下上升，之后电压下降而栅压停在平台附近](../../../assets/power-electronics/devices-and-gate-driving/d3-turn-on.zh-CN.svg)

*图 1　代表性 MOSFET 在 800 V、22.7 A 下的开通过程，由电路模型算出。*

## 边沿背后的电路

![带感性负载的一个桥臂：直流母线、回路电感、续流的上管位置、带三个电容的开关 MOSFET，以及栅极电阻后面的栅极驱动](../../../assets/power-electronics/devices-and-gate-driving/d3-circuit.zh-CN.svg)

*图 2　桥臂中每一次硬开关边沿所对应的电路。*

负载是感性的，所以它的电流 $$I_L$$ 在一个边沿内不变。MOSFET 处于关断状态时，这个电流经上管位置续流。只有 MOSFET 承担了全部负载电流，上管位置才停止续流。

栅极是一个经栅极电阻 $$R_G$$ 充电的电容。栅压决定沟道能承载多大的电流：低于阈值 $$V_{th}$$ 时为零，栅压越高能承载的电流越大。

## 先电流，后电压

![开通和关断过程中漏极电流相对漏极电压的轨迹，远离两条坐标轴](../../../assets/power-electronics/devices-and-gate-driving/d3-locus.zh-CN.svg)

*图 3　两个边沿画在第 1 课的电流-电压平面上。*

开通分三步，在图 1 中已编号。第一步，栅极充电到阈值，其他什么都不发生。第二步，沟道电流随栅压上升，但上管的二极管仍在导通，所以漏极电压保持在 $$V_{dc}$$ 附近。

只有当沟道承担了全部负载电流，电压才能下降。下降的漏极电压通过 $$C_{GD}$$ 从栅极抽走电荷，全部栅极电流都耗在这里：栅压停在平台上，这就是米勒平台。因此平台处的栅极电流决定电压下降时间：

$$
I_{G} = \frac{V_{drive} - V_{plateau}}{R_G}, \qquad t_{fv} \approx \frac{Q_{GD}}{I_G}
$$

在图 3 中，这就是远离两条坐标轴的那条轨迹。

## 关断：电容帮了忙

![关断时的电流和漏极电压：电压上升期间，沟道电流已经低于漏极端子电流](../../../assets/power-electronics/devices-and-gate-driving/d3-turn-off.zh-CN.svg)

*图 4　同一工作点下的关断过程。*

关断的顺序正好相反：电压先上升，然后电流下降。但这时上升的电压要给开关节点上的输出电容充电，其中一部分由负载电流完成。

给电容充电的那部分电流不经过沟道。所以沟道的损耗比端子波形显示的要小。负载电流小时，沟道可以在电压还没怎么变化之前就已关断，关断几乎没有损耗。

## 一个边沿的能量

![开通能量和关断能量的柱状图：估算值与电路模型的对比](../../../assets/power-electronics/devices-and-gate-driving/d3-energies.zh-CN.svg)

*图 5　每次开关动作中沟道损耗的能量。*

通常的估算把两个边沿都当作直线，功率就是一个三角形：

$$
E \approx \tfrac12\,V_{dc}\,I_L\,(t_{current} + t_{voltage})
$$

开通时还要再加一项。器件自身的输出电容经它的沟道放电，对面位置的输出电容则由直流母线经这个沟道充电。两个器件相同时，这部分损耗为

$$
E_{cap} = Q_{oss}\,V_{dc}
$$

其中 $$Q_{oss}$$ 是一个器件在 $$V_{dc}$$ 下的输出电荷。无论开关快慢、电流大小，它都不变。

图 5 把估算与电路模型作了对比。开通时估算偏高约四分之一；关断时估算值是模型结果的三倍，因为它忽略了被电容分走的电流。

## MOSFET 与 IGBT

![每周期开关能量随负载电流的变化：MOSFET 在零电流处为 0.13 mJ，IGBT 的直线在算例电流处约为 MOSFET 的五倍](../../../assets/power-electronics/devices-and-gate-driving/d3-energy-vs-current.zh-CN.svg)

*图 6　800 V 下每个开关周期的开关能量随负载电流的变化。*

IGBT 的开关过程顺序相同，但多出两点。关断时它的电流有拖尾，因为储存的电荷需要复合。开通时它还要承担对面二极管的反向恢复电荷。

因此 IGBT 的数据手册直接给出某一参考电压和电流下的能量 $$E_{on}$$ 和 $$E_{off}$$。一阶近似下，它们与电压和电流都成正比。开关损耗等于每周期的能量乘以开关频率。

## 算例

代表性 MOSFET，工况 800 V、22.68 A，栅压从 −4 V 驱动到 18 V，外部电阻 10 Ω，器件内部另有 2 Ω。所有器件参数均为**假设值**。

1. 平台电压 8.12 V，$$Q_{GD}$$ = 29.8 nC，$$Q_{oss}$$ = 162.6 nC，都来自上一课。平台处的栅极电流：(18 − 8.12)/12 = 0.823 A。
2. 开通时间的估算。栅极充电的时间常数为 12 Ω × 1.92 nF = 23.0 ns，由此得到达阈值的延迟 8.5 ns，以及升到平台的电流上升时间 9.9 ns。电压下降需要 29.8 nC/0.823 A = 36.2 ns。
3. 开通能量的估算：½ × 800 × 22.68 × 46.1 ns = 418.2 μJ，再加上 $$Q_{oss}V_{dc}$$ = 130.0 μJ。按未舍入的数值相加，共 548.3 μJ。
4. 电路模型得到的开通能量为 440.7 μJ。电流峰值 38.7 A；高出负载电流的 16.0 A 用来给上管位置的输出电容充电。
5. 关断：电压上升 29.5 ns，电流下降 13.3 ns，估算为 388.0 μJ。电路模型为 129.3 μJ，电压峰值 855 V。
6. 在这个电流下，一个开关周期消耗 569.9 μJ。一个开关位置只在基波周期的一半时间里硬开关；按正弦电流取平均，10.05 kHz 下它的开关损耗为 1.92 W。
7. 代表性 IGBT 在 600 V、40 A 下为 2.4 mJ 和 1.6 mJ，换算到这里是每周期 3.02 mJ，为 MOSFET 的 5.3 倍，对应 9.67 W。

模型中的电压变化率，开通为 29.1 V/ns，关断为 30.4 V/ns。以上是模型计算结果，不是测量值，所用器件不对应任何产品；模型不含反向恢复，也不含共源电感。

## 动手试试

```sh
python labs/power-electronics/device_switching.py
python labs/power-electronics/device_switching.py --r-g 20
python labs/power-electronics/device_switching.py --current 5 --no-average
```

脚本只需要 Python，并检查每次动作的能量平衡。装有 AIPE Electrical Design 时，它会把重叠损耗公式与该软件包对照；否则报告这一部分被跳过。先预测：5 A 时，哪个边沿的损耗更大？

## 自测

1. 开通过程中电流上升期间，漏极电压为什么保持在直流母线电压？
2. $$Q_{GD}$$ = 40 nC，驱动电压 15 V，平台电压 6 V，栅极总电阻 9 Ω。估算电压下降时间。
3. 两个相同的器件 $$Q_{oss}$$ = 100 nC，在 100 kHz 下开关 400 V。容性开通损耗的功率是多少？
4. 双脉冲测试对器件端子上的电压乘电流做积分。它给出的关断损耗等于沟道的实际损耗吗？
5. 栅极电阻加倍，容性开通损耗怎么变？

<details><summary>答案</summary>

1. 续流二极管仍承担一部分负载电流，所以它还在导通，把开关节点钳在母线上。只有沟道接过全部电流之后，它才能阻断。
2. 栅极电流 (15 − 6)/9 = 1 A，所以 40 nC/1 A = 40 ns。
3. 100 nC × 400 V = 每周期 40 μJ，乘以 100 kHz：4 W。
4. 不等。关断时它把储存在器件输出电容里的能量也算了进去，而这部分能量当时并没有损耗。它在下一次开通时才损耗掉，而那时端子测量又漏掉了它；在一个完整周期内，两个误差相互抵消。
5. 不变。$$Q_{oss}V_{dc}$$ 里既没有时间也没有电阻。变大的只是重叠部分。

</details>

## AIPE 中的应用

AIPE Electrical Design 中有一个 Buck 级的一阶损耗函数 [`aipe_electrical.analysis.losses`](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/src/aipe_electrical/analysis/losses.py)，用的就是本课的直线重叠公式；实验脚本把自己算出的重叠损耗与它对照。[AIPE Semiconductor Database](https://github.com/AIPE-Labs/AIPE-Semiconductor-Database/tree/v3.6.0) 根据器件记录计算一个开关位置的导通损耗和开关损耗，凡是记录支撑不了的量，一律报告为缺口。目前还没有 AIPE 工具像本实验这样从器件电容计算开关波形。

AIPE 网站上的[《双脉冲测试》](https://aipel.co.uk/zh/resources/blog/double-pulse-testing/)介绍了这些能量是怎样测量的。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- N. Mohan, T. M. Undeland, W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 第 3 版, Wiley, 2003：MOSFET 与 IGBT 的开关特性。
- R. W. Erickson, D. Maksimović, *Fundamentals of Power Electronics*, 第 3 版, Springer, 2020：开关损耗。
- B. J. Baliga, *Fundamentals of Power Semiconductor Devices*, 第 2 版, Springer, 2019。
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[读懂功率器件的数据手册](reading-a-power-device-datasheet.zh-CN.md)。下一模块：[栅极驱动必须做到什么](../practical-design/gate-drive-requirements.zh-CN.md)。
