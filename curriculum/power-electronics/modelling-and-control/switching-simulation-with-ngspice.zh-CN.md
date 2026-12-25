# 用 ngspice 做开关仿真

> 模块：`pe.simulation` · 仿真，第 1 课 · 难度：本科 · 建议用时：50 分钟 · 实验：`labs/power-electronics/simulation_netlist.py`

[平衡关系](../dc-dc-conversion/switching-cells-and-steady-state-balance.zh-CN.md)几行就能给出变换器的稳态。仿真器给出每一个时刻，但只针对你写下的那个电路、你让它运行的那段时间和你允许的步长；本课讲怎样读这样的结果。

## 学完能做什么

- 把开环 Buck 变换器写成 ngspice 的网表。
- 判断瞬态仿真是否已到稳态、时间步长是否够细。
- 把仿真结果与解析模型对比，并解释差别。

## 核心图

![八毫秒内的两条曲线：输出电压从零上升，过冲到接近 20 V，再振荡着回落到约 12 V；电感电流升到 10 A 以上，摆到零以下，最后稳定在 2.5 A 附近](../../../assets/power-electronics/simulation/s1-startup.zh-CN.svg)

*图 1　24 V 变 12 V 的变换器从电感、电容全空开始的启动过程，由实验脚本自己的求解器算出。*

瞬态仿真总要从某个状态开始，这里从零开始。电感和电容发生振荡：输出过冲到 19.73 V，电感电流冲到 10.43 A。平衡关系描述的稳态只是这幅图的最右端。

## 网表就是逐行写下的电路

![上图为栅极脉冲，是零到 1 V 之间的矩形波，中间有一条阈值虚线；下图为开关节点电压，是零到 24 V 之间的矩形波，恰好在栅极脉冲为高时为高](../../../assets/power-electronics/simulation/s1-gate.zh-CN.svg)

*图 2　网表中的栅极脉冲和它产生的开关节点电压，由实验脚本的求解器算出。*

ngspice 是开源的电路仿真器，读入一个文本文件，即网表。每行是一个元件：名称、所接的节点、数值。节点 `0` 是参考点。

```text
* Open-loop buck converter, 24 V in, duty cycle 0.5, ideal switches
* AIPE Academy, lesson 'Switching simulation with ngspice'
Vin   in  0   DC 24
* gate pulse: low, high, delay, rise, fall, width, period
Vg    g   0   PULSE(0 1 0 20n 20n 4.98u 10u)
Vhi   hi  0   DC 1
* a switch: its two nodes, the two nodes of its control voltage, its model
S1    in  sw  g   0   ideal
S2    sw  0   hi  g   ideal
.model ideal SW(VT=0.5 VH=0 RON=20m ROFF=1Meg)
* a source of 0 V reads the inductor current as i(Vil)
Vil   sw  lx  DC 0
L1    lx  out 150u IC=0
C1    out 0   100u IC=0
Rload out 0   4.8
* print step, stop time, start of saving, largest step; UIC: start from the IC values
.tran 50n 20m 0 50n UIC
* the last period, and the one before it
.meas tran vout_mean AVG v(out)  FROM=19.99m TO=20m
.meas tran vout_prev AVG v(out)  FROM=19.98m TO=19.99m
.meas tran vout_pp   PP  v(out)  FROM=19.99m TO=20m
.meas tran il_mean   AVG i(Vil)  FROM=19.99m TO=20m
.meas tran il_pp     PP  i(Vil)  FROM=19.99m TO=20m
.end
```

首字母说明元件是什么：`V` 是电压源，`S` 是压控开关。`PULSE` 产生栅极信号，`.model` 规定开关是什么：控制电压高于阈值时为 20 mΩ，低于阈值时为 1 MΩ，两者都是假设值。`S2` 的控制节点接法相反，所以它恰好在 `S1` 断开时闭合。

`S2` 占的是 Buck 变换器中二极管的位置，所以电感电流可以反向；电容没有串联电阻。每个 `.meas` 行读出某一个周期的一个数值。

## 到稳态了吗？

![对数坐标上一条下降的直线，从起始处约 1 V 降到 20 毫秒后不足 1 nV，约在 12 毫秒后穿过 1 μV 的容差虚线；一条竖线标出仿真时间的终点](../../../assets/power-electronics/simulation/s1-settling.zh-CN.svg)

