# 安全工作区

> 模块：`pe.devices` · 功率半导体器件，第 6 课 · 难度：本科 · 建议用时：45 分钟 · 实验：`labs/power-electronics/device_soa.py`

额定电压和额定电流并不能说明器件能否同时承受两者。安全工作区可以：它是一张图，标出器件能承受哪些电压与电流的组合，以及能承受多久。

## 学完能做什么

- 说出安全工作区图的四条界限，以及每一条的来历。
- 由热阻抗和壳温求出器件在单个脉冲中允许耗散的功率。
- 对照安全工作区校核一个脉冲和一次开关过程走过的路径。

## 核心图

![电压和电流双对数坐标上的一块封闭区域：左边是一条上升的直线，上边是一条水平线，右边是一条竖线，它们之间有四条下降的直线，分别对应不同的脉冲长度](../../../assets/power-electronics/devices-inside/a4-area.zh-CN.svg)

*图 1　壳温 25 °C 时代表性 MOSFET 的安全工作区；模型曲线。*

这块区域由四条界限围成。左边，器件两端的电压不可能低于导通电阻上的压降。上边是最大脉冲电流，右边是额定电压。

它们之间是功率界限，而且每一种脉冲长度对应一条不同的线。

## 为什么短脉冲可以更大

![双对数坐标上的一条曲线，随脉冲长度上升，在 0.5 K/W 处变平，上面有三个标记点](../../../assets/power-electronics/devices-inside/a4-impedance.zh-CN.svg)

*图 2　结到壳的热阻抗随单个脉冲长度的变化。*

功率使结发热，而结温不得超过上限 $$T_{j,max}$$。连续工作时，热量要走完到壳的整条路径，对应的是热阻。短脉冲期间，热量只来得及到达芯片及其紧邻的部分，被它们的热容吸收。

热阻抗 $$Z_{th}(t_p)$$ 描述的就是这一点：长度为 $$t_p$$ 的脉冲结束时，每瓦功率引起的温升。壳温为 $$T_c$$ 时，脉冲允许的功率为

$$
P_{max}(t_p) = \frac{T_{j,max} - T_c}{Z_{th}(t_p)}
$$

在双对数坐标上，恒定功率 $$v\,i$$ 是一条下降的直线，脉冲越短，这条线越靠外。

## 壳温高，区域就缩小

![安全工作区及其两条功率界限，还有一个代表 400 V、5 A 脉冲的标记点，它刚好位于 1 毫秒界限之内](../../../assets/power-electronics/devices-inside/a4-derating.zh-CN.svg)

*图 3　壳温 25 °C 时的安全工作区，以及 400 V、5 A、持续 1 ms 的脉冲。在 AIPE 网站上可以改变壳温。*

数据手册上的安全工作区是按室温壳温和单个脉冲画的。在变换器里，壳是热的。

留给温升的余量 $$T_{j,max} - T_c$$ 变小，每一条功率界限都按比例向内移。在印出来的图上安全的脉冲，对实际工作中的器件可能远在区域之外。

## 平面上的一次开关过程

![安全工作区上有两条路径，从左边的导通状态通到右边的关断状态；开通路径在负载电流之上鼓起，两条路径都远在连续功率界限之外](../../../assets/power-electronics/devices-inside/a4-edges.zh-CN.svg)

*图 4　逆变器桥臂的开通和关断路径（电路模型），叠画在安全工作区上。*

硬开关过程中，器件同时承受全部电压、承载全部电流，[讲开关过程的那一课](conduction-and-switching-behaviour.zh-CN.md)已经讲过。它在平面上走过的路径远在连续界限之外。这是允许的，因为整个过程在几十纳秒内结束，前提是路径保持在额定电压和最大脉冲电流之内。

限制反复开关的不是这张图，而是开关的平均损耗，它像连续功率一样使结发热。

## 校核一个脉冲

![结温在 1 毫秒的脉冲期间先陡后缓地上升，结束时略低于一条虚线表示的上限，随后回落](../../../assets/power-electronics/devices-inside/a4-heating.zh-CN.svg)

*图 5　图 3 中的脉冲期间及之后的结温。*

