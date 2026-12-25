# 电路方程的数值积分

> 模块：`f.computation` · 计算与数值方法，第 2 课 · 难度：入门 · 建议用时：55 分钟 · 实验：`labs/foundations/numerical_integration.py`

电路方程给出的是电压或电流的斜率，程序可以沿着这个斜率一小步一小步地往前走。步子要多小，怎样判断答案是否可信，就是本课的内容。

## 学完能做什么

- 用前向欧拉法和中点法，以固定步长逐步推进电路方程。
- 预测步长减半时误差怎样变化，并认出过长的步长。
- 用三种办法检查逐步求得的结果：把步长减半、与解析解对比、核对能量平衡。

## 核心图

![电容电压按指数上升的精确曲线，以及粗、中、细三种步长的折线；步长越短，折线越贴近精确曲线](../../../assets/foundations/computation/p2-steps.zh-CN.svg)

*图 1　12 V 电源接到串联的 4.8 Ω 和 100 μF 上：精确曲线和三条逐步求得的曲线。*

## 前向欧拉法的一步

![精确曲线，以及沿着它的斜率出发、终点落在它上方的两段直线，两处误差用虚线标出](../../../assets/foundations/computation/p2-one-step.zh-CN.svg)

*图 2　最初的两步，每步 0.24 ms，以及每一步落点与曲线的距离。*

图 1 中的电容电压 $$v$$ 服从 RC 阶跃的方程，其中 $$V$$ 是电源电压，$$\tau = RC$$ 是时间常数，这里为 0.48 ms：

$$
\frac{\mathrm{d}v}{\mathrm{d}t} = \frac{V - v}{\tau}
$$

[变化率、面积与一阶方程](../mathematics/rates-areas-and-first-order-equations.zh-CN.md)一课曾经逐步推进过这样的方程。这种做法有个名字，叫前向欧拉法：取当前值 $$v_n$$ 处的斜率，并在整个步长 $$\Delta t$$ 内保持不变。

$$
v_{n+1} = v_n + \Delta t\,\frac{V - v_n}{\tau}
$$

真实的斜率在一步之内是变化的，所以这一步落在曲线旁边：图 2 中偏了 1.28 V。下一步从错误的位置出发，两步之后误差为 1.41 V。

单步的误差大致与 $$\Delta t^2$$ 成正比，而走到某一时刻所需的步数与 $$1/\Delta t$$ 成正比，所以总误差与步长成正比。

## 同样的思路，更好的一步

![对数坐标上的两条直线：前向欧拉法的误差随步长以斜率 1 上升，中点法的误差在它下方，以斜率 2 上升](../../../assets/foundations/computation/p2-order.zh-CN.svg)

*图 3　经过一个时间常数时的误差随步长的变化，两种方法各一条线。*

中点法沿当前斜率走半步，取那里的斜率，再用这个斜率走完整步：

$$
v_{n+1} = v_n + \Delta t\,\frac{V - v_{n+1/2}}{\tau}, \qquad v_{n+1/2} = v_n + \frac{\Delta t}{2}\,\frac{V - v_n}{\tau}
$$

在图 3 的对数坐标上，前向欧拉法的误差沿斜率为 1.02 的直线变化，中点法的误差沿斜率为 2.04 的直线变化。它们接近 1 和 2；多出的部分来自最粗的几个步长。

这个指数就是方法的阶：$$p$$ 阶方法的误差与 $$\Delta t^{p}$$ 成正比，所以步长减半，误差除以 $$2^{p}$$。

## 步子太大，结果爆炸

![升向终值的精确曲线，以及前向欧拉法的折线，它略高于精确曲线并稳定在同一个值](../../../assets/foundations/computation/p2-stability.zh-CN.svg)

*图 4　步长为 0.24 ms（时间常数的 0.5 倍）的前向欧拉法；步长在 AIPE 网站上可调。*

