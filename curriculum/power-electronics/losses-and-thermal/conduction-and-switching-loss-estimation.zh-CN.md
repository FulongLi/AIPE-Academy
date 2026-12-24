# 导通损耗与开关损耗的估算

> 模块：`pe.losses` · 开关损耗与效率，第 1 课（共 2 课）· 难度：本科 · 建议用时：45 分钟 · 实验：`labs/power-electronics/loss_position.py`

开关位置在导通时有损耗，每开关一次也有损耗。本课把前面几课得到的器件参数换算成瓦数。

## 学完能做什么

- 由相电流和工作温度下的导通电阻计算一个开关位置的导通损耗。
- 把随电流变化的开关能量在一个正弦周期内取平均。
- 说明损耗随结温和开关频率如何变化。

## 核心图

![一个开关位置在一个输出电流周期内的损耗：导通损耗与开关损耗相加，在电流峰值附近达到 34 W，周期平均值为 10.1 W](../../../assets/power-electronics/losses-and-thermal/t1-loss-over-period.zh-CN.svg)

*图 1　10 kW 逆变器的一个开关位置在一个相电流周期内的损耗。*

## 导通：电阻乘以电流的平方

![一个周期内：相电流的平方、该位置的占空比，以及两者的乘积，乘积的平均值是峰值电流平方的四分之一](../../../assets/power-electronics/losses-and-thermal/t1-conduction.zh-CN.svg)

*图 2　电流的平方、上管位置的占空比，以及两者的乘积。*

一个位置导通时，它的沟道承载相电流 $$i = \hat{I}\sin\theta$$，两个方向都可以，其中 $$\theta$$ 是该电流周期内的角度。导通的时间比例是调制给定的占空比 $$d$$。在一个周期内取平均，$$d\,i^2$$ 等于峰值平方的四分之一，所以

$$
P_{cond} = R_{DS(on)}(T_j)\,\frac{\hat{I}^2}{4}
$$

调制比以及桥臂电压与电流之间的相位角都消掉了：桥臂的一个位置不承载的部分由另一个位置承载，平均下来各占一半。带门槛电压的器件，即 IGBT 或二极管，还需要平均电流，见[器件电流](../ac-dc-and-dc-ac/inverter-device-and-dc-link-currents.zh-CN.md)一课。

## 开关能量随电流增长

![每个开关周期的开关能量随开关电流的变化：电路模型的若干个点和一条贴近它们的拟合曲线，曲线从 106 μJ 起，在 22.7 A 处达到 878 μJ](../../../assets/power-electronics/losses-and-thermal/t1-energy-fit.zh-CN.svg)

*图 3　一次开通加一次关断的能量随开关电流的变化。*

每个开关周期要付出一次开通和一次关断的能量。这个能量在[开关行为](../devices-and-components/conduction-and-switching-behaviour.zh-CN.md)一课中由电路模型得到，它随开关时刻的电流增大，而且不从零开始：即使没有电流，输出电容也要充放电。

用三个系数来描述，足以用来求平均：

$$
E_{sw}(i) = e_0 + e_1\,i + e_2\,i^2
$$

这组系数是拟合的结果，只对一个直流母线电压、一组栅极电阻和一个温度成立。数据手册用曲线给出同样的信息。

## 在正弦周期内取平均

![一个位置的开关损耗在一个周期内的变化：半个周期内随电流变化，峰值处为 8.8 W，另外半个周期为零；平均值为 2.85 W](../../../assets/power-electronics/losses-and-thermal/t1-averaging.zh-CN.svg)

*图 4　一个相电流周期内开关频率与开关能量的乘积。*

一个位置只在电流沿其正向流动的半个基波周期内换流。另外半个周期的硬开关由桥臂的另一个位置完成。一个基波周期内的平均能量乘以开关频率，就是

$$
P_{sw} = f_{sw}\left(\frac{e_0}{2} + \frac{e_1\hat{I}}{\pi} + \frac{e_2\hat{I}^2}{4}\right)
$$

因子 1/2、$$1/\pi$$ 和 1/4 分别是 1、$$\sin\theta$$ 和 $$\sin^2\theta$$ 只计入换流的那半个周期时的平均值。这条规则在轻载时不成立：电流低于额定值的十分之一左右时，负载电流已不足以在死区内完成开关节点的充放电，两个位置都是硬开关。

## 温度

![一个位置的导通损耗、开关损耗和总损耗随结温的变化：总损耗从 25 °C 时的 8.06 W 升到 150 °C 时的 10.11 W](../../../assets/power-electronics/losses-and-thermal/t1-temperature.zh-CN.svg)

*图 5　额定电流下一个位置的损耗随结温的变化。*

代表性 MOSFET 的导通电阻从 25 °C 到 150 °C 增大到 1.4 倍，导通损耗随之增大。它的开关能量在模型中几乎不变。因此，谈损耗必须同时说明温度。

最贴近实际的做法，是取器件实际达到的温度，下一个模块的最后一课会求出它。在此之前，损耗按 150 °C 取值，这是低于器件允许的 175 °C 的设计上限。

## 开关频率

![一个位置的损耗随开关频率的变化：导通损耗不变，开关损耗成正比上升，两者在 25.4 kHz 处相等](../../../assets/power-electronics/losses-and-thermal/t1-frequency.zh-CN.svg)

*图 6　一个位置的损耗随开关频率的变化。*

导通损耗与开关频率无关，开关损耗和死区损耗都与它成正比。开关损耗与导通损耗相等时的频率是一个有用的参考点。

