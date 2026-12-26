# 损耗预算与效率曲线

> 模块：`pe.losses` · 开关损耗与效率，第 2 课（共 2 课）· 难度：本科 · 建议用时：45 分钟 · 实验：`labs/power-electronics/loss_budget.py`

六个开关位置还不是整台逆变器。本课把所有损耗加起来，再按它们随负载变化的方式归类，由此读出效率曲线。

## 学完能做什么

- 逐项建立一台变换器的损耗预算。
- 把损耗分成恒定、比例和平方三部分，并求出效率最高的负载点。
- 计算加权效率，并说明一项设计改动对它的影响。

## 核心图

![额定功率下 10 kW 逆变器各部分的损耗：95.7 W 中开关器件占 60.6 W，电感 25.4 W，控制与辅助电源 8 W](../../../assets/power-electronics/losses-and-thermal/t2-budget.zh-CN.svg)

*图 1　10 kW 逆变器在额定功率下的损耗预算。*

## 三类损耗

![损耗与负载率的关系，分成三部分堆叠：恒定的 22.0 W、与负载成正比的部分和与负载平方成正比的部分](../../../assets/power-electronics/losses-and-thermal/t2-three-kinds.zh-CN.svg)

*图 2　同一份预算随负载的变化，按各部分与负载的关系归类。*

按成因列出来，预算是一张很长的清单。负载率 $$x$$ 是电压和功率因数不变时输出功率与额定功率 $$P_r$$ 之比。按各部分随它变化的方式归类，预算只有三项：

$$
P_{loss}(x) = a + b\,x + c\,x^2
$$

恒定项包括控制电源、栅极驱动、磁芯损耗，以及没有电流时仍然存在的开关损耗。比例项来自含门槛电压的通态压降，以及开关能量中随电流增长的部分。每一个电阻都贡献平方项：沟道、绕组、电容。

## 效率曲线

![效率随负载率的变化：轻载时迅速上升，在 59% 负载处有一个平坦的最大值 99.16%，到额定功率缓慢降到 99.05%](../../../assets/power-electronics/losses-and-thermal/t2-efficiency-curve.zh-CN.svg)

*图 3　逆变器效率随负载率的变化。在 AIPE 网站上可以改变负载率。*

效率反映损耗相对于交流侧输出功率 $$P_{out}$$ 的大小：

$$
\eta = \frac{P_{out}}{P_{out} + P_{loss}}
$$

轻载时，恒定损耗除以很小的输出功率，效率急剧下降。重载时平方项占主导，曲线缓缓下弯。两者之间是一个平坦的最大值。

## 峰值在哪里

![损耗占输出功率的百分比随负载率的变化：恒定部分下降，平方部分上升，两者在 59% 负载处相交，总和在此最小](../../../assets/power-electronics/losses-and-thermal/t2-peak-condition.zh-CN.svg)

*图 4　损耗与输出功率之比：恒定部分、平方部分和总和。*

除以输出功率 $$x P_r$$，损耗为 $$(a/x + b + c\,x)/P_r$$。下降的一项与上升的一项相等时，它最小：

$$
x_{peak} = \sqrt{a/c}
$$

比例项 $$b$$ 使整条曲线降低，但不移动峰值。设计者要移动峰值，就得在恒定损耗与电阻之间取舍。

## 用一个数概括多个负载点

![欧洲效率加权的六个负载点的柱状图，各点标有效率；加权和为 98.86%](../../../assets/power-electronics/losses-and-thermal/t2-weighted.zh-CN.svg)

*图 5　欧洲效率的权重以及各负载点的效率。*

一台长期运行在部分负载的变换器，用额定功率下的效率来描述并不合适。加权效率把若干负载点 $$x_k$$ 的效率按权重 $$g_k$$ 相加，权重反映实际的使用情况：

$$
\eta_w = \sum_k g_k\,\eta(x_k)
$$

光伏逆变器的欧洲效率把 48 % 的权重放在半载，20 % 放在满载。别的应用需要别的权重，方法不变。

## 设计选择会移动曲线

![三条效率曲线：本设计；开关频率加倍，曲线处处更低；两只器件并联，高负载时更好、轻载时更差](../../../assets/power-electronics/losses-and-thermal/t2-variants.zh-CN.svg)

*图 6　逆变器三种方案的效率。*

