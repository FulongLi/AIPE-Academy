# 周期波形：平均值、有效值与谐波

> 模块：`f.ac` · 周期波形与交流，第 1 课（共 2 课）· 难度：入门 · 建议用时：45 分钟 · 实验：`labs/foundations/periodic_waveforms.py`

变换器靠开关动作产生电压，所以它的波形是周而复始的矩形和三角形。平均值、有效值和组成它的各个正弦分量，就能说明这样的波形对电路做了什么。

## 学完能做什么

- 计算矩形波、三角波和正弦波的平均值与有效值。
- 说明滤波器、电阻和熔断器分别取决于哪个数。
- 读懂频谱：周期波形由哪些正弦分量组成。

## 核心图

![每个周期一半时间为 24 V、其余时间为零的电压，两条水平线分别是它的平均值 12 V 和有效值 16.97 V](../../../assets/foundations/storage-and-waveforms/a3-three-numbers.zh-CN.svg)

*图 1　同一个波形和它的两个数。它们回答的是不同的问题。*

## 平均值：滤波器留下的部分

![矩形电压及其平均值：每个脉冲高出平均值的面积，等于脉冲之间低于平均值的空缺面积](../../../assets/foundations/storage-and-waveforms/a3-average.zh-CN.svg)

*图 2　平均值就是使两块面积相等的那个高度。*

波形以周期 $$T$$ 重复，频率为 $$f = 1/T$$。平均值是一个周期内的面积除以周期：

$$
\bar{x} = \frac{1}{T}\int_0^{T} x\,\mathrm{d}t
$$

矩形波在一个周期内有占比 $$D$$ 的时间为 $$V$$、其余时间为零，这个占比叫占空比，其平均值为 $$D\,V$$。平均值是低通滤波器放过去的部分，也是从直流电源传递功率的部分。

## 有效值：发热的部分

![上面是矩形电压；下面是它的平方，虚线为平方的平均值，其平方根为 16.97 V](../../../assets/foundations/storage-and-waveforms/a3-rms.zh-CN.svg)

*图 3　平方、取平均、开方。*

电阻上的功率在每一时刻都是 $$v^2/R$$，所以平均功率取决于平方的平均值。有效值（RMS，方均根值）就是在电阻上产生同样热量的那个恒定值：

$$
X_{rms} = \sqrt{\frac{1}{T}\int_0^{T} x^2\,\mathrm{d}t}
$$

矩形波的有效值是 $$V\sqrt{D}$$，高于平均值 $$D\,V$$，因为 $$\sqrt{D}$$ 大于 $$D$$。正弦波的有效值是峰值除以 $$\sqrt 2$$。导线、绕组和熔断器都按电流有效值选取。

## 纹波与斩波

![上面是带有小三角纹波的 2.5 A 电流；下面是同一个电流只在每个周期的前一半流通，平均值 1.25 A，有效值 1.77 A](../../../assets/foundations/storage-and-waveforms/a3-ripple.zh-CN.svg)

*图 4　变换器的电感电流，以及其中由一只开关承载的部分。*

一个波形等于它的平均值加上交流部分。平均值的平方与交流部分有效值的平方相加：

$$
X_{rms}^2 = \bar{x}^2 + X_{ac,rms}^2
$$

峰峰值为 $$\Delta$$ 的三角波，有效值是 $$\Delta/(2\sqrt 3)$$，所以小的纹波几乎不增加什么。斩波则不同：一个恒定电流 $$I$$ 只在占比 $$D$$ 的时间里流通，平均值为 $$D\,I$$，有效值却是 $$\sqrt{D}\,I$$。

## 波形是若干正弦波之和

![±12 V 方波的一个周期，以及逐步逼近它的三条曲线：单个正弦波、加上 3 次谐波、再加上 5 次谐波](../../../assets/foundations/storage-and-waveforms/a3-harmonic-sum.zh-CN.svg)

*图 5　用前几次谐波拼出方波。*

任何周期波形都等于它的平均值，加上频率为 $$f$$ 及其整数倍的正弦波。频率为 $$f$$ 的正弦波叫基波，其余的叫谐波。幅值为 $$A$$ 的对称方波只含奇次谐波，其峰值为

$$
\hat{X}_n = \frac{4A}{n\pi}, \qquad n = 1, 3, 5, \dots
$$

陡峭的边沿需要高次谐波。所以开关电压会在远高于开关频率的频段上干扰电路。

## 读懂频谱

![24 V 矩形波的柱状图：零频率处 12 V，基波处 15.3 V，之后在各奇数倍频处是越来越小的柱](../../../assets/foundations/storage-and-waveforms/a3-spectrum.zh-CN.svg)

