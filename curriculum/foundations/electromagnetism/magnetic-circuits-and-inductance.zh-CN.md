# 磁路、电感与饱和

> 模块：`f.magnetism` · 磁学与工程测量，第 1 课 · 难度：本科 · 建议用时：60 分钟 · 实验：`labs/foundations/magnetic_circuits.py`

电感不只是按数值挑出来的，而是做出来的：绕多少匝，用什么磁芯，留多大气隙。这一课给出做这个选择所用的模型，并说明要求磁芯承载超出其能力的磁通时会发生什么。

## 学完能做什么

- 计算磁芯和气隙的磁阻，以及绕在上面的绕组的电感。
- 按所需电感选定匝数和气隙，并对照饱和检查峰值磁通密度。
- 说明饱和对电感值和电感电流的影响。

## 核心图

![矩形磁芯，左柱上有绕组，右柱上有一段用黄色标出的短气隙；环绕磁芯的虚线是磁通的路径](../../../assets/foundations/fields-and-magnetics/m2-gapped-core.zh-CN.svg)

*图 1　小型变换器的电感，绕在带气隙的磁芯上（假设值，不对应任何产品）：30 匝，气隙 0.34 mm，150 μH。箭头表示电流及其驱动的磁通的方向。*

## 磁路

![两栏对照：电压、电流、电阻对应安匝、磁通、磁阻；最后一行说明电阻把能量变成热，磁阻把能量储存起来](../../../assets/foundations/fields-and-magnetics/m2-analogy.zh-CN.svg)

*图 2　电路与磁路逐项对照。*

对上一课的磁环，把安培环路定律和 $$\Phi = B\,A$$ 合成一个式子：安匝等于磁通乘以路径的一种性质。

$$
N\,i = \mathcal{R}\,\Phi, \qquad \mathcal{R} = \frac{l}{\mu A}
$$

$$\mathcal{R}$$ 是一段磁路的磁阻，单位是安每韦伯，这段磁路的长度为 $$l$$、截面积 $$A$$、磁导率 $$\mu$$。这个式子形同欧姆定律：安匝（也叫作磁动势）驱动磁通通过磁阻，串联的各段磁阻相加。相似之处到能量为止：电阻把能量变成热，磁阻把能量储存起来再交还。

## 气隙起主导作用

![三条横条：磁芯的磁阻，长得多的气隙磁阻，以及两者首尾相接的总和](../../../assets/foundations/fields-and-magnetics/m2-reluctances.zh-CN.svg)

*图 3　长 80 mm 的磁芯和长 0.34 mm 的气隙的磁阻；1 MA/Wb 即每韦伯一百万安。*

磁芯的磁导率是空气的 2000 倍。因此在磁芯上切开 0.34 mm，就在整个磁芯的 0.64 MA/Wb 之外又加上 5.36 MA/Wb。此后决定磁通的是气隙，靠的是空气的磁导率：它不会饱和，也不会因磁芯不同而不同。

由 $$\lambda = N\,\Phi = L\,i$$ 和上式得到电感：

$$
L = \frac{N^2}{\mathcal{R}}
$$

能量跟着磁阻走：$$\tfrac12 L i^2$$ 的 89 % 储存在气隙里。

## 磁通密度决定极限

![随气隙长度下降的两条曲线：上面是电感，横线标出所需的 150 微亨；下面是 2.7 A 时的磁通密度，横线标出 0.35 T 的饱和值](../../../assets/foundations/fields-and-magnetics/m2-gap.zh-CN.svg)

*图 4　30 匝时，电感以及线性磁芯在 2.7 A 时所需的磁通密度随气隙长度的变化；气隙长度在 AIPE 网站上可调。*

峰值电流 $$i_{pk}$$ 时的磁链是 $$L\,i_{pk}$$。它由 $$N$$ 匝分担，并分布在截面积 $$A$$ 上：

$$
B_{pk} = \frac{L\,i_{pk}}{N\,A}
$$

磁芯材料能承载的磁通密度有限，这个上限叫作饱和磁通密度 $$B_{sat}$$，这里假设为 0.35 T。电感和峰值电流给定时，匝数越多 $$B_{pk}$$ 越低，再用气隙把电感调回所需的值。如果不留气隙，同样的 30 匝会得到 1414 μH，而磁芯在 0.37 A 时就饱和了。

## 磁芯会饱和

![曲线从原点出发，起初沿一条倾斜的虚线上升，随后弯离它，在 0.35 T 的水平虚线下方变平](../../../assets/foundations/fields-and-magnetics/m2-material.zh-CN.svg)

*图 5　在 0.35 T 饱和的磁芯材料，其磁通密度随磁场强度的变化（假设的曲线，不对应任何产品）。*

到这里为止，$$B = \mu\,H$$ 一直是一条直线。实际的磁芯只在磁通密度较低时沿着它走：随后曲线弯平，过了膝点，磁场强度再增加，磁通几乎不再增加。实验脚本用一条简单的光滑曲线来描述这一点，写在脚本的开头。

对电感来说，要紧的是曲线的斜率。曲线变平的地方，磁芯的磁导率下降，磁阻上升，电感 $$N^2/\mathcal{R}$$ 随之下降。从这里起，电感指的是磁链随电流变化的斜率 $$\mathrm{d}\lambda/\mathrm{d}i$$，电流的斜率正是由它决定的。

## 饱和对电流的影响

![上图：电流起初沿一条倾斜的虚线上升，随后几乎垂直上冲；下图：电感先缓慢下降，然后跌到几乎为零](../../../assets/foundations/fields-and-magnetics/m2-runaway.zh-CN.svg)

*图 6　算例中的电感两端加恒定的 12 V，电流从零开始。*

