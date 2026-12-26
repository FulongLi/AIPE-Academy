# 电场、磁场、磁通与电磁感应

> 模块：`f.electromagnetism` · 电磁学，第 1 课 · 难度：入门 · 建议用时：50 分钟 · 实验：`labs/foundations/fields_and_induction.py`

电容和电感的电路定律说的是它们端子上发生的事。这一课往里面看：极板之间有什么，磁芯里发生什么，以及线圈为什么用电流的斜率来回应电压。

## 学完能做什么

- 求两块极板之间的电场，以及绕组在磁芯中产生的磁场强度。
- 由磁场强度依次求出磁通密度、磁通和线圈的磁链。
- 用法拉第定律解释电感的电路定律和两个绕组的电压比。

## 核心图

![上图：电压先是 +12 V 持续 5 微秒，再是 −12 V 持续 5 微秒；下图：线圈的磁链上升 60 微伏秒后又降回原值](../../../assets/foundations/fields-and-magnetics/m1-linkage.zh-CN.svg)

*图 1　小型变换器中的电感，150 μH，两端先加 +12 V 再加 −12 V。*

前面的课把电感电压曲线下方的面积叫作伏秒。这块面积就是线圈磁链的变化量：磁链是磁芯中的磁通乘以线圈的匝数。伏秒平衡说的就是磁通回到了起点。

## 电场就是单位距离上的电压

![两块平行极板，箭头从上极板指向下极板；两条横条把 80 V/μm 的电场与介质能承受的 300 V/μm 作比较](../../../assets/foundations/fields-and-magnetics/m1-plates.zh-CN.svg)

*图 2　相距 10 μm 的两块极板，之间加 800 V；介质能承受 300 V/μm（假设值，不对应任何产品）。*

两个导体之间有电压，它们之间的空间里就有电场 $$E$$，单位是伏每米。相距 $$d$$ 的两块平行极板之间，除边缘附近外，电场处处相同：

$$
E = \frac{V}{d}
$$

这里是 80 V/μm。极板之间的绝缘材料叫作介质，它必须承受住这个电场，这就决定了它可以做到多薄。电容器就是这样的两块极板：电容随极板面积 $$A$$ 增大、随间距减小，$$C = \varepsilon A/d$$，其中 $$\varepsilon$$ 是介质的一种性质。

## 电流产生磁场

![环形磁芯，左侧绕有绕组；穿过磁环中部的虚线圆是闭合路径，沿这条路径的磁场强度为 500 A/m](../../../assets/foundations/fields-and-magnetics/m1-ring.zh-CN.svg)

*图 3　环形磁芯上有 20 匝绕组，电流 2.5 A；磁芯内的磁路长度为 100 mm。箭头表示电流及其产生的磁场的方向。*

电流在自己周围产生磁场，磁场强度 $$H$$ 的单位是安每米，由安培环路定律给出。如果沿一条闭合路径磁场强度处处相同（磁环就是这样），那么磁场强度乘以路径长度，等于穿过这条路径所围面积的电流。$$N$$ 匝的绕组让电流 $$i$$ 穿过这个面 $$N$$ 次，所以

$$
H\,l = N\,i
$$

其中 $$l$$ 是路径的长度。乘积 $$N\,i$$ 用安匝来计。图中的磁环里，$$H$$ = 20 × 2.5 A/100 mm = 500 A/m。

## 从磁场强度到磁通

![从原点出发的两条直线：陡的一条是磁芯，在 500 A/m 时达到 0.375 T；另一条是空气，几乎贴着横轴](../../../assets/foundations/fields-and-magnetics/m1-permeability.zh-CN.svg)

*图 4　磁芯和空气的磁通密度随磁场强度的变化。*

磁场强度能产生多少磁通，取决于材料。磁通密度 $$B$$ 的单位是特斯拉（T）：

$$
B = \mu\,H
$$

