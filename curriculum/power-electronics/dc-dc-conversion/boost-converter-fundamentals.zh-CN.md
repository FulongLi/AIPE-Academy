# Boost 变换器：从低电压得到高电压

> 模块：`pe.boost` · Boost 与 Buck-Boost 变换器，第 1 课 · 难度：本科 · 建议用时：45 分钟 · 实验：`labs/power-electronics/boost_converter.py`

12 V 的电源无法直接向 24 V 的负载送电流，但一只电感、一只开关和一只二极管就能做到。代价出在输出端：输出得到的是脉冲电流。本课说明这是怎么来的。

## 学完能做什么

- 用伏秒平衡推导 Boost 变换器的电压变换比，用电荷平衡求出电感电流。
- 计算电感电流纹波和输出电压纹波，以及开关和二极管必须承受的电压和电流。
- 说明为什么这里的输出电容比 Buck 变换器的负担更重，以及轻载时会发生什么。

## 核心图

![一个电路：电压源接到电感；从电感的另一端向下经一只晶体管接到公共地线，向右经一只二极管接到电容和负载](../../../assets/power-electronics/dc-dc-steady-state/b1-circuit.zh-CN.svg)

*图 1　Boost 变换器：把电源接在低压端口、上面的位置换成二极管的开关单元。*

这就是[开关单元](switching-cells-and-steady-state-balance.zh-CN.md)，只是从低压一侧来看。受控的是下面的开关，从这里起 $$D$$ 表示它的占空比。

## 开关储能，二极管送能

![上面是电感电压：半个周期为 +12 V，另外半个周期为 −12 V，两块面积相等。下面是围绕 2.5 A 的小三角波电感电流](../../../assets/power-electronics/dc-dc-steady-state/b1-duty.zh-CN.svg)

*图 2　占空比 50 % 时的电感电压和电感电流。在 AIPE 网站上可以改变占空比。*

开关导通时，开关节点电位为零，电源电压 $$V_{in}$$ 全部加在电感上。电感电流上升，负载只由电容供电。开关关断后，电感电流只能走二极管：它顶着 $$V_{out} - V_{in}$$ 流向输出端，并逐渐下降。

稳态时，电感电压的两块面积在一个周期 $$T$$ 内相互抵消：

$$
V_{in}\,D\,T = (V_{out} - V_{in})\,(1 - D)\,T
$$

$$
\Rightarrow\quad V_{out} = \frac{V_{in}}{1 - D}
$$

只看导通区间，就得到电流纹波的峰峰值：

$$
\Delta i_L = \frac{V_{in}\,D\,T}{L}
$$

## 没有上限的变比，以及它的代价

![一条曲线，占空比为零时等于 1，占空比 0.5 时等于 2，之后越来越陡；下方的虚直线是 Buck 变换器](../../../assets/power-electronics/dc-dc-steady-state/b1-ratio.zh-CN.svg)

*图 3　理想 Boost 变换器的变比随其开关占空比的变化；虚线是 Buck 变换器，横轴是它自己那只开关的占空比。*

开关始终不导通时，输出等于输入；从公式看，$$D$$ 趋近于一时输出可以无限升高。功率却不会跟着升高。二极管在占周期 $$1 - D$$ 的时间里承载电感电流，而电容的电荷平衡要求二极管电流的平均值等于负载电流：

$$
I_L = \frac{I_{out}}{1 - D}
$$

所以变比高，就意味着电感电流和电源电流都大。在实际元件中，这个电流引起的损耗给变比设了上限，[讲等效电路的那一课](steady-state-equivalent-circuit-and-efficiency.zh-CN.md)已经为这个开关单元求出了它。

## 输出端得到的是脉冲

![上面是二极管电流：半个周期为零，随后是约 2.5 A 的脉冲，虚线是负载电流。下面是输出电压，起落几十毫伏](../../../assets/power-electronics/dc-dc-steady-state/b1-pulses.zh-CN.svg)

*图 4　二极管电流和输出电压纹波。*

在 Buck 变换器里，电感在输出侧，电容只承受纹波那个小三角波。这里电感在输入侧：电源电流是平滑的，输出端得到的却是被斩波的二极管电流。开关导通时，全部负载电流都由电容提供。只要电感电流始终高于负载电流，输出电压一降一升的幅度就是

$$
\Delta v_{out} = \frac{I_{out}\,D\,T}{C}
$$

电容承载的是二极管电流与负载电流之差。占空比为 0.5 时，它的电流有效值和负载电流本身一样大，占空比更高时还要更大。选电容时起决定作用的往往是这个电流，而不是纹波电压。

## 开关和二极管要承受什么

![上面是开关和二极管的电压：两个在零和 24 V 之间交替的矩形波。下面是它们的电流：两者轮流承载一段电感电流](../../../assets/power-electronics/dc-dc-steady-state/b1-stress.zh-CN.svg)

*图 5　开关和二极管各自的端电压和电流。*

开关导通时开关节点电位为零，二极管导通时它等于 $$V_{out}$$。所以在连续导通时，两者中不导通的那一只承受的就是输出电压。两者轮流承载全部电感电流，因此峰值电流都是 $$I_L + \Delta i_L/2$$。

