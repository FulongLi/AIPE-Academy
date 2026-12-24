# 正弦脉宽调制（SPWM）

> 模块：`pe.inverters` · 三相逆变器与调制，第 2 课（共 5 课）· 难度：本科 · 建议用时：40 分钟 · 实验：`labs/power-electronics/inverter_spwm.py`

逆变桥只能在两个电平之间切换，负载却需要正弦波。把正弦波和三角波作比较，是最简单的办法。

## 学完能做什么

- 求出一个工作点所需的调制比，以及它对应的基波电压。
- 说出线性调制区到哪里为止，与六拍运行相比损失多少电压。
- 预测谐波出现在哪些频率，其中哪些会到达负载。

## 核心图

![上：正弦调制波与三角载波；下：两电平的桥臂电压，其局部平均值跟随调制波](../../../assets/power-electronics/three-phase-inverter/l2-carrier-reference.zh-CN.svg)

*图 1　每个桥臂把自己的调制波与公共三角载波比较：调制波高于载波时上管导通。*

## 占空比跟着调制波走

![一个载波周期，调制波恒为 0.4：上管在 70% 的时间里导通](../../../assets/power-electronics/three-phase-inverter/l2-duty-cycle.zh-CN.svg)

*图 2　在一个载波周期内，调制波几乎不变。*

设调制波 $$m$$ 在 −1 与 +1 之间，也就是载波的范围。上管在一个载波周期 $$T_{sw}$$ 内的导通比例为

$$
d = \frac{1 + m}{2}
$$

桥臂电压在该周期内的平均值是 $$(2d - 1)V_{dc}/2 = m\,V_{dc}/2$$。所以调制波就是按比例缩小后的目标电压，逆变桥在平均意义上把它复现出来。

## 调制比与基波

![基波线电压有效值随调制比线性上升，到 M = 1 时为 490 V（母线 800 V）](../../../assets/power-electronics/three-phase-inverter/l2-linear-range.zh-CN.svg)

*图 3　$$V_{dc}$$ = 800 V 时基波线电压与调制比的关系。*

取调制波 $$m_a = M\cos\omega t$$，相电压基波的峰值就是 $$M\,V_{dc}/2$$。本模块的**调制比** $$M$$ 就按这个式子定义。换成线电压有效值：

$$
V_{ll,1} = \frac{\sqrt 3}{2\sqrt 2}\,M\,V_{dc} \approx 0.612\,M\,V_{dc}
$$

只有调制波不超出载波，即 $$M \le 1$$ 时，这个关系才是线性的。$$M = 1$$ 时逆变桥输出的基波是第 1 课六拍基波的 $$\pi/4$$ = 78.5 %。比较不同资料的数值前，先看清它的定义：有的以六拍基波为基准定义 $$M$$；峰值与有效值、相电压与线电压之间还差着 $$\sqrt 2$$ 和 $$\sqrt 3$$。

## 谐波去了哪里

![线电压频谱：基波之后一片空白，直到 201 次和 402 次附近才出现成组的边带](../../../assets/power-electronics/three-phase-inverter/l2-spectrum.zh-CN.svg)

*图 4　每个基波周期 201 个载波周期（50 Hz 输出，开关频率 10.05 kHz）时的谐波。*

开关动作会带来谐波，但不在基波附近。它们成组出现在开关频率整数倍的两侧：$$f_{sw} \pm 2f$$、$$2f_{sw} \pm f$$，依此类推。

恰好位于 $$f_{sw}$$ 的分量是桥臂电压中最大的谐波。三个桥臂共用一个载波，这个分量在三相中完全相同，因此在线电压中抵消。偏离载波整数倍 $$3f$$ 的整数倍的边带（如 $$2f_{sw} \pm 3f$$）也是如此；没有中性线时，它们都不会产生电流。

## 电流为什么是平滑的

![一个周期内的相电流：正弦波上叠加很小的开关纹波](../../../assets/power-electronics/three-phase-inverter/l2-current-ripple.zh-CN.svg)

*图 5　算例工作点的相电流。*

线电压仍是一串脉冲；在这个工作点上，它的总谐波畸变率（THD）为基波的 87 %。它最终变成什么，由负载电感决定：感抗 $$2\pi f L$$ 在开关频率处约为 50 Hz 时的 200 倍。

所以纹波电流很小，并且按 $$1/(L\,f_{sw})$$ 减小。这就是设计时要做的取舍：提高开关频率，或者加大电感，换取更小的纹波。