把到终值的距离记为 $$d_n = v_n - V$$。前向欧拉法每走一步，就把它乘以一个固定的因子：

$$
d_{n+1} = \left(1 - \frac{\Delta t}{\tau}\right) d_n
$$

步长短时，这个因子略小于 1。步长大于 $$\tau$$ 时它为负：算出的数在终值两侧来回跳，但只要步长小于 $$2\tau$$，仍然越跳越近。超过 $$2\tau$$（这里是 0.96 ms）之后，因子的绝对值大于 1，每一步都比上一步离得更远。

一只电阻和一只电容不可能来回摆动：摆动来自方法本身，仿真结果一步一跳地振荡时，首先该怀疑的就是它。

$$2\tau$$ 这个极限只属于这一个方程和这一种方法。能振荡的电路有它自己的极限，通常更短：对带负载的小型变换器滤波器，前向欧拉法只在步长小于 31.25 μs 时才稳定。

## 两种时间尺度

![上图是变换器五毫秒内的电感电流：一条衰减振荡的曲线，开关纹波只表现为线条的粗细。下图把最后三个开关周期拉开：一条三角波](../../../assets/foundations/computation/p2-time-scales.zh-CN.svg)

*图 5　小型变换器从静止开始的电感电流，用中点法逐步求得，以两种放大倍率显示；理想开关可以双向导通，所以电流可以为负。*

小型变换器每 10 μs 开关一次，而它的滤波器固有周期约为 770 μs。步长必须分辨得出开关动作，仿真又必须持续到滤波器稳定下来。

实验把变换器推进了 5 ms，每个开关周期 100 步，一共 50000 步。如果只有滤波器，按它自己的每个周期 100 步来算，只需要 650 步。

如果最快的时间常数早已衰减完毕，却仍然决定着步长，这样的电路叫作刚性电路。电路仿真器使用的隐式方法在这类电路上用大步长也不发散；但它并不能让大步长变得准确，变换器的开关动作仍然必须分辨出来。本课程目前还没有讲隐式方法。

## 相信仿真之前的三项检查

![对数坐标上的三组柱，每组对应一项检查；每一组里，细步长的柱都比粗步长的柱短得多](../../../assets/foundations/computation/p2-checks.zh-CN.svg)

*图 6　带负载的滤波器加 12 V 阶跃、用中点法逐步求解时，各项检查留下的残差，粗步长和细步长各一组。*

逐步求得的结果出了错，并不会发出警告。有三项检查可以帮忙，其中第一项和第三项随时可以做。

把步长减半再算一遍：结果的变化要是超出你能接受的范围，原来的步长就太长。只要有解析解，就与它对比。把一个守恒量加起来核对：电源送出的能量必须等于储存的能量加上电阻上的热量。

图 6 中，步长变细时三个残差一起缩小。能量残差远小于电压的误差：它能发现方程写错，却不能衡量精度。

## 算例

图 1 的 RC 阶跃：12 V，$$\tau$$ = 0.48 ms。$$t = \tau$$ 时电压的精确值为 7.59 V。

1. 前向欧拉法，$$\Delta t = \tau/10$$：得到 7.82 V，误差 +0.230 V。
2. 前向欧拉法，$$\Delta t = \tau/20$$：得到 7.70 V，误差 +0.113 V。步长减半，误差随之缩小，两者之比为 2.04，接近 2。
3. 中点法，$$\Delta t = \tau/10$$：误差为 −0.008 V。
4. 稳定性：对这个方程，超过 $$\Delta t = 2\tau$$ = 0.96 ms，前向欧拉法不再稳定。
5. 对带负载的滤波器，前向欧拉法的极限是 31.25 μs。这两个极限，实验都通过逐个尝试步长找到了。

以上是对理想元件的计算，不是测量值。

## 动手试试

