# 读懂功率器件的数据手册

> 模块：`pe.devices` · 功率半导体器件，第 2 课（共 3 课）· 难度：本科 · 建议用时：45 分钟 · 实验：`labs/power-electronics/device_datasheet.py`

数据手册上有几十个数值，每一个都只在它旁边注明的条件下成立。本课把其中要紧的数值换算成设计真正需要的数值。

## 学完能做什么

- 找到 MOSFET 的通态、电容、电荷和热参数，以及它们各自的测试条件。
- 把这些数值换算到自己的工况：热态电阻，以及自己电压下的电荷和能量。
- 说清首页标称电流的含义，并计算给定损耗下的结温。

## 核心图

![数据手册中的四组数据各用一个方框表示：极限值、通态、开关和热，每组给出代表性器件的一个数值及其测试条件](../../../assets/power-electronics/devices-and-gate-driving/d2-datasheet-map.zh-CN.svg)

*图 1　四组数据。每组下方的黄色一行是它的条件。*

## 热态电阻

![导通电阻随结温的变化：典型值曲线从 25 °C 的 40 mΩ 上升到 150 °C 的 56 mΩ，最大值曲线高 30%](../../../assets/power-electronics/devices-and-gate-driving/d2-r-on-temperature.zh-CN.svg)

*图 2　代表性器件的导通电阻随结温的变化。*

标称的 $$R_{DS(on)}$$ 是 25 °C、满栅压下的典型值。工作中的器件是热的，本例中这时电阻是标称值的 1.4 倍。硅 MOSFET 升得更多，常常达到两倍。

“典型”还意味着有一半器件比它差。设计要用最大值；如果数据手册只给出 25 °C 的最大值，就按同一条曲线折算到高温。

## 随电压减小的电容

![对数坐标上输入电容、输出电容和反向传输电容随漏源电压的变化；输出电容和反向传输电容下降一个数量级以上](../../../assets/power-electronics/devices-and-gate-driving/d2-capacitances.zh-CN.svg)

*图 3　数据手册中随漏源电压变化的三个电容。*

MOSFET 的每两个端子之间都有电容。数据手册把它们组合成三个小信号值，测量时栅极为 0 V：

$$
C_{iss} = C_{GS} + C_{GD}, \qquad C_{oss} = C_{DS} + C_{GD}, \qquad C_{rss} = C_{GD}
$$

电压升高时，器件内部的耗尽区变宽，$$C_{oss}$$ 和 $$C_{rss}$$ 随之急剧下降。因此，表格里在某一个电压下给出的数值，对其他电压几乎没有参考意义。

## 电荷与能量

![两幅图：输出电容的电荷和储能随电压的变化，各与按常数电容算出的结果对比](../../../assets/power-electronics/devices-and-gate-driving/d2-charge-energy.zh-CN.svg)

*图 4　输出电容的电荷与储能，以及把它当作常数得到的结果（虚线）。*

电路真正需要的，是使电压变化到该值所需转移的电荷，以及最后储存的能量。两者都是图 3 中曲线的积分：

$$
Q_{oss} = \int_0^{V} C_{oss}\,\mathrm{d}v, \qquad E_{oss} = \int_0^{V} C_{oss}\,v\,\mathrm{d}v
$$

数据手册常常直接给出这两个量，或者给出两个等效电容：与时间相关的 $$C_{o(tr)} = Q_{oss}/V$$，和与能量相关的 $$C_{o(er)} = 2E_{oss}/V^2$$。两者并不相等，而且都大于该电压下的 $$C_{oss}$$。

## 栅极电荷曲线

![栅极电压随栅极电荷的变化：先上升到平台，在平台上漏极电压发生变化，然后再上升到满栅压](../../../assets/power-electronics/devices-and-gate-driving/d2-gate-charge.zh-CN.svg)

*图 5　代表性器件的栅极电荷曲线，负载电流和漏极电压与算例相同。*

栅极电荷曲线给出恒定电流给栅极充电时栅压的变化，分为三段。$$Q_{GS}$$ 把栅压抬到平台电压，这时沟道刚好能承载负载电流。

在平台上，栅压保持不变，$$Q_{GD}$$ 流入 $$C_{GD}$$，漏极电压在此期间变化。之后栅压继续上升到最终值。总电荷 $$Q_G$$ 就是栅极驱动每次必须提供的电荷，讲[栅极驱动必须做到什么](../practical-design/gate-drive-requirements.zh-CN.md)的那一课将以它为基础。

这条曲线同样依赖测试条件：漏极电压越高，平台越长；电流越大，平台越高。

## 电流额定值的含义

![使结温达到上限的连续电流随壳温的变化：25 °C 时 70 A，100 °C 时 49 A，175 °C 时为零](../../../assets/power-electronics/devices-and-gate-driving/d2-current-rating.zh-CN.svg)

*图 6　连续电流额定值随壳温的变化。*

首页上的连续电流并不单是芯片本身的属性。它指的是：在壳温保持 25 °C 的条件下，其损耗恰好使结温升到上限的那个电流：

$$
I_D = \sqrt{\frac{T_{j,max} - T_c}{R_{th(j\text{-}c)}\,R_{DS(on)}(T_{j,max})}}
$$

