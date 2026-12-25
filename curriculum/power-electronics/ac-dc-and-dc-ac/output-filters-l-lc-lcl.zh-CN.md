# 输出滤波器：L、LC 与 LCL

> 模块：`pe.inverters` · 逆变器与滤波器，第 2 课 · 难度：本科 · 建议用时：50 分钟 · 实验：`labs/power-electronics/inverter_output_filter.py`

逆变器输出的并不是正弦。它输出的是平均值为正弦的脉冲，其余的成分要靠滤波器挡在电网或负载之外。

## 学完能做什么

- 说出逆变器电压的谐波在哪里，以及电感对它们起什么作用。
- 一步一步地确定 LCL 滤波器的参数，并求出它的谐振频率。
- 解释阻尼电阻对谐振、衰减和损耗的影响。

## 核心图

![三个电路：脉冲电压源与电网或负载之间的三种滤波器，各画一相：一只电感；一只电感加一只电容；一只电感、一只串联小电阻的电容，再加第二只电感](../../../assets/power-electronics/rectifiers-and-inverters/f2-filters.zh-CN.svg)

*图 1　本课的三种滤波器，各画一相；逆变桥用脉冲电压源表示。*

电网本身就是一个电压，接电网时最简单的滤波器是一只电感：它把两个电压之差变成电流。负载需要的是电压，接负载时在负载两端再并联一只电容，电感和电容组成 LC 滤波器。LCL 滤波器把这只电容放在两只电感之间，是并网时的常用选择。

## 要滤掉什么

![一幅线谱，有三组谱线，分别在 10、20 和 30 千赫附近，各组之间什么也没有](../../../assets/power-electronics/rectifiers-and-inverters/f2-harmonics.zh-CN.svg)

*图 2　前面各课三相逆变桥相电压的谐波。*

逆变桥的电压含有基波，以及远高于基波、聚在开关频率各整数倍附近的几组谐波。基波与第一组谐波之间什么也没有。所以滤波器有余地：它要让基波通过，把第一组及以上的谐波全部挡住。

## 一只电感，还是三个元件

![双对数坐标上两条下降的曲线：电感是一条虚直线；LCL 滤波器是实线，在谐振处鼓起一个峰，然后下降得陡得多；点线标出开关频率](../../../assets/power-electronics/rectifiers-and-inverters/f2-response.zh-CN.svg)

*图 3　每伏逆变桥电压产生的电网电流随频率的变化。*

角频率为 $$\omega$$ 的电压加在电感 $$L$$ 上，每伏产生的电流为 $$1/(\omega L)$$。频率高十倍，电流是十分之一。在 LCL 滤波器里，电容 $$C$$ 给谐波提供了一条比网侧电感更容易走的路；远高于谐振频率、且没有阻尼电阻时，每伏产生的电网电流按下式下降：

$$
\left\lvert\frac{I_g}{V}\right\rvert \approx \frac{1}{\omega^3\,L_1\,L_2\,C}
$$

其中 $$L_1$$ 是变换器侧电感，$$L_2$$ 是网侧电感。现在频率高十倍，电流是千分之一。两者之间是谐振：电容和两只电感在这里交换能量，每伏产生的电流出现一个峰：

$$
f_{res} = \frac{1}{2\pi}\sqrt{\frac{L_1 + L_2}{L_1\,L_2\,C}}
$$

## 一步一步定参数

![电网电流纹波占基波比例的三根柱：前面各课的电感、与 LCL 滤波器总电感相同的单只电感，以及低得多的 LCL 滤波器](../../../assets/power-electronics/rectifiers-and-inverters/f2-compare.zh-CN.svg)

*图 4　三种滤波器下电网电流的纹波。*

先选变换器侧电感，依据是开关可以承受的纹波电流。再选电容：它始终取用电网频率的无功电流，通常允许它占额定功率的百分之几。最后由网侧电感决定衰减量。

图 4 给出算例的结果。中间那根柱是一只单独的电感，电感量等于 LCL 滤波器的总电感：起作用的是电容，而不是多出来的电感。

由此得到的谐振频率必须远高于电网频率，那里是控制起作用的范围；又必须远低于开关频率，那里是谐波开始的地方。常用的范围是电网频率的十倍到开关频率的一半。

## 给谐振加阻尼

