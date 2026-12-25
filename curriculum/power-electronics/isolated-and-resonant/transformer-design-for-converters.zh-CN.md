# 变换器中的变压器：模型与设计

> 模块：`pe.isolated` · 隔离型变换器，第 1 课 · 难度：本科 · 建议用时：50 分钟 · 实验：`labs/power-electronics/transformer_design.py`

变压器让变换器按固定的比例改变电压，并把两侧隔开。它用的磁芯、窗口和导线与电感相同，要做的事却相反：把能量传过去，自己尽量少储存。

## 学完能做什么

- 用匝比、励磁电感和漏感三个元件为变压器建模。
- 由电压、电压持续的时间和匝数求出磁通密度，并在磁芯损耗和铜损之间选定匝数。
- 说出漏感由什么决定，以及变换器为什么在意它。

## 核心图

![从原边看的等效电路：串联的漏感、并联的励磁电感，以及带匝比的理想变压器](../../../assets/power-electronics/magnetics/t1-model.zh-CN.svg)

*图 1　从原边看，变换器中的变压器用三个元件描述。*

原边 $$N_1$$ 匝、副边 $$N_2$$ 匝的理想变压器按 $$n = N_1/N_2$$ 变换电压，按它的倒数变换电流。实际的变压器多出两个电感。

励磁电感 $$L_m$$ 并联在原边：流过它的电流在磁芯中建立磁通。漏感 $$L_\sigma$$ 串联在回路里：它代表只与一个绕组交链、不与另一个绕组交链的磁通。

## 电压决定磁通

![两个周期的方波原边电压，下面是三角形的磁通密度：电压为正时上升，为负时下降](../../../assets/power-electronics/magnetics/t1-flux.zh-CN.svg)

*图 2　原边电压和磁芯中的磁通密度。*

磁芯中的磁通是绕组电压的积分除以匝数，与负载无关。对幅值为 $$V$$、频率为 $$f$$ 的方波，磁通密度是三角波，峰值为

$$
\hat{B} = \frac{V}{4\,N_1\,A_e\,f}
$$

其中 $$A_e$$ 是磁芯截面积。前半个周期的伏秒（电压乘以时间）必须在后半个周期抵消，否则磁通会一步步漂向饱和。

## 原边的两个电流

![上面是小的三角形励磁电流，下面是原边电流：顶部略带斜度的方波](../../../assets/power-electronics/magnetics/t1-currents.zh-CN.svg)

*图 3　两个周期内的励磁电流和原边电流。*

三角形的磁通需要 $$L_m$$ 中有三角形的电流，峰值为

$$
\hat{I}_m = \frac{V}{4\,L_m\,f}
$$

原边电流是这个励磁电流叠加在副边负载电流除以 $$n$$ 之上。不开气隙的磁芯给出很大的 $$L_m$$ 和很小的励磁电流，这正是变压器所要的。电感则需要气隙，因为它必须储能。

## 匝数：磁芯损耗与铜损的取舍

![随原边匝数变化的三条曲线：磁芯损耗下降，铜损上升，两者之和有一个平缓的最小值；标记点表示所选的匝数](../../../assets/power-electronics/magnetics/t1-turns.zh-CN.svg)

*图 4　变压器的损耗随原边匝数的变化。在 AIPE 网站上可以改变匝数。*

匝比由电压决定，匝数却没有定。匝数少，磁通密度大，磁芯损耗也大。匝数多，磁通密度小，但导线更长，而且在同一个窗口里只能更细。

总损耗在两项损耗大小相近的地方最低，而且这个最小值很平缓。

在 100 kHz 下，限制变压器磁通密度的通常是损耗，而不是饱和。

## 漏感：两个绕组之间的磁场

![按比例画出的绕组窗口，原边在上、副边在下；下面是窗口宽度方向上的磁场：在原边内上升，在两个绕组之间持平，在副边内下降](../../../assets/power-electronics/magnetics/t1-window.zh-CN.svg)

*图 5　放有两个绕组的窗口，以及原边每安培电流产生的磁场沿窗口宽度方向的分布。*

两个绕组的电流方向相反，它们的磁场在磁芯里相互抵消，在两个绕组之间的空间里相互叠加。这个磁场的能量就是漏感。两个层式绕组厚度分别为 $$a_1$$ 和 $$a_2$$，间距为 $$d$$，窗口高度为 $$h_w$$（图中的长边），平均匝长为 $$l_w$$ 时：