## 算例

逆变桥 $$V_{dc}$$ = 800 V，经每相 2.5 mH 电感向 400 V、50 Hz 三相电源输送 10 kW，功率因数 0.9（滞后）。开关频率 10.05 kHz，即每个基波周期 201 个载波周期（载波比）。电流以流出逆变桥为正，并滞后于电源电压。

1. 电源相电压峰值：$$E = \sqrt 2 \times 400/\sqrt 3$$ = 326.6 V。
2. 相电流峰值，由 $$P = \tfrac32 E\,\hat I\cos\varphi$$ 得 $$\hat I$$ = 22.68 A（有效值 16.04 A）。
3. 电感：$$\omega L$$ = 0.785 Ω，其电压峰值 17.8 V，超前电流 90°。
4. 桥侧电压（相量相加）：$$\hat U = \lvert E + j\omega L\,\hat I\,e^{-j\varphi}\rvert$$ = 334.7 V，超前电源电压 2.75°。
5. 调制比：$$M$$ = 334.7/400 = 0.837。若忽略电感压降则为 0.816。
6. 裕量：在该母线电压下，$$M = 1$$ 时基波线电压有效值最大为 489.9 V。

实验脚本生成各开关时刻，再从中读出相电压基波峰值为 334.7 V。线电压中最大的谐波是 401、403 次的 144.3 V（有效值）和 199、203 次的 116.4 V（有效值）。电流纹波有效值 0.74 A，为基波的 4.6 %。

以上为理想开关、无死区模型的计算结果，不是测量值。

## 动手试试

```sh
python labs/power-electronics/inverter_spwm.py
python labs/power-electronics/inverter_spwm.py --v-dc 700
python labs/power-electronics/inverter_spwm.py --pulses 99
```

只用 Python 标准库。如果装有 AIPE Electrical Design，脚本还会把自己的结果与该软件包对照并输出差值；没有安装时，会说明这一部分被跳过。

先预测：母线降到 700 V 时 $$M$$ 怎么变？载波比降到 99 时纹波怎么变？

## 自测

1. $$V_{dc}$$ = 600 V，$$M$$ = 0.9，基波线电压有效值是多少？
2. 某个载波周期内调制波为 +0.5。上管导通比例是多少？$$V_{dc}$$ = 800 V 时桥臂电压平均值是多少？
3. 开关频率 10.05 kHz、输出 50 Hz：线电压中最大的谐波在哪些频率？
4. 恰好位于开关频率的那个谐波，为什么不出现在相电流里？
5. 其他条件不变，开关频率加倍。基波和纹波电流各有什么变化？

<details><summary>答案</summary>

1. 0.6124 × 0.9 × 600 = 331 V。
2. $$d$$ = (1 + 0.5)/2 = 0.75；平均值 0.5 × 400 = +200 V。
3. 开关频率两侧：10.05 kHz ± 100 Hz（9.95 与 10.15 kHz）；两倍开关频率两侧：20.1 kHz ± 50 Hz。
4. 它在三个桥臂中幅值、相位都相同，是共模电压：在线电压中抵消；没有中性线时也无法形成电流。
5. 基波不变，它只取决于 $$M$$ 和 $$V_{dc}$$。纹波大约减半。

</details>

## AIPE 中的应用

[AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/three-phase-inverter.md) 的三相逆变器单元做的正是这套计算：由母线电压、电源电压、功率、功率因数和电感求出调制比，$$M > 1$$ 时拒绝计算，然后求解开关电路。它的 10 kW 参考工作点就是上面的算例；命令 `aipe-electrical inverter-sim crosscheck --point 10kw --out DIR` 会在 ngspice 中运行同一个电路。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息（卷、期、年份）尚未联网核对。

- D. G. Holmes, T. A. Lipo, *Pulse Width Modulation for Power Converters: Principles and Practice*, Wiley-IEEE Press, 2003：自然采样 PWM 的谐波分析。
- N. Mohan, T. M. Undeland, W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 第 3 版, Wiley, 2003。
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/
- MIT 6.334 — Power Electronics (Spring 2007), https://ocw.mit.edu/courses/6-334-power-electronics-spring-2007/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[两电平逆变桥](two-level-inverter-switching-states.zh-CN.md)。下一课：[三次谐波注入与空间矢量调制](third-harmonic-injection-and-svm.zh-CN.md)。
