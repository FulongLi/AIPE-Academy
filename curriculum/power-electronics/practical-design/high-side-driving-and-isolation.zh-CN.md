# 上管驱动、自举与隔离

> 模块：`pe.gate-driving` · 栅极驱动与保护，第 2 课（共 3 课）· 难度：本科 · 建议用时：45 分钟 · 实验：`labs/power-electronics/gate_drive_high_side.py`

桥臂上管的源极接在开关节点上，而这个节点在两条母线之间来回跳变。上管的驱动器必须跟着它一起跳。本课给出实现这一点的两种办法及其参数，并说明各自适用的场合。

## 学完能做什么

- 解释上管驱动器为什么需要浮动电源。
- 确定自举电容的大小，并找出它对占空比和导通时间的限制。
- 在自举与隔离电源之间做出选择，并给出隔离所需的共模抗扰度。

## 核心图

![两条矩形波形：开关节点在 0 V 与 800 V 之间跳变，而以该节点为参考的上管栅极电压只在 −4 V 与 +18 V 之间变化](../../../assets/power-electronics/devices-and-gate-driving/d5-floating-reference.zh-CN.svg)

*图 1　开关节点的电压，以及以它为参考的上管栅极电压。*

## 会移动的参考点

![带自举电源的一个桥臂：下管侧电源经电阻和二极管给电容充电，电容接在上管驱动器的电源引脚与开关节点之间](../../../assets/power-electronics/devices-and-gate-driving/d5-bootstrap-circuit.zh-CN.svg)

*图 2　上管驱动器的自举电源。*

栅极电压总是相对器件自己的源极来衡量。对下管，源极就是负母线，控制器也在这个电位上。对上管，源极是开关节点 $$v_{sw}$$。

因此上管驱动器的电源和输入信号都必须浮在 $$v_{sw}$$ 上。最简单的浮动电源是一个电容，如图 2 所示。

## 自举：下管导通时补充电荷

![三个开关周期内的自举电压：每次开通时下跳一步，上管导通期间缓慢下降，下管导通时得到补充](../../../assets/power-electronics/devices-and-gate-driving/d5-bootstrap-voltage.zh-CN.svg)

*图 3　上管在每个周期的大部分时间导通时的自举电压。*

下管导通时，开关节点位于负母线，下管侧电源 $$V_{CC}$$ 经二极管给自举电容充电。节点跳到高电位后，二极管截止，上管驱动器只靠这个电容供电。

在下一次补充之前，它要提供栅极电荷，还要在导通时间 $$t_{on}$$ 内提供驱动器自身的静态电流 $$I_q$$。若允许它的电压下降 $$\Delta V$$：

$$
C_{boot} \ge \frac{Q_G + I_q\,t_{on}}{\Delta V}
$$

电容补充电荷也需要时间，大约是自举电阻与 $$C_{boot}$$ 时间常数的几倍。下管至少要导通这么长时间，这就限制了上管的占空比。

## 自举的尽头

![对数坐标上最小自举电容随不补充电荷的导通时间的变化：一个开关周期需 0.34 μF，3.3 ms 需 6.8 μF，20 ms 需 40 μF](../../../assets/power-electronics/devices-and-gate-driving/d5-capacitance-vs-on-time.zh-CN.svg)

*图 4　最小自举电容随不补充电荷的时间的变化。*

只要下管有规律地导通，自举就能工作。上管持续导通时它就失效了：占空比 100 % 时、传动系统静止时，或者不连续调制的钳位区间内。

它也只能提供一个电压。需要负关断电压的栅极，靠一个二极管和一个电容是不够的。

在低压、普通 PWM 的场合，自举是最便宜的方案，也是通常的做法。

## 隔离电源

![方框图：控制器和隔离电源的原边处于控制电位，电源副边和驱动器位于开关节点一侧，中间是隔离带，隔离带上有寄生电容](../../../assets/power-electronics/devices-and-gate-driving/d5-isolated-circuit.zh-CN.svg)

*图 5　隔离驱动器与隔离电源。*

通用的办法是给上管驱动器配一个专用的小型隔离电源，输出一正一负两个电压，并让栅极信号跨过隔离带传送。这样导通时间和占空比都不受限制。

这个电源要提供第 4 课的驱动功率，再加上驱动器的静态功耗。每个开关只需要零点几瓦。

## 什么跨过了隔离带

![隔离电容为 2 pF 和 10 pF 时，流过它的电流随开关节点电压变化率的变化，并标出算例中的变化率](../../../assets/power-electronics/devices-and-gate-driving/d5-common-mode-current.zh-CN.svg)

*图 6　流过隔离电容的共模电流。*