法拉第定律依然成立：12 V 使磁链以恒定的速率上升。只要电感还是 150 μH，电流就是一条斜直线。在这个模型里，到设计的峰值电流时电感已降到 132 μH，到 3.66 A 时只剩 75 μH。

在这个模型里，很快就只剩 0.7 μH：此时磁芯对磁通的引导作用并不比空气强。线性斜坡只到 3.5 A 的时刻，电流已达 10 A，而在变换器里这个电流要流过开关。要记住的就是这幅图：一只电感的规格既包括电感值，也包括电感值能保持到多大的电流。

## 算例

小型变换器的电感：150 μH，峰值电流 2.7 A。磁芯（假设值，不对应任何产品）截面积 50 mm²，磁路长度 80 mm，相对磁导率 2000，在 0.35 T 饱和。

1. 使 $$B_{pk}$$ 低于饱和的最少匝数：$$N > L\,i_{pk}/(B_{sat} A)$$ = 23.1。留出裕量，取 30 匝。
2. 所需磁阻：$$\mathcal{R} = N^2/L$$ = 6.00 MA/Wb。
3. 磁芯本身的磁阻 $$l/(\mu A)$$ = 0.64 MA/Wb，所以气隙要补上 5.36 MA/Wb。
4. 气隙长度：$$g = \mathcal{R}_g\,\mu_0 A$$ = 0.34 mm。
5. 峰值磁通密度：$$L\,i_{pk}/(N\,A)$$ = 0.27 T，低于 0.35 T。这个裕量是必要的，因为还没到饱和，电感就已经开始下降。
6. 峰值电流时的能量有 89 % 在气隙里。

以上是对一个不计边缘效应、漏磁和损耗的模型的计算，不是测量值。

## 动手试试

```sh
python labs/foundations/magnetic_circuits.py
python labs/foundations/magnetic_circuits.py --turns 24
python labs/foundations/magnetic_circuits.py --saturation 0.3
```

脚本只需要 Python。输出很长，因为其中带有曲线数据；本课的数值在 `design` 和 `energy` 两段，以及 `saturation` 一段的 `at_the_peak_current`、`inductance_halved` 和 `under_constant_voltage` 之下。

脚本还求解磁芯和气隙的场方程，并让法拉第定律在会饱和的磁芯中逐步推进，再把两者与公式对比。先预测：改用 24 匝时，气隙变长还是变短？距饱和还剩多少裕量？

## 自测

1. 磁芯的磁路长度为 60 mm，截面积 40 mm²，相对磁导率 1500。它的磁阻是多少？
2. 在这个磁芯上切出 0.5 mm 的气隙。气隙的磁阻是多少？
3. 20 匝的绕组所在的磁路，总磁阻为 4 MA/Wb。电感是多少？
4. 这只电感的峰值电流为 3 A，磁芯截面积 40 mm²，在 0.35 T 饱和。这个设计可行吗？如果改绕 25 匝并调整气隙使电感不变，会有什么变化？
5. 有人把电感的气隙合上，“好让电感更大”。变换器里会发生什么？

<details><summary>答案</summary>

1. $$\mathcal{R} = l/(\mu A)$$ = 60 mm/(1500 × 1.257 μH/m × 40 mm²) = 0.80 MA/Wb。
2. 同一个公式，换成空气的磁导率：0.5 mm/(1.257 μH/m × 40 mm²) = 9.95 MA/Wb，是整个磁芯的十二倍多。
3. $$L = N^2/\mathcal{R}$$ = 400/4 MA/Wb = 100 μH。
4. $$B_{pk} = L\,i_{pk}/(N\,A)$$ = 100 μH × 3 A/(20 × 40 mm²) = 0.375 T，高于饱和值：不可行。改为 25 匝时是 0.30 T。气隙必须加长，因为所需磁阻随 $$N^2$$ 增大。
5. 小电流下的电感增大许多倍，但同样电流下的磁通密度也增大同样的倍数。磁芯在远低于工作电流时就饱和，电感在那里骤降，变换器的电流在每个周期里都急剧上升。

</details>

## AIPE 中的应用

这里设计的电感就是[开关单元](../../power-electronics/dc-dc-conversion/switching-cells-and-steady-state-balance.zh-CN.md)里的那一只：它的纹波和峰值电流是本课的输入。

这个模型没有考虑气隙周围磁通的边缘效应、不经过磁芯的漏磁通，以及磁芯和绕组中的损耗。它们在电力电子课程的两课里讨论：[电感设计：一步一步来](../../power-electronics/magnetics-design/inductor-design-step-by-step.zh-CN.md)和[磁芯损耗与绕组损耗](../../power-electronics/magnetics-design/core-loss-and-winding-loss.zh-CN.md)。本课不需要任何 AIPE 工具。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- R. W. Erickson, D. Maksimović, *Fundamentals of Power Electronics*, 第 3 版, Springer, 2020：磁学基本理论和电感设计各章。
- M. K. Kazimierczuk, *High-Frequency Magnetic Components*, 第 2 版, Wiley, 2014：磁性器件基础一章。
- MIT 6.013 — Electromagnetics and Applications (Fall 2005), https://ocw.mit.edu/courses/6-013-electromagnetics-and-applications-fall-2005/
- MIT 6.061 — Introduction to Electric Power Systems (Spring 2011), https://ocw.mit.edu/courses/6-061-introduction-to-electric-power-systems-spring-2011/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[电压、电流和时间的测量](../electronics/measuring-voltage-current-and-time.zh-CN.md)。下一课：[向量、矩阵与状态空间](../mathematics/vectors-matrices-and-state-space.zh-CN.md)。
