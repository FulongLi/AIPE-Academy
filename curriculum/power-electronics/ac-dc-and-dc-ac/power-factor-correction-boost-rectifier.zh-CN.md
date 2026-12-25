# 用 Boost 整流器校正功率因数

> 模块：`pe.rectifiers` · 整流与功率因数校正，第 2 课 · 难度：本科 · 建议用时：50 分钟 · 实验：`labs/power-electronics/pfc_boost.py`

带电容的二极管整流桥取用的是脉冲电流。在整流桥和电容之间加一级 Boost 变换器，同样的负载取用的就是正弦电流。

## 学完能做什么

- 解释 Boost 级的占空比怎样使电网电流跟随电网电压。
- 求出电感电流在电网周期内的纹波，以及输出电压上两倍电网频率的纹波。
- 说出使这种电路的功率因数低于 1 的原因，以及每个原因在什么情况下起作用。

## 核心图

![一个电路：电网、滤波电容和二极管整流桥，后接由电感、开关、二极管和输出电容组成的 Boost 级；控制部分没有画出](../../../assets/power-electronics/rectifiers-and-inverters/p2-circuit.zh-CN.svg)

*图 1　Boost 整流器。控制部分没有画出：快环控制电感电流的波形，慢环保持输出电压。*

整流桥后面没有电容，只有 Boost 变换器的电感。电感电流就是整流后的电网电流。控制器使这个电流与整流后的电网电压成正比，整个电路在电网看来就像一只电阻。

Boost 级在电网周期的每一时刻都能做到这一点，因为它的输入电压可以是低于输出电压的任何值，直到零。另有一个慢环调节电流的大小，使输出电压保持在给定值。整流桥前面的小电容把开关纹波挡在电网之外。

## 占空比跟着电网变

![半个电网周期内的两幅图：整流后的电网电压和电感电流是同相的半正弦，低于输出电压；占空比在过零点处为 1，在峰值处最低](../../../assets/power-electronics/rectifiers-and-inverters/p2-line.zh-CN.svg)

*图 2　半个电网周期内的电网电压、电感电流平均值和占空比。*

[Boost 变换器](../dc-dc-conversion/boost-converter-fundamentals.zh-CN.md)满足平衡关系 $$v_{in} = (1-d)\,V_{out}$$。相对于开关周期，电网电压变化极慢，所以这个关系在每一时刻都成立：

$$
d(t) = 1 - \frac{\hat{V}\,\lvert\sin\omega t\rvert}{V_{out}}
$$

电流环会自己找到这个占空比：它把电感电流与形状为整流正弦的参考值比较，不断修正占空比，直到两者一致。输出电压必须高于电网电压的峰值。

## 正弦上面的纹波

![一条半正弦，外面是一条阴影带：电感电流的平均值，以及一个开关周期内电流的变化范围，在到峰值约五分之二处最宽](../../../assets/power-electronics/rectifiers-and-inverters/p2-ripple.zh-CN.svg)

*图 3　半个电网周期内的电感电流及其纹波带。在 AIPE 网站上可以改变负载。*

在每个开关周期内，电感电流有升有降，与任何 Boost 变换器一样。电感为 $$L$$、开关频率为 $$f_{sw}$$ 时，纹波为

$$
\Delta i_L = \frac{v_{in}\,d}{L\,f_{sw}}, \qquad \Delta i_{L,max} = \frac{V_{out}}{4\,L\,f_{sw}}
$$

最大值出现在电网电压等于输出电压一半的地方，前提是电网电压的峰值够得到这个值。轻载时，过零点附近的正弦电流比纹波还小，电流在那里变为断续。只有正弦电流的峰值不小于 $$\hat{V}/(2\,L\,f_{sw})$$，电流才处处连续。

## 功率是脉动的

![半个电网周期内的两幅图：电网输入功率围绕恒定的负载功率在零和两倍负载功率之间摆动；输出电压对平均值的偏差是一个完整的正弦](../../../assets/power-electronics/rectifiers-and-inverters/p2-power.zh-CN.svg)

*图 4　电网输入功率、负载功率和输出电压的纹波。*

与正弦电压同相的正弦电流传输的功率为

$$
p(t) = 2\,P\,\sin^2\omega t
$$

它以两倍电网频率在零和平均值的两倍之间摆动。负载取用的功率是平稳的。差额由输出电容 $$C$$ 承担，电容电压从最低到最高的摆幅为

