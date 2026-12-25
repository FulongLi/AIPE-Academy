# 功率 MOSFET 与 IGBT 的内部结构

> 模块：`pe.devices` · 功率半导体器件，第 5 课 · 难度：本科 · 建议用时：50 分钟 · 实验：`labs/power-electronics/device_structure.py`

数据手册上的各项参数并不是相互独立的。导通电阻、阻断电压、电容、体二极管和拖尾电流，都取决于器件里的同一层是怎样做出来的。

## 学完能做什么

- 针对给定的额定电压，求出硅和碳化硅漂移区的厚度及其电阻。
- 从结构上解释电容为什么随电压下降，体二极管从哪里来。
- 解释 IGBT 为什么导通压降低，关断时却有拖尾电流。

## 核心图

![用分层方式画出的剖面：顶部是源极金属和栅极，下面是两个带小块 n+ 区的 p 阱，再往下是较厚的 n− 漂移区、n+ 衬底和底部的漏极金属；箭头表示电子在栅极下方流过后向下流动](../../../assets/power-electronics/devices-inside/s4-cell.zh-CN.svg)

*图 1　垂直型功率 MOSFET 的一个元胞；示意图，未按比例。*

一块芯片上并联着成千上万个这样的元胞。栅极开通时，氧化层下面的一条薄沟道把 n+ 源区和漂移区连通，电子一直向下流到漏极。

栅极关断时，p 体区和漂移区之间的结承担阻断。这个结同时也是一只从源极到漏极的二极管，也就是体二极管。

## 电场与厚度

![面积相同的两个电场三角形：硅的又矮又长，碳化硅的又高又短](../../../assets/power-electronics/devices-inside/s4-field.zh-CN.svg)

*图 2　1200 V 时硅和碳化硅漂移区内的电场。*

器件阻断时，漂移区里的载流子被抽空，区内的电场随深度沿直线下降。阻断电压就是这个三角形的面积。材料在击穿之前能承受的电场有一个临界值 $$E_c$$，所以厚度为 $$W$$ 的漂移区最多能阻断

$$
V_B = \tfrac12\,E_c\,W
$$

硅能承受约 0.3 MV/cm，碳化硅约 2.5 MV/cm。同样的电压下，碳化硅的这一层薄得多，而且掺杂浓度还可以更高，因为其中的电场可以降得更陡。

## 电阻按平方增长

![双对数坐标上两条平行上升的直线，硅比碳化硅高出两个数量级以上，两条线在 1200 V 处各有一个标记点](../../../assets/power-electronics/devices-inside/s4-resistance.zh-CN.svg)

*图 3　漂移区的电阻与面积之积随额定电压的变化，标出了 1200 V 的点。在 AIPE 网站上可以改变额定电压。*

导通时，电流穿过的是同一层。这一层越厚、掺杂越轻，阻断能力越强，导电却越差，两种影响相乘。设材料的介电常数为 $$\varepsilon$$，电子迁移率为 $$\mu_n$$，电阻与芯片面积之积为

$$
R_{on}\,A = \frac{4\,V_B^2}{\varepsilon\,\mu_n\,E_c^3}
$$

分母里是临界电场的立方，这正是碳化硅在高压 MOSFET 中取代硅的原因。要得到一定的导通电阻，就得付出芯片面积，而芯片面积决定了成本和电容。

掺杂越轻，临界电场本身也略有下降，所以实际器件的电阻增长得比平方还快一些。超结 MOSFET 和场截止型 IGBT 用别的方式安排电场，不受这个简单三角形的限制。实验中硅和碳化硅的迁移率分别取 1350 和 950 cm²/(V·s)，相对介电常数分别取 11.7 和 9.7。

## 会缩小的电容

![上面是随电压平方根增大的耗尽层宽度；下面是单位面积电容，先急剧下降，然后缓慢下降](../../../assets/power-electronics/devices-inside/s4-capacitance.zh-CN.svg)

*图 4　碳化硅漂移区的耗尽层宽度和单位面积电容。*

漂移区中被抽空的部分叫耗尽层，它就是漏极和源极之间那只电容的介质。它的宽度 $$W_d$$ 随电压 $$v$$ 的平方根增大，所以单位面积电容随之下降：

$$
\frac{C}{A} = \frac{\varepsilon}{W_d(v)}, \qquad W_d(v) = W\sqrt{v/V_B}
$$

这就是[数据手册一课](reading-a-power-device-datasheet.zh-CN.md)里那条下降的曲线。它也说明了为什么存储的电荷和能量必须按整条曲线来计算。

## IGBT：被载流子淹没的漂移区

![同样的剖面，底部的 n+ 衬底换成了 p+ 层；除了电子箭头之外，还有箭头从这一层向上指向漂移区](../../../assets/power-electronics/devices-inside/s4-igbt.zh-CN.svg)

*图 5　IGBT 的一个元胞；示意图，未按比例。*

IGBT 具有 MOSFET 的栅极结构，但底层是 p+ 而不是 n+。器件导通时，这一层向漂移区注入空穴。于是漂移区里的载流子远多于掺杂所能提供的数量，电阻大幅下降。

