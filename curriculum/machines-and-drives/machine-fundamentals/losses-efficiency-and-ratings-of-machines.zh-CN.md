# 损耗、效率与额定值：铭牌承诺了什么

> 模块：`md.electromechanics` · 机电能量转换，第 2 课 · 难度：本科 · 建议用时：45 分钟 · 实验：`labs/machines-and-drives/md_losses_ratings.py`

电机把电功率变成机械功率，其中一部分变成了热。这一课把这些热按来源分开，并说明铭牌上的额定值是对发热、绝缘、磁通和机械强度的承诺。

## 学完能做什么

- 区分电机的铜耗、铁耗和机械损耗，说出每一项怎样随负载和转速变化，并计算某一负载下的效率。
- 说出每个额定值限制的是什么：温度、绝缘、饱和还是机械强度。
- 根据热时间常数计算过载可以持续多久。

## 核心图

![一条从端子到转轴逐渐变窄的功率带。四条细带依次分出：励磁功率、电枢铜耗，过气隙之后是铁耗和摩擦损耗。大部分功率到达转轴](../../../assets/machines-and-drives/machine-fundamentals/md02-flow.zh-CN.svg)

*图 1　课程传动系统的直流电机在额定点：从端子到转轴。*

这台电机是课程传动系统中的直流电机（`labs/machines-and-drives/drive_design.py`）。它的全部参数都是有代表性的假设值，不对应任何产品。[力、转矩与反电动势](force-torque-and-back-emf.zh-CN.md)一课跟踪的是穿过气隙的功率；这一课补上气隙两侧损失的部分。

## 铜耗随电流变化

![四层损耗叠加，横轴为电枢电流。励磁、摩擦和铁耗是高度不变的带；最上面的电枢铜耗按抛物线增大](../../../assets/machines-and-drives/machine-fundamentals/md02-current.zh-CN.svg)

*图 2　额定转速下各项损耗随电枢电流的变化。*

电阻为 $$R$$（Ω）的绕组通过电流 $$i$$（A）时，把功率 $$R\,i^2$$ 变成热，这就是铜耗。这台电机里只有它随负载变化，而且与电流的平方成正比。电流减半，铜耗只剩四分之一。

励磁绕组也有铜耗，但它由单独的电源以恒定功率供电，与负载无关。即使电枢完全没有电流，电机在额定转速下仍然损耗 507 W。

## 铁耗和摩擦随转速变化

![四层损耗叠加，横轴为转速。励磁和电枢铜耗是高度不变的带；其上的摩擦损耗与转速成正比，铁耗随转速的平方增大](../../../assets/machines-and-drives/machine-fundamentals/md02-speed.zh-CN.svg)

*图 3　额定电流下各项损耗随转速的变化。*

转子的铁心在磁场中旋转，它的磁化方向反复改变。磁滞和涡流使铁心发热，这就是铁耗；在本课的模型里它随转速的平方增大。轴承和电刷以摩擦转矩 $$T_\mathrm{f}$$（N m）阻碍转子，这里取为常数，所以摩擦消耗的功率是 $$T_\mathrm{f}\,\omega$$，与角速度 $$\omega$$（rad/s）成正比。

静止时这两项都消失，但铜耗和励磁仍然消耗 584 W，而转轴没有任何输出。

## 效率：到达的功率比付出的功率

![两条效率随电枢电流变化的曲线。两条都从零迅速上升，接近额定电流时趋于平缓；一半额定转速下的曲线位于额定转速曲线的下方](../../../assets/machines-and-drives/machine-fundamentals/md02-efficiency.zh-CN.svg)

*图 4　两种转速下效率随电枢电流的变化。*

效率 $$\eta$$ 是转轴上的功率 $$P_\mathrm{out}$$ 与所付出的电功率 $$P_\mathrm{in}$$ 之比（单位都是 W），励磁功率计算在内：

