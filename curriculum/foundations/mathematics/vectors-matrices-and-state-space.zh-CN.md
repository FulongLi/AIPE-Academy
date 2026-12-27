# 向量、矩阵与状态空间

> 模块：`f.linear-algebra` · 线性代数与状态空间，第 1 课 · 难度：本科 · 建议用时：55 分钟 · 实验：`labs/foundations/state_space.py`

有两个储能元件的电路，要用两个数才能说清它此刻处在哪里。本课把这两个数写成一个向量，把电路写成一个矩阵，再从矩阵读出电路的状态最后停在哪里、又是怎样走到那里的。

## 学完能做什么

- 把电路的两条储能定律写成 $$\mathrm{d}x/\mathrm{d}t = Ax + Bu$$，并说出每个元素的含义。
- 解两个未知数的两个方程，求出状态的平衡点。
- 把 2×2 矩阵的特征值读成衰减率和振荡频率，或者两个时间常数。

## 核心图

![一个平面，向右是电感电流，向上是电容电压：曲线从原点出发，向右上方甩出去，然后一圈比一圈小地向内绕，直到停在平衡点](../../../assets/foundations/state-space/v1-trajectory.zh-CN.svg)

*图 1　上一课的电路在阶跃到 12 V 之后：150 μH、100 μF，负载 4.8 Ω。*

## 状态是一个向量

![随时间变化的两条曲线，上面是电感电流，下面是电容电压，都在振荡后稳定下来；一条竖直点线在两条曲线上标出同一时刻](../../../assets/foundations/state-space/v1-components.zh-CN.svg)

*图 2　图 1 背后的两条曲线；标出的时刻就是图 1 中标出的那个点。*

向量就是一组属于同一事物的数。这里它包含电感电流 $$i$$（单位安培）和电容电压 $$v$$（单位伏特）：

$$
x = \begin{pmatrix} i \\ v \end{pmatrix}
$$

这两个量就是电路的状态：它们不能突变，电路的能量也存在它们里面。知道它们现在的值，再知道从现在起的电源电压，未来就确定了。

在电压的第一个峰，即 0.388 ms 时，状态是图 1 中的点 (4.17 A, 20.0 V)；时间只是让这个点沿着路径移动。

## 矩阵把状态变成它的变化率

![电流和电压的平面上布满箭头，箭头绕着平衡点转；状态的路径顺着箭头走，其中一支箭头被标出](../../../assets/foundations/state-space/v1-field.zh-CN.svg)

*图 3　一组网格状态上的变化率，以及顺着它走的路径。*

上一课的两条储能定律是 $$L\,\mathrm{d}i/\mathrm{d}t = u - v$$ 和 $$C\,\mathrm{d}v/\mathrm{d}t = i - v/R$$，其中 $$u$$ 是电源电压。分别除以 $$L$$ 和 $$C$$，上下叠在一起：

$$
\frac{\mathrm{d}}{\mathrm{d}t}\begin{pmatrix} i \\ v \end{pmatrix}
$$

$$
{} = \begin{pmatrix} 0 & -1/L \\ 1/C & -1/(RC) \end{pmatrix}\begin{pmatrix} i \\ v \end{pmatrix}
$$

$$
{} + \begin{pmatrix} 1/L \\ 0 \end{pmatrix} u
$$

简写为 $$\mathrm{d}x/\mathrm{d}t = Ax + Bu$$。这一块数 $$A$$ 是一个矩阵：一条把一个向量变成另一个向量的规则。相乘的做法是：取一行，把它的两个元素分别乘以 $$i$$ 和 $$v$$，再相加；每一行给出一个分量。

时间以毫秒计，电容上每一伏使电流的斜率减小 6.67 A/ms；每一安使电压的斜率增大 10 V/ms，每一伏又通过负载使它减小 2.08 V/ms。那个零的意思是：没有串联电阻。

用状态 (5 A, 6 V) 试一次。第一行给出 0·5 − 6.67·6 = −40.0 A/ms，第二行给出 10·5 − 2.08·6 = 37.5 V/ms。再加上 $$Bu$$（第一行是 80 A/ms），就得到图 3 中标出的箭头：40.0 A/ms 和 37.5 V/ms。

## 状态停在哪里

![电流和电压平面上的两条直线，一条水平，一条从原点向上倾斜；它们在平衡点相交](../../../assets/foundations/state-space/v1-rest.zh-CN.svg)

*图 4　在每条线上，两个变化率中有一个为零。*

状态不再变化的点叫平衡点。在那里 $$\mathrm{d}x/\mathrm{d}t = 0$$，所以

$$
A x = -B u
$$

这是两个未知数的两个方程。用代入法：第一行给出 $$v = u$$ = 12 V，第二行接着给出 $$i = v/R$$ = 2.5 A。在图 4 中，每个方程是一条线，两线交于平衡点。

