# 开关和直流母线承受什么

> 模块：`pe.inverters` · 三相逆变器与调制，第 4 课（共 5 课）· 难度：本科 · 建议用时：45 分钟 · 实验：`labs/power-electronics/inverter_currents.py`

选器件看的不是输出电流，而是输出电流中由这个器件自己导通的那一份。本课把这一份算出来：开关、它的二极管，以及直流母线电容。

## 学完能做什么

- 根据桥臂状态和电流方向，判断导通的是开关还是二极管。
- 计算开关与二极管的平均电流和有效值，以及母线电容电流的有效值。
- 把这些电流换算成器件选型所依据的电压、电流和损耗数据。

## 核心图

![一个周期内的相电流，以及其中由 a 相上桥臂承担的部分：电流为正时是开关，电流为负时是二极管](../../../assets/power-electronics/three-phase-inverter/l4-who-conducts.zh-CN.svg)

*图 1　10 kW 工作点的相电流（虚线），以及 a 相上桥臂承担的电流（按载波周期平均）。*

## 电流方向说了算

![同一桥臂的四种情况：电流流出且桥臂为高，上管导通；电流流出且桥臂为低，下二极管导通；电流流入且桥臂为高，上二极管导通；电流流入且桥臂为低，下管导通](../../../assets/power-electronics/three-phase-inverter/l4-commutation.zh-CN.svg)

*图 2　上、下桥臂各由一个开关（S）和一个反并联二极管（D）组成。*

不管桥臂怎么动作，电感都让相电流继续流动。$$i_a > 0$$ 时，电流在上管 S1 和下二极管 D2 之间来回换流；$$i_a < 0$$ 时，在下管 S2 和上二极管 D1 之间换流。上桥臂的导通比例就是第 2 课的占空比 $$d = (1 + m_a)/2$$，所以按载波周期平均，它承担的电流是 $$d \cdot i_a$$。

## 平均值与有效值的闭式解

![开关与二极管的平均电流和有效值随“调制比 × 位移因数”的变化，标出了 10 kW 工作点](../../../assets/power-electronics/three-phase-inverter/l4-currents-vs-mcos.zh-CN.svg)

*图 3　以相电流峰值 $$\hat I$$ 为基准的器件电流。*

把 $$d \cdot i_a$$（求有效值时用 $$d \cdot i_a^2$$）在电流为正的半个周期上取平均，得到开关的电流；另外半个周期给出二极管的电流：

$$
I_{S,avg} = \hat I\left(\frac{1}{2\pi} + \frac{M\cos\varphi}{8}\right), \qquad
I_{S,rms} = \hat I\sqrt{\frac18 + \frac{M\cos\varphi}{3\pi}}
$$

二极管的公式只需把 $$M\cos\varphi$$ 前的符号改为负号。注意这里的 $$\varphi$$ 是电流与逆变桥交流端（**桥侧**）基波电压之间的夹角，不是电感后面电源处的功率因数角。

整个上桥臂（开关管加反并联二极管）的电流有效值恒为 $$\hat I/2$$；$$M\cos\varphi$$ 只决定开关和二极管怎么分。整流运行时这个乘积为负，二极管承担大头。公式假设调制波为正弦；采用第 3 课的注入时，分配只在第三位数字上有变化。

## 直流母线看到的是脉冲

![四个载波周期内的逆变桥输入电流，在零、某一相电流和两相电流之和之间跳变，平均值 12.5 A](../../../assets/power-electronics/three-phase-inverter/l4-dc-link-current.zh-CN.svg)

*图 4　从直流母线取出的电流 $$i_{dc} = s_a i_a + s_b i_b + s_c i_c$$。*

每相桥臂在其上管导通时，把自己的相电流接到正母线上。三者之和是一串脉冲，它的平均值对应传输的功率：

$$
I_{dc} = \frac{P}{V_{dc}} = \frac34\,M\,\hat I\cos\varphi
$$

其余部分都以开关频率及更高的频率交变。模型中这部分全部由紧靠逆变桥的电容提供，电源只提供平均值。

## 电容电流

![三种位移因数下，电容电流有效值与相电流有效值之比随调制比的变化](../../../assets/power-electronics/three-phase-inverter/l4-capacitor-rms.zh-CN.svg)

*图 5　连续调制下 Kolar 与 Round 给出的闭式解。*

这个交变部分的有效值，就是选择母线电容时所依据的纹波电流定额：

$$
I_{C,rms} = I_{rms}\sqrt{2M\left[\frac{\sqrt 3}{4\pi} + \cos^2\varphi\left(\frac{\sqrt 3}{\pi} - \frac{9M}{16}\right)\right]}
$$

其中 $$I_{rms}$$ 为相电流有效值。它不会超过约 0.65 $$I_{rms}$$。位移因数为 1 时，最大值出现在 $$M$$ = 0.6 附近，而不是调制比最大时；位移因数较低时，最大值移向更高的 $$M$$。

