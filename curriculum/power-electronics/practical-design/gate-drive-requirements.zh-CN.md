# 栅极驱动必须做到什么

> 模块：`pe.gate-driving` · 栅极驱动与保护，第 1 课（共 3 课）· 难度：本科 · 建议用时：45 分钟 · 实验：`labs/power-electronics/gate_drive_sizing.py`

逻辑信号开关不了功率器件：栅极需要电荷，要快速送进去，也要快速抽出来。本课确定驱动器的规格，并选取决定开关速度的栅极电阻。

## 学完能做什么

- 由栅极电荷计算驱动功率和栅极峰值电流。
- 按要求的电压变化率分别选择开通和关断的栅极电阻。
- 说明边沿放慢后开关损耗付出多少代价，过冲又得到多少好处。

## 核心图

![栅极回路：驱动器在 +18 V 与 −4 V 之间切换，开通支路和关断支路各有一个电阻和一个二极管，器件内部是内部栅极电阻和栅极电容](../../../assets/power-electronics/devices-and-gate-driving/d4-gate-loop.zh-CN.svg)

*图 1　开通和关断各用一个电阻的栅极回路。*

## 栅极是一个电容

![对数坐标上栅极驱动功率随开关频率的变化：一条直线，经过 10 kHz 的 17 mW 和 100 kHz 的 171 mW](../../../assets/power-electronics/devices-and-gate-driving/d4-drive-power.zh-CN.svg)

*图 2　代表性 MOSFET 的驱动功率随开关频率的变化。*

每个开关周期，驱动器把栅极电荷 $$Q_G$$ 送进栅极，再把它抽出来。这些电荷由驱动电源提供，经过的电压差为栅压摆幅 $$\Delta V_G$$，所以电源提供的功率为

$$
P_{drive} = Q_G\,\Delta V_G\,f_{sw}
$$

这些功率全部在栅极回路的电阻上变成热。公式里没有栅极电阻：它只决定热量在外部电阻、器件和驱动器之间如何分配。

## 峰值电流

![开通过程中栅极电流随时间的变化：先跳到 1.83 A，随后衰减，漏极电压下降期间保持在约 0.7 A，最后衰减到零](../../../assets/power-electronics/devices-and-gate-driving/d4-gate-current.zh-CN.svg)

*图 3　外部电阻 10 Ω 时一次开通的栅极电流，由电路模型算出。*

驱动器翻转的瞬间，全部摆幅都加在栅极电阻上。驱动器必须能输出这个峰值电流：

$$
I_{G,peak} = \frac{\Delta V_G}{R_{G,ext} + R_{G,int}}
$$

电源的平均电流很小，只有 $$Q_G f_{sw}$$，所以峰值电流由紧贴驱动器放置的电容提供。驱动器的电流能力如果低于这个峰值，开关就会比电阻预示的更慢。

## 电阻决定变化率

![开通和关断的电压变化率随外部栅极电阻的变化，从 2 Ω 时的约 60 V/ns 降到 47 Ω 时的约 8 V/ns，并标出要求的 20 V/ns](../../../assets/power-electronics/devices-and-gate-driving/d4-slope-vs-rg.zh-CN.svg)

*图 4　漏极电压变化率（10 % 到 90 %）随外部栅极电阻的变化。*

讲[开关行为](../devices-and-components/conduction-and-switching-behaviour.zh-CN.md)的那一课已经说明：漏极电压在栅压停留于平台（即米勒平台）时变化，快慢取决于栅极电流给 $$C_{GD}$$ 充电的速度。栅极电阻越大，平台电流越小，边沿越慢。

要求的变化率 $$\mathrm{d}v/\mathrm{d}t$$ 是设计输入。限制它的有电机绕组的绝缘、电磁干扰，以及栅极驱动自身的隔离能承受多少，后者是下一课的内容。

初值可以由 $$t_{fv} \approx Q_{GD}/I_G$$ 得到。最终值要在实际电路上确定，本课则在电路模型上确定，而且它只对某一个电流和某一个温度成立。

约 9 Ω 以下，图 4 中开通曲线的读数偏低。电流上升得很快，使电压在真正下降之前就先跌过了 90 % 电平，测得的时间因此变长。

## 速度与损耗的取舍

![开通能量、关断能量及其总和随外部栅极电阻的变化；总和从 2 Ω 的 0.24 mJ 上升到 47 Ω 的 2.1 mJ](../../../assets/power-electronics/devices-and-gate-driving/d4-energy-vs-rg.zh-CN.svg)

*图 5　开关能量随外部栅极电阻的变化。*

同一个电阻也决定开关损耗。边沿越慢，电压和电流同时存在的时间越长。开通能量中的重叠部分与栅极电阻成正比；关断能量从接近零开始，增长得更快。

所以选栅极电阻是一种取舍：在系统能承受的变化率下，取它允许的最低损耗。容性部分 $$Q_{oss}V_{dc}$$ 无论怎么选都不变。

## 过冲与两个电阻