*图 3　输出电压周期平均值的最大变化量随时间的变化。在 AIPE 网站上可以改变仿真时间。*

稳态下每个周期都重复前一个周期。所以，把最后一个周期的输出平均值与它前一个周期的平均值相比，网表里有两行 `.meas` 就是做这件事。

要等多久由滤波器决定，而不是由开关决定。设 $$R_s$$ 为与电感串联的电阻（Ω），这里就是闭合开关的电阻；电感 $$L$$（H）、电容 $$C$$（F）和负载 $$R$$（Ω）的振荡按下面的时间常数衰减

$$
\tau = \frac{2\,L\,C}{L/R + R_s\,C}
$$

这里 $$\tau$$ 为 0.90 ms；滤波器的谐振频率为 1.30 kHz，Q 为 3.69。有个陷阱：在振荡的波峰处，平均值有几个周期几乎不变，所以要看半个振荡周期内的最大变化量。

## 时间步长

![对数横轴上按时间步长排列的六个点：三个落在 12 V 附近的虚线上，三个在它下方，最低的在步长为两微秒处、约 9.6 V，全部位于随步长变宽的色带之内](../../../assets/power-electronics/simulation/s1-step.zh-CN.svg)

*图 4　稳态平均输出随实验脚本求解器的时间步长的变化。*

实验脚本的求解器步长 $$h$$（s）固定，在栅极脉冲越过阈值后的第一个时间步才切换开关。导通时间不是步长的整数倍时，它最多会差一个步长，平均输出 $$V_{out}$$（V）的偏差最大为

$$
\lvert \Delta V_{out} \rvert \le V_{in}\,\frac{h}{T}
$$

其中 $$V_{in}$$ 是输入电压（V），$$T$$ 是周期（s）。步长为 400 ns 时，导通时间缩短到 4.80 μs，输出读数为 11.472 V。一个更粗、却恰好与导通时间对齐的步长又能给出正确的平均值。

ngspice 还会在脉冲的拐角处安排时间点，并在开关切换时缩短步长，所以受的影响小一些。但规则对任何求解器都一样：用更小的步长重新运行一遍，看结果是否不变。

## 与解析模型对比

![一条直线，从电阻为零时的 12 V 降到 100 mΩ 时的约 11.76 V，上面有五个仿真点；20 mΩ 处的点作了标记，略低于理想开关的虚线](../../../assets/power-electronics/simulation/s1-resistance.zh-CN.svg)

*图 5　仿真和预测的平均输出随开关导通电阻的变化。*

已经稳定、又不随步长变化的结果应当与平衡关系一致；不一致时，差别要有原因。这里仿真给出 11.950 V，而不是 12 V。总有一只闭合的开关与电感串联，所以开关节点的平均电压，即占空比 $$D$$ 乘 $$V_{in}$$，要在 $$R_s$$ 和负载之间分压：

$$
V_{out} = D\,V_{in}\,\frac{R}{R + R_s}
$$

这个预测与仿真值在所示的每一位上都相同。纹波几乎不变：两个状态下电感两端的电压几乎和原来一样。

## 这种仿真没有告诉你的事

![上图：栅极脉冲在两个圆点之间由 1 V 降到零；下图：开关节点电压有四个圆点在约 24 V，随后五个在约零，中间什么也没有](../../../assets/power-electronics/simulation/s1-edge.zh-CN.svg)

*图 6　上管断开时刻附近求解器的各个步长。*

这份网表里的开关是一个瞬间改变阻值的电阻。所以仿真只显示导通损耗，这里是 0.12 W，实际器件的其他一切都没有：没有开关损耗，没有振铃，没有死区，也没有反向恢复。从中读出的效率会好得不真实；这些效应需要器件模型和寄生元件，由[MOSFET 与 IGBT 的导通和开关行为](../devices-and-components/conduction-and-switching-behaviour.zh-CN.md)和讲栅极驱动的几课来处理。

## 算例

上面网表中的变换器，开关电阻、步长和停止时间都是假设值，不对应任何产品。