开关频率加倍，各个负载点的开关损耗都增加，整条曲线下降；它换来的是更小的滤波器，这一点图中没有体现。每个位置用两只器件并联，电阻减半，但每次开关要充放电的输出电容也加倍。于是平方项减小、恒定项增大，峰值移向更高的负载。

这样的改动是否划算，取决于变换器主要工作在哪个负载区间。要用加权效率来判断。

## 算例

额定功率下的逆变器，开关器件的损耗取上一课的热态结果。绕组电阻、电容的等效串联电阻、磁芯损耗、驱动功耗和辅助电源功率均为**假设值**，`python labs/power-electronics/loss_budget.py --help` 中有说明。

1. 开关器件：6 × 10.105 W = 60.6 W。
2. 其余部分：绕组、磁芯、直流母线电容、栅极驱动和辅助电源。实验脚本逐项给出。
3. 合计 95.7 W，所以效率为 $$P_{out}/(P_{out} + P_{loss})$$ = 99.05 %。
4. 按随负载变化的规律归类：$$a$$ = 22.0 W，额定功率时 $$b$$ = 10.9 W、$$c$$ = 62.8 W。
5. 峰值：由 $$\sqrt{a/c}$$ 得到它在 59 % 负载处，效率 99.16 %。此处恒定损耗与平方项损耗相等。
6. 六个负载点加权：98.86 %。
7. 开关频率加倍：额定功率时 113.2 W，98.88 %。两只器件并联：75.7 W。

以上是采用假设参数的模型计算结果，不是测量值。所有负载点都用热态的导通电阻，没有计入电流纹波，两种开关频率用的是同一个电感。

轻载一端最不确定。电流低于约 2.2 A 时，桥臂的两个位置都是硬开关，而模型没有计入，所以最低几个负载点的效率偏高。

## 动手试试

```sh
python labs/power-electronics/loss_budget.py
python labs/power-electronics/loss_budget.py --load 0.5
python labs/power-electronics/loss_budget.py --f-sw 20100
python labs/power-electronics/loss_budget.py --parallel 2
```

脚本只需要 Python。先预测：半载时，预算中哪些部分完全不变？

## 自测

1. 一台变换器的恒定损耗为 30 W，平方项损耗在额定功率时为 120 W，没有比例项。它在多大负载下效率最高？
2. 第 1 题的变换器额定功率为 5 kW。在第 1 题求出的负载点上，它的效率是多少？
3. 一项改动只降低了比例项 $$b$$。效率最高的负载点怎么变？
4. 某种使用情况用两个点描述：30 % 负载的权重为 0.7，该点效率 96 %；满载的权重为 0.3，效率 98 %。加权效率是多少？
5. 每个位置用两只器件并联：$$a$$、$$b$$、$$c$$ 中哪些增大，哪些减小？

<details><summary>答案</summary>

1. √(30/120) = 0.5：半载。
2. 损耗 30 W + 120 W × 0.25 = 60 W，输出 2500 W：2500/2560 = 97.66 %。
3. 不变。效率曲线在每个负载点都更高。
4. 0.7 × 96 % + 0.3 × 98 % = 96.6 %。
5. $$c$$ 减小，因为电阻减半。$$a$$ 增大，因为每次开关要充放电的电容和栅极电荷都加倍。$$b$$ 基本不变，因为两只器件分担电流。

</details>

## AIPE 中的应用

[AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/component-stress.md) 计算一个工作点下各元件承载的电流，[AIPE Semiconductor Database](https://github.com/AIPE-Labs/AIPE-Semiconductor-Database/blob/v3.6.0/docs/loss-evaluation.md) 把开关器件的电流换算成损耗，做法与上一课相同。目前还没有 AIPE 工具把磁性元件、电容和辅助电路一起汇总成完整的预算。本实验对这些部分全部采用假设参数来完成这件事；磁芯损耗的模型见[磁芯损耗与绕组损耗](../magnetics-design/core-loss-and-winding-loss.zh-CN.md)一课。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- R. W. Erickson, D. Maksimović, *Fundamentals of Power Electronics*, 第 3 版, Springer, 2020：稳态等效电路、损耗与效率各章。
- N. Mohan, T. M. Undeland, W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 第 3 版, Wiley, 2003：半导体器件和无源元件的损耗。
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[导通损耗与开关损耗的估算](conduction-and-switching-loss-estimation.zh-CN.md)。下一模块：[热网络与散热器选型](thermal-networks-and-heatsink-selection.zh-CN.md)。
