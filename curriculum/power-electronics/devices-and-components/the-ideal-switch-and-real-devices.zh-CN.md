# 理想开关与逼近它的实际器件

> 模块：`pe.devices` · 功率半导体器件，第 1 课（共 3 课）· 难度：本科 · 建议用时：40 分钟 · 实验：`labs/power-electronics/device_quadrants.py`

变换器的电路图上画的都是开关，而每个开关最终都要用真实的半导体器件来实现。本课说明一个开关位置对器件提出什么要求，以及哪些器件能够满足。

## 学完能做什么

- 从电路中看出一个开关位置要承载哪些方向的电流、阻断哪些极性的电压。
- 选出能覆盖这些象限的器件组合。
- 比较 MOSFET 与 IGBT 的通态损耗，并留有裕量地选定阻断电压。

## 核心图

![五个小的电流-电压平面：二极管、晶体管、带反并联二极管的晶体管、逆阻型开关和双向开关，各自标出能承载的电流方向和能阻断的电压极性](../../../assets/power-electronics/devices-and-gate-driving/d1-arrangements.zh-CN.svg)

*图 1　五种器件组合。蓝色：导通时承载的电流；橙色：关断时阻断的电压。方向以处在同一位置的晶体管为准。在 AIPE 网站上可以逐个选出每种组合。*

## 只有两种状态，没有中间状态

![电流-电压平面：导通状态位于电流轴上，关断状态位于电压轴上，中间的阴影区内电压与电流同时存在](../../../assets/power-electronics/devices-and-gate-driving/d1-ideal-switch.zh-CN.svg)

*图 2　开关的两种状态，画在其电流 $$i$$ 与电压 $$v$$ 的平面上。*

理想开关要么导通，有电流而没有电压；要么关断，有电压而没有电流。两种状态下功率 $$p = v\,i$$ 都是零。用开关搭成的变换器之所以能够高效，原因就在这里。

实际器件可以很接近理想情况。本模块的例子是一台 10 kW 三相逆变器的一个开关位置：直流母线 800 V，相电流峰值 22.7 A，开关频率 10 kHz。

导通时，开关承载 22.7 A，压降 0.9 V，损耗 21 W。如果在 800 V 的满电压下承载同样的电流，就是 18 kW。器件只在每次开关动作的几十纳秒内经过这个区域，这是第 3 课的内容。

## 每个位置要求特定的象限

![变换器中的五个开关位置，各自需要处理的电流方向和电压极性，以及满足要求的最简器件组合](../../../assets/power-electronics/devices-and-gate-driving/d1-positions.zh-CN.svg)

*图 3　五个位置各自的要求。方向以放在该位置上的晶体管为准。*

分别看一个位置的两种状态。导通时，它流过由外电路决定的电流，可能只有一个方向，也可能两个方向都有。关断时，它阻断电路加在它两端的电压，可能只有一种极性，也可能两种都有。

一个电流方向和一种电压极性的组合，就是图 2 中的一个象限。Buck 变换器的开关管只需要一个象限；它的续流位置也只需要一个象限，而且连栅极都不需要：用二极管即可。

逆变器桥臂的每个位置要承载两个方向的相电流，但阻断的电压极性始终不变。这需要两个象限：在晶体管两端并联一个导通方向相反的二极管，即反并联二极管。MOSFET 的结构里本来就有一个，称为体二极管。

## 电阻，还是门槛电压

![通态压降随电流的变化：MOSFET 冷态和热态各一条过原点的直线，IGBT 的直线从 1 V 出发，在 38 A 处与热态 MOSFET 的直线相交](../../../assets/power-electronics/devices-and-gate-driving/d1-on-state.zh-CN.svg)

*图 4　两种代表性器件的通态压降。*

没有哪种实际器件能真正落在图 2 的电流轴上。MOSFET 导通时相当于一个电阻 $$R_{DS(on)}$$，它随温度升高而增大。IGBT 和二极管一样，要先越过门槛电压 $$V_0$$ 才有电流，之后还有一个不大的斜率电阻 $$r$$：

$$
v_{MOSFET} = R_{DS(on)}\,i, \qquad v_{IGBT} = V_0 + r\,i
$$

在两条直线交点以下的电流范围内，MOSFET 的损耗更小；在交点以上，IGBT 更小：

$$
I_x = \frac{V_0}{R_{DS(on)} - r}
$$

MOSFET 还能通过沟道反向导通，电阻不变。IGBT 做不到，反向电流只能由它的二极管承担，而二极管自己也有门槛电压。

## 阻断电压要留裕量

![四根水平条：直流母线 800 V，关断时的峰值 855 V，设计上限 960 V，阻断电压 1200 V](../../../assets/power-electronics/devices-and-gate-driving/d1-voltage-margin.zh-CN.svg)

*图 5　逆变器一个开关位置上的各电压。*

阻断电压是一次也不能越过的极限。一个位置承受的不只是直流母线电压：每次关断都会叠加一个过冲，母线电压本身也有波动。

常见的做法是让峰值不超过额定值的约 80 %。对 800 V 母线，这就要选 1200 V 等级的器件，这里只用到额定值的 67 %。

## 各类器件的适用范围

