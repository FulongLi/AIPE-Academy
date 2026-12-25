# 电压模式控制与补偿器设计

> 模块：`pe.control` · 反馈与数字控制，第 1 课 · 难度：本科 · 建议用时：60 分钟 · 实验：`labs/power-electronics/control_voltage_mode.py`

占空比固定的变换器，只有在输入和负载都不变时才能保持输出不变。电压模式控制测量输出电压并修正占空比；设计要回答的问题是：用什么样的补偿器，才能让这个环路既快又不失稳。

## 学完能做什么

- 根据变换器在所要穿越频率处的相位，读出补偿器必须提升多少相位。
- 确定 3 型补偿器的零点、极点和增益，并说出什么时候 2 型就够用。
- 预测环路对负载阶跃和输出阻抗的影响。

## 核心图

![框图：参考电压与检测到的输出在求和点相减；误差依次经过补偿器、调制器和变换器得到输出电压，输出电压经检测增益返回；负载电流经输出阻抗在输出端进入](../../../assets/power-electronics/modelling-and-control/k1-loop.zh-CN.svg)

*图 1　电压环：前向通道是补偿器、调制器和变换器，检测到的输出被反馈回来，负载电流是扰动。*

环路把检测到的输出 $$H\,v_{out}$$ 与参考电压 $$v_{ref}$$（V）相比较。补偿器 $$G_c(s)$$ 把误差变成控制电压 $$v_c$$（V），调制器再把它变成占空比 $$d$$，变换器则以控制到输出响应 $$G_{vd}(s)$$（V）作出反应。它们的乘积就是环路增益：

$$
T(s) = H\,G_c(s)\,\frac{1}{V_{ramp}}\,G_{vd}(s)
$$

变换器就是本课程一直使用的那一个：输入 24 V，输出 12 V，开关频率 100 kHz。另有三个假设值，不对应任何产品：电容串联电阻 0.05 Ω，锯齿波峰值 $$V_{ramp}$$ 为 2 V，检测增益 $$H$$ 为 1。

## 调制器也有增益

![上图：每个 10 微秒周期内从零升到 2 V 的锯齿波，以及位于 1 V 的水平控制电压；下图：上管在每个周期的前一半导通](../../../assets/power-electronics/modelling-and-control/k1-modulator.zh-CN.svg)

*图 2　锯齿波、控制电压以及由它们产生的开关信号。*

上管从每个周期开始导通，到峰值为 $$V_{ramp}$$ 的锯齿波超过控制电压时关断，所以

$$
d = \frac{v_c}{V_{ramp}}
$$

它的增益是 $$1/V_{ramp}$$，这里是每伏 0.5。锯齿波峰值越小，同一个补偿器的作用越强。

## 变换器提出的要求

![上图：变换器的相位随频率的变化：低频时接近零，在谐振频率处急剧下降并趋向 −180°，10 kHz 处的圆点位于 −160°。下图：2 型提升的相位始终低于 70°，3 型在 10 kHz 处提升约 137°，虚线是所需的 130°](../../../assets/power-electronics/modelling-and-control/k1-plant-phase.zh-CN.svg)

*图 3　变换器的相位，以及按下一节的规则放置的 2 型和 3 型补偿器的相位提升。*

过了 1.29 kHz 的谐振频率，变换器的相位向 −180° 下降，位于 31.8 kHz 的电容支路零点只能拉回一部分。环路要快，就必须在谐振频率以上穿越：穿越频率 $$f_c$$ 取 10 kHz 时，变换器在该处的相位是 −160.3°。

这里的每一种补偿器都从积分器开始，它消除稳态误差，但要付出 90° 的相位。零点和极点在此之上提升相位 $$\varphi_{boost}$$，相位裕度为

$$
\varphi_m = 180^\circ - 90^\circ + \angle G_{vd}(j 2\pi f_c) + \varphi_{boost}
$$

只用积分器，裕度是 −70.3°；要得到 60° 的裕度，需要提升 130.3°。一个零点配上位于其上方的一个极点，提升不到 90°：2 型只有一对，3 型有两对。

## 3 型补偿器的放置规则