代价是电流路径上多了一个结：导通电压有一个约一伏的拐点，[本模块第一课](the-ideal-switch-and-real-devices.zh-CN.md)已经讲过。它也没有体二极管，所以要另外反并联一只二极管。

## 拖尾

![关断时的电流：虚线降到零并保持为零，实线先迅速降到几安，然后缓慢衰减，缓慢衰减部分下面的面积画了阴影](../../../assets/power-electronics/devices-inside/s4-tail.zh-CN.svg)

*图 6　MOSFET 和 IGBT 关断时的电流。*

栅极关断后，沟道立刻停止提供电子。存储在漂移区里的空穴还在：一部分随着电压上升被扫出，其余的靠复合或经集电极慢慢消失。在它们消失之前一直有拖尾电流流过，而此时器件已经承受全部电压。

拖尾从 $$I_0$$ 开始、以时间常数 $$\tau$$ 衰减时，含有电荷 $$Q_{tail} = I_0\,\tau$$，它在每次关断时消耗

$$
E_{tail} = V_{dc}\,Q_{tail}
$$

所以同样电压等级的 IGBT，所用的开关频率比 MOSFET 低。

## 算例

一个 1200 V 的漂移区，以及本模块那只 40 mΩ 的代表性 MOSFET。材料常数取近似值；IGBT 的拖尾是假设的。这里没有任何产品的数据。

1. 硅：厚度 80 μm，电阻与面积之积为 152.5 mΩ·cm²。
2. 碳化硅：9.6 μm 和 0.452 mΩ·cm²。
3. 要做到 40 mΩ，仅漂移区就需要 3.81 cm² 的硅，芯片大得不现实；用碳化硅只需 1.13 mm²。实际器件的电阻还包括沟道、衬底和封装，所以实际芯片要比这大好几倍。
4. 800 V 下的 IGBT：拖尾从 3.4 A 开始，以 250 ns 的时间常数衰减，含有 0.85 μC 的电荷。
5. 拖尾的能量：800 V × 0.85 μC = 0.68 mJ，而代表性 IGBT 每次关断共损耗 1.21 mJ。

以上是采用近似常数的一维示意，不是器件仿真，也不是测量值。

## 动手试试

```sh
python labs/power-electronics/device_structure.py
python labs/power-electronics/device_structure.py --blocking-voltage 650
python labs/power-electronics/device_structure.py --tail-time 500e-9
```

脚本只需要 Python，不使用任何 AIPE 工具。它检查电场三角形的面积等于阻断电压，并检查耗尽层电容的下降规律与代表性 MOSFET 的电容公式一致。

先预测：漂移区按 650 V 而不是 1200 V 设计。它的电阻与面积之积大约减半，还是远小于一半？

## 自测

1. 按本课的临界电场，阻断 650 V 的碳化硅漂移区有多厚？
2. 从 650 V 到 1200 V，电阻与面积之积增大到多少倍？
3. 一个结电容在 100 V 下测得。到 400 V 时还剩多少？
4. 一只 IGBT 的拖尾从 2 A 开始，以 200 ns 的时间常数衰减，电压 600 V。它消耗多少能量？
5. 为什么 1200 V 的硅开关通常是 IGBT，而碳化硅开关是 MOSFET？

<details><summary>答案</summary>

1. $$W = 2 V_B/E_c$$ = 2 × 650 V/(2.5 MV/cm) = 5.2 μm。
2. $$(1200/650)^2$$ = 3.41。
3. 电压为四倍时耗尽层宽度为两倍，所以电容剩下一半。
4. $$Q_{tail}$$ = 2 A × 200 ns = 0.4 μC，600 V × 0.4 μC = 0.24 mJ。
5. 在 1200 V 下，硅漂移区的电阻太大，做成 MOSFET 需要大得不现实的芯片。像 IGBT 那样向它注入空穴，它就能导电，代价是拐点电压和拖尾。碳化硅的漂移区又薄、掺杂又重，所以 MOSFET 不靠存储电荷就能达到很低的电阻。

</details>

## AIPE 中的应用

[AIPE Semiconductor Database](https://github.com/AIPE-Labs/AIPE-Semiconductor-Database/tree/v3.6.0) 保存的是这种结构在端子上表现出来的量：已收录的 MOSFET 和 IGBT 的导通电阻、电容和开关能量，每一项都带着测试条件。它不对器件内部建模，其他 AIPE 工具也不这样做。本课的实验是帮助理解的示意，不是设计工具。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- B. J. Baliga, *Fundamentals of Power Semiconductor Devices*, 第 2 版, Springer, 2019：击穿电压、功率 MOSFET 和绝缘栅双极晶体管。
- N. Mohan, T. M. Undeland, W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 第 3 版, Wiley, 2003：半导体物理和各类器件的章节。
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[功率二极管与反向恢复](power-diodes-and-reverse-recovery.zh-CN.md)。下一课：[安全工作区](safe-operating-area.zh-CN.md)。
