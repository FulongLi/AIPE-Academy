# 双有源桥基础

> 模块：`pe.isolated` · 隔离型变换器，第 2 课 · 难度：本科 · 建议用时：50 分钟 · 实验：`labs/power-electronics/dual_active_bridge.py`

变压器两侧各一个全桥，中间一只电感：这种变换器可以双向传输功率，而控制它的只是一个全桥相对另一个全桥的延迟。

## 学完能做什么

- 解释两个全桥之间的移相角怎样决定串联电感传输的功率。
- 计算功率、最大功率，以及两个全桥开关时刻的电感电流。
- 说出电流方向何时符合零电压开关的要求，以及为什么只有方向对还不够。

## 核心图

![一个电路：直流电容和四只开关组成的全桥，两个桥臂中点之间串联一只电感和变压器原边，副边接第二个全桥及其直流电容](../../../assets/power-electronics/dual-active-bridge/x1-circuit.zh-CN.svg)

*图 1　双有源桥：两个全桥、一台变压器，以及它们之间的串联电感。*

每个全桥在变压器自己这一侧加上一个方波：半个周期为正的全部直流电压，另外半个周期为负。[上一课](transformer-design-for-converters.zh-CN.md)的变压器把两个电压折算到同一尺度，并隔离两个端口。原边与副边的匝比为 $$n$$ 时，从原边看到的第二个电压是 $$V_2' = n\,V_2$$。

电感 $$L$$ 夹在两个方波之间。它就是变压器的漏感；漏感太小时，再串联一只电感。

## 第二个全桥晚一点开关

![一个周期内的两幅图：两个高度相同的方波，第二个向右移动；电感电流在两个电压不相等时陡变，相等时保持不变](../../../assets/power-electronics/dual-active-bridge/x1-waveforms.zh-CN.svg)

*图 2　一个开关周期内两个全桥的电压和电感电流。在 AIPE 网站上可以改变移相角。*

第二个全桥重复第一个全桥的动作，只是晚一个移相角 $$\varphi$$；它按角度计，一个完整周期为 360 度。两个电压符号相反时，电感承受两者之和，电流变化很快。符号相同时，电感承受两者之差；$$V_2' = V_1$$ 时这个差为零。

平均来看，功率从超前的全桥流向滞后的全桥。移相角取负值，功率反向。

## 功率与移相角

![功率随移相角变化的曲线：上升得越来越慢，到四分之一周期为止，设计点处有一个标记](../../../assets/power-electronics/dual-active-bridge/x1-power.zh-CN.svg)

*图 3　功率随移相角的变化。*

开关理想、直流电压恒定时，功率为