## 算例

10 kW 逆变器的一个开关位置：800 V，峰值 22.68 A，10.05 kHz，栅极电阻 17.3 Ω 和 17.7 Ω，死区 150 ns。器件参数为**假设值**。

1. 150 °C 时的导通损耗：56.0 mΩ × 22.68²/4 = 56.0 mΩ × 128.6 A² = 7.20 W。25 °C 时导通电阻为 40.0 mΩ：5.14 W。器件电流一课把电流纹波也算在内，该位置的电流是 11.35 A 而不是 11.34 A，得到 5.2 W。
2. 150 °C 时的开关能量，由电路模型在正弦电流的九个电流值上拟合：$$e_0$$ = 106.3 μJ，$$e_1$$ = 24.09 μJ/A，$$e_2$$ = 0.438 μJ/A²。峰值电流下每个开关周期 0.878 mJ。拟合是为求平均而做的；几乎没有电流时，电路模型给出 130 μJ，高于 $$e_0$$。
3. 开关损耗：10.05 kHz × (106.3/2 + 24.09 × 22.68/π + 0.438 × 128.6) μJ = 0.53 W + 1.75 W + 0.57 W = 2.85 W，与[栅极驱动](../practical-design/gate-drive-requirements.zh-CN.md)一课直接对电路模型取平均得到的数值相同。
4. 死区期间由体二极管（3.0 V + 30 mΩ）代替沟道导通，增加 $$t_d f_{sw}\,(V_{F0}\,2\hat{I}/\pi + (r_F - R_{DS(on)})\,\hat{I}^2/2)$$ = 0.06 W。150 °C 时合计 10.105 W；25 °C 时为 8.06 W，两者相差 1.25 倍。
5. 150 °C 时的占比：导通 71 %，开关 28 %。电流峰值稍前，该位置损耗 34.0 W，是平均值的 3.4 倍。
6. 开关频率每提高 1 kHz，损耗增加 0.29 W（含死区损耗）。开关损耗在 25.4 kHz 时等于导通损耗；20 kHz 时该位置损耗 12.98 W。

以上是模型计算结果，不是测量值；所用器件不对应任何产品。模型不含反向恢复，开关能量只对 800 V 成立；电流纹波没有计入，计入的话会增加 0.02 W。

## 动手试试

```sh
python labs/power-electronics/loss_position.py
python labs/power-electronics/loss_position.py --t-j 25
python labs/power-electronics/loss_position.py --f-sw 20000 --no-chain
```

脚本只需要 Python。如果安装了 `requirements-labs.txt` 中可选的 AIPE 工具，它还会用这些工具计算同一个工作点；没有安装时，它会说明跳过了什么。先预测：20 kHz 时，损耗的三个部分中哪些会变？

## 自测

1. 一只 MOSFET 在工作温度下的导通电阻为 25 mΩ，在逆变器桥臂中承载峰值 40 A 的正弦相电流。一个位置的导通损耗是多少？
2. 开关能量为 100 μJ + 20 μJ/A × $$i$$，峰值电流 30 A，开关频率 20 kHz。一个位置的开关损耗是多少？
3. 为什么用 MOSFET 的开关位置，导通损耗公式里不出现调制比？
4. 一个位置在 25 °C 时导通损耗 6 W、开关损耗 3 W。导通电阻到 150 °C 时翻倍，开关能量不变。150 °C 时总损耗是多少？
5. 8 kHz 时一个位置的导通损耗为 8 W，开关损耗为 2 W。开关频率多高时两者相等？

<details><summary>答案</summary>

1. 0.025 Ω × 40²/4 = 10 W。
2. 20 kHz × (100/2 + 20 × 30/π) μJ = 20 kHz × 241 μJ = 4.8 W。
3. 沟道可以双向导通，所以桥臂的两个位置共同分担电流。占空比从一个位置拿走的，正好给了另一个位置，一个周期下来各承担一半。
4. 12 W + 3 W = 15 W。
5. 开关损耗与频率成正比：2 W × 4 = 8 W，即 32 kHz。

</details>

## AIPE 中的应用

[AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/component-stress.md) 计算每个开关位置的电流，[AIPE Semiconductor Database](https://github.com/AIPE-Labs/AIPE-Semiconductor-Database/blob/v3.6.0/docs/loss-evaluation.md) 再针对数据库中已收录的器件把电流换算成导通损耗和开关损耗。两者都安装时，实验会用它们计算同一个工作点，器件为 Wolfspeed C3M0040120K（记录 `wolfspeed_c3m0040120k`，数据库标签 v3.6.0）：25 °C 时导通 5.11 W、开关 4.01 W，150 °C 时为 8.19 W 和 5.16 W。

这些数值由工具根据厂商仿真模型的数据表计算得到，并按厂商给出的公式换算到这里的栅极电阻，工具把这一步标为近似。它们不是测量值，而且属于另一只器件，两组数不能互相验证。该记录没有反向恢复能量，结果中这一项标明为未评估。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- N. Mohan, T. M. Undeland, W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 第 3 版, Wiley, 2003：功率器件的开关特性与损耗。
- R. W. Erickson, D. Maksimović, *Fundamentals of Power Electronics*, 第 3 版, Springer, 2020：开关的实现与开关损耗。
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一模块：[死区、米勒误导通与保护](../practical-design/dead-time-miller-turn-on-and-protection.zh-CN.md)。下一课：[损耗预算与效率曲线](loss-breakdown-and-efficiency-curves.zh-CN.md)。
