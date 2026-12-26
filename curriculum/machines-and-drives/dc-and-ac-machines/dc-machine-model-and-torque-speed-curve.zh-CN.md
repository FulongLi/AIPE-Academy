# 直流电机：电枢回路与机械特性

> 模块：`md.dc-machines` · 直流电机，第 1 课 · 难度：本科 · 建议用时：50 分钟 · 实验：`labs/machines-and-drives/md_dc_machine.py`

从电刷看进去，直流电机近似一段短路，里面串着一个随转速增大的电压。这一课把这个回路变成一条转矩随转速变化的直线，并说明什么能移动这条直线，以及为什么这种电机从不直接合闸起动。

## 学完能做什么

- 写出电枢回路的方程，并由电压、电阻和电机常数预测带负载时的转速、电流和转矩。
- 画出机械特性直线，并用电枢电压和励磁移动它。
- 计算起动过程的电气时间常数和机械时间常数。

## 核心图

![一幅电路图：直流电源，上面的线路中串有电阻和电感，直流电机的电枢画成带两个电刷的圆，闭合回路。电机旁的箭头表示反电动势。转轴把电机与代表风机的方框连在一起。下方的文字给出回路方程](../../../assets/machines-and-drives/dc-and-ac-machines/md05-circuit.zh-CN.svg)

*图 1　课程传动系统直流电机的电枢回路，轴上带着风机。*

[力、转矩与反电动势](../machine-fundamentals/force-torque-and-back-emf.zh-CN.md)一课已经说明：换向器使转矩保持一个方向，同一个常数 $$k$$ 同时给出 $$T = k\,i$$ 和 $$e = k\,\omega$$。于是在两个电刷之间，电枢就是电阻 $$R$$（Ω）、电感 $$L$$（H）与反电动势的串联：

$$
v = R\,i + L\,\frac{di}{dt} + k\,\omega
$$

这台电机是课程传动系统中的直流电机（`labs/machines-and-drives/drive_design.py`）。它的参数都是有代表性的假设值，不对应任何产品。它的励磁由单独的电源供电，励磁决定 $$k$$。

## 稳态时转矩沿一条直线下降

![一条转矩随转速变化的直线，从静止时的最大值下降到空载转速处的零。靠近下端的圆点是额定点，虚线标出额定转矩](../../../assets/machines-and-drives/dc-and-ac-machines/md05-line.zh-CN.svg)

*图 2　电枢电压 400 V、额定励磁下的机械特性。*

稳态时电流不变，电感上没有电压：$$v = R\,i + k\,\omega$$。代入 $$i = T/k$$，就得到转矩随转速变化的一条直线：

$$
T = \frac{k}{R}\,(v - k\,\omega)
$$

这条直线有两个端点。在空载转速 $$v/k$$ 处（这里是 1592 rpm），反电动势等于电压，没有电流。静止时没有反电动势，只有电阻限制电流：$$v/R$$ = 267 A，对应 640 N m。

额定电流 16 A 只用到直线最下面的一段。从空载到额定电流，转速只下降 10 rad/s：电机带上负载后转速几乎不变。

## 负载决定工作点，电枢电压移动直线

![九条陡峭的平行直线，分别是九个电枢电压下转矩随转速的变化，另有一条随转速平方上升的风机负载曲线。所选电压的直线加粗，圆点标出它与负载曲线的交点。几行文字给出电压、转速、电流和转矩](../../../assets/machines-and-drives/dc-and-ac-machines/md05-voltage.zh-CN.svg)

*图 3　九个电枢电压下的直线和风机负载。在 AIPE 网站上可以改变电枢电压。*

课程传动系统的负载是一台风机：一个摩擦转矩，加上随转速平方增大的转矩，在额定转速下合计为额定转矩的 80 %。电机稳定在气隙转矩等于这个负载转矩（含摩擦）的地方。400 V 时是 1513 rpm 和 13.1 A。

设计把铁耗记作功率，额定转速下为 150 W。这个转矩平衡没有计入它，因为折成转矩在额定转速下只有 0.96 N m；实验脚本把它从轴上的功率中扣除。

电压降低时直线向左平移，斜率不变：空载转速是 $$v/k$$，而斜率 $$k^2/R$$ 中没有电压。200 V 时工作点在 774 rpm。调速系统就是用电枢电压来设定转速的。

## 励磁减弱：转速更高，每安培的转矩更小

![同一电压下转矩随转速变化的三条直线，分别对应额定励磁和两种较弱的励磁。励磁越弱，空载转速越靠右，直线越平。一条风机负载曲线与三条直线相交，圆点标出交点](../../../assets/machines-and-drives/dc-and-ac-machines/md05-field.zh-CN.svg)

*图 4　电枢电压 400 V、三种励磁下的直线，带风机负载。*

常数 $$k$$ 随励磁变化。励磁减弱时，空载转速 $$v/k$$ 升高，直线变平，因为它的斜率是 $$k^2/R$$。励磁为额定值的 80 % 时，空载转速为 1989 rpm。

这时每一牛·米转矩都要更多的电流。带这台风机时，电机会运行在 1815 rpm，电流达到 23.3 A，超过额定的 16 A。弱磁用于高于额定转速、而且负载轻到电流允许的场合。

## 起动：两个时间常数

![在静止状态下合上全电压之后，随时间变化的两条曲线。电枢电流迅速上升到一个峰值，它远高于额定电流而低于堵转电流，然后回落到稳态值。转速上升，略微超过最终值后稳定下来](../../../assets/machines-and-drives/dc-and-ac-machines/md05-start.zh-CN.svg)

*图 5　在静止状态下合上 400 V 之后的电流和转速；仿真结果。*

