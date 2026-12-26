# 电热迭代

> 模块：`pe.thermal` · 热管理，第 3 课（共 3 课）· 难度：本科 · 建议用时：45 分钟 · 实验：`labs/power-electronics/thermal_electro.py`

损耗使结升温，结越热损耗越大。因此损耗计算和热计算必须互相吻合，本课就来做这件事。

## 学完能做什么

- 用迭代求出损耗与散热相一致的工作点。
- 说明按固定温度取损耗在什么情况下够用，以及它偏向哪一边。
- 识别热失控的条件。

## 核心图

![功率随结温的变化：器件的损耗缓慢上升，散热路径带走的功率从 40 °C 起迅速上升，两者相交于 113.2 °C、9.21 W](../../../assets/power-electronics/losses-and-thermal/t5-intersection.zh-CN.svg)

*图 1　一只器件的损耗和散热路径带走的功率随结温的变化。*

## 一个回路

![两个方框首尾相接：损耗模型把电流和温度变成 9.21 W 的损耗，热网络把损耗变成 113.2 °C 的结温，结温再回到损耗模型](../../../assets/power-electronics/losses-and-thermal/t5-loop.zh-CN.svg)

*图 2　电热回路。*

损耗模型需要结温，热网络需要损耗：

$$
P = P_{loss}(T_j), \qquad T_j = T_a + R_{th}\,P
$$

这里的 $$R_{th}$$ 是器件自身每瓦损耗引起的结温升，共用的散热器要按它上面的全部器件来计。两个方程谁也不能先算。工作点是同时满足两者的那一对数值，也就是图 1 中的交点。

## 绕回路迭代

![从 40 °C 出发，绕回路每一圈之后的结温：104.8 °C、111.9 °C、113.0 °C、113.2 °C，逐步逼近 113.2 °C](../../../assets/power-electronics/losses-and-thermal/t5-iteration.zh-CN.svg)

*图 3　从环境温度出发，每一圈之后的结温。在 AIPE 网站上可以改变散热器的热阻。*

最简单的办法是先猜一个温度，算出损耗，再算出温度，如此反复：

$$
T_{k+1} = T_a + R_{th}\,P_{loss}(T_k)
$$

每绕一圈，误差就乘以一次环路增益：

$$
g = R_{th}\,\frac{\mathrm{d}P_{loss}}{\mathrm{d}T_j}
$$

增益远小于 1 时，绕三四圈就够了。

## 固定损耗错在哪里

![用三种算法得到的结温：损耗按 25 °C 取值为 104.1 °C，闭合回路为 113.2 °C，损耗按 150 °C 取值为 120.3 °C](../../../assets/power-electronics/losses-and-thermal/t5-pessimism.zh-CN.svg)

*图 4　按固定损耗和按闭合回路算出的结温。*

前面几课把损耗按 150 °C 的设计上限取值。只要结果低于 150 °C，这样就偏安全，因为实际结温更低、损耗更小；结果高于 150 °C 时则偏低。按 25 °C 取损耗总是偏低，是不安全的。

恰好在上限处，两种算法结果相同。所以，按上限温度下的损耗、针对上限来选的散热器，大小是正确的。

## 热失控

![散热路径的直线，以及一只导通电阻随温度上升很陡的器件的三条损耗曲线：一条与直线相交，一条在远高于器件上限处与直线相切，一条处处在直线之上](../../../assets/power-electronics/losses-and-thermal/t5-runaway.zh-CN.svg)

*图 5　导通电阻随温度上升很陡的器件在三个负载下的损耗曲线，与同一条散热直线对照。*

散热直线的斜率是 $$1/R_{th}$$。在损耗曲线比它更陡的交点上，环路增益大于 1，这个交点是不稳定的。如果损耗曲线处处在直线之上，就不存在工作点，温度会一直上升，直到某处失效。

导通电阻随温度上升很陡、散热器偏弱、电流又大，这三者凑在一起最需要警惕。从温度上看，早在两条线分离之前结温就已经超过上限；但从负载上看，余量很小。实际中的征兆是温度随负载上升得越来越快。

## 负载能加到多少

![闭合回路时两种器件的结温随负载率的变化：代表性器件在 120% 负载时到达 150 °C，导通电阻随温度上升更陡的器件在 103% 负载时到达](../../../assets/power-electronics/losses-and-thermal/t5-limits.zh-CN.svg)