式中 $$R_{th(j\text{-}c)}$$ 是结到壳的热阻，$$T_c$$ 是壳温，$$T_{j,max}$$ 是结温上限。没有哪种散热器能把壳温维持在 25 °C，所以在实际的壳温下额定值要低得多。可用的电流还得给开关损耗留出余地。

做设计时把同一个关系反过来用：结温等于壳温加上损耗乘以 $$R_{th(j\text{-}c)}$$。

## 算例

10 kW 逆变器中的代表性 MOSFET，工况为 800 V、22.68 A。器件参数为**假设值**。

1. 导通电阻：25 °C 时典型值 40 mΩ，150 °C 时变为 56.0 mΩ。最大值取典型值的 1.3 倍，设计用值为 72.8 mΩ。
2. 输出电容：0 V 时 2400 pF，800 V 时降到 106.3 pF。
3. 800 V 下的电荷和能量：$$Q_{oss}$$ = 162.6 nC，$$E_{oss}$$ = 45.3 μJ。等效电容分别为 203.2 pF（按电荷）和 141.5 pF（按能量）。若把 106.3 pF 当作常数，只得到 34.0 μJ，少了四分之一。
4. 栅压从 −4 V 到 18 V 的栅极电荷：$$Q_{GS}$$ = 23.2 nC，$$Q_{GD}$$ = 29.8 nC，$$Q_G$$ = 77.7 nC，平台电压 8.12 V。
5. 电流额定值：热阻 0.5 K/W、结温上限 175 °C，壳温 25 °C 时器件可耗散 300 W，按典型电阻计算对应 69.7 A；壳温 100 °C 时为 150 W，对应 49.3 A。按最大电阻计算，两个电流都更低。
6. 实际使用：壳温 100 °C、假设损耗为 12 W 时，结温为 106.0 °C。

以上是模型计算结果，不是测量值；所用器件不对应任何产品。对于真实器件，请打开厂家自己的数据手册，在那里读取同样的数值及其各自的条件。

## 动手试试

```sh
python labs/power-electronics/device_datasheet.py
python labs/power-electronics/device_datasheet.py --v-ds 400
python labs/power-electronics/device_datasheet.py --t-case 80 --loss 20
```

脚本只需要 Python。先预测：电压从 800 V 改为 400 V，$$E_{oss}$$ 是原来的四分之一、不到四分之一，还是超过四分之一？

## 自测

1. 数据手册给出 25 °C 时 30 mΩ，150 °C 时的系数为 1.6。热态下电流有效值 20 A 时的导通损耗是多少？
2. 对随电压下降的电容，为什么 $$C_{o(tr)}$$ 大于 $$C_{o(er)}$$？
3. 某器件结到壳热阻 0.8 K/W，结温上限 150 °C。壳温 90 °C 时它最多能耗散多少功率？
4. 栅极电荷的测试条件是 400 V，而你的电路工作在 800 V。电荷的哪一部分会变大，为什么？
5. 某数据手册标称“100 A”。举出两个理由，说明该器件在变换器里不能连续开关 100 A。

<details><summary>答案</summary>

1. 30 mΩ × 1.6 = 48 mΩ，0.048 × 20² = 19.2 W。
2. 电荷对各个电压一视同仁，能量则偏重高电压，而高电压处电容小。所以按能量得到的平均电容更小。
3. (150 − 90)/0.8 = 75 W。
4. $$Q_{GD}$$：栅漏电容要经历两倍的电压摆幅。但它远没有翻倍，这里只从 22.0 nC 增加到 29.8 nC，因为高压下电容很小。$$Q_{GS}$$ 几乎不变。
5. 这个数值假设壳温为 25 °C，没有散热器做得到；而且它把全部温升裕量都用在导通损耗上，没有给开关损耗留任何余地。

</details>

## AIPE 中的应用

[AIPE Semiconductor Database](https://github.com/AIPE-Labs/AIPE-Semiconductor-Database/tree/v3.6.0) 保存器件记录的方式，正是本课要求读者采用的方式：每个数值都带有单位、工作条件、来源和权利状态。命令 `aipe-devices devices --query` 后接器件型号，即可打印一条记录。

AIPE 网站上的[《栅极电荷、非线性电容与动态导通电阻》](https://aipel.co.uk/zh/resources/blog/gate-charge-capacitance-dynamic-resistance/)和[《稳态热阻测量》](https://aipel.co.uk/zh/resources/blog/steady-state-thermal-resistance/)介绍了这些数值是怎样测量的，以及测得的值为什么依赖测试条件。进入热计算的损耗，来自 [AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/component-stress.md) 为每个开关位置算出的电流。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- B. J. Baliga, *Fundamentals of Power Semiconductor Devices*, 第 2 版, Springer, 2019：器件电容与导通电阻。
- N. Mohan, T. M. Undeland, W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 第 3 版, Wiley, 2003：功率 MOSFET 和热设计的章节。
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[理想开关与逼近它的实际器件](the-ideal-switch-and-real-devices.zh-CN.md)。下一课：[MOSFET 与 IGBT 的导通和开关行为](conduction-and-switching-behaviour.zh-CN.md)。
