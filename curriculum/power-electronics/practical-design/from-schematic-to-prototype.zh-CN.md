# 从原理图到样机：首次上电计划

> 模块：`pe.practical` · 工程实践设计，第 1 课（共 6 课） · 难度：本科 · 建议用时：45 分钟 · 实验：`labs/power-electronics/practice_bring_up.py`

样机第一次上电就加满电压，等于用电路能储存的全部能量同时检验所有环节。本课把首次上电分成若干步，并在每一步之前写下应当看到什么、什么情况下停止试验。

## 学完能做什么

- 把变换器的首次上电排成若干阶段，每个阶段只新增一样东西。
- 把某一步的期望观测写成带容差带的数值，并写出停止条件。
- 说出某一步发生故障时能释放多少能量，以及温度要等多久才能读数。

## 核心图

![跨越十一步的两条阶梯线：阶段 2 和阶段 3 中直流母线电压从 48 伏升到 800 伏，功率保持为零；阶段 4 中功率分四步升到 10 千瓦；电压各步旁标出的储能从约半焦耳增加到约 150 焦耳](../../../assets/power-electronics/prototype-and-measurement/p1-staircase.zh-CN.svg)

*图 1　前面各模块中 10 kW 逆变器的上电计划：先升电压，后升功率；这是由模型得出的计划。*

阶段 0 不通电：检查极性、短路和元件值。阶段 1 只接通辅助电源，这里假设为 24 V。此时每个栅极都应在 +18 V 与 −4 V 之间摆动，死区为 150 ns，辅助电源的电流应为 0.36 A。

阶段 2 加上特低电压等级的直流母线电压，阶段 3 把它升高，阶段 4 升功率。每一步只新增一样东西，出现意外时原因只有一个。

AIPE 没有实验室。本课是为进实验室做准备，不能代替实验室，也不能代替实验室的安全培训。各步的取值都是**假设值**；什么算安全，由适用的安全规范和实验室自己的规定决定。

## 上电之前先写下期望值

![六个直流母线电压下的期望电源电流位于涂色的容差带之内，带的上方是限流值虚线；电流在 48 伏时为 65 毫安，在 400 伏附近降到最小，800 伏时为 24 毫安](../../../assets/power-electronics/prototype-and-measurement/p1-expectation.zh-CN.svg)

*图 2　阶段 2 和阶段 3 的期望电源电流、容差带和限流值；模型结果。*

读数只有对照事先写下的数才有意义。每项观测有三个值：期望值、容差带，以及使这一步终止的限值。

在阶段 2 和阶段 3，三个相电感的远端接在一起，逆变桥使峰值 5.67 A（额定电流的四分之一）的试验电流在其中环流。没有功率送出，直流电源只提供损耗 $$P_{loss}$$（W），在直流母线电压 $$V_{dc}$$（V）下它的电流为

$$
I_{supply} = \frac{P_{loss}}{V_{dc}}
$$

损耗取自[损耗课程](../losses-and-thermal/loss-breakdown-and-efficiency-curves.zh-CN.md)。48 V 时损耗主要是导通损耗，电源应输出 65 mA；800 V 时只有 24 mA。读数落在容差带之外就停止试验，把偏差解释清楚再走下一步。

## 从故障释放能量小的地方开始

![对数坐标上储能随直流母线电压上升的直线，线上标出六个电压台阶；48 伏的台阶略高于 0.49 焦耳处的虚线，即单个器件短路时能耐受的能量；800 伏的台阶约为它的三百倍](../../../assets/power-electronics/prototype-and-measurement/p1-energy.zh-CN.svg)

*图 3　各电压台阶上直流母线的储能；在 AIPE 网站上可以切换台阶。*

首次上电时，还没有任何保护被证明有效。故障能释放的，就是电路里存着的。电容为 $$C$$（F）的直流母线在电压 $$V_{dc}$$ 下储存的能量为

$$
E = \tfrac{1}{2}\,C\,V_{dc}^{2}
$$

电容假设为 470 μF，48 V 时储能为 0.54 J，与器件在全电压下 3 μs 短路耐受时间内吸收的 0.49 J 相当（见[保护一课](dead-time-miller-turn-on-and-protection.zh-CN.md)）。800 V 时母线储能 150.4 J，是前者的 278 倍。

电容放空之后，由电源向故障点供电。把限流值设在容差带上方不远处，48 V 时这个功率就被限制在 4.7 W。

## 过冲取决于电流

![两种直流母线电压下关断过冲与被关断电流的关系：800 伏时从四分之一额定电流下的约 6 伏增加到额定电流下的约 42 伏；48 伏时分别约为 12 伏和 37 伏](../../../assets/power-electronics/prototype-and-measurement/p1-overshoot.zh-CN.svg)

*图 4　最低电压和全电压下，关断过冲与被关断电流的关系；模型结果。*

开关关断时，下降的电流在回路电感 $$L_\sigma$$（H）上感应出电压，叠加在直流母线电压之上：

$$
\Delta v = L_\sigma\,\frac{\mathrm{d}i}{\mathrm{d}t}
$$

它主要取决于被关断的电流，受电压的影响小得多：通以额定电流时，模型给出 48 V 下 37.1 V、800 V 下 41.6 V。在试验电流下两者相差较大，分别为 12.3 V 和 5.8 V。

因此布局可以及早评判。由于 48 V 足以在电感中驱动出额定电流，器件承受的只有 85.1 V。800 V 下同样的电流给出 841.6 V，假设的限值为 960 V。