$$
\eta = \frac{P_\mathrm{out}}{P_\mathrm{in}} = \frac{P_\mathrm{in} - P_\mathrm{loss}}{P_\mathrm{in}}
$$

额定转速下，额定电流时效率为 86.5 %，电流减半时为 81.8 %，只有四分之一时为 69.3 %。轻载的代价很高，因为不随电流变化的损耗一分不少。低速的代价同样高：在一半额定转速和额定电流下效率是 80.5 %，因为铜耗不变，输出却减半。

## 四个额定值，四种限制

![电枢电流与转速的平面，其中有一块阴影区域。它的上边界是额定电流，右边界是额定电压用尽的地方，两者的交点是额定点。上边界以上的一条带标为只能持续有限时间的过载](../../../assets/machines-and-drives/machine-fundamentals/md02-ratings.zh-CN.svg)

*图 5　电流与转速平面上，电机可以长期工作的范围。*

所有损耗最终都变成热，铭牌给出的是电机可以长期运行的数值。额定电流守住的是绕组的温度：绝缘长期过热会迅速老化，标准按允许达到的温度把绝缘分成若干等级。额定电压守住的是绝缘本身，包括匝与匝之间以及绕组对机壳的绝缘。

额定励磁对应铁心饱和之前所能承载的磁通；超过它，再加励磁电流也增加不了多少磁通。额定转速是转子、轴承和换向器的设计转速，因为转子受到的力随转速的平方增大。

电流和电压圈出图 5 中的区域：16 A 时，反电动势加上电阻上的压降在 1496 rpm 用尽 400 V。额定功率就是转轴在这个交点上输出的功率。

## 过载是时间问题

![四行文字给出过载电流、铜耗、绕组最终会稳定到的温升和过载可以持续的时间。下方是绕组温升随时间变化的曲线：从起始值沿指数曲线上升，圆点标出它越过允许温升虚线的位置](../../../assets/machines-and-drives/machine-fundamentals/md02-overload.zh-CN.svg)

*图 6　电流为额定值 1.5 倍的过载期间绕组的温升。在 AIPE 网站上可以改变过载电流。*

绕组不会立刻变热：它的温升以热时间常数 $$\tau$$ 跟随损耗，与[瞬态热设计](../../power-electronics/losses-and-thermal/transient-thermal-design.zh-CN.md)中一样。把温升 $$\vartheta$$ 表示为额定连续运行最终温升的百分数，这个最终温升就是额定值允许的温升。电流为额定值的 $$x$$ 倍时，最终温升是 $$\vartheta_\infty = x^2 \cdot 100\,\%$$；从温升 $$\vartheta_0$$ 出发，绕组按下式变化

$$
\vartheta(t) = \vartheta_\infty - (\vartheta_\infty - \vartheta_0)\,e^{-t/\tau}
$$

温升达到 100 % 时过载必须结束：

$$
t_\mathrm{max} = \tau \ln\frac{\vartheta_\infty - \vartheta_0}{\vartheta_\infty - 100\,\%}
$$

这个模型有意取得很简单：只有一个时间常数，热源只有电枢铜耗。对这类时有时无的负载，标准规定了若干种工作制。

## 算例

课程传动系统的直流电机在额定点；所有数值均为假设值。

1. 输入：电枢取用 400 V × 16 A = 6.40 kW，励磁取用 200 W，合计 6.60 kW。
2. 电枢铜耗：$$R\,i^2$$ = 1.5 Ω × (16 A)² = 384 W。
3. 摩擦消耗 157 W，铁耗 150 W。
4. 转轴：输入减去四项损耗，剩下 5.71 kW，效率为 86.5 %。
5. 过载之前电机带着课程传动系统的风机运行，绕组已稳定在允许温升的 64 %。电流为额定值的 1.5 倍时，最终会稳定在 225 %。
6. $$\tau$$ = 20 min 时，过载可以持续 5.1 min。

以上是在假设参数的模型上所做的计算，不是测量值：热模型只有一个时间常数和一个热源，也不计算任何温度。

