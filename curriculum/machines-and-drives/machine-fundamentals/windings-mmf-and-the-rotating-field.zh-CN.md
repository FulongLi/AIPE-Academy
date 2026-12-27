# 绕组与旋转磁场

> 模块：`md.rotating-fields` · 绕组与旋转磁场，第 1 课 · 难度：本科 · 建议用时：45 分钟 · 实验：`labs/machines-and-drives/md_rotating_field.py`

交流电机的定子并不转动，它产生的磁场却在旋转。这一课说明三个静止的绕组怎样做到这一点，磁场转得多快，又怎样让它反转。

## 学完能做什么

- 画出一相绕组沿气隙圆周的磁动势，并指出它的基波。
- 说明相隔 120° 的三个绕组通入对称电流后，合成一个大小不变的旋转磁场，并把它与逆变器各课的空间矢量联系起来。
- 由频率和极对数计算同步转速，并通过对调两相使磁场反转。

## 核心图

![沿转轴方向看定子：三条虚线是 a、b、c 三个绕组的轴线，彼此相隔三分之一周；每个绕组画成一个线圈，两条边上各有一个圆点或叉号；穿过圆心的粗箭头是它们合成的磁场](../../../assets/machines-and-drives/machine-fundamentals/md04-stator.zh-CN.svg)

*图 1　时刻 $$\omega t$$ = 60° 沿转轴方向看到的定子；每个绕组画成一个线圈。*

本课的极对数和频率取自课程传动系统的两台交流电机（`labs/machines-and-drives/drive_design.py`）。这套设计的全部参数都是有代表性的假设值，不对应任何产品。设计中没有绕组数据，所以这里的磁场都是相对值：一相所能达到的峰值为 1。

## 一个绕组沿气隙产生一个波

![气隙一周内的两幅曲线：一个线圈的波是方波，三个线圈并排的波呈阶梯状上升；每幅图中的虚线余弦是基波](../../../assets/machines-and-drives/machine-fundamentals/md04-mmf.zh-CN.svg)

*图 2　一个线圈和 3 个线圈并排时的磁动势，以及各自的基波。*

气隙上位置 $$\theta$$ 处的磁动势，是在那里推动磁通穿过气隙的电流，单位是安匝，见[磁路、电感与饱和](../../foundations/electromagnetism/magnetic-circuits-and-inductance.zh-CN.md)。一个线圈在自己的一侧把磁通向外推，在另一侧向里推：这是方波，在线圈安匝数的正、负一半之间跳变。它的基波，也就是沿气隙一周为一个周期、与它最贴近的正弦波，高度是它的 $$4/\pi$$ = 1.27 倍。

实际的绕组把线匝分布在若干个槽里。3 个线圈并排、彼此相隔 $$\theta$$ 的 20° 时，波形呈阶梯状上升：五次谐波从基波的 20 % 降到 4.5 %。三次谐波只从 33 % 降到 23 %，但电流对称时，三相的三次谐波在合成中互相抵消。

下面只考虑基波。a 相通入电流 $$\cos\omega t$$ 时，基波为

$$
F_a(\theta, t) = \cos\omega t\,\cos\theta
$$

这个波停在绕组的轴线上，只改变大小：单独一相产生的是脉振磁场。

## 三个绕组产生一个行进的波

![定子的示意图，标出此刻的电流和磁场的箭头；下方是气隙一周内的曲线：三条余弦固定在各自绕组的轴线上，它们的和是一条更大的余弦，峰值处有标记](../../../assets/machines-and-drives/machine-fundamentals/md04-field.zh-CN.svg)

*图 3　$$\omega t$$ = 60° 时三相的贡献及其合成。在 AIPE 网站上可以改变时刻。*

b、c 两个绕组沿圆周再转过 120° 和 240°，它们的电流在时间上滞后 120° 和 240°，见[Three-phase system fundamentals: balanced operation, power and the per-unit system](../../power-systems/ac-power-networks/three-phase-fundamentals.md)（英文）。把三个波相加：

$$
F(\theta, t)
$$

$$
{} = \sum_{k=0}^{2} \cos(\omega t - k\,120^\circ)\,\cos(\theta - k\,120^\circ)
$$

$$
{} = \tfrac32 \cos(\theta - \omega t)
$$