通用的办法是用逆矩阵 $$A^{-1}$$，它把 $$A$$ 的作用抵消掉：$$x = -A^{-1}Bu$$。对于两行分别为 $$(a, b)$$ 和 $$(c, d)$$ 的 2×2 矩阵：

$$
A^{-1} = \frac{1}{ad - bc}\begin{pmatrix} d & -b \\ -c & a \end{pmatrix}
$$

$$ad - bc$$ 这个数叫行列式。它为零时两条线平行：没有唯一的平衡点。

## 特征值：衰减与振荡

![左边是复平面，上面有两个圆点，一个在实轴上方、一个在下方，都落在一条虚线半圆上；右边是状态的路径，沿螺旋线绕进平衡点](../../../assets/foundations/state-space/v1-eigenvalues.zh-CN.svg)

*图 5　负载为 4.8 Ω 时的两个特征值和状态的路径；负载在 AIPE 网站上可调。*

把状态从平衡点量起，$$Bu$$ 就消掉了。有没有一种状态，只沿着自身的方向运动，$$x(t) = x_0\,e^{\lambda t}$$？它的变化率是 $$\lambda x$$，所以要求 $$Ax = \lambda x$$。

这样的 $$\lambda$$ 叫作 $$A$$ 的特征值。把 $$Ax = \lambda x$$ 写开，就是 $$(a - \lambda)i + bv = 0$$ 和 $$ci + (d - \lambda)v = 0$$。只有当它们的行列式为零时，才有不为零的状态同时满足这两个方程：

$$
\lambda^2 - (a + d)\,\lambda + (ad - bc) = 0
$$

$$a + d$$ 这个和叫迹。这里它们是一对共轭复数，而指数为复数时，$$e^{\lambda t}$$ 是一支边转边缩短的箭头：

$$
\lambda = -\zeta\omega_0 \pm \mathrm{j}\,\omega_\mathrm{d}
$$

实部是包络线的衰减率，虚部是上一课的振荡频率 $$\omega_\mathrm{d}$$，$$\zeta$$ 和 $$\omega_0$$ 也是上一课的。行列式等于 $$\omega_0^2$$，所以这一对特征值落在半径为 $$\omega_0$$ 的圆上。$$\lambda$$ 为复数时，没有哪个实数状态能这样运动：实际的路径是两个复数解之和，绕成螺旋线。

负载电阻减小时，这一对特征值沿着圆移动，到 0.61 Ω 时在实轴上相遇。再往下它们是实数：两个笔直的方向，两个时间常数 $$-1/\lambda$$，不再振荡。它们在[传递函数与波特图](../signals/transfer-functions-and-bode-plots.zh-CN.md)一课中再次出现：这个电路传递函数的极点就是 $$A$$ 的特征值。

## 让模型一步步走

![电容电压随时间变化的三条振荡曲线：精确曲线，用短步长逐步推进、几乎与它重合的一条，以及用长步长逐步推进、摆得过远的一条](../../../assets/foundations/state-space/v1-stepping.zh-CN.svg)

*图 6　每 5 μs 和每 20 μs 走一步的模型，与精确曲线对比。*

像处理一阶方程那样，模型怎么说就怎么做：算出变化率，顺着它走一小段时间 $$\Delta t$$，然后重复。

$$
x_{k+1} = x_k + \Delta t\,(A x_k + B u)
$$

步长为 5 μs 时，第一个峰落在 20.5 V 而不是 20.0 V，步长为 20 μs 时落在 22.4 V。步长超过 31 μs 时，算出的振荡甚至越来越大；步长怎样选，见[电路方程的数值积分](../computation/numerical-integration-of-circuit-equations.zh-CN.md)一课。

开关变换器的开关每处在一个位置，就有一个矩阵 $$A$$；把两个矩阵在一个周期内取平均，就是变换器的建模方法。

## 算例

上一课的电路：150 μH、100 μF、4.8 Ω，阶跃到 12 V。时间以毫秒计，这样矩阵的元素便于阅读。

$$
\frac{\mathrm{d}}{\mathrm{d}t}\begin{pmatrix} i \\ v \end{pmatrix} = \begin{pmatrix} 0 & -6.67 \\ 10 & -2.08 \end{pmatrix}\begin{pmatrix} i \\ v \end{pmatrix}
$$

$$
{} + \begin{pmatrix} 6.67 \\ 0 \end{pmatrix} u
$$

