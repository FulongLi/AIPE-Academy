# Buck-Boost 变换器基础

> 模块：`pe.boost` · Boost 与 Buck-Boost 变换器，第 2 课 · 难度：本科 · 建议用时：45 分钟 · 实验：`labs/power-electronics/buck_boost_converter.py`

Buck 变换器只能降压，Boost 变换器只能升压。把三个元件再换一次位置，一个变换器就两样都能做，不过要付出代价。

## 学完能做什么

- 由电感的伏秒平衡推导 Buck-Boost 变换器的输出电压。
- 求出电感电流，以及开关和二极管要阻断的电压。
- 把它与 Buck、Boost 变换器比较，说出更宽的范围要付出什么代价。

## 核心图

![一个电路：电压源、上面线路中的晶体管、从开关节点向下接到公共线的电感、方向指回开关节点的二极管，以及并联在输出端的电容和负载](../../../assets/power-electronics/buck-boost/u1-circuit.zh-CN.svg)

*图 1　Buck-Boost 变换器。输出相对公共线为负。*

还是原来的三个元件，这是第三种可能的排法：开关在输入侧，二极管在输出侧，电感接在开关节点和公共线之间。开关导通时，输入给电感充电，二极管截止。开关关断时，电感电流改走二极管，把输出拉到公共线以下。

电感从不同时接到输入和输出。全部能量都要在电感里停留一下，三种变换器中只有它如此。

## 两个平衡

![两个周期内的电感电流：开关导通时的上升段和二极管导通时的下降段](../../../assets/power-electronics/buck-boost/u1-waveforms.zh-CN.svg)

*图 2　负载电流取本课数值时的电感电流，图中的占空比略低于算例。在 AIPE 网站上可以改变占空比。*

稳态且连续导通时，电感电压的平均值为零，这一点见[开关单元与两个平衡](switching-cells-and-steady-state-balance.zh-CN.md)。在占空比 $$D$$ 的时间里它是输入电压 $$V_{in}$$，其余时间是方向相反的输出电压，其幅值记作 $$V_{out}$$：

$$
V_{in}\,D = V_{out}\,(1-D)
$$

$$
\Rightarrow\quad V_{out} = V_{in}\,\frac{D}{1-D}
$$

只有二极管导通时，电容才得到电感电流。设负载电流为 $$I_{out}$$，电感为 $$L$$，开关频率为 $$f_{sw}$$，由电容的电荷平衡得到电感电流平均值 $$I_L$$，由导通期间电感上的输入电压得到纹波峰峰值 $$\Delta I_L$$：

$$
I_L = \frac{I_{out}}{1-D}, \qquad \Delta I_L = \frac{V_{in}\,D}{L\,f_{sw}}
$$

## 低于输入，也高于输入

![随占空比变化的三条曲线：Buck 变换器是一条直线，Boost 变换器从 1 向上，Buck-Boost 变换器从 0 经过 1 向上](../../../assets/power-electronics/buck-boost/u1-ratio.zh-CN.svg)

*图 3　理想情况、连续导通时三种变换器的输出电压与输入电压之比。*

占空比为一半时，输出等于输入。低于它，变换器降压；高于它，变换器升压；中间没有任何切换。电池放电时，电压会从高于负载所需电压降到低于它，只要可以接受反极性的输出，需要的正是这种变换器。

## 代价是什么

![Buck 与 Buck-Boost 变换器完成同一任务的三组柱：电感电流、阻断电压和开关电流有效值，Buck-Boost 变换器的都更大](../../../assets/power-electronics/buck-boost/u1-compare.zh-CN.svg)

*图 4　同一任务分别由 Buck 变换器和 Buck-Boost 变换器完成。*

开关和二极管各自要阻断输入电压与输出电压之和：

$$
V_{sw} = V_D = V_{in} + V_{out}
$$

输出相同的 Buck 变换器，电感里流的就是负载电流，器件只阻断输入电压。Buck-Boost 变换器需要更大的电感电流和耐压更高的器件。它的输入电流和输出电流都是脉动的，所以两侧都需要吸收纹波的电容。