*图 6　闭合回路时结温随负载率的变化。*

回路闭合后，每个负载都有各自的结温，而且随着增益增大，曲线向上弯。曲线碰到上限时的负载，就是该设计在这个环境温度下的额定能力。这一个点不需要迭代，因为在这里按上限温度取的损耗正是实际的损耗。

## 算例

六只代表性器件，散热路径和环境温度与前两课相同。器件和散热参数均为**假设值**。

1. 六只器件损耗相同时，每只器件每瓦损耗对应的结温升：7.95 K/W，即从一只器件看出去的整条热路。
2. 从环境温度出发，第一圈得到 104.8 °C，第四圈得到 113.2 °C。第三圈与最终值相差已不到 1 K。
3. 工作点：113.2 °C，每只器件 9.21 W。此处的环路增益为 0.17。
4. 用 150 °C 时的损耗 10.105 W，得到 120.3 °C：偏高 7.1 K。用 25 °C 时的损耗则偏向另一边，偏低约 9 K。
5. 闭合回路时，结温在 120 % 负载下到达 150 °C。
6. 换一只导通电阻到 150 °C 时翻倍的器件，散热路径不变：额定负载下 140.1 °C，环路增益 0.46。负载超过 113 % 就没有工作点。

以上是采用假设参数的模型计算结果，不是测量值。超出损耗模型与电路模型核对过的负载和温度范围后，热失控部分的数字只说明机理，不能当作额定值。

## 动手试试

```sh
python labs/power-electronics/thermal_electro.py
python labs/power-electronics/thermal_electro.py --steep
python labs/power-electronics/thermal_electro.py --steep --load 1.2
```

脚本只需要 Python；如果安装了可选的 AIPE 工具，它还会把自己算出的结温与工具的结果相比较。第三条命令会报错退出：在这个负载下，导通电阻随温度上升更陡的器件没有工作点，脚本会说明原因。先预测：导通电阻随温度上升更陡的器件，环路增益比代表性器件的 0.17 大还是小？

## 自测

1. 一只器件在结温 25 °C 时损耗 20 W，结温每升高 1 K 多损耗 0.1 W。结到环境的热阻为 2 K/W，环境温度 25 °C。工作点在哪里？
2. 第 1 题中的环路增益是多少？
3. 第 1 题中，用 25 °C 时的损耗算出的结温是多少？偏差多少？
4. 热阻多大时，第 1 题的器件会失去工作点？
5. 为什么按上限温度取的损耗适合用来校核上限，却不适合用来求实际温度？

<details><summary>答案</summary>

1. 温升 $$\Delta T$$ 满足 $$\Delta T = 2\,(20 + 0.1\,\Delta T)$$，所以它等于 40/0.8 = 50 K：75 °C、25 W。
2. 2 K/W × 0.1 W/K = 0.2。
3. 25 °C + 2 K/W × 20 W = 65 °C，偏低 10 K。
4. 10 K/W 时增益为 1：损耗曲线与散热直线一样陡，两者永远不相交。
5. 如果结温低于上限，实际损耗比假设的小，结果偏高但安全。只有结温恰好等于上限时，它才等于实际温度。

</details>

## AIPE 中的应用

[AIPE Thermal Design](https://github.com/AIPE-Labs/AIPE-Thermal-Design/blob/v0.3.2/docs/models.md) 在它的系统级评估中闭合了这个回路：器件的损耗可以作为结温的函数给出。安装该工具后，实验把同样的损耗函数和网络交给它，并同时打印两个结温；两者之差在该工具 0.01 K 的收敛容差以内。

这里的损耗函数属于本模块的代表性器件。对数据库中已收录的器件，它则取自 AIPE Semiconductor Database，做法见[损耗估算](conduction-and-switching-loss-estimation.zh-CN.md)一课。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- N. Mohan, T. M. Undeland, W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 第 3 版, Wiley, 2003：元件温度控制与散热器一章。
- J. G. Kassakian, D. J. Perreault, G. C. Verghese, M. F. Schlecht, *Principles of Power Electronics*, 第 2 版, Cambridge University Press, 2023：热建模与散热一章。
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[瞬态热设计](transient-thermal-design.zh-CN.md)。下一课：[平均法与 Buck 变换器的小信号模型](../modelling-and-control/averaging-and-the-buck-small-signal-model.zh-CN.md)。