1. 理想开关的平衡关系：12 V 和 2.5 A，纹波为 0.4 A 和 5 mV。
2. 计入导通电阻的平衡关系：$$V_{out}$$ = 11.950 V，低了 49.8 mV。
3. 求解器，最后一个周期：11.950 V 和 2.490 A，纹波为 0.400 A 和 5.00 mV。
4. 稳态：时间常数为 0.90 ms，每周期的变化量在 12.48 ms 之后一直低于假设的 1 μV，相当于 13.8 个时间常数。
5. 时间步长：步长为 400 ns 时输出读数为 11.472 V，因为求解器的时间网格缩短了导通时间。

这是对理想元件的仿真，不是测量值。

## 动手试试

```sh
python labs/power-electronics/simulation_netlist.py
python labs/power-electronics/simulation_netlist.py --netlist
python labs/power-electronics/simulation_netlist.py --time-step 400e-9 --no-ngspice
```

脚本只需要 Python。若在路径上找到 `ngspice`，它会运行网表，并报告结果与自己求解器的差别；找不到时，它会说明跳过了什么及其原因。它还把理想平衡关系与 `labs/power-electronics/switching_cell.py` 和 `labs/buck_open.py` 对比。

编写本课时，曾用 ngspice 42 运行过这份网表；它给出的最后一个周期的平均输出、平均电感电流和两个纹波，与实验脚本求解器的差别都在 0.1 % 以内。本课的数值和图仍然来自实验脚本的求解器，实验脚本及其测试不需要 ngspice 也能运行。

先预测：用 `--on-resistance 0.05` 时，输出会稳定在比 12 V 低多少的地方？

## 自测

1. 网表中 `L1` 接在哪两个节点之间？电压源 `Vil` 是做什么用的？
2. 某滤波器的振荡时间常数为 2 ms。仿真要运行多久，振荡才衰减到起始值的百万分之一？
3. 一个固定步长的求解器用 250 ns 的步长仿真一台开关频率 200 kHz、输入 48 V 的变换器。步长可能造成的平均输出误差最大是多少？
4. 一台 Buck 变换器输入 48 V，占空比 0.25，负载 6 Ω，开关电阻 0.06 Ω。平均输出是多少？
5. 一次理想开关的仿真报出 99.6 % 的效率。为什么这不是变换器的效率？

<details><summary>答案</summary>

1. `lx` 和 `out`。`Vil` 是接在 `sw` 和 `lx` 之间的 0 V 电压源：它不改变电路，而仿真器会给出流过电压源的电流，这里就是电感电流。
2. 百万分之一是 $$e^{-13.8}$$，即 13.8 个时间常数：13.8 × 2 ms = 27.6 ms。
3. 周期为 5 μs，步长是它的 0.05：0.05 × 48 V = 2.4 V。
4. 0.25 × 48 V = 12 V，再乘 6/(6 + 0.06)：11.881 V。
5. 其中唯一的损耗是导通电阻上的导通损耗。开关损耗、死区导通、电感的绕组损耗和磁芯损耗以及栅极驱动都不在电路里，所以也不在结果里。

</details>

## AIPE 中的应用

[AIPE Simulation Skills](https://github.com/AIPE-Labs/AIPE-Simulation-Skills/blob/v0.3.1/pe-ngspice-switching-validation/SKILL.md) 中有一份用 ngspice 验证开关仿真的书面流程，附带一个数值不同的开环 Buck 小网表。[AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/dab-simulation-models.md) 有 ngspice 运行器以及与其解析模型的交叉核对，但只针对它自己生成的电路：双有源桥和三相逆变器。两者都没有本课这台变换器的网表，所以实验脚本自己写网表，并用自己的求解器来核对。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- *Ngspice User's Manual*，ngspice 项目：电路描述、独立源、开关、瞬态分析和 `.meas` 语句各章。
- R. W. Erickson, D. Maksimović, *Fundamentals of Power Electronics*, 第 3 版, Springer, 2020：变换器稳态分析一章，仿真就是与其中的平衡关系对比。

本课建立在 [Predict and check an ideal buck converter](../../03-converters/buck-open-lab.md)（英文）之上。按教学顺序，上一篇已写成的课：[死区、米勒误导通与保护](../practical-design/dead-time-miller-turn-on-and-protection.zh-CN.md)；两者之间讲布局和磁性元件的几课尚在计划中。下一课：“二极管整流器：单相与三相”（计划中）。下一篇已写成的课：[从直流到三相交流：两电平逆变桥](../ac-dc-and-dc-ac/two-level-inverter-switching-states.zh-CN.md)。