![两种栅极电阻下关断时的漏极电压，都超过 800 V，但都低于 960 V 的设计上限](../../../assets/power-electronics/devices-and-gate-driving/d4-overshoot.zh-CN.svg)

*图 6　5 Ω 时的关断，以及按 20 V/ns 选定电阻后的关断。*

关断时，电流要从换流回路的回路电感 $$L_\sigma$$ 中退出，在漏极电压上叠加 $$L_\sigma\,\mathrm{d}i/\mathrm{d}t$$。峰值必须低于器件的电压上限。在这一点上，缩短回路比加大电阻更有效。

开通和关断很少需要同样的电阻。像图 1 那样用两个电阻各串一个二极管，就能分别设定。本模块最后一课会发现，处于关断状态的开关希望栅极上的电阻很小，这与变化率的限制相矛盾，那里用钳位来解决。

## 算例

10 kW 逆变器中的代表性 MOSFET，栅压在 −4 V 与 18 V 之间驱动，工况 800 V、22.68 A。器件参数为**假设值**，要求的变化率 20 V/ns 也是假设值。

1. 驱动功率：77.7 nC × 22 V = 每周期 1.71 μJ，乘以 10.05 kHz：17.2 mW。电源平均电流为 0.78 mA。
2. 外部 10 Ω、内部 2 Ω 时的峰值电流：22/12 = 1.83 A。平台电压 8.12 V 时，估算的平台电流开通为 0.82 A，关断为 1.01 A。
3. 10 Ω 时，电路模型给出开通 29.1 V/ns、关断 30.4 V/ns：太快。模型中电压下降期间的栅极电流为 0.74 A，低于估算值，因为沟道还要承担对面输出电容的充电电流，平台因此更高。
4. 20 V/ns 的初值：800 V 在 40 ns 内完成，需要 29.8 nC/40 ns = 0.74 A，于是 (18 − 8.12)/0.74 = 13.3 Ω 总电阻，外部 11.3 Ω。
5. 电路模型需要更大的电阻：开通 17.3 Ω，关断 17.7 Ω。电流为十分之一时开通边沿更陡，为 25.6 V/ns；150 °C 时为 21.5 V/ns。
6. 代价：负载电流峰值下每周期的能量从 0.570 mJ 增加到 0.878 mJ，为 1.54 倍。按正弦电流取平均，一个开关位置的开关损耗从 1.92 W 增加到 2.85 W。
7. 选定电阻后的过冲：峰值 842 V，距 960 V 的上限还有 118 V。

以上是模型计算结果，不是测量值；所用器件不对应任何产品。模型不含共源电感，实际中它会使边沿进一步变慢。

## 动手试试

```sh
python labs/power-electronics/gate_drive_sizing.py
python labs/power-electronics/gate_drive_sizing.py --dv-dt 10e9
python labs/power-electronics/gate_drive_sizing.py --f-sw 50000
```

脚本只需要 Python，并且会用选定的电阻再运行一次电路模型加以确认。运行需要几秒钟。先预测：50 kHz 时，哪些结果会变，哪些不变？

## 自测

1. $$Q_G$$ = 120 nC，栅压摆幅 20 V，40 kHz。驱动功率是多少？
2. 同一个栅极经总共 8 Ω 驱动。驱动器必须输出多大的峰值电流？
3. 栅极电阻加倍，驱动功率怎么变？
4. 希望 800 V 的边沿在 40 ns 内完成，$$Q_{GD}$$ = 30 nC。平台处大约需要多大的栅极电流？
5. 回路电感 30 nH，电流以 2 A/ns 下降。由此增加多少过冲？

<details><summary>答案</summary>

1. 120 nC × 20 V × 40 kHz = 96 mW。
2. 20/8 = 2.5 A。
3. 不变。同样的电荷跨过同样的电压；变的只是发热的位置，更多地转移到外部电阻上。
4. 30 nC/40 ns = 0.75 A。
5. 30 nH × 2 A/ns = 60 V。

</details>

## AIPE 中的应用

目前还没有 AIPE 工具负责栅极驱动的参数设计；在 AIPE 的各个仓库中，只有本实验做了这件事。它所用的负载电流和直流母线电压，是 [AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/component-stress.md) 为每个开关位置算出的。AIPE 网站上的[《栅极电荷、非线性电容与动态导通电阻》](https://aipel.co.uk/zh/resources/blog/gate-charge-capacitance-dynamic-resistance/)介绍了栅极电荷是怎样测量的。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- N. Mohan, T. M. Undeland, W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 第 3 版, Wiley, 2003：栅极与基极驱动电路一章。
- R. W. Erickson, D. Maksimović, *Fundamentals of Power Electronics*, 第 3 版, Springer, 2020：开关损耗与栅极驱动。
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一模块：[MOSFET 与 IGBT 的导通和开关行为](../devices-and-components/conduction-and-switching-behaviour.zh-CN.md)。下一课：[上管驱动、自举与隔离](high-side-driving-and-isolation.zh-CN.md)。