1. 元素：$$-1/L$$ = −6.67 A/(V·ms)，$$1/C$$ = 10 V/(A·ms)，$$-1/(RC)$$ = −2.08 /ms；$$B$$ 中的 $$1/L$$ = 6.67 A/(V·ms)。
2. 输入：$$Bu$$ 的第一行是 80 A/ms。
3. 平衡点：$$v = u$$ = 12 V，$$i = v/R$$ = 2.5 A。
4. 迹：$$a + d$$ = −2.08 /ms。行列式：$$ad - bc$$ = 66.67 /ms²；它的平方根是 $$\omega_0$$ = 8.165 rad/ms。
5. 用逆矩阵：$$i = -d \cdot 80/(ad - bc)$$ = 2.5 A，$$v = c \cdot 80/(ad - bc)$$ = 12 V。
6. 特征值：实部 −1.04 /ms，即迹除以 2；虚部 $$\pm\sqrt{66.67 - 1.04^2}$$ = ±8.10 rad/ms。
7. 包络线：时间常数 1/(1.04 /ms) = 0.96 ms。振荡：8.10 rad/ms 即 1289 Hz。

以上是对理想元件的计算，不是测量值。

## 动手试试

```sh
python labs/foundations/state_space.py
python labs/foundations/state_space.py --resistance 0.5
```

脚本只需要 Python；本课的数值在 `matrices`、`example_product`、`resting_point`、`eigen` 和 `stepping` 各段。

只要有一项检验没有通过，脚本就报错停止。先预测：负载为 0.5 Ω 时，两个时间常数中，哪一个对应的分量衰减得更慢？

## 自测

1. 一个矩阵的两行是 (2, 1) 和 (0, 3)。它把向量 (4, 5) 变成什么？
2. 求这个矩阵的行列式和逆矩阵，并用第 1 题的结果检验逆矩阵。
3. 求这个矩阵的特征值。服从 $$\mathrm{d}x/\mathrm{d}t = Ax$$ 的状态会停在平衡点吗？
4. 把本课电路的负载拿掉。矩阵、它的迹和特征值各变成什么？状态的路径是什么样子？
5. 负载为 1.2 Ω。求迹、行列式、特征值、包络线的时间常数和振荡频率。

<details><summary>答案</summary>

1. 第一行：2·4 + 1·5 = 13。第二行：0·4 + 3·5 = 15。结果是 (13, 15)。
2. 行列式是 2·3 − 1·0 = 6。逆矩阵的两行是 (3, −1)/6 和 (0, 2)/6。作用在 (13, 15) 上：(3·13 − 15)/6 = 4，2·15/6 = 5，正是第 1 题的向量。
3. 迹是 5，行列式是 6，所以 $$\lambda^2 - 5\lambda + 6 = 0$$，解为 2 和 3。两个都是正数，$$e^{\lambda t}$$ 会增长：状态越跑越远，不会停下来。
4. 没有负载，就没有电流从电容流走，所以元素 $$-1/(RC)$$ 变成 0，迹也随之为 0。行列式仍是 66.67 /ms²，所以 $$\lambda^2 = -66.67$$ /ms²，特征值是 ±j8.165 rad/ms，没有实部。什么都不衰减：状态按固有频率绕着平衡点（0 A、12 V）永远转下去。
5. $$-1/(RC)$$ = −8.33 /ms，它也就是迹；行列式与负载无关，仍是 66.67 /ms²。特征值的实部是 −4.17 /ms，虚部是 $$\pm\sqrt{66.67 - 4.17^2}$$ = ±7.02 rad/ms。包络线的时间常数是 1/(4.17 /ms) = 0.24 ms，振荡频率是 7.02 rad/ms ÷ 2π = 1.12 kHz。

</details>

## AIPE 中的应用

[dq 坐标系与电流环](../../power-electronics/ac-dc-and-dc-ac/dq-frame-and-current-loop.zh-CN.md)用两个方程把一对电流转到旋转的坐标轴上：这两个方程就是一个 2×2 矩阵的两行。实验 `labs/power-electronics/buck_switching.py` 按开关区间逐段积分 Buck 变换器的两个状态方程。取平均的做法留给[平均法与 Buck 变换器的小信号模型](../../power-electronics/modelling-and-control/averaging-and-the-buck-small-signal-model.zh-CN.md)一课。

本课不需要任何 AIPE 工具。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- G. Strang, *Introduction to Linear Algebra*, 第 5 版, Wellesley-Cambridge Press, 2016：线性方程组求解、行列式、特征值与特征向量各章。
- K. Ogata, *Modern Control Engineering*, 第 5 版, Prentice Hall, 2010：控制系统的状态空间分析一章。
- R. W. Erickson, D. Maksimović, *Fundamentals of Power Electronics*, 第 3 版, Springer, 2020：状态空间平均法一节。
- MIT 18.06SC — Linear Algebra (Fall 2011), https://ocw.mit.edu/courses/18-06sc-linear-algebra-fall-2011/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[磁路、电感与饱和](../electromagnetism/magnetic-circuits-and-inductance.zh-CN.md)。下一课：[传递函数与波特图](../signals/transfer-functions-and-bode-plots.zh-CN.md)。