合成的是一个幅值恒为 1.50 的波，峰值位于 $$\theta = \omega t$$。在图示的时刻，三相电流分别是峰值的 +0.50、+0.50 和 −1.00，磁场的峰值在 60°。实验脚本在相隔 30° 的十二个时刻都得到同样的结果。

原因是：每个脉振的波都可以看成两个幅值为 0.50、朝相反方向行进的波。三个正向行进的波彼此重合；三个反向行进的波相隔 120°，互相抵消。

## 极对数决定转速

![两个圆环，各自分成依次标着 N 和 S 的磁极，一个有四个极，一个有八个极；环外的箭头表示磁场在一个周期内转过多远：从一个 N 极到下一个 N 极](../../../assets/machines-and-drives/machine-fundamentals/md04-speed.zh-CN.svg)

*图 4　课程传动系统两台交流电机中磁场的磁极。*

前面的 $$\theta$$ 走过 360°，对应一个 N 极和一个 S 极。绕组可以沿定子圆周把这个图样重复 $$p$$ 次：这时电机有 $$p$$ 对极，$$\theta$$ 称为电角度，是定子机械角度的 $$p$$ 倍。每个周期磁场仍然前进一对极，现在只相当于 $$1/p$$ 周。频率为 $$f$$（Hz）时，磁场的转速（rpm）即同步转速为

$$
n_s = \frac{60\,f}{p}
$$

## 对调两根线，磁场反转

![同一定子在同一时刻的两幅示意图：左图中磁场逆时针转过一个角度；右图中 b、c 两相的电流对调，磁场顺时针转过同样的角度](../../../assets/machines-and-drives/machine-fundamentals/md04-reversal.zh-CN.svg)

*图 5　$$\omega t$$ = 60° 时的定子：电源接法不变，以及对调两根线之后。*

把两个绕组（比如 b 和 c）的电源线对调。这时 b 相绕组通入滞后 240° 的电流，c 相绕组通入滞后 120° 的电流。

合成变为 $$\tfrac32\cos(\theta + \omega t)$$：同一个波，朝反方向行进。在图示的时刻，它的峰值由原来的 60° 变到 300°。

## 同一个磁场，用空间矢量来表示

![三个箭头首尾相接，各自沿所属绕组的轴线，长度等于该相电流；第四个箭头从原点指向这条链的末端：它是三者之和，与 a 相轴线的夹角为 ωt](../../../assets/machines-and-drives/machine-fundamentals/md04-vector.zh-CN.svg)

*图 6　$$\omega t$$ = 40° 时，三相的贡献画成沿各自绕组轴线的箭头。*

把每一相的贡献画成沿其绕组轴线的箭头，长度等于该相电流，再把箭头相加。电流为 +0.77、+0.17 和 −0.94 时，和是一个长度 1.50、位于 40° 的箭头：它指向磁场的峰值。[从直流到三相交流：两电平逆变桥](../../power-electronics/ac-dc-and-dc-ac/two-level-inverter-switching-states.zh-CN.md)用同样的办法由三相的量构成空间矢量，只是乘了系数 2/3：

$$
x_\alpha = \frac{2x_a - x_b - x_c}{3}, \qquad x_\beta = \frac{x_b - x_c}{\sqrt 3}
$$

对这组电流，矢量的长度为 1.00，即相电流的峰值，角度为 40°。所以定子电流的空间矢量说明了它们的磁场指向哪里、有多强。

## 算例

课程传动系统的两台交流电机；所有数值均为假设值。

1. 感应电机：2 对极，50 Hz，所以 $$n_s = 60\,f/p$$ = 1500 rpm。
2. 一个周期为 20 ms。在这段时间里磁场走过一对极：定子圆周的 180°。
3. 永磁电机：4 对极。要达到 3000 rpm，需要 $$f = p\,n_s/60$$ = 200 Hz，每个周期它的磁场转过定子圆周的 90°。
4. $$\omega t$$ = 60° 时，三相电流分别是峰值的 +0.50、+0.50 和 −1.00。三个波合成一个幅值 1.50 的波，峰值位于 $$\theta$$ 的 60° 处。
5. 在定子上，这个峰值距 a 相轴线的角度，感应电机是 30°，永磁电机是 15°。
6. 对调两根线后，感应电机的磁场以 −1500 rpm 旋转。