## 高变比的代价

![一条从 1 出发、随占空比越升越陡的曲线，设计点处有一个标记](../../../assets/power-electronics/buck-boost/u1-price.zh-CN.svg)

*图 5　电感电流与负载电流之比、阻断电压与输入电压之比随占空比的变化。*

图 5 的两个比值都是 $$1/(1-D)$$。占空比接近 1 时它们无限增大，每个元件的损耗也随之增大。所以实际变换器远在此之前电压就升不上去了，[直流等效电路与效率](steady-state-equivalent-circuit-and-efficiency.zh-CN.md)对 Boost 变换器讲过这一点。

## 算例

前面各课的那个电路接成 Buck-Boost 变换器：输入 24 V，输出电压幅值 12 V，150 μH，100 μF，100 kHz，负载 2.5 A。这些数值不代表任何产品。

1. 占空比：0.33。
2. 电感电流：平均 3.75 A，纹波 0.53 A，所以峰值为 4.02 A。
3. 开关和二极管阻断 36 V。
4. 输出纹波：83 mV。
5. Buck 变换器得到同样大小、不反相的电压，占空比为 0.50，电感电流 2.5 A，器件承受 24 V。
6. 负载低于 0.18 A 时，电感电流在周期的一部分时间里停在零：连续导通到此为止。

以上是对理想元件的计算，不是测量值。

## 动手试试

```sh
python labs/power-electronics/buck_boost_converter.py
python labs/power-electronics/buck_boost_converter.py --v-out 48
python labs/power-electronics/buck_boost_converter.py --load-current 0.1
```

脚本只需要 Python，不使用任何 AIPE 工具。有一项测试按时间步进仿真这个电路，把输出电压、输出纹波和峰值电流与公式比较。

先预测：输出是 48 V 而不是 12 V。占空比、电感电流和器件阻断的电压各怎样变化？

## 自测

1. 一台 Buck-Boost 变换器用 5 V 得到 15 V。占空比是多少？
2. 它输出 1 A。电感电流的平均值是多少？
3. 它的开关和二极管要阻断多高的电压？
4. 占空比为多少时输出等于输入？
5. 输出相同时，为什么 Buck-Boost 变换器的电感要流过更大的电流、储存更多的能量？

<details><summary>答案</summary>

1. 15 V/(5 V + 15 V) = 0.75。
2. 1 A/(1 − 0.75) = 4 A。
3. 5 V + 15 V = 20 V。
4. 一半。
5. 电感只在二极管导通时向输出供电，所以它的电流必须大于负载电流，平均下来才够。它还要储存每个周期的全部能量，而 Buck 变换器的电感会把一部分能量直接传过去。

</details>

## AIPE 中的应用

编写本课时阅读了 [AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/tree/v0.6.0) 的 v0.6.0 版，没有运行。按阅读所见，它在连续导通模式下为 DC-DC 变换器做参数设计，除 Buck、Boost、SEPIC 和 Cuk 变换器外也包括 Buck-Boost 变换器。本课的实验不使用任何 AIPE 工具。

AIPE 网站上的文章[Buck–Boost 变换器：从零开始的完整指南](https://aipel.co.uk/zh/resources/blog/buck-boost-converter-from-zero-to-everything/)对同一种变换器有详细的讲解。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- R. W. Erickson, D. Maksimović, *Fundamentals of Power Electronics*, 第 3 版, Springer, 2020：变换器稳态分析和变换器电路各章。
- N. Mohan, T. M. Undeland, W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 第 3 版, Wiley, 2003：DC-DC 开关变换器一章。
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[Boost 变换器基础](boost-converter-fundamentals.zh-CN.md)。下一课：[栅极驱动必须做到什么](../practical-design/gate-drive-requirements.zh-CN.md)。AIPE 网站上的文章：[Buck–Boost 变换器：从零开始的完整指南](https://aipel.co.uk/zh/resources/blog/buck-boost-converter-from-zero-to-everything/)。
