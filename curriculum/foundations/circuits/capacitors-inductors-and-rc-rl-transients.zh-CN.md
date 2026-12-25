# 电容、电感与 RC/RL 暂态

> 模块：`f.dynamics` · 储能元件动态，第 1 课 · 难度：入门 · 建议用时：45 分钟 · 实验：`labs/foundations/storage_transients.py`

电阻没有记忆：它的电流立刻跟随电压。电容和电感能储存能量，这就让电路有了“过去”。

## 学完能做什么

- 由电流求电容电压的斜率，由电压求电感电流的斜率。
- 用时间常数预测 RC 和 RL 电路的阶跃响应。
- 说明伏秒平衡和电荷平衡对周期性工作的电路意味着什么。

## 核心图

![两幅小图：恒定电流流入电容，电压沿斜线上升；电感加上恒定电压，电流沿斜线上升](../../../assets/foundations/storage-and-waveforms/a2-duals.zh-CN.svg)

*图 1　两种储能元件。一个对电压做的事，另一个对电流做。*

## 电容阻碍电压的变化

![0.5 A 的电流持续 1 毫秒，电容电压在这段时间内沿直线升高 5 V](../../../assets/foundations/storage-and-waveforms/a2-capacitor.zh-CN.svg)

*图 2　恒定电流流入 100 μF 的电容。*

电容储存的电荷与它的电压成正比，$$q = C\,v$$。电流是电荷到达的快慢，所以电流决定电压的斜率：

$$
i = C\,\frac{\mathrm{d}v}{\mathrm{d}t}
$$

电流以流入电压正端的方向为正，这里和下面的电感都如此。电压若要跳变，就需要无穷大的电流，所以电容电压是连续的。它储存的能量为 $$\tfrac12 C v^2$$。

## 电感阻碍电流的变化

![电压前 5 微秒为 +12 V、后 5 微秒为 −12 V，电感电流上升 0.4 A 后又降回原值](../../../assets/foundations/storage-and-waveforms/a2-inductor.zh-CN.svg)

*图 3　150 μH 的电感上加正负交替的电压。*

把电压和电流对调，同样的话对电感也成立。电感两端的电压决定它电流的斜率：

$$
v = L\,\frac{\mathrm{d}i}{\mathrm{d}t}
$$

电流若要跳变，就需要无穷大的电压，所以电感电流是连续的。它储存的能量为 $$\tfrac12 L i^2$$。用开关切断这个电流，电感就会把电压抬高，直到电流找到通路为止：每一种变换器都要给它留一条通路。

## RC 阶跃

![五个时间常数（每个 0.48 ms）内，电容电压趋近 12 V，电流从 2.5 A 衰减](../../../assets/foundations/storage-and-waveforms/a2-rc-step.zh-CN.svg)

*图 4　12 V 电源接到 4.8 Ω 与 100 μF 的串联电路上，电容起初不带电。*

与电压为 $$V$$ 的电源之间串入电阻后，电流取决于还差多少电压，$$i = (V - v)/R$$。代入电容的关系式，就得到上一课的方程：

$$
\frac{\mathrm{d}v}{\mathrm{d}t} = -\frac{v - V}{RC}
$$

电压按指数规律趋近 $$V$$，时间常数为 $$\tau = RC$$。最初一瞬间，不带电的电容相当于短路，电流只由电阻决定；到最后它完全不通过电流。

## RL 阶跃

![五个时间常数（每个 31.25 微秒）内，电感电流趋近 2.5 A，电感电压从 12 V 衰减](../../../assets/foundations/storage-and-waveforms/a2-rl-step.zh-CN.svg)

*图 5　同一个电源接到 4.8 Ω 与 150 μH 的串联电路上，电感起初没有电流。*

换成电感，两者的角色对调。电感得到电阻没有占去的那部分电压，$$v_L = V - R\,i$$，电流趋近 $$V/R$$，时间常数为

$$
\tau = \frac{L}{R}
$$

最初一瞬间，还没有电流的电感相当于开路，承受全部电压。到最后它相当于一根导线。

## 一个周期内的平衡

![左：正负伏秒相等，三角波电流周而复始。右：正电压时间更长，每个周期结束时电流高出 0.16 A](../../../assets/foundations/storage-and-waveforms/a2-balance.zh-CN.svg)

*图 6　周期性电压驱动的电感：平衡与不平衡两种情况。在 AIPE 网站上可以改变正电压持续的时间。*