![对数坐标上的矩形，横轴为开关频率，纵轴为阻断电压，分别表示硅 MOSFET、硅 IGBT、碳化硅 MOSFET 和氮化镓晶体管，并标出 10 kW 逆变器](../../../assets/power-electronics/devices-and-gate-driving/d1-device-classes.zh-CN.svg)

*图 6　各类商用器件主要分布的范围：用作定位参考，并非极限。*

硅 MOSFET 用于低压、高频场合，它的导通电阻随额定电压升高而急剧增大。硅 IGBT 能在高压下承载大电流，但开关慢。碳化硅 MOSFET 把 MOSFET 的特性带到了 IGBT 的电压等级，氮化镓晶体管则在 650 V 及以下把频率推得更高。

例子中的逆变器使用 1200 V 器件、开关频率 10 kHz，正处在 IGBT 与碳化硅 MOSFET 重叠的区域。两者之间如何选择，取决于损耗和成本，而不是能不能实现。

## 算例

半桥桥臂的一个开关位置：它阻断 800 V 的直流母线电压，承载峰值 22.68 A 的正弦负载电流，电流有正有负。两种器件都是代表性器件，参数为**假设值**：MOSFET 在 150 °C 时为 56 mΩ；IGBT 为 1.0 V + 30 mΩ。

1. 象限：电流有正有负，阻断的电压只有一种极性。需要晶体管加反并联二极管。
2. 电压：在 1200 V 器件上加 800 V。关断时的电压尖峰必须低于 960 V，即额定值的 80 %。
3. 热态下电流峰值处的压降：MOSFET 为 1.27 V，IGBT 为 1.68 V。
4. 热态的交点电流：1.0 V/(56 − 30) mΩ = 38.5 A。这个桥臂的电流始终低于它，所以 MOSFET 的压降一直更小。
5. 热态的平均导通损耗，MOSFET 在两个电流方向上都由栅极开通。这时该位置的电流有效值为 $$\hat I/2$$ = 11.34 A（逆变器模块中推导），损耗为 56 mΩ × 11.34² = 7.20 W。
6. IGBT 与其二极管按电流方向分担同样的电流，分担比例要到逆变器模块才推导；按那里的比例，实验脚本得到两者合计 11.26 W。

以上是模型计算结果，不是测量值；所用器件不对应任何产品。

## 动手试试

```sh
python labs/power-electronics/device_quadrants.py
python labs/power-electronics/device_quadrants.py --cell buck-rectifier
python labs/power-electronics/device_quadrants.py --current 60
```

脚本只需要 Python。先预测：60 A、150 °C 时，两种器件中哪一个压降更低？

## 自测

1. 某个位置只承载一个方向的电流，但要阻断两种极性的电压。这是几个象限？用什么器件？
2. 为什么 Buck 变换器的续流位置可以用二极管，而逆变器桥臂的位置不行？
3. 一个 MOSFET 热态电阻为 25 mΩ，一个 IGBT 为 0.9 V + 15 mΩ。电流多大时两者压降相等？
4. 直流母线 600 V，关断过冲 60 V：按 80 % 的做法，650 V 的器件可以用吗？
5. 把算例中的 MOSFET 换成两只并联。相对同一个 IGBT，交点电流怎么变？

<details><summary>答案</summary>

1. 两个象限。晶体管串联二极管，或逆阻型器件。
2. Buck 变换器中流过该位置的电流从不反向，而且只要开关管关断它就导通，所以不需要栅极。逆变器桥臂中电流两个方向都有，该位置何时导通必须由栅极信号决定，而不能由电流方向决定。
3. 0.9/(0.025 − 0.015) = 90 A。
4. 不可以。峰值 660 V 已经超过额定值本身；650 V 的 80 % 只有 520 V。需要更高的电压等级。
5. 热态电阻减半为 28 mΩ，低于 IGBT 的斜率电阻 30 mΩ。两条直线不再相交：并联后的 MOSFET 在任何电流下压降都更低。

</details>

## AIPE 中的应用

[AIPE Semiconductor Database](https://github.com/AIPE-Labs/AIPE-Semiconductor-Database/tree/v3.6.0) 可以为一个开关位置筛选器件：它根据该位置的电应力和库中的器件记录计算损耗，并把并联器件的数量作为搜索变量。本模块没有使用它的记录，而是用一个代表性器件。

[AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/component-stress.md) 提供电应力：每个开关位置阻断的电压，以及它承载电流的平均值、有效值和峰值。AIPE 网站上的[《静态电气表征》](https://aipel.co.uk/zh/resources/blog/static-electrical-characterisation/)介绍了实际器件的通态曲线和阻断曲线是怎样测量的。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- R. W. Erickson, D. Maksimović, *Fundamentals of Power Electronics*, 第 3 版, Springer, 2020：开关实现一章。
- N. Mohan, T. M. Undeland, W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 第 3 版, Wiley, 2003：功率半导体开关概述。
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

这个开关位置所在的逆变器，在后面的[三相逆变器与调制](../ac-dc-and-dc-ac/two-level-inverter-switching-states.zh-CN.md)模块中搭建。上一课：[稳态等效电路：计入损耗的变比](../dc-dc-conversion/steady-state-equivalent-circuit-and-efficiency.zh-CN.md)。下一课：[读懂功率器件的数据手册](reading-a-power-device-datasheet.zh-CN.md)。