## 读温度之前要等

![三十分钟内散热器温度和结温随四级功率台阶上升；每级末尾的圆点是读数，最后一级升功率后一分钟处另有一个圆点，远低于稳定值；150 摄氏度处的虚线是设计上限，在两条曲线之上](../../../assets/power-electronics/prototype-and-measurement/p1-wait.zh-CN.svg)

*图 5　阶段 4 各功率台阶上的散热器温度与结温；模型结果。*

功率阶跃之后，散热器以时间常数 $$\tau$$ 从原来的温度 $$T_0$$ 走向新的温度 $$T_\infty$$；[热设计课程](../losses-and-thermal/transient-thermal-design.zh-CN.md)的实验程序中假设它为 150 s：

$$
T(t) = T_\infty - (T_\infty - T_0)\,e^{-t/\tau}
$$

读得太早，读数偏低。实验室温度假设为 25 °C 时，升到满功率后一分钟，散热器显示 71.1 °C；它最终稳定在 88.8 °C。计划等待 449 s，直到阶跃只剩二十分之一尚未完成。

结温由散热器温度和损耗估算：满功率稳定后为 95.5 °C，低于 150 °C 的设计上限。设计课程按 40 °C 的环境温度计算，得到 113.2 °C。

## 算例

计划的阶段 2：直流母线 48 V，470 μF，试验电流环流。各步取值、容差带和限流值均为**假设值**，不取自任何标准。

1. 储能：½ × 470 μF × (48 V)² = 0.54 J，与单个器件能耐受的 0.49 J 相当。
2. 峰值 5.67 A 时的损耗：3.1 W，几乎全是导通损耗和绕组电阻损耗。
3. 期望电源电流：3.1 W / 48 V = 65 mA。
4. 上下各 20 % 的容差带：52 mA 至 78 mA。限流值取期望值的 1.5 倍：98 mA。
5. 关断时器件两端的期望峰值：48 V + 12.3 V = 60.3 V。
6. 电源进入限流、某个电流超出容差带、或峰值高于期望值时，停止试验。

这些是有待测量确认的模型结果，不是测量值。

## 动手试试

```sh
python labs/power-electronics/practice_bring_up.py
python labs/power-electronics/practice_bring_up.py --test-current 0.5
python labs/power-electronics/practice_bring_up.py --c-link 1e-3
python labs/power-electronics/practice_bring_up.py --v-start 24
```

脚本只需要 Python。它在 `cross_check` 中把开关损耗与损耗课程的拟合结果对比，并说明跳过了什么：没有 AIPE 工具计算这些期望值，也没有做过任何测量。先预测：试验电流加倍，48 V 下的期望电源电流是加倍，还是更多？

## 自测

1. 1 mF 的直流母线充电到 600 V，储存多少能量？
2. 某一步的期望电源电流为 40 mA，容差带为上下各 20 %，限流值为期望值的 1.5 倍。电源显示 52 mA。接下来怎么办？
3. 换流回路电感为 30 nH，电流以 2 A/ns 下降。直流母线为 600 V 时器件承受的峰值是多少？
4. 散热器的时间常数为 200 s。要等多久阶跃才只剩二十分之一？100 s 后能看到阶跃的多少？
5. 图 2 中，为什么 48 V 下的期望电源电流比 400 V 下大？

<details><summary>答案</summary>

1. ½ × 0.001 F × (600 V)² = 180 J。
2. 容差带为 32 mA 至 48 mA，限流值为 60 mA。电源没有进入限流，但读数在容差带之外：停止试验，把偏差解释清楚再走下一步。
3. 30 nH × 2 A/ns = 60 V 的过冲，所以是 660 V。
4. 200 s × ln 20 = 599 s，约十分钟。100 s 后散热器完成了阶跃的 1 − e^(−0.5) = 39 %。
5. 电流相同，导通损耗和绕组损耗也就相同，而低电压下它们占主导。电源在较低的电压下提供这份损耗，所以需要更大的电流；随电压增大的开关损耗和磁芯损耗在 400 V 时还很小。

</details>

## AIPE 中的应用

没有任何 AIPE 工具编写上电计划，也没有哪个工具给硬件上过电。计划中的电流可以取自 [AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/three-phase-inverter.md)，温度可以取自 [AIPE Thermal Design](https://github.com/AIPE-Labs/AIPE-Thermal-Design/blob/v0.3.2/docs/models.md)。

[AIPE Workflows](https://github.com/AIPE-Labs/AIPE-Workflows/blob/v0.5.1/README.md) 中的实验关口和硬件关口一直是“未运行”，因为没有任何测量。小型变换器首次检查的顺序，见 [Buck 变换器一文](https://aipel.co.uk/zh/resources/blog/buck-converter-from-zero-to-everything/)。

## 参考资料

延伸阅读；以下内容均未在本课中转载。书目信息尚未在线核实。

- N. Mohan, T. M. Undeland and W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 第 3 版, Wiley, 2003：关于变换器实际设计考虑的部分。

本课不是安全或合规指导。上一课：[dq 坐标系与电流环](../ac-dc-and-dc-ac/dq-frame-and-current-loop.zh-CN.md)。下一课：[电流与电压检测](current-and-voltage-sensing.zh-CN.md)，之后是[开关波形的探测](probing-switching-waveforms.zh-CN.md)和[效率与损耗的测量](measuring-efficiency-and-loss.zh-CN.md)。