$$
L_\sigma = \mu_0\,N_1^2\,\frac{l_w}{h_w}\left(d + \frac{a_1 + a_2}{3}\right)
$$

漏感使电流的每一次换向都推迟，并储存一份必须由开关承受的能量。有些变换器正是围绕它构成的：在双有源桥里，它决定传输的功率。

## 算例

一只变压器：输入是 100 kHz、24 V 的方波，输出 12 V、30 W，用电感各课的磁芯，不开气隙。磁芯和材料是假设的，不代表任何产品。

1. 匝数：原边 14 匝，此时总损耗最低；副边是它的一半。
2. 磁通密度：峰值 86 mT。
3. 励磁电感：308 μH，所以励磁电流的峰值为 0.19 A，而折算到原边的负载电流为 1.25 A。
4. 损耗：磁芯 0.25 W，铜 0.33 W，合计 0.58 W，温升 17.4 K。
5. 漏感：折算到原边为 0.75 μH。

以上是磁芯和材料为假设值的模型结果，不是测量值。铜损计入了方波电流的各次谐波。绕组之间的绝缘在这里没有设计；它要占用窗口面积，而本例把这些面积都给了铜。

## 动手试试

```sh
python labs/power-electronics/transformer_design.py
python labs/power-electronics/transformer_design.py --primary-turns 16
python labs/power-electronics/transformer_design.py --spacing 0.6e-3
```

脚本只需要 Python，不使用任何 AIPE 工具。它用两种方法求漏感：上面的公式，以及窗口中磁场的能量；并核对两者一致。

先预测：原边用 16 匝而不是 14 匝。哪一项损耗下降，哪一项上升，漏感怎样变化？

## 自测

1. 50 kHz、48 V 的方波加在截面积 100 mm² 的磁芯上。磁通密度要保持在 0.15 T。原边需要多少匝？
2. 这个绕组的励磁电感为 1.6 mH。励磁电流的峰值是多少？
3. 匝比为 4，副边输出 8 A。原边流过多大的负载电流？
4. 某变压器的漏感为 2 μH。几何尺寸不变，两个绕组的匝数都加倍。现在漏感是多少？
5. 为什么负载不改变磁芯中的磁通？

<details><summary>答案</summary>

1. 48 V/(4 × 0.15 T × 100 mm² × 50 kHz) = 16 匝。
2. 48 V/(4 × 1.6 mH × 50 kHz) = 0.15 A。
3. 8 A/4 = 2 A。
4. 漏感与匝数的平方成正比：8 μH。
5. 磁通由绕组上的电压及其持续时间决定。副边的负载电流在原边引起大小相等、方向相反的安匝，两者在磁芯里相互抵消。

</details>

## AIPE 中的应用

[AIPE Magnetics Design](https://github.com/AIPE-Labs/AIPE-Magnetics-Design/tree/v0.8.0) 有一个变压器设计功能，输入是功率、频率、各绕组电压、电压波形和磁通密度上限；另一个功能从双有源桥的仿真波形出发，它的演示算例为 10 kW、100 kHz 设计了这样一只变压器。编写本课时阅读了 v0.8.0 版；它的变压器设计没有运行，本课的数值也没有与它比较。它使用 AIPE Magnetics Database 中的磁芯和材料，而不是假设的磁芯。

AIPE 网站上的文章[固态变压器高频变压器设计：从伏秒到可测试方案](https://aipel.co.uk/zh/resources/blog/sst-high-frequency-transformer-design/)对一只大得多的变压器走了同样的步骤，并补上了本课没有讲的内容：磁通偏置和绕组之间的绝缘。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- R. W. Erickson, D. Maksimović, *Fundamentals of Power Electronics*, 第 3 版, Springer, 2020：磁学基础和变压器设计各章。
- W. G. Hurley, W. H. Wölfle, *Transformers and Inductors for Power Electronics*, Wiley, 2013：变压器设计和漏感。
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[磁芯损耗与绕组损耗](../magnetics-design/core-loss-and-winding-loss.zh-CN.md)。下一课：[软开关：ZVS 与 ZCS](soft-switching-zvs-and-zcs.zh-CN.md)。AIPE 网站上的文章：[反激变换器：从零开始的完整指南](https://aipel.co.uk/zh/resources/blog/flyback-converter-from-zero-to-everything/)。
