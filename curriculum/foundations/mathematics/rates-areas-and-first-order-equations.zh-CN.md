# 变化率、面积与一阶方程

> 模块：`f.calculus` · 微积分与微分方程，第 1 课 · 难度：入门 · 建议用时：40 分钟 · 实验：`labs/foundations/rates_and_areas.py`

学电力电子，靠的是读波形。从波形上读的东西几乎只有两样：曲线有多陡，以及曲线下方有多大的面积。

## 学完能做什么

- 把波形的斜率读成变化率，并带上单位。
- 把波形下方的面积读成累积量，并由它求平均值。
- 画出并计算“变化率与到终值的距离成正比”的量。

## 核心图

![同一段 12 毫秒内的两条曲线：上面是升到 2 A、保持、再下降的电流，下面是到当前时刻为止流过的电荷，最终为 18 毫库](../../../assets/foundations/storage-and-waveforms/a1-slope-and-area.zh-CN.svg)

*图 1　一个电流和它输送的电荷。两条曲线可以互相求出。*

## 斜率就是变化率

![电流波形上画了两个三角形：上升段 4 毫秒升高 2 A，下降段 2 毫秒下降 2 A](../../../assets/foundations/storage-and-waveforms/a1-slope.zh-CN.svg)

*图 2　读斜率：变化量除以所用的时间。*

曲线的斜率说明这个量变化得有多快。在一段直线上任取两点，用变化量除以两点之间的时间：

$$
\text{斜率} = \frac{\Delta x}{\Delta t}
$$

它的单位是“该量的单位每秒”。在弯曲的一段上，斜率逐点变化，某一点的斜率就是该点切线的斜率。这个逐点的斜率叫导数，记作 $$\mathrm{d}x/\mathrm{d}t$$。

## 面积就是累积量

![电流曲线下方的面积分成 4 毫库的三角形、12 毫库的矩形和 2 毫库的三角形，虚线是 1.5 A 的平均电流](../../../assets/foundations/storage-and-waveforms/a1-area.zh-CN.svg)

*图 3　电流曲线下方的面积（逐块计算）和平均值。*

电流本身是一个变化率：每秒流过的电荷。在很短的时间里流过的电荷等于电流乘以这段时间，也就是曲线下方的一条细长条。所有细条加起来就是曲线下方的面积，即积分：

$$
Q = \int_0^{t} i\,\mathrm{d}t
$$

对由直线段组成的波形，面积就是若干矩形和三角形之和。用面积除以时间得到平均值：面积相同的那个恒定值。

斜率和面积互为逆运算。图 1 中下面的曲线是上面曲线下方的面积，上面的曲线又是下面曲线的斜率。

## 变化率取决于这个量本身

![温度从 90 °C 向 25 °C 下降，几条短切线在开始时很陡，之后越来越平](../../../assets/foundations/storage-and-waveforms/a1-rate-proportional.zh-CN.svg)

*图 4　向周围空气的温度冷却：剩下的距离越小，斜率越小。*

一个温度较高的零件比周围环境热得越多，散热就越快。它的变化率与它到终值 $$x_\infty$$ 的距离成正比：

$$
\frac{\mathrm{d}x}{\mathrm{d}t} = -\frac{x - x_\infty}{\tau}
$$

常数 $$\tau$$ 是一个时间，负号使这个量总是向终值靠近。这是一阶微分方程：它给出的是斜率，而不是曲线。电容经电阻充电、电感电流趋于稳定，服从的都是同一个方程。

## 时间常数

![冷却曲线，从起点画出的一条虚线在 120 秒时到达终值，曲线上标出 48.9、28.2 和 25.4 °C](../../../assets/foundations/storage-and-waveforms/a1-time-constant.zh-CN.svg)

*图 5　从曲线上读出时间常数。*

满足这个方程的曲线是从 $$x_0$$ 出发的指数曲线：

$$
x(t) = x_\infty + (x_0 - x_\infty)\,e^{-t/\tau}
$$

时间常数 $$\tau$$ 可以用两种方式从曲线上读出。按起始斜率画一条直线，它在 $$\tau$$ 时到达终值；而经过 $$\tau$$ 时，曲线本身已经走完全程的 63 %。

经过五个时间常数后，剩下的不到 1 %，在大多数场合可以认为过程已经结束。距离从 $$d_0$$ 缩小到 $$d$$ 所需的时间为 $$\tau\ln(d_0/d)$$。

## 用逐步推进来求解

