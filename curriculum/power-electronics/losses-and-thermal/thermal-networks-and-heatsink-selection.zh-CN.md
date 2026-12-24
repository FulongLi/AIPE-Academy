# 热网络与散热器选型

> 模块：`pe.thermal` · 热管理，第 1 课（共 3 课）· 难度：本科 · 建议用时：45 分钟 · 实验：`labs/power-electronics/thermal_chain.py`

损耗以热的形式离开器件，热量走的路径决定了结温有多高。本课把这条路径当作电路来读，并选出散热器。

## 学完能做什么

- 由一串热阻计算结温、壳温和散热器温度。
- 正确处理多只器件共用一个散热器的情况。
- 选出能把结温保持在上限以内的最大散热器热阻。

## 核心图

![沿散热路径的四个温度：结 120.3 °C、壳 115.2 °C、散热器 112.7 °C、环境 40 °C，都低于 150 °C 的设计上限和 175 °C 的器件上限](../../../assets/power-electronics/losses-and-thermal/t3-ladder.zh-CN.svg)

*图 1　额定功率下一只器件沿散热路径的温度。*

## 把热流看作电路

![画成电路的散热路径：损耗是源，结到壳、壳到散热器、散热器到环境三个热阻串联，环境温度是参考点](../../../assets/power-electronics/losses-and-thermal/t3-analogy.zh-CN.svg)

*图 2　一只器件单独用一个散热器时的散热路径，画成电路。*

稳态下，路径上某一段两端的温差与流过它的热量成正比，$$\Delta T = R_{th}\,P$$。热阻 $$R_{th}$$ 的单位是 K/W，它的作用相当于电阻，串联的热阻相加：

$$
T_j = T_a + P\,(R_{th(j-c)} + R_{th(c-s)} + R_{th(s-a)})
$$

结到壳的热阻属于器件，写在数据手册里。壳到散热器是接触界面，散热器到环境则是散热器连同它的气流。

## 多只器件共用一个散热器

![一排六只器件，各有自己的路径通到同一个 112.7 °C 的散热器，散热器再经一个 1.2 K/W 的热阻通到环境](../../../assets/power-electronics/losses-and-thermal/t3-shared-sink.zh-CN.svg)

*图 3　逆变器的六只器件装在同一个散热器上。*

逆变器的六只器件装在同一个散热器上。散热器带走的是它们损耗的总和，它的温度对所有器件是共同的：

$$
T_s = T_a + R_{th(s-a)} \sum_k P_k
$$

每个结再比散热器高出“自身损耗乘以自身两个热阻”。把散热器热阻只对一只器件的损耗来算，是这里最常见的错误：六只相同的器件，它要算六倍。

## 选择散热器

![结温与散热器热阻：一条直线，在 1.69 K/W 处到达 150 °C 的设计上限；选定的 1.2 K/W 对应 120.3 °C](../../../assets/power-electronics/losses-and-thermal/t3-sink-selection.zh-CN.svg)

*图 4　结温与散热器到环境的热阻。*

设计是倒着算的。结温上限、环境温度和损耗是已知的，未知的是在 $$N$$ 只相同器件的情况下仍能守住上限的最大散热器热阻：

$$
R_{th(s-a)} \le \frac{T_{j,max} - T_a - P\,(R_{th(j-c)} + R_{th(c-s)})}{N\,P}
$$

把设计上限定得低于器件的绝对上限，是为计算中没有考虑的因素留出余地：器件之间分配不均、界面老化、散热器上的热点。产品目录中的热阻只对给定的风量成立；自然对流时，只对给定的温升成立。

## 接触界面

![两根堆叠的温升条：散热器上 72.7 K，绝缘垫上 2.5 K 或硅脂上 1.0 K，壳到结 5.0 K](../../../assets/power-electronics/losses-and-thermal/t3-interface.zh-CN.svg)

*图 5　温升出现在哪里：用绝缘垫时，以及只涂硅脂时。*

在壳与散热器之间，热量要穿过一个薄层：导热硅脂，或者在外壳带电时用的绝缘垫。在本设计中它影响不大，因为 91 % 的温升落在散热器上。

如果一个又大、冷却又好的散热器配一个小封装，情况就不同了。这时结到壳的热阻和界面占主导，再好的散热器也弥补不了。

## 环境温度是设计的一部分

![结温与环境温度：一条斜率为 1 的直线，环境 40 °C 时结温 120.3 °C，环境 69.7 °C 时到达 150 °C 的设计上限](../../../assets/power-electronics/losses-and-thermal/t3-ambient.zh-CN.svg)