## 动手试试

```sh
python labs/machines-and-drives/md_losses_ratings.py
python labs/machines-and-drives/md_losses_ratings.py --overload 2.5
python labs/machines-and-drives/md_losses_ratings.py --preload 0
```

脚本只需要 Python。本课的数值在 `point`、`against_current`、`against_speed`、`ratings` 和 `thermal` 各段。

先预测：用 `--preload 0` 时绕组从冷态开始。同样的过载可以持续的时间大约是原来的两倍，还是比两倍更长？

## 自测

1. 一台电动机从端子取用 2000 W，铜耗 150 W，铁耗 60 W，摩擦损耗 40 W。到达转轴的功率是多少？效率是多少？
2. 某绕组在 10 A 时铜耗为 200 W。15 A 时是多少？5 A 时呢？
3. 一台电机在 1000 rpm 时铁耗为 120 W，摩擦损耗为 80 W。按本课的模型，500 rpm 时这两项损耗各是多少？
4. 下面两种情况各超过了哪个额定值，危险在哪里？(a) 电机在额定电压和额定转速下长期输出比额定值大 30 % 的转矩。(b) 为了提高每安培的转矩，把励磁电流调到额定值以上。
5. 某绕组的热时间常数为 30 min。它带一半额定电流运行了数小时，然后改带两倍额定电流。这种状态可以持续多久？

<details><summary>答案</summary>

1. 损耗为 150 W + 60 W + 40 W = 250 W，所以到达转轴的是 2000 W − 250 W = 1750 W。$$\eta$$ = 1750 W / 2000 W = 87.5 %。
2. 铜耗与电流的平方成正比。15 A 时为 200 W × 1.5² = 450 W；5 A 时为 200 W × 0.5² = 50 W。
3. 铁耗与转速的平方成正比：120 W × 0.5² = 30 W。摩擦转矩不变，所以摩擦功率与转速成正比：80 W × 0.5 = 40 W。
4. (a) 额定电流：转矩要靠电流，铜耗增大到 1.3² = 1.69 倍，绕组的温度超出绝缘所能长期承受的范围。(b) 额定励磁：铁心饱和，磁通和每安培的转矩增加很少，励磁绕组却更热。
5. 一半电流对应允许温升的 0.5² × 100 % = 25 %，两倍电流最终会稳定在 2² × 100 % = 400 %。$$t_\mathrm{max}$$ = 30 min × ln((400 − 25) / (400 − 100)) = 30 min × ln 1.25 = 6.7 min。

</details>

## AIPE 中的应用

本课的损耗就是课程传动系统中直流电机的损耗，该传动系统把电枢电流限制在额定值，原因正在这里。热的部分以[热网络与散热器选型](../../power-electronics/losses-and-thermal/thermal-networks-and-heatsink-selection.zh-CN.md)为依据。本课不需要任何 AIPE 工具。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- A. E. Fitzgerald, C. Kingsley, S. D. Umans, *Electric Machinery*, 第 6 版, McGraw-Hill, 2003：讲电机性能工程问题的附录，其中讨论损耗、额定值和发热。
- S. J. Chapman, *Electric Machinery Fundamentals*, 第 5 版, McGraw-Hill, 2012：直流电机基础一章中关于功率流向和损耗的部分。
- MIT 6.685 — Electric Machines (Fall 2013), https://ocw.mit.edu/courses/6-685-electric-machines-fall-2013/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

本课以[力、转矩与反电动势：磁场中的一个线圈](force-torque-and-back-emf.zh-CN.md)和[热网络与散热器选型](../../power-electronics/losses-and-thermal/thermal-networks-and-heatsink-selection.zh-CN.md)为基础。上一课：[力、转矩与反电动势：磁场中的一个线圈](force-torque-and-back-emf.zh-CN.md)。下一课：[电力变压器：试验、损耗与电压调整率](transformer-tests-losses-and-regulation.zh-CN.md)。
