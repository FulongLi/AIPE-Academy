# 相量、阻抗与交流功率

> 模块：`f.ac` · 周期波形与交流，第 2 课（共 2 课）· 难度：入门 · 建议用时：50 分钟 · 实验：`labs/foundations/phasors_ac_power.py`

由一个正弦源驱动的电路里，每个电压、每个电流都是同一频率的正弦量。它们之间只可能有两点不同：大小和时间上的先后，而一根箭头正好能同时表示这两点。

## 学完能做什么

- 用相量表示正弦电压或电流，并做相量加法。
- 用电阻、电感和电容的阻抗求解正弦稳态电路。
- 区分有功功率、无功功率和视在功率，并计算功率因数。

## 核心图

![左边是电压箭头和比它滞后 25.8° 的电流箭头；右边是它们代表的两个正弦波，电流比电压晚 1.44 毫秒到达峰值](../../../assets/foundations/storage-and-waveforms/a4-wave-and-arrow.zh-CN.svg)

*图 1　两个同频率的正弦量，以及代表它们的两根箭头。*

## 正弦量是旋转的箭头

![圆内一根转过 50° 的箭头和一条正弦曲线；一条虚线把箭头顶端与曲线上同一角度的点连起来](../../../assets/foundations/storage-and-waveforms/a4-rotating.zh-CN.svg)

*图 2　旋转箭头顶端的高度随角度的变化。*

让一根长度为 $$\hat{X}$$ 的箭头沿逆时针方向匀速旋转，每个周期转一圈。它顶端的高度画出来就是正弦曲线：

$$
x(t) = \hat{X}\,\sin(\omega t + \varphi), \qquad \omega = 2\pi f
$$

电路中所有的箭头一起旋转，所以它们的长度和彼此的夹角保持不变。相量就是定格在某一时刻的箭头：一个长度和一个角度。按惯例，它的长度改用有效值表示，即峰值除以 $$\sqrt 2$$。

## 阻抗

![三幅小图，各有一根电流箭头和一根电压箭头：电阻上两者同向，电感上电压超前四分之一圈，电容上电压滞后四分之一圈](../../../assets/foundations/storage-and-waveforms/a4-impedance.zh-CN.svg)

*图 3　每种元件对两根箭头做了什么。*

电阻上的电压和电流同相。对电感，$$v = L\,\mathrm{d}i/\mathrm{d}t$$ 使电压在电流变化最快处最大，比电流的峰值早四分之一个周期。这两句话可以写成同一条定律，其中的复数 $$Z$$ 叫阻抗：

$$
\underline{V} = Z\,\underline{I}, \qquad Z_R = R, \quad Z_L = j\omega L, \quad Z_C = \frac{1}{j\omega C}
$$

因子 $$j$$ 把箭头向前转四分之一圈，除以 $$j$$ 则向后转四分之一圈：电容上的电压滞后于它的电流。$$\omega L$$ 和 $$1/(\omega C)$$ 这两个量叫电抗（感抗、容抗），单位是欧姆，并且随频率变化。

## 电压相加

![左边是电源电压、电流和电感在变换器一侧的电压；右边是箭头顶端的放大图：一根 12.6 V、与电流垂直的短箭头把两个电压的顶端连起来](../../../assets/foundations/storage-and-waveforms/a4-adding.zh-CN.svg)

*图 4　用箭头表示的基尔霍夫电压定律。在 AIPE 网站上可以改变电流滞后的角度。*

基尔霍夫定律对相量同样成立，就像对直流量一样，只是求和变成了箭头相加。串联的阻抗也这样相加，实部和虚部分别相加。两个不同相的电压相加，结果小于它们大小之和。

## 功率在脉动

![一相电压与电流的乘积在一个周期内的变化：围绕平均值 3333 W、以两倍频率变化的正弦曲线，有两次降到零以下](../../../assets/foundations/storage-and-waveforms/a4-power-wave.zh-CN.svg)

*图 5　一相的瞬时功率。*

两个同频率正弦量的乘积，以两倍的频率围绕一个平均值脉动。设有效值为 $$V$$ 和 $$I$$，电流滞后于电压的角度为 $$\varphi$$：

$$
P = V\,I\cos\varphi
$$

这个平均值就是有功功率，单位是瓦。乘积为负的那些时刻，能量短暂地倒流。

## 有功、无功与视在功率

![一个直角三角形：底边是 3333 W 的有功功率，高是 1614 var 的无功功率，斜边是 3704 VA 的视在功率；另一个更高的虚线三角形对应电感在变换器一侧的那一端](../../../assets/foundations/storage-and-waveforms/a4-power-triangle.zh-CN.svg)

*图 6　算例中一相的功率三角形。*

电流中与电压同相的部分传递有功功率。与电压相差四分之一圈的部分只让能量来回交换，平均为零；它的大小乘以电压就是无功功率，单位是 var：

$$
Q = V\,I\sin\varphi, \qquad S = V\,I = \sqrt{P^2 + Q^2}
$$