在一段时间内，电感电流的变化量等于其电压曲线下方的面积除以 $$L$$。电路若周期性工作，电流必须回到起始值，所以一个周期内的面积为零：

$$
\int_0^{T} v_L\,\mathrm{d}t = 0
$$

这就是伏秒平衡。同样的道理用在电容上，就是电容电流的平均值为零：电荷平衡。分析变换器靠的就是这两句话，一个微分方程也不用解。

## 算例

一个小型变换器中的电容和电感，分别为 100 μF 和 150 μH，电源 12 V，电阻 4.8 Ω。

1. 0.5 A 的恒定电流流入电容：$$\mathrm{d}v/\mathrm{d}t = i/C$$，即每毫秒 5 V。
2. 电感加上恒定的 12 V：$$\mathrm{d}i/\mathrm{d}t = v/L$$ = 0.08 A/μs，所以 5 μs 内变化 0.4 A。
3. 电容起初不带电的 RC 阶跃：$$\tau$$ = 4.8 Ω × 100 μF = 0.48 ms。电流从 2.5 A 开始，经过一个时间常数时电压为 7.59 V。
4. 电流从零开始的 RL 阶跃：$$\tau$$ = 150 μH/4.8 Ω = 31.25 μs。电流最终为 2.5 A，经过一个时间常数时为 1.58 A。
5. 平衡：+12 V 持续 5 μs、−12 V 持续 5 μs，分别是 +60 μV·s 和 −60 μV·s。电流回到起点。
6. 不平衡：正电压 6 μs、负电压 4 μs 时，每个周期结束时电流都高出 0.16 A。

以上是对理想元件的计算，不是测量值。

## 动手试试

```sh
python labs/foundations/storage_transients.py
python labs/foundations/storage_transients.py --positive-share 0.6
python labs/foundations/storage_transients.py --resistance 48
```

脚本只需要 Python。输出很长，因为其中带有曲线数据；本课的数值在 `capacitor`、`inductor`、`rc_step`、`rl_step` 各段的开头，以及末尾的 `balance` 一段。

脚本还用逐步推进电路方程的办法求解两个阶跃过程，并与指数曲线对比。先预测：电阻增大到十倍时，哪个时间常数变长，哪个变短？

## 自测

1. 2 A 的电流流入 470 μF 的电容。电压上升得有多快？
2. 10 mH 的电感两端加 5 V。2 ms 内电流变化多少？
3. 10 μF 的电容经 1 kΩ 充电。时间常数是多少？经过多长时间暂态基本结束？
4. 周期性工作的电路中，电感在每个周期里有 3 μs 承受 +20 V。它必须承受 −12 V 多长时间？
5. 与载流电感串联的开关断开。这对开关为什么危险？

<details><summary>答案</summary>

1. $$\mathrm{d}v/\mathrm{d}t = i/C$$ = 2 A/470 μF = 4255 V/s，约每毫秒 4.3 V。
2. $$\Delta i = v\,\Delta t/L$$ = 5 V × 2 ms/10 mH = 1 A。
3. $$\tau = RC$$ = 1 kΩ × 10 μF = 10 ms。五个时间常数之后，即 50 ms。
4. 两块面积必须抵消：20 V × 3 μs = 60 μV·s，所以 60 μV·s/12 V = 5 μs。
5. 电流不能立刻停止。电感会把断开中的开关两端的电压抬高，直到电流找到通路，必要时就从开关本身通过（电弧或击穿）。

</details>

## AIPE 中的应用

本课程的每一种变换器都用这两个平衡来分析，从[开关单元](../../power-electronics/dc-dc-conversion/switching-cells-and-steady-state-balance.zh-CN.md)开始，那里的电感和电容就是本课的这两只。阶跃响应会在直流母线的充电过程和控制各课的一阶环节中再次出现。本课不需要任何 AIPE 工具。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- A. Agarwal, J. H. Lang, *Foundations of Analog and Digital Electronic Circuits*, Morgan Kaufmann, 2005：储能元件和一阶暂态各章。
- J. W. Nilsson, S. A. Riedel, *Electric Circuits*, 第 11 版, Pearson, 2019：电感、电容和一阶电路响应各章。
- MIT 6.002 — Circuits and Electronics (Spring 2007), https://ocw.mit.edu/courses/6-002-circuits-and-electronics-spring-2007/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[变化率、面积与一阶方程](../mathematics/rates-areas-and-first-order-equations.zh-CN.md)。下一课：[周期波形：平均值、有效值与谐波](periodic-waveforms-average-rms-and-harmonics.zh-CN.md)。