![某个阻尼电阻下 LCL 滤波器的响应，叠在表示电感的虚线上：谐振处有一个峰，其上陡降](../../../assets/power-electronics/rectifiers-and-inverters/f2-damping.zh-CN.svg)

*图 5　每只电容串联一只电阻时 LCL 滤波器的响应。在 AIPE 网站上可以改变电阻。*

没有损耗的 LCL 滤波器在谐振频率上，任何微小的扰动都能引起很大的电流。与电容串联的电阻 $$R_d$$ 可以限制它。常用的初值是电容在谐振频率下电抗的三分之一：

$$
R_d \approx \frac{1}{3\,\omega_{res}\,C}
$$

这只电阻有两重代价。它流过电容电流，把其中一部分变成热；它还使电容这条支路不那么容易让谐波通过，于是更多的谐波到达电网。另一种办法是用控制来实现阻尼，不用电阻。

## 算例

前面各课的逆变器，接在 400 V 电网上，开关频率 10.05 kHz，相电流有效值 16.0 A。滤波器参数是假设的，不代表任何产品。

1. 只用 2.5 mH 的电感：电网电流纹波有效值 0.74 A，是基波的 4.6 %。
2. 变换器侧电感 1.5 mH：逆变桥电流纹波有效值 1.24 A。
3. 电容 10 μF：它的无功功率是额定功率的 5.0 %。
4. 网侧电感 0.5 mH：谐振频率为 2.6 kHz。
5. 阻尼电阻 2.0 Ω：三只电阻共损耗 13.2 W，电网电流纹波为 0.56 %。

以上是对理想元件的计算，不是测量值。电网自身的电感会移动谐振频率，控制也会与谐振相互作用。

## 动手试试

```sh
python labs/power-electronics/inverter_output_filter.py
python labs/power-electronics/inverter_output_filter.py --damping 0
python labs/power-electronics/inverter_output_filter.py --l-grid 0.2e-3
```

脚本只需要 Python，不使用任何 AIPE 工具。谐波取自逆变器各课中精确的开关时刻；脚本还核对滤波器在低频和高频下的极限。

先预测：去掉阻尼电阻。开关频率处的电网电流纹波上升还是下降？失去的是什么？

## 自测

1. 有效值 50 V、10 kHz 的谐波加在 2 mH 的电感上。流过多大的电流？
2. 某 LCL 滤波器由 1 mH、20 μF 和 1 mH 组成。它的谐振频率在哪里？
3. 逆变器以 8 kHz 开关，接在 50 Hz 的电网上。这个谐振频率在常用的范围内吗？
4. 给出这个滤波器阻尼电阻的初值。
5. 为什么阻尼电阻使开关频率处通过的纹波变多？

<details><summary>答案</summary>

1. 50 V/(6.283 × 10 kHz × 2 mH) = 0.40 A。
2. 2 mH/(1 mH × 1 mH × 20 μF) 的平方根是 10000 rad/s，即 1.59 kHz。
3. 范围是 500 Hz 到 4 kHz，所以 1.59 kHz 在范围之内。
4. 20 μF 在 10000 rad/s 下的电抗为 5.0 Ω，它的三分之一是 1.7 Ω。
5. 在谐振频率以上，电容是把谐波从电网引开的通路。串联电阻提高了这条通路的阻抗；频率很高时，这条支路是一只电阻，而不再是电容。

</details>

## AIPE 中的应用

[AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/three-phase-inverter.md) 为本课的逆变器建模时每相只用一只电感，并计算它的电流纹波；它的文档写明 v0.6.0 版没有 LCL 滤波器。编写本课时阅读了这个版本，没有运行。目前没有任何 AIPE 工具设计输出滤波器或校核谐波限值，本课的实验也不使用 AIPE 工具。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- M. Liserre, F. Blaabjerg, S. Hansen, "Design and control of an LCL-filter-based three-phase active rectifier", IEEE Transactions on Industry Applications, vol. 41, 2005.
- D. G. Holmes, T. A. Lipo, *Pulse Width Modulation for Power Converters: Principles and Practice*, Wiley-IEEE Press, 2003.
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[单相半桥与全桥逆变器](single-phase-inverter-and-pwm.zh-CN.md)。下一课：[多电平逆变器：中点钳位、飞跨电容与级联 H 桥](multilevel-inverters.zh-CN.md)。
