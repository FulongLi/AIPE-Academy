# 反激变换器基础

> 模块：`pe.isolated` · 隔离型变换器，第 2 课 · 难度：本科 · 建议用时：50 分钟 · 实验：`labs/power-electronics/flyback_converter.py`

给电感加上第二个绕组，它从输入取得并储存的能量就可以从电气隔离的另一侧送出去，输入与输出之间没有导电通路。这就是整个反激变换器：一只开关、一只二极管、一个磁性元件。

## 学完能做什么

- 解释反激变换器的两个绕组怎样轮流承载同一个磁芯的电流。
- 计算输出电压、励磁电流，以及开关和二极管要阻断的电压。
- 说出关断时漏感起什么作用，以及钳位电路的代价。

## 核心图

![只由变压器连接的两部分电路：左边是直流电源、原边绕组和一只晶体管；右边是副边绕组、二极管、电容和负载](../../../assets/power-electronics/flyback/y1-circuit.zh-CN.svg)

*图 1　反激变换器。圆点标出同一时刻为正的绕组端；副边的两根导线交叉而不相连。*

中间的元件画得像[上一课](transformer-design-for-converters.zh-CN.md)的变压器，工作起来却是一个带两个绕组的电感（耦合电感）。它的励磁电感 $$L_m$$ 要储能，所以磁芯开有气隙，和[一步一步设计电感](../magnetics-design/inductor-design-step-by-step.zh-CN.md)里一样。

副边绕组是反向连接的。所以开关导通时二极管截止，负载只由电容供电。

## 两个绕组轮流导通

![两个周期内的两个电流：原边电流在开关导通时上升，其余时间为零；副边电流在开关关断时从峰值开始下降](../../../assets/power-electronics/flyback/y1-waveforms.zh-CN.svg)

*图 2　两个绕组的电流。在 AIPE 网站上可以改变负载电流。*

开关导通时，输入电压 $$V_{in}$$ 加在原边绕组上，$$L_m$$ 中的电流上升。开关关断时，磁芯里的磁通不能突然停下。电流改走副边绕组，大小乘以原边与副边的匝比 $$n$$，并在输出电压的作用下下降。

从原边看，输出电压是 $$n\,V_{out}$$，即反射电压。没有能量从输入直接送到输出：全部能量都先存在磁芯里。

## 电压变换比

![输出电压随占空比变化的三条曲线，越升越陡，每种匝比一条，虚线标出本课的输出电压](../../../assets/power-electronics/flyback/y1-ratio.zh-CN.svg)

*图 3　三种匝比下输出电压随占空比的变化。*

稳态时 $$L_m$$ 上电压的平均值为零：周期中占空比 $$D$$ 的时间为 $$V_{in}$$，其余时间为 $$-n\,V_{out}$$。由此得到

$$
V_{out} = \frac{V_{in}}{n}\,\frac{D}{1-D}
$$

条件是电流始终不降到零，即连续导通。匝比可以自由选择，设计者用它把占空比放在想要的位置。从原边绕组看，负载电流为 $$I_{out}$$、开关频率为 $$f_{sw}$$ 时，励磁电流的平均值和纹波为

$$
I_m = \frac{I_{out}}{n\,(1-D)}, \qquad \Delta I_m = \frac{V_{in}\,D}{L_m\,f_{sw}}
$$

轻载时电流在周期结束之前降到零，即断续导通。这时输出电压还与负载有关，控制必须缩短导通时间。

## 开关和二极管要阻断的电压

![三种匝比的三组柱：开关电压随匝比升高，二极管的反向电压随匝比降低](../../../assets/power-electronics/flyback/y1-stress.zh-CN.svg)

*图 4　开关和二极管承受的电压，不含漏感尖峰。*

二极管导通时，原边绕组上是反射电压，它与输入电压相加后落在开关上。开关导通时，副边绕组上是 $$V_{in}/n$$，它与输出电压相加后落在二极管上：

$$
V_{sw} = V_{in} + n\,V_{out}, \qquad V_D = V_{out} + \frac{V_{in}}{n}
$$

匝比增大，电压应力就从二极管转移到开关上。

## 漏感与钳位

![钳位功率随开关电压下降的曲线：开关电压接近其平台值处很陡，远离时趋于平缓，设计点处有一个标记](../../../assets/power-electronics/flyback/y1-clamp.zh-CN.svg)