```sh
python labs/foundations/numerical_integration.py
python labs/foundations/numerical_integration.py --steps-per-period 20
python labs/foundations/numerical_integration.py --resistance 48
```

脚本只需要 Python；本课的数值在 `at_one_time_constant`、`convergence`、`stability`、`two_time_scales` 和 `trust` 各段。

先预测：像第二条命令那样每个开关周期只走 20 步，`last_period` 里的纹波会有明显变化吗？

第三条命令把负载减轻到原来的十分之一：5 ms 就不够滤波器稳定下来，最后一个周期还不是稳态。

## 自测

1. 150 μH 的电感经 2.4 Ω 达到稳态。前向欧拉法保持稳定的最大步长是多少？
2. 一种一阶方法在步长为 10 μs 时误差为 40 mV。步长为 2.5 μs 时误差大约是多少？换成二阶方法呢？
3. 图 1 的电容处在 6 V。前向欧拉法走一步 0.12 ms，会把它带到哪里？
4. 逐步求得的电压这一步高于预期值，下一步低于预期值，而且越偏越远。你首先该做什么？
5. 一台没有损耗的仿真变换器处于稳态，向负载送出 31 W，却只从电源取用 30 W。把步长减半，结果不变。这说明什么？

<details><summary>答案</summary>

1. $$\tau = L/R$$ = 150 μH/2.4 Ω = 62.5 μs。极限是 $$2\tau$$ = 125 μs。
2. 步长除以 4。一阶：40 mV/4 = 10 mV。二阶：40 mV/16 = 2.5 mV。
3. 斜率为 (12 V − 6 V)/0.48 ms = 12.5 V/ms。乘以 0.12 ms 是 1.5 V，所以下一个值是 7.5 V。
4. 缩短步长。一步一跳而且不断增大的摆动，是步长超出方法稳定极限的标志，与电路无关。
5. 能量平衡不成立，原因又不在步长，所以是方程或能量的核算出了错：符号错了、漏了一项，或者平均值取错了区间。在稳态下按一个周期平均，没有损耗的电路送出的不可能比取用的多。

</details>

## AIPE 中的应用

[Buck converter fundamentals](../../power-electronics/dc-dc-conversion/buck-converter-fundamentals.md)（英文）一课的仿真实验 [`labs/power-electronics/buck_switching.py`](../../../labs/power-electronics/buck_switching.py) 在时间上逐步推进一台 Buck 变换器。它的文档写明了所用的方法（固定步长、显式、一阶的欧拉类方法），步长大于其稳定极限的一半（0.5 倍）时拒绝运行。和每个实验一样，它遵守[实验约定](../../../docs/curriculum-guide.md)，范例是 [`labs/buck_open.py`](../../../labs/buck_open.py)。

[向量、矩阵与状态空间](../mathematics/vectors-matrices-and-state-space.zh-CN.md)一课把本课的滤波器写成有两个状态的模型，再逐步推进一次。

[逆变器各课](../../power-electronics/ac-dc-and-dc-ac/sine-triangle-pwm.zh-CN.md)的实验在装有 AIPE 工具时还会把自己的结果与该工具的结果对比。本课不需要任何 AIPE 工具。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- U. M. Ascher, L. R. Petzold, *Computer Methods for Ordinary Differential Equations and Differential-Algebraic Equations*, SIAM, 1998：基本方法和刚性问题各章。
- W. H. Press, S. A. Teukolsky, W. T. Vetterling, B. P. Flannery, *Numerical Recipes: The Art of Scientific Computing*, 第 3 版, Cambridge University Press, 2007：常微分方程积分一章。
- MIT 18.03SC — Differential Equations (Fall 2011), https://ocw.mit.edu/courses/18-03sc-differential-equations-fall-2011/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[用 Python 做工程计算](python-for-engineering-calculations.zh-CN.md)。下一课：[电场、磁场、磁通与电磁感应](../electromagnetism/fields-flux-and-induction.zh-CN.md)。