其中 $$\mu$$ 是材料的磁导率。空气的磁导率是 $$\mu_0$$ = 1.257 μH/m，电感所用磁芯材料的磁导率是它的几百到几千倍，所以电感要绕在磁芯上。这里假设的磁芯，磁导率是空气的 597 倍（假设值，不对应任何产品）：500 A/m 在磁芯中产生 0.375 T，在空气中只有 0.63 mT。

磁通密度乘以磁芯的截面积 $$A$$ 就是磁通，$$\Phi = B\,A$$，单位是韦伯（Wb）。1 韦伯就是 1 伏秒，1 特斯拉就是每平方米 1 韦伯。

## 法拉第定律

![一个周期内形状相同的两条三角波：上面是磁芯中的磁通，下面是绕组的电流](../../../assets/foundations/fields-and-magnetics/m1-flux-current.zh-CN.svg)

*图 5　变换器一个周期内磁芯中的磁通和绕组的电流。*

变化的磁通会在环绕它的每一匝里感应出电压。对于 $$N$$ 匝都包围同一磁通的线圈：

$$
v = N\,\frac{\mathrm{d}\Phi}{\mathrm{d}t} = \frac{\mathrm{d}\lambda}{\mathrm{d}t}
$$

乘积 $$\lambda = N\,\Phi$$ 叫作磁链，单位是伏秒。线性磁芯中磁通与电流成正比，所以 $$\lambda = L\,i$$，法拉第定律就成了 $$v = L\,\mathrm{d}i/\mathrm{d}t$$，也就是电感的电路定律。把从 $$i$$ 到 $$\lambda$$ 的各步连起来，就得到磁环的电感 $$L = N^2 \mu A/l$$。

和前面的课一样，电流以流入电压参考正端为正。磁通以正电流所产生的方向为正，这个方向由右手给出：四指顺着线匝中的电流，拇指所指就是磁通的方向。于是正电压使磁通增加。

物理教材把这条定律写成带负号的形式，那是把电压的参考方向反过来之后的同一句话。感应电压总是阻碍引起它的电流变化。这就是楞次定律，也是电感阻碍电流变化的原因。

## 同一磁芯上的两个绕组

![虚线是 20 匝绕组的 ±12 V 矩形电压，实线是 10 匝的第二个绕组的 ±6 V 矩形电压，后者较小](../../../assets/foundations/fields-and-magnetics/m1-turns.zh-CN.svg)

*图 6　20 匝的绕组两端为 ±12 V，同一磁芯上再绕第二个绕组；它的匝数在 AIPE 网站上可调。*

在同一个磁芯上再绕一个绕组。理想情况下，同一个磁通穿过两个绕组的每一匝，所以每一匝得到的电压相同，这里是 0.6 V。因此两个绕组的电压之比等于匝数之比，正负号取决于各自的绕向：

$$
\frac{v_2}{v_1} = \frac{N_2}{N_1}
$$

这就是变压器。它不能传递直流：恒定的电压会让磁通一直增加下去，所以每个绕组的伏秒在一个周期内必须平衡。电流如何分配、实际变压器还多出些什么，见[变换器中的变压器：模型与设计](../../power-electronics/isolated-and-resonant/transformer-design-for-converters.zh-CN.md)一课。

## 算例

小型变换器的电感，150 μH，绕在没有气隙的环形磁芯上：20 匝，截面积 50 mm²，磁路长度 100 mm（假设值，不对应任何产品）。实验脚本选取磁导率，使这个磁环正好是 150 μH：为空气的 597 倍。

1. 磁链：12 V 持续 5 μs，使 $$\lambda$$ 变化 60 μV·s。
2. 磁通：$$\Delta\Phi = \Delta\lambda/N$$ = 3 μWb。
3. 磁通密度：$$\Delta B = \Delta\Phi/A$$ = 60 mT。
4. 电流：$$\Delta i = \Delta\lambda/L$$ = 0.4 A，就是变换器的电流纹波。
5. 平均电流 2.5 A 时：$$H = N\,i/l$$ = 500 A/m，$$B = \mu\,H$$ = 0.375 T。
6. 能量：$$\tfrac12 L i^2$$ = 469 μJ。实验脚本由磁场算出同样的值，即 $$\tfrac12 B H$$ 乘以磁芯体积。