*图 5　钳位电路吸收的功率随开关电压的变化。*

原边磁通有一小部分不与副边绕组交链；它相当于与原边串联的漏感 $$L_k$$。漏感电流不能立刻转到副边，于是把开关电压往上推，直到钳位电路吸收它。钳位电路由并联在原边绕组上的二极管、电容和电阻组成，图 1 没有画出；它把绕组电压限制在高于反射电压的 $$V_{cl}$$，开关于是承受 $$V_{in} + V_{cl}$$。

漏感电流从峰值 $$\hat{I}$$ 下降期间，它流过钳位电路而不是副边，并由磁芯供给能量。所以钳位电路除了漏感能量，还从磁芯取走能量：

$$
P_{cl} = \tfrac{1}{2}\,L_k\,\hat{I}^2\,f_{sw}\,\frac{V_{cl}}{V_{cl} - n\,V_{out}}
$$

钳位电压贴近 $$n\,V_{out}$$，开关的电压应力小，但损耗大。钳位电压远高于它，则相反。

## 算例

前面各课的那个电路，现在加上隔离：输入 24 V，输出 12 V，150 μH，100 kHz，负载 2.5 A，匝比假设为 2。漏感和钳位也是假设的，这些数值不代表任何产品。

1. 占空比：0.50。
2. 励磁电流：平均 2.5 A，纹波 0.8 A，所以峰值为 2.9 A。
3. 开关阻断 48 V，二极管阻断 24 V。
4. 漏感 1.5 μH，钳位电路把绕组电压限制在 36 V：开关承受 60 V，钳位电路吸收 1.9 W。
5. 负载低于 0.4 A 时，电流在周期的一部分时间里停在零。

以上是对理想元件的计算，不是测量值。

## 动手试试

```sh
python labs/power-electronics/flyback_converter.py
python labs/power-electronics/flyback_converter.py --load-current 0.2
python labs/power-electronics/flyback_converter.py --turns-ratio 1
```

脚本只需要 Python，不使用任何 AIPE 工具。有一项测试按时间步进仿真这个电路，把输出电压、峰值电流和钳位功率与公式比较。

先预测：匝比是 1 而不是 2。占空比、开关电压和原边电流峰值各怎样变化？

## 自测

1. 一台反激变换器用 48 V 得到 5 V，匝比为 8。占空比是多少？
2. 不计漏感尖峰，它的开关要阻断多高的电压？
3. 它的二极管要阻断多高的电压？
4. 它输出 3 A。励磁电流的平均值是多少？
5. 为什么反激变换器的磁芯要开气隙，而变压器的磁芯不需要？

<details><summary>答案</summary>

1. 反射的输出电压为 8 × 5 V = 40 V，所以占空比为 40/(48 + 40) = 0.45。
2. 48 V + 40 V = 88 V。
3. 5 V + 48 V/8 = 11 V。
4. 3 A × 88 V/(8 × 48 V) = 0.69 A。
5. 反激变换器的磁芯要在两个阶段之间储存每个周期的能量，这些能量几乎全部存在气隙里。变压器是立即把能量传过去，储存得越少越好。

</details>

## AIPE 中的应用

编写本课时阅读了 [AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/tree/v0.6.0) 的 v0.6.0 版和 [AIPE Magnetics Design](https://github.com/AIPE-Labs/AIPE-Magnetics-Design/tree/v0.8.0) 的 v0.8.0 版，均未运行（没有运行）。两者都没有反激变换器模型。

本课的实验不使用任何 AIPE 工具。AIPE 网站上的文章[反激变换器：从零开始的完整指南](https://aipel.co.uk/zh/resources/blog/flyback-converter-from-zero-to-everything/)对同一种变换器有详细的讲解。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- R. W. Erickson, D. Maksimović, *Fundamentals of Power Electronics*, 第 3 版, Springer, 2020：变换器电路一章中的变压器隔离部分。
- N. Mohan, T. M. Undeland, W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 第 3 版, Wiley, 2003：开关直流电源一章。
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[变换器中的变压器：模型与设计](transformer-design-for-converters.zh-CN.md)。下一课：[双有源桥基础](dual-active-bridge-fundamentals.zh-CN.md)。