![上图：环路增益的幅值，在 10 kHz 处降到 1。下图：相位在谐振频率之后下凹，在 10 kHz 处比 −180° 高 66°；高亮竖条标出这一裕度](../../../assets/power-electronics/modelling-and-control/k1-loop-gain.zh-CN.svg)

*图 4　采用 3 型补偿器时的环路增益。在 AIPE 网站上可以把补偿器换成积分器或 2 型。*

$$
G_c(s) = \frac{\omega_i}{s}\,\frac{(1 + s/\omega_z)^2}{(1 + s/\omega_{p1})(1 + s/\omega_{p2})}
$$

两个零点都放在谐振频率处，抵消变换器那一对极点造成的相位下降。第一个极点放在电容支路的零点上，第二个放在开关频率的一半处，使补偿器在只剩纹波的频段不再放大。然后用增益 $$\omega_i$$（1/s）把环路增益在所要的穿越频率处定为 1。

这里相位提升为 136.5°，裕度为 66.2°。只在谐振频率处放一个零点的 2 型，提升 65.2°，裕度为 −5.1°：不稳定，和只用积分器时一样。如果变换器在穿越频率处的相位下降只比 90° 多一点，2 型就够用，电流模式控制下就是这样。

这个环路的相位在开关频率的一半以下始终到不了 −180°，所以模型给不出增益裕度。但这并不是说增益可以随意加大：模型没有包含调制器的采样和任何延迟。

## 时域中的负载阶跃

![负载阶跃后输出电压偏差随时间的变化：几个开关周期内跌落约 60 mV，略有过冲，然后缓慢回到零；开关电路与平均模型的曲线重合](../../../assets/power-electronics/modelling-and-control/k1-load-step.zh-CN.svg)

*图 5　负载电流由 2.5 A 阶跃到 3 A 后的输出电压，穿越频率为 10 kHz。在 AIPE 网站上可以改变穿越频率。*

环路不可能立刻响应：先由电容补上缺少的电流，输出电压跌落，随后补偿器才把占空比提高。跌落和恢复时间都按每个开关周期内输出电压的平均值读取，所以其中不含纹波。

穿越频率为 10 kHz 时，开关电路的输出跌落 61.3 mV，420 μs 之后保持在参考值的 5 mV 以内；穿越频率为 3 kHz 时，跌落为 169.0 mV。阶跃到 5 A 会把控制电压推到锯齿波的峰值：环路不再是线性的，跌落为 504.0 mV，而按比例推算只有 306.3 mV。

## 环路降低输出阻抗

![双对数坐标下输出阻抗幅值随频率的变化：开环曲线在谐振频率处有约 4 欧的峰；闭环曲线在低频远低于开环，在 5 kHz 附近有约 0.18 欧的峰，10 kHz 以上与开环曲线汇合](../../../assets/power-electronics/modelling-and-control/k1-impedance.zh-CN.svg)

*图 6　不闭环与闭合 3 型环路时的输出阻抗。*

负载电流经输出阻抗 $$Z_{out}(s)$$（Ω）作用到输出端，而环路会抵抗它：

$$
Z_{out,cl}(s) = \frac{Z_{out}(s)}{1 + T(s)}
$$

环路增益大的地方，阻抗就被它除掉：谐振频率处 4.14 Ω 的峰消失了，最大值变成 5.34 kHz 处的 0.176 Ω。在穿越频率以上环路不再起作用：在 30 kHz 处，闭环为 0.083 Ω，开环为 0.072 Ω。

## 算例

变换器和假设值同图 1。要求：穿越频率 10 kHz，相位裕度不低于 60°。

1. 变换器在穿越频率处的相位：−160.3°。只用积分器时裕度为 −70.3°。
2. 需要的相位提升：130.3°。2 型提升 65.2°，裕度为 −5.1°：不够。
3. 3 型：两个零点都在 1.29 kHz，极点在 31.8 kHz 和 50 kHz，相位提升 136.5°，裕度 66.2°。
4. 开关电路的时域仿真：与这三种补偿器的稳定性结论全部一致。
5. 图 5 的负载阶跃：开关电路跌落 61.3 mV，平均模型跌落 61.8 mV，420 μs 之后回到 5 mV 以内。