$$
\Delta V_{out} = \frac{P}{\omega\,C\,V_{out}}
$$

每一台单相整流器都有一只大电容，原因就在这里；任何控制都消除不了它。

## 是什么使功率因数达不到 1

![随负载变化的两条曲线：计入滤波电容的功率因数接近 1，轻载时下降；电流断续的时间占周期的比例，在约半载以上为零](../../../assets/power-electronics/rectifiers-and-inverters/p2-limits.zh-CN.svg)

*图 5　只计入滤波电容时的功率因数，以及电流断续的时间占周期的比例。*

有四件事使这个电路的功率因数达不到 1。输入滤波器的电容（实验中为 1 μF）取用一个超前于电压的小电流，它不随负载减小。开关纹波要靠这个滤波器挡在电网之外。

轻载时，电流在周期的一部分时间里是断续的，简单的控制器在那里不能很好地控制波形。另外，电压环必须慢：如果它跟随图 4 中的纹波，就会给电流参考值叠加上三次谐波。

## 算例

230 V 上的 Boost 整流器，输出 400 V、1 kW，500 μH，470 μF，100 kHz。这些数值是假设的，不代表任何产品。

1. 电网电流：有效值 4.35 A，峰值 6.15 A。
2. 电网电压峰值处的占空比：0.19。
3. 电感纹波：最大 2.0 A，出现在电网电压为 200 V 处。
4. 输出：二极管电流平均值为 2.5 A，输出电压有 16.9 V、100 Hz 的纹波。
5. 轻载：低于 529 W 时，电流在过零点附近断续。

以上是对理想元件和理想电流环的计算，不是测量值。

## 动手试试

```sh
python labs/power-electronics/pfc_boost.py
python labs/power-electronics/pfc_boost.py --power 300
python labs/power-electronics/pfc_boost.py --capacitance 220e-6
```

脚本只需要 Python，不使用任何 AIPE 工具。它逐个开关周期地推算半个电网周期内的电感电流，核对其平均值跟随正弦，并核对电容电压的纹波与公式一致。

先预测：负载是 300 W 而不是 1 kW。电感电流的最大纹波变不变？输出电压的纹波呢？

## 自测

1. 120 V 上的 Boost 整流器输出稳定在 200 V。电网电压峰值处的占空比是多少？
2. 它输出 600 W。电网电流的有效值和峰值各是多少？
3. 电感为 300 μH，开关频率为 100 kHz。电感电流的最大纹波是多少？
4. 电网频率为 60 Hz，输出电容为 680 μF。输出电压的纹波是多少？
5. 为什么更快的电压环消除不了这个纹波？

<details><summary>答案</summary>

1. 峰值为 1.414 × 120 V = 170 V，所以占空比为 1 − 170/200 = 0.15。
2. 有效值 600 W/120 V = 5.0 A，峰值 1.414 × 5.0 A = 7.07 A。
3. 200 V/(4 × 300 μH × 100 kHz) = 1.67 A。
4. 600 W/(377 rad/s × 680 μF × 200 V) = 11.7 V。
5. 纹波来自电网不均匀送来、负载均匀取用的那部分能量，它必须存在某个地方。要让输出电压纹丝不动，电压环就得从电网取用恒定的功率，那样电网电流就不是正弦了。

</details>

## AIPE 中的应用

[AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/tree/v0.6.0) 按恒定的输入电压计算 Boost 级的电感和电容；[Boost 变换器一课](../dc-dc-conversion/boost-converter-fundamentals.zh-CN.md)把实验与这个函数作了比较。v0.6.0 版没有接在整流电网上的 Boost 级模型：没有电网周期，没有电流环，也没有功率因数。编写本课时阅读了这个版本，没有运行；目前也没有其他 AIPE 工具计算功率因数校正电路。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- R. W. Erickson, D. Maksimović, *Fundamentals of Power Electronics*, 第 3 版, Springer, 2020：脉宽调制整流器一章。
- N. Mohan, T. M. Undeland, W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 第 3 版, Wiley, 2003：电网接口与谐波一章。
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[二极管整流：单相与三相](diode-rectifiers-single-and-three-phase.zh-CN.md)。下一课：[从直流到三相交流：两电平逆变桥](two-level-inverter-switching-states.zh-CN.md)。