![冷却过程的前 120 秒：精确曲线，以及由十段直线连成、略低于它的折线](../../../assets/foundations/storage-and-waveforms/a1-stepping.zh-CN.svg)

*图 6　十步的结果与精确曲线的对比。在 AIPE 网站上可以改变步数。*

这个方程也可以照字面去做：算出此刻的斜率，沿着它走一小步，然后重复。步长越短，折线就越接近精确曲线；电路仿真器就是这样工作的。

## 算例

一个电流在 4 ms 内从零沿直线升到 2 A，保持 6 ms，再在 2 ms 内降回零。另外，一个 90 °C 的零件在 25 °C 的空气中冷却，时间常数为 120 s。

1. 斜率：上升段 4 ms 升高 2 A，为 500 A/s；下降段为 −1000 A/s。
2. 面积：4 mC + 12 mC + 2 mC = 18 mC 的电荷。
3. 平均值：12 ms 内流过 18 mC，为 1.5 A。
4. 冷却的起始时刻：到终值的距离为 65 K，所以变化率为 65 K/120 s = 0.54 K/s（下降）。
5. 120 s 后：25 °C + 65 K × $$e^{-1}$$ = 48.9 °C。
6. 逐步推进：每步 12 s、共十步，最终为 47.7 °C，偏低 1.2 K。一百步的误差只有它的十分之一。

以上是对理想波形的计算，不是测量值。

## 动手试试

```sh
python labs/foundations/rates_and_areas.py
python labs/foundations/rates_and_areas.py --tau 60
python labs/foundations/rates_and_areas.py --rise-time 0.001 --fall-time 0.001
```

脚本只需要 Python。输出很长，因为其中带有曲线数据；本课的数值在 `waveform` 和 `first_order` 两段的开头，其中 `time_to_threshold` 是降到 40 °C 所需的时间。

脚本检查累积电荷的斜率是否等于电流，以及步长缩短后结果是否更接近指数曲线。先预测：像第二条命令那样把时间常数减半后，零件降到 40 °C 需要多长时间？

## 自测

1. 一个电压在 4 ms 内沿直线从 3 V 升到 15 V。它的斜率是多少？
2. 一个电流先为 3 A 持续 2 s，再为 1 A 持续 6 s。一共流过多少电荷？平均电流是多少？
3. 一个量从 100 开始，终值为 20，时间常数为 5 s。起始斜率是多少？5 s 后的数值是多少？
4. 算例中的零件处于 90 °C。它降到 40 °C 需要多长时间？
5. 为什么用“五个时间常数”而不是一个时间常数作为暂态结束的标志？

<details><summary>答案</summary>

1. 4 ms 内变化 12 V：3 V/ms，即 3000 V/s。
2. 3 A × 2 s + 1 A × 6 s = 12 C。平均值：12 C/8 s = 1.5 A。
3. 斜率：−(100 − 20)/5 s = 每秒 −16。经过一个时间常数走完 80 的 63.2 %，还剩 36.8 %：20 + 80 × 0.368 = 49.4。
4. $$t = \tau \ln\frac{65}{15}$$ = 120 s × 1.466 = 176 s：距离要从 65 K 缩小到 15 K。
5. 经过一个时间常数，还剩下 37 % 的距离。经过五个时间常数，只剩 $$e^{-5}$$ = 0.7 %，在大多数场合可以认为过程已经结束。

</details>

## AIPE 中的应用

AIPE 中做时域仿真的实验脚本，都按图 6 的方式把电路或热网络一步一步向前推进，只是步长更短、每一步的算法更好。同一条指数曲线会在下一课作为电容的充电过程再次出现，并在[瞬态热设计](../../power-electronics/losses-and-thermal/transient-thermal-design.zh-CN.md)中作为结温的升高过程出现。本课不需要任何 AIPE 工具。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- G. Strang, *Calculus*, 第 3 版, Wellesley-Cambridge Press, 2017：导数、积分和指数函数各章。
- MIT 18.01SC — Single Variable Calculus (Fall 2010), https://ocw.mit.edu/courses/18-01sc-single-variable-calculus-fall-2010/
- MIT 18.03SC — Differential Equations (Fall 2011), https://ocw.mit.edu/courses/18-03sc-differential-equations-fall-2011/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[DC circuit fundamentals](../circuits/dc-circuit-fundamentals.md)（仅有英文版）。下一课：[电容、电感与 RC/RL 暂态](../circuits/capacitors-inductors-and-rc-rl-transients.zh-CN.md)。