忽略相电流纹波时，它与开关频率无关。开关频率只决定在给定电压纹波下需要多大的电容量。

## 算例

10 kW 工作点：$$\hat I$$ = 22.68 A，$$M$$ = 0.837，电源侧功率因数 0.9。

1. 桥侧位移因数为 0.878，因为桥侧电压超前电源电压 2.75°。所以 $$M\cos\varphi$$ = 0.735。
2. 开关：$$I_{S,avg}$$ = 22.68 × (0.159 + 0.092) = 5.69 A，$$I_{S,rms}$$ = 10.22 A。
3. 二极管：$$I_{D,avg}$$ = 1.53 A，$$I_{D,rms}$$ = 4.92 A。
4. 直流母线：$$I_{dc}$$ = 10 000/800 = 12.5 A；电容 $$I_{C,rms}$$ = 9.28 A，为相电流有效值的 0.58 倍。

计入纹波的开关模型给出 5.69 A、10.23 A、1.53 A、4.92 A 和 9.30 A，闭式解与之相差约 0.2 % 以内。

对同一电路实际运行 ngspice 仿真，电容电流为 9.30 A。所有对比量（相电流、桥臂电流和母线电流）的偏差都在 0.2 % 以内。

器件选型依据：

- 电压：每个开关管都要阻断全部母线电压 $$V_{dc}$$ = 800 V，还要加上关断时的电压过冲。800 V 母线通常选 1200 V 器件，原因就在这里。
- 峰值电流：含纹波 23.8 A。
- 导通损耗，器件参数为**假设值**，仅作示意。若用 MOSFET，导通电阻取 40 mΩ，正反向电流都由沟道导通（同步整流），承担含纹波的桥臂电流有效值 11.35 A：0.040 × 11.35² = 5.2 W。IGBT 加二极管，假设分别为 1.0 V + 30 mΩ 和 1.2 V + 25 mΩ：8.83 W + 2.44 W = 11.3 W。

此外还有开关损耗，本课不涉及。以上是模型计算结果，不是测量值；所用器件参数不对应任何产品。

## 动手试试

```sh
python labs/power-electronics/inverter_currents.py
python labs/power-electronics/inverter_currents.py --no-ngspice --power-factor 0.5
python labs/power-electronics/inverter_currents.py --no-ngspice --scheme svm
```

解析部分只需要 Python。装有 AIPE Electrical Design 时，脚本会与该软件包对照；装有 ngspice 时还会运行电路仿真，需要几秒钟。

否则脚本会报告哪一部分被跳过以及原因。先预测：功率因数为 0.5 时，二极管承担的电流变多还是变少？

## 自测

1. $$i_a < 0$$ 且桥臂为高，哪个器件导通？
2. $$\hat I$$ = 30 A，$$M\cos\varphi$$ = 0.5。求开关的平均电流和有效值。
3. 同一台逆变器改作整流运行，$$M\cos\varphi$$ = −0.735。开关和二极管有什么变化？
4. 一位同事把电网侧功率因数直接代入公式。什么时候这是好的近似，什么时候不是？
5. 开关频率加倍，电容电流有效值怎么变？

<details><summary>答案</summary>

1. 上二极管 D1：电流从相端流入正母线。
2. $$I_{S,avg}$$ = 30 × (0.159 + 0.0625) = 6.65 A。$$I_{S,rms}$$ = 30 × √(0.125 + 0.0531) = 12.7 A。
3. 两者互换角色：二极管平均 5.69 A、有效值 10.22 A，开关平均 1.53 A、有效值 4.92 A。
4. 电感压降远小于电源电压时是好的近似，本例即如此（0.878 对 0.9）。滤波电抗较大，或功率因数较低（余弦对同样的小角度偏移更敏感）时，近似变差。
5. 一阶近似下不变：闭式解中没有频率。变小的只是给定电容上的电压纹波。

</details>

## AIPE 中的应用

这些电流正是 [AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/component-stress.md) 写入“元件应力（Component Stress）”文档的内容：每个开关位置、每个电感和母线电容的波形及其平均值、有效值和峰值。AIPE 的半导体数据库、磁性元件设计和热设计工具读取这些文档来选型。本课的实验脚本会把自己的数值与该软件包对照。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息（卷、期、年份）尚未联网核对。

- J. W. Kolar, S. D. Round, "Analytical calculation of the RMS current stress on the DC-link capacitor of voltage-PWM converter systems", *IEE Proceedings - Electric Power Applications*, vol. 153, no. 4, 2006：电容电流公式。
- N. Mohan, T. M. Undeland, W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 第 3 版, Wiley, 2003。
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[三次谐波注入与空间矢量调制](third-harmonic-injection-and-svm.zh-CN.md)。下一课：[dq 坐标系与电流环](dq-frame-and-current-loop.zh-CN.md)。
