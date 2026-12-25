# LLC 增益曲线基础

> 模块：`pe.resonant` · 谐振与软开关变换器，第 2 课 · 难度：本科 · 建议用时：50 分钟 · 实验：`labs/power-electronics/llc_gain_curve.py`

LLC 变换器没有占空比可调。它靠让开关频率沿一条曲线移动来设定输出电压，而这条曲线就是全部设计。

## 学完能做什么

- 说出 LLC 谐振腔的三个元件和它的两个谐振频率。
- 用基波近似画出轻载和重载下增益随频率变化的曲线。
- 在曲线上标出工作点，并说出在它的哪一侧半桥能实现软开关。

## 核心图

![一个电路：直流电源和两只开关组成的桥臂；桥臂中点经串联的电容和电感接到变压器原边，原边绕组两端并联着第二只电感；副边接四只二极管组成的整流桥、电容和负载](../../../assets/power-electronics/llc-gain/g1-circuit.zh-CN.svg)

*图 1　半桥 LLC 变换器：串联电容、串联电感和变压器的励磁电感。*

桥臂把一个方波加到谐振腔上。谐振腔由串联的电容 $$C_r$$ 和电感 $$L_r$$ 组成，后面是变压器的励磁电感 $$L_m$$，它并联在原边绕组两端。三个元件的名字合起来就是变换器的名字：L、L、C。

在谐振频率附近，谐振腔基本只让方波的基波通过。基波近似只保留这个正弦波，并把变压器后面的一切看成一只电阻。

带电容的整流器取用的电流与它的电压同相，所以对正弦波来说它像一只电阻。原边与副边的匝比为 $$n$$、负载电阻为 $$R$$ 时，谐振腔看到的是

$$
R_{ac} = \frac{8\,n^2}{\pi^2}\,R
$$

谐振腔现在是两个阻抗组成的分压器：上面是串联支路，下面是 $$L_m$$ 与 $$R_{ac}$$ 的并联。增益 $$M$$ 就是半桥电压落到下面这个阻抗上的比例。

## 增益曲线

![增益随频率变化的五条曲线，每条在串联谐振频率以下有一个峰，轻载时又高又窄，重载时又低又宽；所有曲线在串联谐振频率处以增益 1 相交](../../../assets/power-electronics/llc-gain/g1-gain.zh-CN.svg)

*图 2　五种负载下谐振腔增益随开关频率的变化。在 AIPE 网站上可以改变负载。*

在串联谐振频率

$$
f_r = \frac{1}{2\pi\sqrt{L_r\,C_r}}
$$

处，电容和串联电感相互抵消。串联支路上没有压降，无论负载多大，增益都是 1。频率 $$f_n$$ 以 $$f_r$$ 为单位，电感比 $$L_n = L_m/L_r$$，品质因数 $$Q = \sqrt{L_r/C_r}/R_{ac}$$，则增益为

$$
M = \frac{1}{\sqrt{\left(1 + \dfrac{1}{L_n} - \dfrac{1}{L_n\,f_n^2}\right)^2 + Q^2\left(f_n - \dfrac{1}{f_n}\right)^2}}, \qquad V_{out} = M\,\frac{V_{in}}{2\,n}
$$

在串联谐振频率以下，增益升到一个峰，因为 $$L_m$$ 也参与了谐振。轻载时 $$Q$$ 小，峰高；重载把峰压平。

## 在峰的哪一侧

![额定负载的增益曲线，边界左侧的区域加了阴影，曲线下降段上的三个工作点都在边界右侧](../../../assets/power-electronics/llc-gain/g1-regions.zh-CN.svg)

*图 3　额定负载下的增益。阴影区内谐振腔呈容性。*

在紧挨着峰的一条边界右侧，谐振腔对半桥呈感性：它的电流滞后于半桥电压。这正是[软开关：零电压开关与零电流开关](soft-switching-zvs-and-zcs.zh-CN.md)所要求的方向，半桥在零电压下开关。在边界左侧，电流超前，半桥只能硬开关，二极管还要反向恢复。

所以变换器只工作在曲线的下降段。在那里频率越高增益越低，始终如此，这正是控制环路需要的。

## 稳住输出电压