以上是对理想线性磁芯的计算，不是测量值。实际的磁芯材料在这样的磁通密度下已接近极限：见下一课。

## 动手试试

```sh
python labs/foundations/fields_and_induction.py
python labs/foundations/fields_and_induction.py --turns 40
python labs/foundations/fields_and_induction.py --secondary-turns 60
```

脚本只需要 Python。本课的数值在 `electric_field`、`core`、`energy` 和 `two_windings` 各段。

先预测：同一个磁环、同样的电感，改绕 40 匝时，磁通密度的摆幅会怎样变化？

## 自测

1. 400 V 加在 5 μm 厚的薄膜上。膜内的电场是多少？
2. 50 匝的绕组电流为 0.2 A，磁环的磁路长度为 80 mm。磁环内的磁场强度是多少？
3. 磁芯截面积 80 mm²，磁通密度 0.25 T。磁通是多少？绕在上面的 40 匝线圈的磁链是多少？
4. 24 V 加在 12 匝的线圈上，持续 4 μs。磁通变化多少？截面积为 80 mm² 时，磁通密度变化多少？
5. 变压器一次绕组 100 匝，二次绕组 25 匝，一次电压是 ±48 V 的矩形波。二次电压是多少？一次绕组为什么不能接恒定电压？

<details><summary>答案</summary>

1. $$E = V/d$$ = 400 V/5 μm = 80 V/μm。
2. $$H = N\,i/l$$ = 50 × 0.2 A/80 mm = 125 A/m。
3. $$\Phi = B\,A$$ = 0.25 T × 80 mm² = 20 μWb，$$\lambda = N\,\Phi$$ = 40 × 20 μWb = 800 μV·s。
4. 磁链变化 24 V × 4 μs = 96 μV·s，所以磁通变化 96 μV·s/12 = 8 μWb，磁通密度变化 8 μWb/80 mm² = 0.1 T。
5. $$v_2 = v_1 N_2/N_1$$ = ±48 V × 25/100 = ±12 V。恒定电压会让磁通无止境地增加。没有哪种磁芯能承载不断增加的磁通，下一课会说明此时电流将失控。

</details>

## AIPE 中的应用

[开关单元](../../power-electronics/dc-dc-conversion/switching-cells-and-steady-state-balance.zh-CN.md)里的电感就是本课的这一只，它的伏秒平衡说的是磁芯中的磁通周而复始。下一课把这只电感设计在带气隙的磁芯上。

见[电感设计：一步一步来](../../power-electronics/magnetics-design/inductor-design-step-by-step.zh-CN.md)和[磁芯损耗与绕组损耗](../../power-electronics/magnetics-design/core-loss-and-winding-loss.zh-CN.md)两课。本课不需要任何 AIPE 工具。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- D. Halliday, R. Resnick, J. Walker, *Fundamentals of Physics*, 第 10 版, Wiley, 2013：电场、电容、电流的磁场、电磁感应与电感各章。
- R. W. Erickson, D. Maksimović, *Fundamentals of Power Electronics*, 第 3 版, Springer, 2020：磁学基本理论一章。
- MIT 8.02 — Physics II: Electricity and Magnetism (Spring 2007), https://ocw.mit.edu/courses/8-02-physics-ii-electricity-and-magnetism-spring-2007/
- MIT 6.013 — Electromagnetics and Applications (Fall 2005), https://ocw.mit.edu/courses/6-013-electromagnetics-and-applications-fall-2005/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[电路方程的数值积分](../computation/numerical-integration-of-circuit-equations.zh-CN.md)。下一课：[用作开关的二极管与晶体管](../electronics/diodes-and-transistors-as-switches.zh-CN.md)。
