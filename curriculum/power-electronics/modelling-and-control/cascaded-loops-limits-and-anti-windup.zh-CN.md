# 级联环路、限幅与抗积分饱和

> 模块：`pe.control` · 反馈与数字控制，第 4 课 · 难度：本科 · 建议用时：50 分钟 · 实验：`labs/power-electronics/control_cascaded.py`

电压环只管输出电压，不管为此要流过多大的电流。在它里面再放一个电流环，电流就成了一个可以限幅的信号。代价是多一个控制器、电压环变慢，以及一个必须知道限幅何时起作用的积分器。

## 学完能做什么

- 设计 PI 电流环和套在它外面的 PI 电压环，并说出两者的穿越频率要相隔多远。
- 通过电流给定限制电感电流，并预测过载时会发生什么。
- 解释积分饱和，并在停止积分与反算之间作出选择。

## 核心图

![框图：电压给定进入求和点，经电压 PI 控制器和限幅器得到电流给定；第二个求和点、电流 PI 控制器和变换器给出电感电流，电感电流流入负载和电容；电流返回第二个求和点，输出电压返回第一个求和点](../../../assets/power-electronics/modelling-and-control/k4-cascade.zh-CN.svg)

*图 1　24 V 变 12 V 变换器上的级联控制：电压控制器的输出经限幅后，就是电流环的给定。*

## 内环把电感变成电流源

![电流闭环的两幅伯德图：幅值在约 10 kHz 以下保持在 0 dB 附近，随后下降；相位在低频接近零，在 2 kHz 以上滞后越来越多；测得的点落在曲线上](../../../assets/power-electronics/modelling-and-control/k4-inner.zh-CN.svg)

*图 2　本课程变换器的电流闭环：每安培给定对应的电感电流。*

在[电流模式控制一课](current-mode-control.zh-CN.md)中，电流环由比较器闭合。这里改用 PI 控制器：它把电感电流的平均值 $$i_L$$（A）与给定 $$i_{ref}$$（A）比较，并给出占空比 $$d$$。这样两个环路都是线性的。

在谐振频率以上，占空比到电感电流的被控对象只剩电感，即 $$V_{in}/(sL)$$，其中 $$V_{in}$$ 是输入电压（V），$$L$$ 是电感（H）。于是比例增益 $$K_{pi}$$（1/A）决定穿越频率 $$f_{ci}$$（Hz）：

$$
K_{pi} \approx \frac{2\pi f_{ci}\,L}{V_{in}}
$$

取 10 kHz 时，按精确的被控对象算出 0.379/A。PI 的零点放在穿越频率的五分之一处，相位裕度为 79.0°，闭环在 11.6 kHz 以下跟随给定。[dq 坐标系中逆变器的电流环](../ac-dc-and-dc-ac/dq-frame-and-current-loop.zh-CN.md)按同一规则设计。

## 两个环路要相隔多远

![给定小幅阶跃后输出电压随时间的变化：约半毫秒内从 12 V 升到新的给定，只有很小的超调；图上方的四行文字给出穿越频率、相位裕度、超调和负载阶跃的跌落](../../../assets/power-electronics/modelling-and-control/k4-separation.zh-CN.svg)

*图 3　电压环在 2 kHz 处穿越时的给定阶跃。在 AIPE 网站上可以改变穿越频率。*

电压环给出 $$i_{ref}$$，它看到的是电流闭环向负载 $$R$$（Ω）与电容支路 $$Z_C$$（Ω）的并联供电：

$$
\frac{\hat v_{out}}{\hat i_{ref}} = \frac{\hat i_L}{\hat i_{ref}}\cdot\frac{R\,Z_C}{R + Z_C}
$$

第二个因子就是电流模式控制一课的被控对象：只有一个位于 328 Hz 的极点，没有谐振，所以再用一个 PI 就够了。第一个因子只有在远低于内环穿越频率时才等于 1。接近内环穿越频率时，电流滞后于给定，这个滞后直接从电压环的相位裕度中扣除。

在 2 kHz 处滞后为 4.3°，裕度为 87.3°。在 10 kHz 处滞后为 50.5°，裕度为 47.5°，给定阶跃的超调达 29.5 %。

常用的规则是让外环穿越频率不超过内环的五分之一。代价是速度：负载由 2.5 A 阶跃到 3 A 时，输出现在跌落 261.1 mV。

## 限幅：单环做不到的事

![过载时随时间变化的两幅图：单电压环时电感电流升到 6 A，电压回到 12 V；级联控制时电流保持在 4 A，电压降到 8 V](../../../assets/power-electronics/modelling-and-control/k4-limit.zh-CN.svg)

*图 4　过载：负载电阻由 4.8 Ω 降到 2 Ω。*

单独的电压环为了保住电压，要多大电流就给多大电流：这里是 6.0 A，短路时还要大得多。在级联控制中，对 $$i_{ref}$$ 限幅就限制了电感电流本身。限幅值取 4 A（假设值）时，电流的周期平均值最高到 4.28 A，随后稳定在 4.0 A，输出降到 8.0 V。

变换器此时成了电流源。只要限幅在起作用，电压环就是断开的：它的控制器输出已到不了被控对象。

## 积分饱和与两种对策

![过载 2 ms 时输出电压和积分器状态随时间的变化：停止积分时积分器保持在原值附近，输出带着很小的超调回到 12 V；灰色曲线为无抗饱和的情况，积分器升到远高于限幅值，输出冲到远高于 12 V](../../../assets/power-electronics/modelling-and-control/k4-windup.zh-CN.svg)

