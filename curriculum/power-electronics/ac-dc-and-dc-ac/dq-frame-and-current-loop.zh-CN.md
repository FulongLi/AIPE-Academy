# dq 坐标系与电流环

> 模块：`pe.inverters` · 三相逆变器与调制，第 5 课（共 5 课）· 难度：本科 · 建议用时：50 分钟 · 实验：`labs/power-electronics/inverter_dq_current_loop.py`

到目前为止，桥侧电压都是人为给定的。实际的逆变器要调节自己的电流，而且是在两个恒定量上调节，而不是三个正弦量。

## 学完能做什么

- 把三相量变换到 dq 坐标系再变回来，并用 dq 量计算功率。
- 写出每个轴的电流被控对象，说清交叉耦合项是什么。
- 按选定的穿越频率设计 PI 电流控制器，并解释它受什么限制。

## 核心图

![上：三相正弦电流。下：同样的电流在 dq 坐标系中是两个恒定量，20.4 A 和 −9.9 A](../../../assets/power-electronics/three-phase-inverter/l5-abc-to-dq.zh-CN.svg)

*图 1　10 kW 工作点的电流在 abc 坐标和 dq 坐标下的样子。*

## 从三相到两个恒定量

![固定的 αβ 坐标系和转过一个角度的 dq 坐标系；电压矢量在 d 轴上，电流矢量滞后于它，并向 d、q 轴投影](../../../assets/power-electronics/three-phase-inverter/l5-vector-diagram.zh-CN.svg)

*图 2　dq 坐标系随电源电压矢量一起旋转。*

第 1 课用 $$x_\alpha = (2x_a - x_b - x_c)/3$$、$$x_\beta = (x_b - x_c)/\sqrt 3$$ 把和为零的三个量放到了平面上。峰值为 $$X$$ 的对称三相量，就是一个长度为 $$X$$、以 $$\omega$$ 旋转的矢量。现在换到跟它一起转的坐标轴（同步旋转坐标系，即 dq 坐标系）上去看，转角 $$\theta = \omega t$$：

$$
x_d = x_\alpha\cos\theta + x_\beta\sin\theta, \qquad x_q = -x_\alpha\sin\theta + x_\beta\cos\theta
$$

让 d 轴落在电源电压矢量上，则 $$v_d = E$$（相电压峰值），$$v_q = 0$$。滞后 $$\varphi$$ 的电流变成 $$i_d = \hat I\cos\varphi$$、$$i_q = -\hat I\sin\varphi$$。功率为

$$
P = \tfrac32\,(v_d i_d + v_q i_q), \qquad Q = \tfrac32\,(v_q i_d - v_d i_q)
$$

电流以流出逆变桥为正时，这两个量是送给电源的功率；电流滞后时 $$Q$$ 为正。所以 $$i_d$$ 决定有功，$$i_q$$ 决定无功。

系数 3/2 来自这里采用的等幅值（幅值不变）变换。等功率（功率不变）变换没有这个系数，各量的数值大 $$\sqrt{3/2}$$ 倍；两种变换绝不能混用。

## 被控对象与环路

![方框图：电流误差进入 PI 控制器，加上前馈，经过延迟环节，再到被控对象 1/(R + sL)，电流被反馈回来](../../../assets/power-electronics/three-phase-inverter/l5-loop-block-diagram.zh-CN.svg)

*图 3　电流环的一个轴。*

每相电感满足 $$L\,di/dt = u - R\,i - v$$，其中 $$u$$ 是桥侧电压，$$v$$ 是电源电压。dq 轴在旋转，求导时会多出一项来自另一个轴的量：

$$
L\frac{di_d}{dt} = u_d - R\,i_d - v_d + \omega L\,i_q, \qquad
L\frac{di_q}{dt} = u_q - R\,i_q - v_q - \omega L\,i_d
$$

控制器在输出上加 $$v_d - \omega L\,i_q$$（以及 $$v_q + \omega L\,i_d$$），把这些已知项抵消掉。每个轴剩下的就是一阶对象 $$1/(R + sL)$$。PI 控制器取

$$
K_p = \omega_c L, \qquad K_i = \omega_c R
$$

它的零点正好落在对象的极点上。环路增益变成 $$\omega_c/s$$：穿越频率为 $$\omega_c$$，不计延迟时相位裕度 90°。

## 阶跃响应

![d 轴电流给定从 18.4 A 阶跃到 20.4 A 的仿真响应，以及有、无解耦时它在 q 轴上引起的扰动](../../../assets/power-electronics/three-phase-inverter/l5-step-response.zh-CN.svg)

*图 4　穿越频率取开关频率的二十分之一时的 10 % 阶跃。*

新的电压在阶跃之后一个周期才施加出去，控制器要再过一个周期才采到第一个变化了的电流值。此后的上升时间约为 0.3 ms。

q 轴几乎不受扰动，因为前馈已经消掉了耦合项。没有前馈时，耦合只能靠 PI 自己去抑制。由于 PI 的零点与对象极点对消，这个偏差要按 $$L/R$$ = 125 ms 的时间常数才能消除，远远超出图中的 3 ms。

## 带宽受什么限制

![采样环路的相位裕度随穿越频率的变化：开关频率的二十分之一处 63 度，十分之一处 35 度，约六分之一处降到零](../../../assets/power-electronics/three-phase-inverter/l5-phase-margin.zh-CN.svg)

*图 5　相位裕度随穿越频率的变化。*

数字控制器每个开关周期 $$T_{sw}$$ 采样一次，用一个周期计算，输出再保持一个周期。平均下来，电压晚了 $$1.5\,T_{sw}$$ 才起作用。延迟造成的相位滞后与频率成正比：