隔离并不完美：信号隔离器和电源变压器在隔离带两侧都有一个很小的电容 $$C_{iso}$$。开关节点每跳变一次，就有电流流过它：

$$
i_{cm} = C_{iso}\,\frac{\mathrm{d}v_{sw}}{\mathrm{d}t}
$$

这个电流流入控制侧，可能破坏栅极信号。因此隔离器会标明共模瞬态抗扰度，即它还能正确传递信号的最大变化率。它必须高于开关节点的变化率并留有裕量，这也是开关不要比需要的更快的理由之一。

## 算例

10 kW 逆变器一个桥臂的上管，使用代表性 MOSFET。电源、驱动器和隔离带的各项参数均为**假设值**，取常见量级。

1. 开关节点：800 V，变化率 29.1 V/ns，即第 3 课的开通变化率。
2. 自举电压：18 V 电源减去二极管压降 0.8 V，为 17.2 V。栅压从 0 V 到 17.2 V 的栅极电荷为 68.0 nC。
3. 普通 PWM：一个周期 99.5 μs 内驱动器消耗 1 mA，电容失去 68.0 nC + 99.5 nC = 167.5 nC。允许下降 0.5 V 时需要 0.335 μF；取两倍并向上取标称值，为 0.68 μF。
4. 经 5 Ω 补充电荷需要 3 × 5 Ω × 0.68 μF = 10.2 μs。上管最多能在 89.7 % 的周期内导通。
5. 50 Hz 下钳位 60° 时，上管连续导通 3.33 ms。这时电荷为 3.40 μC，最小电容 6.80 μF，是前者的二十倍。
6. 隔离电源：驱动功率 17.2 mW，加上静态功耗 5 mA × 22 V，共 0.127 W。
7. 隔离带：29.1 V/ns 下，2 pF 流过 0.058 A，10 pF 流过 0.291 A。取两倍裕量，隔离需要 58.2 V/ns 的抗扰度。

这个器件关断时需要 −4 V，一个自举电容不够，因此本设计采用隔离电源和隔离驱动器。以上是模型计算结果和假设的元件参数，不是测量值。

## 动手试试

```sh
python labs/power-electronics/gate_drive_high_side.py
python labs/power-electronics/gate_drive_high_side.py --clamp-time 0.02
python labs/power-electronics/gate_drive_high_side.py --f-sw 100000 --droop 0.3
```

脚本只需要 Python。先预测：100 kHz 时，最小自举电容是变大还是变小？

## 自测

1. 上管驱动器为什么不能直接用下管驱动器的电源供电？
2. $$Q_G$$ = 50 nC，$$I_q$$ = 0.5 mA，导通时间 200 μs，允许下降 0.3 V。求最小自举电容。
3. 某桥臂必须以 100 % 占空比运行数秒。这对自举电源意味着什么？
4. 隔离电容 5 pF，变化率 50 V/ns：流过隔离带的电流是多少？
5. 为什么开关速度高对栅极驱动的隔离是一种负担？

<details><summary>答案</summary>

1. 它的参考点是开关节点，上管导通时该节点位于正母线。以负母线为参考的电源，这时比需要的位置低几百伏。
2. 电荷 50 nC + 0.5 mA × 200 μs = 150 nC，150 nC/0.3 V = 0.5 μF。
3. 行不通：电容始终得不到补充，电压降到欠压阈值后驱动器就会锁定。需要隔离电源，或者用电荷泵持续给电容补充电荷。
4. 5 pF × 50 V/ns = 0.25 A。
5. 共模电流与变化率成正比，而隔离器只能在其额定变化率以内正确传递信号。

</details>

## AIPE 中的应用

目前还没有 AIPE 工具负责上管电源的设计；在 AIPE 的各个仓库中，只有本实验做了这件事。

它所需的最长导通时间来自调制方式。不连续调制每次把一个桥臂钳位在母线上 60°，它是[三次谐波注入与空间矢量调制](../ac-dc-and-dc-ac/third-harmonic-injection-and-svm.zh-CN.md)一课中公共信号的又一种选法，那一课没有讲到。[AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/three-phase-inverter.md) 计算的是正弦-三角波调制的栅极信号，这种调制下每个桥臂在每个载波周期都动作。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- N. Mohan, T. M. Undeland, W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 第 3 版, Wiley, 2003：栅极与基极驱动电路一章。
- R. W. Erickson, D. Maksimović, *Fundamentals of Power Electronics*, 第 3 版, Springer, 2020。
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[栅极驱动必须做到什么](gate-drive-requirements.zh-CN.md)。下一课：[死区、米勒误导通与保护](dead-time-miller-turn-on-and-protection.zh-CN.md)。