通过器件给电容充电时，或者发生故障时，器件会在一个脉冲里同时承受电压和电流。脉冲功率 $$P$$ 使结温在脉冲结束时升到

$$
T_j = T_c + P\,Z_{th}(t_p)
$$

只要它低于上限，这个脉冲就在安全工作区之内。

只按温度画出的图并不是全部真相。高电压下，同时承受电压和电流的 MOSFET 各元胞之间电流分配不均，厂家给出的界限在那里可能更低。短路耐受时间和雪崩能量是另外的额定值。

## 算例

本模块的代表性 MOSFET，结温上限 175 °C。它的参数和热路径都是假设的，不代表任何产品。

1. 壳温 25 °C，连续工作：300 W。
2. 1 ms 的脉冲：热阻抗为 0.069 K/W，允许 2171 W。
3. 待校核的脉冲：400 V、5 A、持续 1 ms，即 2000 W。它使结温升高 138 K，达到 163.2 °C：在安全区内。
4. 同样的脉冲，壳温为 100 °C：只允许 1086 W，结温将达到 238 °C：超出安全区。
5. 逆变器桥臂的开通过程瞬时达到 25.8 kW，持续 70 ns。它保持在额定电压之下，也在 100 A 的最大脉冲电流之下。

以上是由假设的热网络得到的模型曲线，不是任何产品的安全工作区图，也不是测量值。对于远短于 100 μs 的脉冲，这个网络给不出可靠的结果。

## 动手试试

```sh
python labs/power-electronics/device_soa.py
python labs/power-electronics/device_soa.py --case-temperature 100
python labs/power-electronics/device_soa.py --pulse-duration 1e-2 --pulse-current 1.5
```

脚本只需要 Python，不使用任何 AIPE 工具。器件取自器件各课，热路径取自热设计各课；脚本还用逐步计算核对脉冲结束时的温度。

先预测：壳温 25 °C，脉冲持续 10 ms 而不是 1 ms。2000 W 还允许吗？

## 自测

1. 一只器件的结温上限为 150 °C，结到壳的热阻为 0.6 K/W，壳温 75 °C。它可以连续耗散多大功率？
2. 在 50 V 下这对应多大的电流？
3. 它对 1 ms 脉冲的热阻抗为 0.075 K/W。这样的脉冲允许多大功率？
4. 一个 300 V、4 A 的脉冲持续 1 ms。结温最终是多少？这个脉冲在安全工作区之内吗？
5. 为什么开关过程的路径可以越出连续工作区？

<details><summary>答案</summary>

1. (150 − 75) K/(0.6 K/W) = 125 W。
2. 125 W/50 V = 2.5 A。
3. (150 − 75) K/(0.075 K/W) = 1000 W。
4. 1200 W × 0.075 K/W = 90 K，所以结温最终为 165 °C。它高于上限：这个脉冲在安全工作区之外。
5. 连续界限假设功率一直持续到整条热路径达到平衡。一次开关过程只有几十纳秒，它的能量被芯片的热容吸收。对反复开关来说，起作用的是平均功率。

</details>

## AIPE 中的应用

[AIPE Thermal Design](https://github.com/AIPE-Labs/AIPE-Thermal-Design/blob/v0.3.2/docs/models.md) 可以由损耗曲线和 Foster 或 Cauer 热阻抗计算结温；[瞬态热设计](../losses-and-thermal/transient-thermal-design.zh-CN.md)一课用它计算逆变器的周期性损耗。目前没有哪个 AIPE 工具绘制安全工作区，或对照它校核脉冲。本课的实验采用同一个热网络，不依赖任何 AIPE 工具。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- N. Mohan, T. M. Undeland, W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 第 3 版, Wiley, 2003：各类器件的安全工作区。
- B. J. Baliga, *Fundamentals of Power Semiconductor Devices*, 第 2 版, Springer, 2019：功率 MOSFET 和绝缘栅双极晶体管各章。
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[功率 MOSFET 与 IGBT 的内部结构](mosfet-and-igbt-structure.zh-CN.md)。下一课：[功率变换器中的电容](capacitors-in-power-converters.zh-CN.md)。
