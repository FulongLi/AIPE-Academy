# 死区、米勒误导通与保护

> 模块：`pe.gate-driving` · 栅极驱动与保护，第 3 课（共 3 课）· 难度：本科 · 建议用时：50 分钟 · 实验：`labs/power-electronics/gate_drive_dead_time.py`

串联跨接在直流母线上的两个开关绝不能同时导通；而一旦真的出了故障，栅极驱动就是最后一道防线。本课设定死区时间，让关断的开关保持关断，并为切断短路安排时间预算。

## 学完能做什么

- 根据开关延迟设定死区时间，并说明它在电压和畸变上的代价。
- 检查另一个开关开通时，处于关断状态的开关能否保持关断，并选择对策。
- 对照器件的短路耐受时间，安排短路检测与关断的时间预算。

## 核心图

![一个周期内上管和下管的栅极指令，中间有两段死区，以及两种电流方向下的输出电压](../../../assets/power-electronics/devices-and-gate-driving/d6-dead-time.zh-CN.svg)

*图 1　一个桥臂的栅极指令及其输出电压。死区画得远比实际长。*

## 死区要多长

![时间轴：退出的沟道在指令之后还要导通 107 ns；没有死区时接替的沟道 12 ns 后就导通；加入 150 ns 死区后它在 162 ns 后导通](../../../assets/power-electronics/devices-and-gate-driving/d6-timing.zh-CN.svg)

*图 2　桥臂两个沟道各自导通的时间，由电路模型算出。*

开关并不是在关断指令发出时就停止导通：讲[开关行为](../devices-and-components/conduction-and-switching-behaviour.zh-CN.md)的那一课已经说明，它的栅极先得放电并走完平台；它开通前的延迟则更短。

如果中间不留间隔，接替的沟道会在退出的沟道还导通时就打开，每个周期都发生一次短路。死区时间 $$t_d$$ 必须覆盖两者之差：

$$
t_d \ge t_{off,max} - t_{on,min} + \Delta t_{driver}
$$

其中 $$\Delta t_{driver}$$ 是驱动器延迟的离散程度，最长和最短要在各种温度和电流下取。

## 死区的代价

![基波电压误差和 5 次谐波电流（均以百分比表示）随死区时间成正比上升，直到 2 μs](../../../assets/power-electronics/devices-and-gate-driving/d6-voltage-error.zh-CN.svg)

*图 3　死区对 10 kW 逆变器的影响。*

死区内桥臂不受控：负载电流流过某个二极管，由它决定输出接到哪条母线，如图 1 所示。每个周期的输出电压因此少掉或多出一个死区的宽度，方向总是与电流相反：

$$
\Delta V = V_{dc}\,t_d\,f_{sw}
$$

在一个基波周期内，这个误差是与电流同步的方波。它的基波 $$\tfrac{4}{\pi}\Delta V$$ 与电流反向；它的 5 次和 7 次谐波使电流畸变。

## 关断的开关受到干扰

![另一个开关开通时关断开关的栅极电压，关断电阻和关断电压取三种组合，并与热态阈值对比](../../../assets/power-electronics/devices-and-gate-driving/d6-induced-gate.zh-CN.svg)

*图 4　处于关断状态的开关的栅极电压，由 150 °C 下的电路模型算出。*

一个开关开通时，另一个开关两端的电压以每纳秒几十伏的速度上升。这个变化率把电流 $$C_{GD}\,\mathrm{d}v/\mathrm{d}t$$ 推入关断开关的栅极，电流经关断电阻流出时，就把栅压抬了起来。

如果栅压达到阈值，这个开关就自行导通，两个开关同时导通：这就是寄生导通，也叫米勒误导通。器件热的时候风险最大，那时阈值最低。

对策有三种，通常组合使用：减小关断电阻，采用负的关断电压，以及有源米勒钳位，即用一个小晶体管在栅压变低后把栅极短接到源极。

## 短路电流由器件自己限制

![栅极完全开通时，对数电压轴上漏极电流与漏极电压的关系：约十伏以下电流沿导通电阻变化，之后被限制在 204 A，到 800 V 也是如此](../../../assets/power-electronics/devices-and-gate-driving/d6-short-circuit.zh-CN.svg)

*图 5　输出特性上的正常工作点和短路点。*

如果负载被短路，或者一个桥臂的两个开关同时导通，电路中就没有任何东西限制电流。限流的是器件：沟道承载的电流不会超过转移特性在满栅压下给出的值。

它是在全部直流母线电压下承载这个电流的：一个很小的芯片上耗散一百多千瓦。器件只能在短路耐受时间内撑住，对碳化硅 MOSFET 来说只有几微秒。

## 检测要快，关断要缓

![从短路开始计时的时间条：消隐、滤波、驱动延迟和软关断共用去器件 3 μs 耐受时间中的 0.54 μs](../../../assets/power-electronics/devices-and-gate-driving/d6-fault-timeline.zh-CN.svg)