*图 5　图 4 的过载在 2 ms 后解除。在 AIPE 网站上可以选择积分器的处理方式。*

过载期间电压误差 $$e$$（V）一直很大，普通积分器会不停地对它积分。积分器状态 $$x$$（A）累积到 25.3 A，而能通过的最多只有限幅值。过载解除后，误差必须保持为负，直到积分器退回来：输出超调 6.31 V，要过 2.92 ms 才回到 1 % 以内。

停止积分（条件积分）是指：输出被限幅、且误差还在把它往限幅方向推时，不再积分；结果是 0.15 V 和 0.74 ms。反算则把限幅后的输出 $$i_{ref}$$ 与未限幅输出 $$u$$（A）之差送回积分器，并带一个跟踪时间 $$T_t$$（s）：

$$
\frac{dx}{dt} = K_{iv}\,e + \frac{i_{ref} - u}{T_t}, \qquad u = K_{pv}\,e + x
$$

$$K_{pv}$$（A/V）和 $$K_{iv}$$（A/(V s)）是电压 PI 的增益。取 $$T_t$$ = 0.1 ms（假设值）时没有超调，输出在 0.89 ms 后回到范围内。取 4 ms 时积分器几乎不受约束：超调 5.41 V。

## 算例

本课的设计，用在本课程的变换器上；电流限幅值和跟踪时间为假设值，不代表任何产品。

1. 电流环：增益 0.379/A，相位裕度 79.0°。
2. 电压环：被控对象的极点在 328 Hz，增益 1.20 A/V，内环滞后 4.3°，相位裕度 87.3°。
3. 负载阶跃：最大偏差为 −261.1 mV，而单个 3 型电压环为 −60.5 mV。
4. 过载：单环时 6.0 A；级联控制时 4.0 A 和 8.0 V。
5. 过载解除：无抗饱和时超调 6.31 V，停止积分时 0.15 V，反算时 0.00 V。

以上是平均模型的环路增益，以及采用理想元件和连续控制器的开关电路仿真，不是测量值。采样和延迟留给下一课。

## 动手试试

```sh
python labs/power-electronics/control_cascaded.py
python labs/power-electronics/control_cascaded.py --outer-crossover 7e3
python labs/power-electronics/control_cascaded.py --tracking-time 4e-4 --no-measurement
```

脚本只需要 Python，不使用任何 AIPE 工具。它把电流闭环与在自身开关仿真上测得的点比较，把开关电路与平均电路比较，并把负载阶跃与 `control_core.py` 的单环比较。它会说明跳过了哪一部分以及原因。

先预测：跟踪时间取 0.4 ms 时，超调更接近停止积分的结果，还是更接近无抗饱和的结果？

## 自测

1. 某降压变换器的电感为 47 μH，输入电压为 48 V。只把电感当作被控对象，多大的比例增益能让电流环在 20 kHz 处穿越？
2. 第 1 题的电流环在 4 kHz 处比给定滞后 12°。若只看控制器和输出网络，电压环在该处的相位裕度为 80°。实际裕度是多少？
3. 某变换器稳压在 5 V，电流给定限幅为 10 A。负载变为 0.2 Ω。电感电流和输出电压各是多少？没有限幅时电流会是多少？
4. 第 3 题中电压 PI 的积分增益为 2000 A/(V s)，没有抗饱和。过载 5 ms 后，积分器走了多远？
5. 在该控制器上采用跟踪时间为 0.2 ms 的反算：过载期间，未限幅输出与限幅后输出稳定相差多少时，积分器不再移动？

<details><summary>答案</summary>

1. $$K_{pi}$$ = 2π × 20 kHz × 47 μH / 48 V = 0.123/A。
2. 80° − 12° = 68°。
3. 负载本来要取 5 V / 0.2 Ω = 25 A。限幅把电流保持在 10 A，所以输出为 10 A × 0.2 Ω = 2 V。
4. 误差为 5 V − 2 V = 3 V。积分器移动 2000 A/(V s) × 3 V × 5 ms = 30 A，是限幅值的三倍。
5. 当 $$K_{iv} e = (u - i_{ref})/T_t$$ 时积分器静止：$$u - i_{ref}$$ = 2000 A/(V s) × 3 V × 0.2 ms = 1.2 A。

</details>

## AIPE 中的应用

目前没有哪个 AIPE 工具为降压变换器设计级联控制。[AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/dab-control.md) 在平均模型上为双有源桥给出了同样的结构：内环电流 PI、外环电压补偿器、电流给定的限幅，以及停止积分加跟踪式抗饱和。[AIPE Simulation Skills](https://github.com/AIPE-Labs/AIPE-Simulation-Skills/blob/v0.3.1/pe-control-loop-debug/references/control-loop-checklist.md) 的控制环路检查清单把积分饱和列为要检查的事项；它是一份书面流程，不是计算。

网站文章 [The DC–AC Output Stage of an SST](https://aipel.co.uk/resources/blog/sst-dc-ac-output-stage/) 在逆变器上把电流环和电压环级联起来。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- K. J. Åström, R. M. Murray, *Feedback Systems: An Introduction for Scientists and Engineers*, 第 2 版, Princeton University Press, 2021：PID 控制一章，关于积分饱和。
- R. W. Erickson, D. Maksimović, *Fundamentals of Power Electronics*, 第 3 版, Springer, 2020：控制器设计和电流编程控制各章。

上一课：[输入滤波器设计及其与控制环的相互作用](input-filter-design-and-loop-interaction.zh-CN.md)。下一课：[数字控制：采样、延迟与离散补偿器](digital-control-sampling-and-delay.zh-CN.md)。