*图 6　损耗相同时的结温与环境温度。*

只要损耗不变，环境温度每升高 1 K，结温也升高 1 K。这里的环境指机箱内流到散热器的空气，而不是房间。因此，额定值总是在给定环境温度下的额定值。

## 算例

六只代表性器件装在同一个散热器上，每只损耗 10.10 W，即[损耗估算](conduction-and-switching-loss-estimation.zh-CN.md)一课中 150 °C 时的损耗。各热阻和 40 °C 的环境温度均为**假设值**。

1. 散热器：40 °C + 1.2 K/W × 60.6 W = 112.7 °C。
2. 壳：再高 0.25 K/W × 10.10 W = 2.5 K，为 115.2 °C。结：再高 0.5 K/W × 10.10 W = 5.0 K，为 120.3 °C。
3. 从一只器件看：0.5 + 0.25 + 6 × 1.2 = 7.95 K/W，40 °C + 7.95 K/W × 10.10 W = 120.3 °C。
4. 结温 150 °C 对应的最大散热器热阻：(150 − 40 − 10.10 × 0.75)/(6 × 10.10) = 1.69 K/W。对应器件上限 175 °C：1.95 K/W。选定的 1.2 K/W 距设计上限还有 29.7 K。
5. 不用绝缘垫、只涂硅脂（0.10 K/W）：结温低 1.5 K，为 118.8 °C。
6. 环境温度：到 69.7 °C 时到达设计上限。
7. 换成便宜一些的 1.8 K/W 散热器：结温将达到 156.6 °C，比设计上限高 6.6 K。

以上是采用假设参数的模型计算结果，不是测量值。计算只考虑稳态，不含散热器内的热扩散，也没有其他散热途径。损耗按 150 °C 取值，而实际结温更低，[电热迭代](electro-thermal-iteration.zh-CN.md)一课会修正这一点。

## 动手试试

```sh
python labs/power-electronics/thermal_chain.py
python labs/power-electronics/thermal_chain.py --r-sa 1.8
python labs/power-electronics/thermal_chain.py --t-ambient 60 --r-cs 0.1
```

脚本只需要 Python；如果安装了可选的 AIPE 工具，它还会把自己算出的结温与工具的结果相比较。先预测：换成 1.8 K/W 后，散热器温度升高多少？

## 自测

1. 一只器件损耗 20 W。结到壳 0.8 K/W，壳到散热器 0.2 K/W，散热器到环境 2.0 K/W，环境温度 30 °C。结温是多少？
2. 四只这样的器件共用这个散热器。现在结温是多少？
3. 对这四只器件，要把结温保持在 125 °C，散热器热阻最大是多少？
4. 损耗不变，环境温度从 30 °C 升到 50 °C。结温怎么变？
5. 在第 2 题中，应该先改进哪一个热阻？为什么？

<details><summary>答案</summary>

1. 30 °C + 20 W × 3.0 K/W = 90 °C。
2. 散热器：30 °C + 2.0 K/W × 80 W = 190 °C。结：再高 20 W × 1.0 K/W，为 210 °C。远远过热。
3. (125 − 30 − 20 × 1.0)/(4 × 20) = 0.94 K/W。
4. 同样升高 20 K。
5. 散热器。80 W 流过 2.0 K/W，占 180 K 温升中的 160 K；器件和界面合起来只占 20 K。

</details>

## AIPE 中的应用

[AIPE Thermal Design](https://github.com/AIPE-Labs/AIPE-Thermal-Design/blob/v0.3.2/docs/models.md) 可以对任意数量的开关位置和共用散热器计算这样的网络。安装该工具后，实验把同样的六只器件和热阻交给它，并同时打印两个结温；两者在舍入误差范围内一致。

该工具还能由几何尺寸和风量估算平板翅片散热器的热阻，而本课把这个热阻当作已知数。那些结果是带有适用范围说明的经验关联式估算，不是流场仿真，也不是测量值。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- N. Mohan, T. M. Undeland, W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 第 3 版, Wiley, 2003：元件温度控制与散热器一章。
- J. G. Kassakian, D. J. Perreault, G. C. Verghese, M. F. Schlecht, *Principles of Power Electronics*, 第 2 版, Cambridge University Press, 2023：热建模与散热一章。
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一模块：[损耗预算与效率曲线](loss-breakdown-and-efficiency-curves.zh-CN.md)。下一课：[瞬态热设计](transient-thermal-design.zh-CN.md)。