![开关频率随输入电压上升的一条线，经过四个标记点，虚线标出串联谐振频率](../../../assets/power-electronics/llc-gain/g1-frequency.zh-CN.svg)

*图 4　额定负载下保持输出电压所需的开关频率。*

输入电压下降时，控制降低频率，沿曲线往上走。匝比的选取，要使常用的输入电压所需的增益接近 1。这样变换器工作在串联谐振频率附近，谐振腔电流最接近正弦，损耗最低。

## 增益有多少余量

![最大增益随负载变化的五根柱，从轻载到过载依次降低，虚线标出最低输入电压所需的增益](../../../assets/power-electronics/llc-gain/g1-peak.zh-CN.svg)

*图 5　最大增益随负载的变化，以及最低输入电压所需的增益。*

最低输入电压加最重负载决定设计。这时峰值仍须高于所需增益，并留有余量，因为软开关的边界就在峰旁边。$$L_m$$ 取小一些可以抬高峰值，代价是任何负载下开关里的励磁电流都更大。

## 算例

400 V 上的半桥，输出 48 V、1 kW，匝比为 4，谐振腔为 20 μH、120 nF 和 100 μH。这些数值是假设的，不代表任何产品。

1. 串联谐振频率为 103 kHz。
2. 输入 400 V 时谐振腔需要 0.96 的增益，它在 114 kHz 处有这个增益。
3. 输入 360 V 时需要 1.07，对应 88 kHz。
4. 额定负载下最大增益为 1.31，60 kHz 以下谐振腔呈容性。

以上是按基波近似的计算，不是测量值。基波近似只在串联谐振频率处是精确的；离开这个频率，实际变换器会有百分之几的偏差。

## 动手试试

```sh
python labs/power-electronics/llc_gain_curve.py
python labs/power-electronics/llc_gain_curve.py --power 200
python labs/power-electronics/llc_gain_curve.py --lm 60e-6
```

脚本只需要 Python，不使用任何 AIPE 工具。它还给出开关时刻的励磁电流，以及这个电流转移半桥电荷所需的时间。

先预测：负载是 200 W 而不是 1 kW。在常用输入电压下，保持输出电压所需的频率变化大吗？往哪边变？

## 自测

1. 谐振腔串联着 50 μH 和 50 nF。它的串联谐振频率在哪里？
2. 半载时它在这个频率下的增益是多少？
3. 10 Ω 的负载接在匝比为 3 的变压器后面。谐振腔看到多大的电阻？
4. 380 V 上的半桥 LLC 变换器匝比为 8。在串联谐振频率下它输出多高的电压？
5. 为什么 LLC 变换器必须待在增益曲线的下降段？

<details><summary>答案</summary>

1. 1/(6.283 × √(50 μH × 50 nF)) = 101 kHz。
2. 1：在串联谐振频率下，增益与负载无关。
3. 8 × 9 × 10 Ω/9.87 = 73 Ω。
4. 380 V/(2 × 8) = 23.75 V。
5. 只有在那里谐振腔才呈感性，半桥才能在零电压下开关。也只有在那里，频率升高输出总是降低，同一条控制规律才始终成立。

</details>

## AIPE 中的应用

目前没有 AIPE 工具计算 LLC 变换器。编写本课时阅读了 [AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/tree/v0.6.0) 的 v0.6.0 版，没有运行；其中没有谐振变换器。本课的实验不使用任何 AIPE 工具。

AIPE 网站上的文章[LLC 谐振变换器：从增益曲线到软开关](https://aipel.co.uk/zh/resources/blog/llc-resonant-converter/)对同一种变换器有详细的讲解。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- R. W. Erickson, D. Maksimović, *Fundamentals of Power Electronics*, 第 3 版, Springer, 2020：谐振变换一章。
- R. L. Steigerwald, "A comparison of half-bridge resonant converter topologies", *IEEE Transactions on Power Electronics*, 第 3 卷第 2 期, 1988：基波近似。
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[软开关：零电压开关与零电流开关](soft-switching-zvs-and-zcs.zh-CN.md)。接下来可读 AIPE 网站上的文章：[LLC 谐振变换器：从增益曲线到软开关](https://aipel.co.uk/zh/resources/blog/llc-resonant-converter/)。