以上是用假设值对理想绕组的计算，不是测量值。

## 动手试试

```sh
python labs/machines-and-drives/md_rotating_field.py
python labs/machines-and-drives/md_rotating_field.py --angle 150
python labs/machines-and-drives/md_rotating_field.py --frequency 60
```

脚本只需要 Python。`field` 一段按你给定的频率和极对数给出结果。

先预测：感应电机改用 60 Hz 供电。它的磁场转得多快？一个周期内磁场沿定子圆周转过多少度？

## 自测

1. 一台六极电机由 50 Hz 供电。它的磁场转速是多少？要达到 1800 rpm，需要多高的频率？
2. 一台四极感应电机接在 50 Hz 电源上，带动的风机转向反了。应该改动什么？改动后磁场的转速是多少？
3. 一台四极电机通入峰值 10 A 的对称电流。$$\omega t$$ = 90° 时，三相电流各是多少？磁场的峰值在哪里？
4. 一个线圈的方波在 ±200 A 之间跳变。它的基波和五次谐波各有多大？
5. 某一时刻的电流为 $$i_a$$ = 6 A、$$i_b$$ = −2 A、$$i_c$$ = −4 A。求空间矢量，并说明磁场的峰值在哪里。

<details><summary>答案</summary>

1. 六极就是 3 对极：$$n_s$$ = 60 × 50 Hz / 3 = 1000 rpm。要达到 1800 rpm，$$f = p\,n_s/60$$ = 3 × 1800 / 60 = 90 Hz。
2. 对调三根电源线中的任意两根。磁场的转速与原来相同，60 × 50 Hz / 2 = 1500 rpm，方向相反。
3. $$i_a$$ = 10 A × cos 90° = 0 A，$$i_b$$ = 10 A × cos(90° − 120°) = 8.66 A，$$i_c$$ = 10 A × cos(90° − 240°) = −8.66 A。峰值位于 $$\theta = \omega t$$ = 90°，电机有 2 对极，所以在定子上距 a 相轴线 45°。
4. 基波：$$4/\pi$$ × 200 A = 255 A。五次谐波是它的五分之一，即 51 A。
5. $$i_\alpha$$ = (2 × 6 A + 2 A + 4 A)/3 = 6 A，$$i_\beta$$ = (−2 A + 4 A)/√3 = 1.15 A。矢量的长度为 6.11 A，与 a 相轴线成 10.9°，磁场的峰值就在那里。

</details>

## AIPE 中的应用

本课的空间矢量，正是 [dq 坐标系与电流环](../../power-electronics/ac-dc-and-dc-ac/dq-frame-and-current-loop.zh-CN.md)所控制的那个矢量，所以带有该电流环的逆变器决定了电机磁场的指向。转子在比它转得快的磁场里，或者在与它同步的磁场里会怎样，是每一种交流电机各自回答的问题。本课不需要任何 AIPE 工具。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- A. E. Fitzgerald, C. Kingsley, S. D. Umans, *Electric Machinery*, 第 6 版, McGraw-Hill, 2003：旋转电机基础一章，其中讲分布绕组的磁动势和旋转磁场。
- N. Mohan, *Electric Machines and Drives: A First Course*, Wiley, 2012：用空间矢量引入交流电机的各章。
- MIT 6.685 — Electric Machines (Fall 2013), https://ocw.mit.edu/courses/6-685-electric-machines-fall-2013/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

本课以[Three-phase system fundamentals: balanced operation, power and the per-unit system](../../power-systems/ac-power-networks/three-phase-fundamentals.md)（英文）、[磁路、电感与饱和](../../foundations/electromagnetism/magnetic-circuits-and-inductance.zh-CN.md)、[力、转矩与反电动势：磁场中的一个线圈](force-torque-and-back-emf.zh-CN.md)和[从直流到三相交流：两电平逆变桥](../../power-electronics/ac-dc-and-dc-ac/two-level-inverter-switching-states.zh-CN.md)为基础。上一课：[电力变压器：试验、损耗与电压调整率](transformer-tests-losses-and-regulation.zh-CN.md)。下一课：[直流电机：电枢回路与机械特性](../dc-and-ac-machines/dc-machine-model-and-torque-speed-curve.zh-CN.md)。