$$
\text{PM} \approx 90^\circ - 360^\circ \cdot f_c \cdot 1.5\,T_{sw}
$$

限制带宽的是延迟，不是电感。穿越频率取 $$f_{sw}/20$$ 附近时约有 60° 的裕度；$$f_{sw}/10$$ 已是激进的一端。另一个限制是电压：控制器能要求的电压，不能超过第 2、3 课的调制器所能给出的。

## 算例

10 kW 工作点，**假设**每相绕组电阻为 20 mΩ。

1. dq 量：$$v_d$$ = 326.6 V，$$i_d$$ = 22.68 × 0.9 = 20.41 A，$$i_q$$ = −9.89 A。
2. 验算：$$P$$ = 1.5 × 326.6 × 20.41 = 10.0 kW，$$Q$$ = 4.84 kvar。
3. 桥侧电压：$$u_d$$ = 326.6 + 0.02 × 20.41 + 0.785 × 9.89 = 334.8 V，$$u_q$$ = 15.8 V。幅值 335.1 V，故 $$M$$ = 0.838，即第 2 课的结果再加上很小的电阻压降。
4. 穿越频率取 $$f_{sw}/20$$ = 502.5 Hz：$$K_p$$ = 2π × 502.5 × 0.0025 = 7.89 V/A，$$K_i$$ = 63.1 V/(A·s)。
5. 相位裕度估算：90° − 360° × 502.5 × 1.5/10 050 = 63.0°。

实验脚本对采样环路的计算结果：穿越频率 504.8 Hz，相位裕度 62.9°，增益裕度 10.1 dB。

仿真的 10 % 阶跃超调 2.2 %，调节时间（2 % 误差带）为 0.80 ms；q 轴电流的最大偏移，有解耦时为 0.07 A，无解耦时为 0.21 A。阶跃过程最多需要 351 V，在第 2 课的 400 V 限值之内。取 $$f_{sw}/10$$ 时相位裕度为 35.0°，超调 49 %；取 $$f_{sw}/6$$ 时环路不稳定。

以上是平均模型的裕度：环路里没有开关电路，也没有做任何测量。

## 动手试试

```sh
python labs/power-electronics/inverter_dq_current_loop.py
python labs/power-electronics/inverter_dq_current_loop.py --crossover-hz 1005
python labs/power-electronics/inverter_dq_current_loop.py --trace
```

只用 Python 标准库。装有 AIPE Electrical Design 时，脚本会把增益和裕度与该软件包的设计函数对照；否则会说明这一部分被跳过。先预测：穿越频率加倍，$$K_p$$ 和相位裕度各怎么变？

## 自测

1. 采用幅值不变变换时，400 V（线电压有效值）电网对应的 $$v_d$$ 是多少？采用功率不变变换呢？
2. $$v_d$$ = 326.6 V，$$i_d$$ = 10 A，$$i_q$$ = +5 A。求 $$P$$ 和 $$Q$$。电流是超前还是滞后？
3. $$\pm\omega L\,i$$ 这两项从哪里来？电路里多了什么元件吗？
4. $$L$$ = 1 mH，$$R$$ = 10 mΩ，$$f_{sw}$$ = 20 kHz，穿越频率取 $$f_{sw}/20$$。求 $$K_p$$、$$K_i$$ 和相位裕度的估算值。
5. 有人把 $$K_p$$ 加倍，想让环路更快。相位裕度会怎样？

<details><summary>答案</summary>

1. 幅值不变：相电压峰值，√2 × 400/√3 = 326.6 V。功率不变：√(3/2) × 326.6 = 400 V。
2. $$P$$ = 1.5 × 326.6 × 10 = 4.90 kW。$$Q$$ = −1.5 × 326.6 × 5 = −2.45 kvar。$$i_q$$ 为正表示电流超前。
3. 来自在旋转坐标系中求导。电路里没有多任何元件；在静止坐标系中，同一个电感就没有这一项。
4. $$\omega_c$$ = 2π × 1000 = 6283 rad/s。$$K_p$$ = 6.28 V/A，$$K_i$$ = 62.8 V/(A·s)。PM ≈ 90° − 360° × 1000 × 1.5/20 000 = 63°。
5. 穿越频率加倍到 $$f_{sw}/10$$，按估算式，相位裕度从约 63° 降到约 36°（采样环路为 35°）。

</details>

## AIPE 中的应用

[AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/three-phase-inverter.md) 的控制基线用 `aipe-electrical inverter-control design` 设计的就是这个环路：同样的被控对象、同样的 PI 整定规则、一拍计算延迟。本课的实验脚本复现了它的增益和裕度。网站文章[《三相 dq 建模》](https://aipel.co.uk/zh/resources/blog/three-phase-dq-modelling/)采用同一套约定，并补充了提供角度的锁相环。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息（卷、期、年份）尚未联网核对。

- S. Buso, P. Mattavelli, *Digital Control in Power Electronics*, 第 2 版, Morgan & Claypool, 2015：采样、延迟与电流控制。
- R. Teodorescu, M. Liserre, P. Rodríguez, *Grid Converters for Photovoltaic and Wind Power Systems*, Wiley-IEEE Press, 2011。
- MIT 6.302 — Feedback Systems (Spring 2007), https://ocw.mit.edu/courses/6-302-feedback-systems-spring-2007/
- MIT 6.685 — Electric Machines (Fall 2013), https://ocw.mit.edu/courses/6-685-electric-machines-fall-2013/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[开关和直流母线承受什么](inverter-device-and-dc-link-currents.zh-CN.md)。