*图 6　短路保护的时间预算。*

退饱和检测电路（名称来自它在 IGBT 上的用法）在开关导通期间监视它两端的电压，一旦超过远高于正常值的阈值，就报告故障。它必须忽略刚开通后的一小段时间，那时电压还在下降：这就是消隐时间。

之后故障电流必须比正常电流关得更慢，因为电流下降会在直流母线电压上叠加 $$L_\sigma\,\mathrm{d}i/\mathrm{d}t$$，而故障电流是正常电流的九倍。只在故障时启用的较大关断电阻，即软关断，可以把峰值限制在上限以内。

## 算例

10 kW 逆变器的一个桥臂，使用代表性 MOSFET 和前面选定的栅极电阻：开通 17.3 Ω，关断 17.7 Ω。器件参数和各项检测时间均为**假设值**。

1. 时序，取 25 °C 和 150 °C 中的最坏情况：退出的沟道最长导通 106.7 ns；接替开关的栅压最早在 11.9 ns 后达到阈值。重叠时间将是 94.8 ns。
2. 计入 25 ns 的驱动延迟偏差，最小安全死区为 119.8 ns。本设计取 150 ns。
3. 150 ns 的代价：800 V × 150 ns × 10.05 kHz = 每周期 1.206 V，基波误差 1.54 V，为桥侧电压的 0.46 %。IGBT 常用的 2 μs 死区将造成 6.1 % 的误差，并带来 1.04 A 的 5 次谐波电流，为基波的 4.6 %。
4. 150 °C 下的感应栅压，阈值 2.05 V。经 17.7 Ω 接 −4 V 时，栅压峰值 3.27 V，开关瞬间导通约 1.19 A；接 0 V 时峰值 7.66 V，将流过约 25.2 A。加钳位并保持 −4 V 时峰值为 −1.29 V，保持关断；加钳位而关断电压为 0 V 时仍达到 2.84 V。
5. 热态短路：沟道把电流限制在 203.5 A，为负载电流的 9.0 倍，800 V 下即 162.8 kW。在 3 μs 的耐受时间内，这是 0.488 J。
6. 经 19.7 Ω 按正常方式关断，这个电流将以 14.9 A/ns 下降，经 20 nH 叠加 297 V：达到 1097 V，超过 960 V 的上限。保持在上限以内只允许 8.0 A/ns，总共需要 36.6 Ω。
7. 时间预算：消隐 300 ns，滤波 100 ns，驱动延迟 50 ns，软关断 91 ns：共 0.54 μs，占耐受时间的 18 %。

仅靠选定的关断电阻通不过第 4 步，因此本设计加入有源钳位，并保留 −4 V。以上是模型计算结果，不是测量值；模型不含共源电感，实际中它会使感应栅压更高。

## 动手试试

```sh
python labs/power-electronics/gate_drive_dead_time.py
python labs/power-electronics/gate_drive_dead_time.py --dead-time 2e-6
python labs/power-electronics/gate_drive_dead_time.py --blanking 3e-6
```

脚本只需要 Python。先预测：第三条命令会报告什么？

## 自测

1. 某器件最迟在 400 ns 内关断，最早在 80 ns 后开通；驱动器之间最多相差 50 ns。最小死区时间是多少？
2. 600 V 的桥臂以 20 kHz 开关，死区 1 μs。每个周期的平均电压误差是多少？
3. 为什么器件热的时候更容易发生寄生导通？
4. 退饱和检测的消隐时间为什么不能设得很短？
5. 要关断 300 A 的短路电流，回路电感 25 nH，过冲不得超过 150 V。电流最快允许以多大的速率下降？

<details><summary>答案</summary>

1. 400 − 80 + 50 = 370 ns。
2. 600 V × 1 μs × 20 kHz = 12 V。
3. 阈值电压随温度升高而下降，同样的感应栅压更容易达到它。
4. 刚开通时，开关两端的电压还没有降完，仍然很高。检测得太早，每次正常开通都会被报成故障。
5. 150 V/25 nH = 6 A/ns。

</details>

## AIPE 中的应用

目前还没有 AIPE 工具负责设定死区或保护；在 AIPE 的各个仓库中，只有本实验做了这件事。[AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/three-phase-inverter.md) 用理想开关、不含死区的模型描述逆变器，并在其假设中写明了这一点；这里算出的电压误差正是该模型略去的部分。AIPE 网站上的[《双脉冲测试》](https://aipel.co.uk/zh/resources/blog/double-pulse-testing/)介绍了测量这些延迟所用的试验。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- N. Mohan, T. M. Undeland, W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 第 3 版, Wiley, 2003：死区（blanking time）及其对输出电压的影响；驱动电路中的保护。
- B. J. Baliga, *Fundamentals of Power Semiconductor Devices*, 第 2 版, Springer, 2019：短路行为。
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[上管驱动、自举与隔离](high-side-driving-and-isolation.zh-CN.md)。