*图 6　把图 1 的矩形波画成频谱。在 AIPE 网站上可以改变占空比。*

频谱给每个分量画一根柱：零频率处是平均值，然后是各次谐波。电感或滤波器对每根柱分别处理，因为它在每个频率下的反应不同。

图 6 画的是峰值。谐波的有效值等于它的峰值除以 $$\sqrt 2$$；这些有效值的平方与平均值的平方相加，等于波形有效值的平方。

## 算例

一个每 10 μs 中有一半时间为 24 V 的电压，以及一个 2.5 A、叠加峰峰值 0.4 A 三角纹波的电流。

1. 电压平均值：24 V × 0.5 = 12 V。
2. 电压有效值：24 V × $$\sqrt{0.5}$$ = 16.97 V。其中交流部分的有效值为 12 V。
3. 纹波：0.4 A/$$(2\sqrt 3)$$ = 0.115 A（有效值）。加上平均值，电流有效值为 2.503 A。
4. 同一个电流流过一只仅在 24 V 那段时间导通的开关：平均值 1.25 A，有效值 1.77 A。
5. 电压的基波，频率 100 kHz：4 × 12 V/π = 15.28 V（峰值）。3 次谐波：5.09 V。

以上是对理想波形的计算，不是测量值。

## 动手试试

```sh
python labs/foundations/periodic_waveforms.py
python labs/foundations/periodic_waveforms.py --duty 0.25
python labs/foundations/periodic_waveforms.py --ripple 2.0
```

脚本只需要 Python。它对每个波形采样，由采样值算出平均值、有效值和各次谐波；若与解析式不符，就报错停止。

先预测：占空比为 0.25 时，矩形波不再对称，会出现哪些在 0.5 时不存在的谐波？纹波为 2 A 时，开关电流在导通期间不再恒定，它的有效值还是 $$\sqrt{D}\,I$$ 吗？

## 自测

1. 一个电压在周期的 30 % 时间里为 48 V，其余时间为零。它的平均值和有效值各是多少？
2. 一个正弦波的有效值为 230 V。它的峰值是多少？一个周期内的平均值是多少？
3. 10 A 的电流叠加峰峰值 3 A 的三角纹波。它的有效值是多少？
4. 一只开关在 20 % 的时间里流过 10 A。它电流的平均值和有效值各是多少？
5. 20 kHz、±100 V 的方波：它的前三个分量在哪些频率上？各有多大？

<details><summary>答案</summary>

1. 平均值：0.3 × 48 V = 14.4 V。有效值：48 V × $$\sqrt{0.3}$$ = 26.3 V。
2. 峰值：230 V × $$\sqrt 2$$ = 325 V。整个周期内的平均值为零。
3. 纹波：3 A/$$(2\sqrt 3)$$ = 0.87 A（有效值）。合计：$$\sqrt{10^2 + 0.87^2}$$ = 10.04 A。
4. 平均值：0.2 × 10 A = 2 A。有效值：$$\sqrt{0.2}$$ × 10 A = 4.47 A。
5. 在 20 kHz、60 kHz 和 100 kHz，峰值分别为 4 × 100 V/π = 127 V、42 V 和 25 V。

</details>

## AIPE 中的应用

[开关单元](../../power-electronics/dc-dc-conversion/switching-cells-and-steady-state-balance.zh-CN.md)的开关节点电压和电感电流，就是本课的矩形波和三角波。每个开关位置的电流平均值和有效值，正是 [AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/component-stress.md) 作为元件应力给出的量；频谱会在[正弦脉宽调制（SPWM）](../../power-electronics/ac-dc-and-dc-ac/sine-triangle-pwm.zh-CN.md)中再次出现。本课的实验脚本不使用任何 AIPE 工具。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- A. Agarwal, J. H. Lang, *Foundations of Analog and Digital Electronic Circuits*, Morgan Kaufmann, 2005：正弦稳态与功率一章。
- A. V. Oppenheim, A. S. Willsky, *Signals and Systems*, 第 2 版, Prentice Hall, 1997：周期信号的傅里叶级数一章。
- MIT 6.002 — Circuits and Electronics (Spring 2007), https://ocw.mit.edu/courses/6-002-circuits-and-electronics-spring-2007/
- MIT 6.003 — Signals and Systems (Fall 2011), https://ocw.mit.edu/courses/6-003-signals-and-systems-fall-2011/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[电容、电感与 RC/RL 暂态](capacitors-inductors-and-rc-rl-transients.zh-CN.md)。下一课：[相量、阻抗与交流功率](phasors-impedance-and-ac-power.zh-CN.md)。