$$
P = \frac{V_1\,V_2'\,\varphi\,(\pi-\varphi)}{2\pi^2\,f_{sw}\,L}
$$

其中移相角以弧度计，$$f_{sw}$$ 是开关频率。移相角为四分之一周期时功率最大：

$$
P_{max} = \frac{V_1\,V_2'}{8\,f_{sw}\,L}
$$

移相角相同时，电感越小，传输的功率越大。超过四分之一周期后功率又下降，所以设计时让额定功率落在曲线的上升段。

## 不传输功率的电流

![电感电流随功率变化的三条曲线：电压匹配时是从零出发的近似直线，电压偏低和偏高时曲线从明显高于零处出发](../../../assets/power-electronics/dual-active-bridge/x1-current.zh-CN.svg)

*图 4　端口 2 取三种电压时，电感电流有效值随功率的变化。*

$$V_2'$$ 与 $$V_1$$ 不相等时，即使两个全桥的电压符号相同，电感上也有电压。于是在功率为零时也有电流，在两个端口之间来回流动；轻载时代价最大。它使开关和绕组发热，所以匝比要按变换器最常工作的电压来选，使两个电压匹配。

## 何时失去软开关

![随端口 2 电压变化的五根柱：匹配电压处为零，向两侧升高](../../../assets/power-electronics/dual-active-bridge/x1-soft.zh-CN.svg)

*图 5　低于此功率时，有一个全桥在开关时刻的电流方向不对。*

开关两端的电压已经为零时再开通，就是软开通，即零电压开关，下一课专门讲它。为此电感电流必须先把即将开通的开关的输出电容放电到零。以全桥 1 流向全桥 2 为正：全桥 1 的电压跳到正值时电流必须还是负的，全桥 2 的电压跳到正值时电流必须已经为正，即图 2 中的两个圆点。以零电压开关所需的方向为正，这两个电流是

$$
I_1 = \frac{\pi V_1 + (2\varphi-\pi)\,V_2'}{4\pi\,f_{sw}\,L}, \qquad I_2 = \frac{\pi V_2' + (2\varphi-\pi)\,V_1}{4\pi\,f_{sw}\,L}
$$

两者都必须为正。电压匹配时，只要移相角大于零就都满足；电压不相等时，轻载下其中一个会变号。方向只是必要条件：电感储存的能量还必须达到[软开关：零电压开关与零电流开关](soft-switching-zvs-and-zcs.zh-CN.md)所要求的值。

## 算例

端口 1 为 800 V，端口 2 为 400 V，匝比为 2，开关频率 100 kHz，串联电感 35 μH。这是 AIPE Electrical Design 示例的参数，不代表任何产品。

1. 移相角 22.5 度时传输 10.0 kW。最大功率为 22.9 kW。
2. 两个全桥开关时电感电流都是 14.3 A，有效值为 13.7 A。
3. 端口 2 为 360 V 时，第二个全桥的移相角要大于 9 度方向才对，对应 3.9 kW。
4. 能量：第一个全桥的两个桥臂同时换流，电感还要顶着第二个全桥的电压做功。它在开关时刻需要 3.9 A；电压匹配的变换器在 3.0 kW 以上才有这么大的电流。

以上是对理想元件的计算，不是测量值。第 4 步用的是下一课代表性 MOSFET 的输出电荷，它的参数是假设的。

## 动手试试

```sh
python labs/power-electronics/dual_active_bridge.py
python labs/power-electronics/dual_active_bridge.py --phase-shift 45
python labs/power-electronics/dual_active_bridge.py --v2 360
```

脚本只需要 Python。装有 AIPE Electrical Design 时，它把自己的功率和电流与该工具比较并给出差值；没有安装时，它会说明跳过了比较。

先预测：移相角是 45 度而不是 22.5 度。功率会加倍吗？电流呢？

## 自测

1. 两个全桥各接 400 V，匝比为一，50 kHz，40 μH。最大功率是多少？
2. 在哪个移相角下达到？
3. 同一台变换器在移相角 30 度时传输多少功率？
4. 在这个移相角下，全桥开关时的电感电流是多少？
5. 为什么电压不相等的变换器在轻载时失去零电压开关，而电压匹配的变换器电流方向始终是对的？

<details><summary>答案</summary>

1. 400 V × 400 V/(8 × 50 kHz × 40 μH) = 10 kW。
2. 四分之一周期，即 90 度。
3. 移相角是 π 的六分之一：功率为 10 kW × 4 × (1/6) × (5/6) = 5.6 kW。
4. 电压匹配时电流为 $$V_1\varphi/(2\pi f_{sw} L)$$ = 400 V × 0.524/(6.283 × 50 kHz × 40 μH) = 16.7 A。
5. 电压不相等时有一个不传输功率的电流，它在其中一个全桥处方向不对。移相角大到一定程度，传输功率的电流才能盖过它。电压匹配时没有这个电流。

</details>

## AIPE 中的应用

[AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/tree/v0.6.0) 里就有这个单移相双有源桥模型。编写本课时安装并运行了 v0.6.0 版：对本课的算例，它给出的功率、电流有效值、电流峰值（这里就是开关时刻的电流）和最大功率与实验一致，差别只在舍入误差之内。该工具还用 ngspice 仿真这个电路并设计控制环路；这些部分只阅读过，没有运行。

按其文档所述，该工具给出每个全桥处的电流方向，并称之为必要条件。上面的第 4 步不是该工具算的，而是用了下一课的实验。AIPE 网站上的文章[DAB 隔离级：从开关波形到闭环控制](https://aipel.co.uk/zh/resources/blog/dab-converter-from-principles-to-control/)从这里接着讲。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- R. W. De Doncker, D. M. Divan, M. H. Kheraluwala, "A three-phase soft-switched high-power-density DC/DC converter for high-power applications", *IEEE Transactions on Industry Applications*, 第 27 卷第 1 期, 1991。
- R. W. Erickson, D. Maksimović, *Fundamentals of Power Electronics*, 第 3 版, Springer, 2020：变压器隔离型变换器和软开关各章。
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[变换器中的变压器：模型与设计](transformer-design-for-converters.zh-CN.md)。下一课：[软开关：零电压开关与零电流开关](soft-switching-zvs-and-zcs.zh-CN.md)。