视在功率 $$S$$ 的单位是 VA，导线和电源都要按它来选取。功率因数 $$P/S$$ 说明其中有多少在做功。把 $$\varphi$$ 按滞后计，电感吸收无功功率 $$Q = \omega L\,I^2$$，不吸收有功功率；电容发出无功功率，它的 $$Q$$ 为负。

## 算例

线电压 400 V、50 Hz 的三相电源中的一相；电源三相合计以 0.9 的功率因数吸收 10 kW，每相串联 2.5 mH。电感把变换器（相电压 $$\underline{U}$$）与电源（相电压 $$\underline{E}$$）连接起来；电流从变换器流入电源，并滞后于 $$\underline{E}$$。所有数值都是有效值。

1. 相电压（一根线到中性点）等于线电压除以 $$\sqrt 3$$：$$E$$ = 400 V/$$\sqrt 3$$ = 230.9 V。
2. 每相平均分担，各为 3333 W。电流：用这一份功率算 $$P/(E\cos\varphi)$$，得 16.04 A；滞后的角度就是余弦等于功率因数的那个角，25.8°。
3. 电感：$$\omega L\,I$$ = 12.6 V，与电流垂直。
4. 变换器一侧的电压：$$\underline{U} = \underline{E} + j\omega L\,\underline{I}$$，为 236.7 V。
5. 这一相在电源处的无功功率和视在功率：1614 var 和 3704 VA。
6. 电感另外吸收 202 var，所以变换器一侧的功率因数为 0.878。

以上是对理想元件的计算，不是测量值。

## 动手试试

```sh
python labs/foundations/phasors_ac_power.py
python labs/foundations/phasors_ac_power.py --power-factor 1.0
python labs/foundations/phasors_ac_power.py --inductance 10e-3
```

脚本只需要 Python。它还把两个波形逐点相乘，并检查乘积的平均值是否等于由相量算出的有功功率。先预测：功率因数为 1 时，变换器一侧的电压还会比电源处高吗？

## 自测

1. 一个电压的峰值为 325 V，在 50 Hz 下比参考量晚 2 ms 到达峰值。把它写成相量。
2. 10 mH 在 50 Hz 和 10 kHz 下的阻抗各是多少？
3. 8 Ω 的电阻与 6 Ω 的感抗串联，接在 230 V 上。求电流及其相角。
4. 一个负载从 230 V 取 16 A，功率因数为 0.8。求 $$P$$、$$Q$$ 和 $$S$$。
5. 负载反正要为有功电能付费，电网运营方为什么还关心它的功率因数？

<details><summary>答案</summary>

1. 有效值 325 V/$$\sqrt 2$$ = 230 V。50 Hz 下 2 ms 是周期的十分之一，即 36°，晚到就是滞后：230 V、−36°。
2. $$\omega L$$ = 2π × 50 Hz × 10 mH = 3.14 Ω，10 kHz 下为 628 Ω，两者都写作 $$j\omega L$$。
3. $$\lvert Z \rvert = \sqrt{8^2 + 6^2}$$ = 10 Ω，所以电流为 23 A。电流滞后 $$\arctan(6/8)$$ = 36.9°。
4. $$S$$ = 230 V × 16 A = 3680 VA。$$P$$ = 0.8 × 3680 = 2944 W。$$Q$$ = 0.6 × 3680 = 2208 var。
5. 线路承载的是全部电流，包括不做功的那部分。这部分电流照样在电网中造成损耗和压降，并占用容量。

</details>

## AIPE 中的应用

算例就是后面各模块所搭建的逆变器的一相：电感在变换器一侧 236.7 V 的有效值，就是[正弦脉宽调制（SPWM）](../../power-electronics/ac-dc-and-dc-ac/sine-triangle-pwm.zh-CN.md)要求逆变桥给出的 334.7 V 峰值；那里的功率因数 0.878，就是[开关和直流母线承受什么](../../power-electronics/ac-dc-and-dc-ac/inverter-device-and-dc-link-currents.zh-CN.md)一课中所说的位移因数。[AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/three-phase-inverter.md) 为那台逆变器求解的是同一个相量电路；本课的实验脚本没有使用它。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- A. Agarwal, J. H. Lang, *Foundations of Analog and Digital Electronic Circuits*, Morgan Kaufmann, 2005：正弦稳态、阻抗和功率各章。
- J. W. Nilsson, S. A. Riedel, *Electric Circuits*, 第 11 版, Pearson, 2019：正弦稳态分析和功率计算各章。
- MIT 6.002 — Circuits and Electronics (Spring 2007), https://ocw.mit.edu/courses/6-002-circuits-and-electronics-spring-2007/
- MIT 6.061 — Introduction to Electric Power Systems (Spring 2011), https://ocw.mit.edu/courses/6-061-introduction-to-electric-power-systems-spring-2011/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[周期波形：平均值、有效值与谐波](periodic-waveforms-average-rms-and-harmonics.zh-CN.md)。下一课：[开关单元：Buck、Boost 与半桥](../../power-electronics/dc-dc-conversion/switching-cells-and-steady-state-balance.zh-CN.md)。