以上是采用理想元件的模型与仿真结果，不是测量值。穿越频率、相位裕度、负载阶跃和误差带都是假设值。

## 动手试试

```sh
python labs/power-electronics/control_voltage_mode.py
python labs/power-electronics/control_voltage_mode.py --crossover 5e3
python labs/power-electronics/control_voltage_mode.py --step-load 2.4
```

脚本只需要 Python。它把由裕度读出的稳定性结论与开关电路的时域仿真对比，并把开关电路与平均模型对比；加上 `--no-simulation` 时，它会说明这些部分被跳过。先预测：穿越频率取 5 kHz 时，相位裕度和跌落比 10 kHz 时大还是小？

## 自测

1. 某变换器在所要的穿越频率处相位为 −150°。要得到 45° 的相位裕度，需要多大的相位提升？哪一种补偿器能提供？
2. 把本课的锯齿波峰值加倍到 4 V，补偿器保持不变。环路增益怎样变化？环路现在在哪里穿越？
3. 为什么任何 2 型补偿器都无法让这个变换器在 10 kHz 处得到 60° 的相位裕度？
4. 在 100 Hz 处，算例的环路增益幅值为 99.9，开环输出阻抗为 94.8 mΩ。该处的闭环输出阻抗是多少？
5. 模型没有给出 3 型环路的增益裕度。可以把增益提高到十倍吗？

<details><summary>答案</summary>

1. 只用积分器时剩下 180° − 90° − 150° = −60°，所以需要提升 105°。这超过了一对零极点所能提供的：要用 3 型。
2. 环路增益在所有频率上都减半（−6 dB）。环路增益随频率下降，所以更早降到 1：用实验脚本中的函数算得穿越频率为 5.47 kHz，裕度为 61.4°。
3. 需要提升 130.3°，而一个零点加一个极点无论放在哪里，提升都不到 90°。放在变换器的转折频率上时，提升 65.2°。
4. 环路增益这么大时，那个 1 几乎不起作用，$$\lvert 1 + T \rvert$$ 接近 100：94.8 mΩ/100 = 0.95 mΩ。
5. 不可以。穿越频率会移到开关频率的一半以上，平均模型在那里不成立：调制器每个周期只动作一次，它的延迟会吃掉模型所许诺的相位。

</details>

## AIPE 中的应用

目前没有哪个 AIPE 工具为 Buck 变换器设计 2 型或 3 型补偿器，所以本课的实验脚本不依赖其他工具。[AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/dab-control.md) 为双有源桥的电压环设计了一个相近的离散补偿器（一个积分器、两个零点和一个极点），并说明其裕度是模型裕度。

AIPE Simulation Skills 中的 [pe-control-loop-debug](https://github.com/AIPE-Labs/AIPE-Simulation-Skills/blob/v0.3.1/pe-control-loop-debug/SKILL.md) 是排查环路问题的检查清单，不是程序。网站文章 [Buck Converter: From Zero to Everything](https://aipel.co.uk/resources/blog/buck-converter-from-zero-to-everything/)（英文）提到了 3 型补偿器，但没有设计它。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- R. W. Erickson, D. Maksimović, *Fundamentals of Power Electronics*, 第 3 版, Springer, 2020：控制器设计一章。
- J. G. Kassakian, D. J. Perreault, G. C. Verghese, M. F. Schlecht, *Principles of Power Electronics*, 第 2 版, Cambridge University Press, 2023：反馈控制设计各章。
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/
- MIT 6.302 — Feedback Systems (Spring 2007), https://ocw.mit.edu/courses/6-302-feedback-systems-spring-2007/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[传递函数的面向设计分析](design-oriented-analysis-of-transfer-functions.zh-CN.md)。下一课：[电流模式控制](current-mode-control.zh-CN.md)。本课以[平均法与 Buck 变换器的小信号模型](averaging-and-the-buck-small-signal-model.zh-CN.md)以及基础部分“反馈、环路增益与稳定裕度”一课为前提。