平均电流方面，开关为 $$D\,I_L$$，二极管为 $$(1 - D)\,I_L$$，也就是负载电流。两只器件都要按输出电压和输入电流来选：这是变换器里较高的电压和较大的电流。

## 轻载：电流断续

![三条三角形的电感电流：一条位于 2.5 A 附近，一条在每个周期结束时刚好降到零，一条提前降到零并保持为零](../../../assets/power-electronics/dc-dc-steady-state/b1-boundary.zh-CN.svg)

*图 6　占空比相同时三种负载下的电感电流。*

二极管只能单向导通。当电感电流的平均值小于 $$\Delta i_L/2$$ 时，电流在周期结束前就降到零并停在那里，这叫断续导通。此时平衡关系有三个区间，输出电压高于 $$V_{in}/(1 - D)$$，并且随负载变化。

完全空载时，每个导通区间仍然向电容送入能量，电压会一直上升，直到有元件损坏。所以 Boost 变换器绝不能在没有负载的情况下以固定占空比运行。

## 算例

把开关单元当作 Boost 级：输入 12 V，占空比 0.5，开关频率 100 kHz，电感 150 μH，电容 100 μF，负载 19.2 Ω。

1. 输出：12 V/(1 − 0.5) = 24 V，所以负载电流为 1.25 A。
2. 电感电流：1.25 A/(1 − 0.5) = 2.5 A。这就是从电源取出的电流。
3. 电感电流纹波：12 V × 5 μs/150 μH = 0.4 A。开关和二极管的峰值电流为 2.7 A，各自承受 24 V。
4. 输出电压纹波：1.25 A × 5 μs/100 μF = 62.5 mV。
5. 电容电流有效值：1.25 A。同一个单元当作 Buck 级时，电容电流有效值只有 0.12 A。
6. 在这个占空比下，负载电阻超过 240 Ω 时进入断续导通。负载为 500 Ω 时输出为 31.2 V。

以上是对理想元件的计算，不是测量值。

## 动手试试

```sh
python labs/power-electronics/boost_converter.py
python labs/power-electronics/boost_converter.py --duty 0.75
python labs/power-electronics/boost_converter.py --load 500 --no-simulation
```

脚本只需要 Python。它用开关单元的实验和开关电路的周期稳态解来检查自己，后者不用任何平衡关系。装有 AIPE Electrical Design 时，它还会让该工具给出这一级的电感量和电容量；没有安装时，它会说明跳过了哪一部分。

先预测：负载不变、占空比为 0.75 时，电感电流是占空比 0.5 时的两倍，还是更多？

## 自测

1. 一个 Boost 变换器输入 5 V，占空比 0.6。输出电压是多少？
2. 它输出 0.4 A。电感电流的平均值是多少？
3. 电感 47 μH，开关频率 500 kHz。电感电流纹波是多少？
4. 输出电容为 22 μF。输出电压纹波是多少？
5. 让开关一直关断。输出电压是多少？变换器能把负载和电源断开吗？

<details><summary>答案</summary>

1. 5 V/(1 − 0.6) = 12.5 V。
2. 0.4 A/(1 − 0.6) = 1 A。
3. $$T$$ = 2 μs，所以开关导通 1.2 μs：5 V × 1.2 μs/47 μH = 0.13 A。
4. 0.4 A × 1.2 μs/22 μF = 22 mV。
5. 输出等于电源电压 5 V 减去二极管压降：电感和二极管构成了从电源到负载的直通路径。变换器无法把负载断开，输出短路时也无法限制电流；这需要另加一只开关或熔断器。

</details>

## AIPE 中的应用

[AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/models.md) 可以为连续导通的 Boost 级计算参数：给定两个纹波，它返回电感量和电容量。按发布标签安装后对这一级运行，它返回的正是算例中的 150 μH 和 100 μF。它假设元件理想，不处理断续导通，也不给出电容电流的有效值。

AIPE 网站上的 [Boost 升压变换器：从零开始的完整指南](https://aipel.co.uk/zh/resources/blog/boost-converter-from-zero-to-everything/) 把同一个 12 V 升 24 V 的变换器从需求一直讲到控制环路和样机。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- R. W. Erickson, D. Maksimović, *Fundamentals of Power Electronics*, 第 3 版, Springer, 2020：变换器稳态分析和断续导通模式各章。
- J. G. Kassakian, D. J. Perreault, G. C. Verghese, M. F. Schlecht, *Principles of Power Electronics*, 第 2 版, Cambridge University Press, 2023：DC-DC 变换器各章。
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

本课建立在 [Buck converter fundamentals](buck-converter-fundamentals.md)（英文）之上。上一课：[功率变换器中的电容](../devices-and-components/capacitors-in-power-converters.zh-CN.md)。下一课：[Buck-Boost 变换器基础](buck-boost-converter-fundamentals.zh-CN.md)。AIPE 网站上的文章：[Boost 升压变换器：从零开始的完整指南](https://aipel.co.uk/zh/resources/blog/boost-converter-from-zero-to-everything/)。