电机在电感中储能，也在转子和负载的转动惯量 $$J$$（kg m²）中储能。每一处储能给出一个时间常数：

$$
\tau_e = \frac{L}{R}, \qquad \tau_m = \frac{J\,R}{k^2}
$$

转速不变时，电流以 $$\tau_e$$ = 13.3 ms 趋于稳定，这就是[电容、电感与 RC/RL 暂态](../../foundations/circuits/capacitors-inductors-and-rc-rl-transients.zh-CN.md)一课中的暂态。$$\tau_m$$ = 26.0 ms 是堵转转矩把这个转动惯量加速到空载转速所需的时间。

合闸瞬间还没有反电动势，电流朝着堵转电流上升。转速跟上来的速度几乎同样快，电流在 21 ms 后达到峰值 171 A，是额定电流的 10.7 倍。

换向器、电刷和转轴都不是按这样的电流设计的。因此电枢电压要随转速逐步升高，调速系统把电流限制在 16 A。

## 算例

课程传动系统的直流电机；所有数值均为假设值。

1. 额定点：400 V、16 A 时，1.5 Ω 的电阻上压降为 24 V，所以反电动势为 376 V。
2. 转速和转矩：$$k$$ = 2.4 V s/rad，$$\omega = e/k$$ 为 1496 rpm，$$T = k\,i$$ = 38.4 N m。
3. 直线的端点：空载时 $$v/k$$ 为 1592 rpm，静止时 $$v/R$$ = 267 A。
4. 带风机时：直线与负载曲线相交于 1513 rpm 和 13.1 A。
5. 起动：$$\tau_e$$ = 13.3 ms，$$\tau_m$$ = 26.0 ms；直接合闸时电流峰值为 171 A。

以上是对参数恒定、电源理想的模型所作的计算和仿真，不是测量值。

## 动手试试

```sh
python labs/machines-and-drives/md_dc_machine.py
python labs/machines-and-drives/md_dc_machine.py --voltage 200
python labs/machines-and-drives/md_dc_machine.py --field 0.8
```

脚本只需要 Python。本课的数值在 `rated`、`line`、`point`、`against_voltage`、`against_field` 和 `start` 各段。

先预测：电枢电压减半时，空载转速、堵转电流以及从空载到额定电流的转速降各会怎样变化？

## 自测

1. 一台电机的常数为 0.5 V s/rad，电枢电阻为 2 Ω，电枢电压为 100 V。它的空载转速、堵转电流和堵转转矩各是多少？
2. 第 1 题的电机带 5 N m 的负载。它的电流、反电动势和转速各是多少？
3. 电压降到 60 V，负载仍要求 5 N m。现在的转速是多少？比新的空载转速低多少？
4. 在 100 V、5 N m 下把励磁减弱到 80 %。电流和转速各是多少？
5. 第 1 题的电机电枢电感为 10 mH，带动的转动惯量为 0.02 kg m²。它的两个时间常数各是多少？两者之比说明直接起动时的电流会怎样？

<details><summary>答案</summary>

1. 空载转速 $$v/k$$ = 100 V / 0.5 V s/rad = 200 rad/s。堵转电流 $$v/R$$ = 100 V / 2 Ω = 50 A，转矩为 0.5 N m/A × 50 A = 25 N m。
2. $$i = T/k$$ = 5 N m / 0.5 N m/A = 10 A。电阻上的压降为 2 Ω × 10 A = 20 V，所以 $$e$$ = 80 V，$$\omega = e/k$$ = 160 rad/s。
3. 电流仍是 10 A，压降仍是 20 V，所以 $$e$$ = 40 V，转速为 80 rad/s。空载转速为 60 V / 0.5 V s/rad = 120 rad/s：转速比它低 40 rad/s，与原来相同。
4. $$k$$ = 0.4 V s/rad。电流为 5 N m / 0.4 N m/A = 12.5 A，压降为 25 V，所以 $$e$$ = 75 V，转速为 75 V / 0.4 V s/rad = 187.5 rad/s：转速更高，电流更大。
5. $$\tau_e = L/R$$ = 0.01 H / 2 Ω = 5 ms。$$\tau_m = J R/k^2$$ = 0.02 kg m² × 2 Ω / (0.5 V s/rad)² = 160 ms。转速比电流慢得多，所以直接起动时，反电动势还没有建立，电流就已接近 50 A 的堵转电流。

</details>

## AIPE 中的应用

本课的电枢回路和风机负载，是本课程中所有驱动这台直流电机的课的被控对象。[损耗、效率与额定值：铭牌承诺了什么](../machine-fundamentals/losses-efficiency-and-ratings-of-machines.zh-CN.md)一课跟踪同一台电机从端子到转轴的功率。本课不需要任何 AIPE 工具。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- A. E. Fitzgerald, C. Kingsley, S. D. Umans, *Electric Machinery*, 第 6 版, McGraw-Hill, 2003：直流电机一章。
- N. Mohan, *Electric Machines and Drives: A First Course*, Wiley, 2012：直流电动机传动一章。
- MIT 6.685 — Electric Machines (Fall 2013), https://ocw.mit.edu/courses/6-685-electric-machines-fall-2013/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

本课以[力、转矩与反电动势：磁场中的一个线圈](../machine-fundamentals/force-torque-and-back-emf.zh-CN.md)和[电容、电感与 RC/RL 暂态](../../foundations/circuits/capacitors-inductors-and-rc-rl-transients.zh-CN.md)为基础。上一课：[绕组与旋转磁场](../machine-fundamentals/windings-mmf-and-the-rotating-field.zh-CN.md)。下一课：[机械侧：负载、转动惯量与四象限运行](../drives-and-control/mechanical-load-and-four-quadrant-operation.zh-CN.md)。
