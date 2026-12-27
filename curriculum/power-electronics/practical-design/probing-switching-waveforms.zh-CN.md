# 开关波形的探测

> 模块：`pe.practical` · 工程实践设计 · 难度：本科 · 建议用时：50 分钟 · 实验：`labs/power-electronics/practice_probing.py`

探头既是被测电路的一部分，也是所显示图像的一部分。本课以逆变器桥臂的一个开关沿为例，算出测量链掩盖了什么、又添加了什么；它为实验室做准备，但不能代替实验室。

## 学完能做什么

- 针对开关沿及其振荡，选择测量链的带宽。
- 认出由探头地线添加的振荡，并估算它的频率。
- 为浮在开关节点上的电压选择参考点和探头。

## 核心图

![一个半桥桥臂的原理图，下管两端接无源探头：接在开关节点上的探针、探头的输入电容和画成电感的地线构成一个突出显示的回路，回到下管的源极；参考导线继续接入仪器并在那里与保护地相连，于是负母排也接了地](../../../assets/power-electronics/prototype-and-measurement/p2-arrangement.zh-CN.svg)

*图 1　接在一个桥臂下管上的无源探头：它的输入电容、地线围成的回路，以及参考端带到负母排上的保护地；模型的原理图。*

这里没有一幅图是测量结果：每幅图都取[栅极驱动](gate-drive-requirements.zh-CN.md)一课算出的关断过程，把它当作真实波形，再让它通过一个测量模型。探头的所有参数都是**假设值**，不对应任何产品。

先确认探头的额定电压够用，并确认负母排允许接地：地线经仪器把它接到了保护地。否则要用差分探头或隔离探头。安全培训由实验室负责。

## 带宽：测量链掩盖了什么

![电路模型给出的关断沿，上升到 840 V 以上的峰值并振荡；同一开关沿经过 50 MHz 的一阶低通之后：上升看上去一样，峰值变低，振荡不到原来的一半](../../../assets/power-electronics/prototype-and-measurement/p2-bandwidth.zh-CN.svg)

*图 2　电路模型给出的关断沿，以及 50 MHz 的测量链所显示的波形；计算结果。在 AIPE 网站上可以改变测量链的带宽。*

把探头和仪器各看作一个一阶低通，带宽为 $$B$$（Hz），时间常数为 $$\tau = 1/(2\pi B)$$（s）。它的阶跃响应 $$1 - e^{-t/\tau}$$ 从 10 % 到 90 % 需要 $$\tau \ln 9$$：

$$
t_r = \frac{\ln 9}{2\pi B} \approx \frac{0.35}{B}
$$

所以上升时间为 $$t_r$$（s）的开关沿，其频率成分大约到 $$0.35/t_r$$。串联各级的上升时间大致按平方相加：

$$
t_{r,shown}
$$

$$
{} \approx \sqrt{t_{r,true}^2 + t_{r,probe}^2 + t_{r,inst}^2}
$$

这里的开关沿用时 32.0 ns，只需要 10.9 MHz，但它以 109 MHz 振荡。在模型中，50 MHz 的测量链显示的上升时间是 32.5 ns，比这条规则略小，却只显示出 42 % 的振荡。

单极点把频率为 $$f$$（Hz）的正弦波显示为原来的 $$1/\sqrt{1 + (f/B)^2}$$。要把这个振荡显示到误差 5 % 以内，需要 332 MHz。

## 地线：探头添加了什么

![关断沿的顶部：模型曲线的峰值约 842 V 并振荡；用长地线时显示的曲线峰值约 850 V，振荡更强；用弹簧接地针时显示的曲线与模型曲线重合](../../../assets/power-electronics/prototype-and-measurement/p2-ground-lead.zh-CN.svg)

*图 3　开关沿的顶部：模型给出的波形，以及假设的无源探头分别用长地线和弹簧接地针时显示的波形；计算结果。*

地线与探针围成一个回路。它的电感 $$L_g$$（H）与探头的输入电容 $$C_p$$（F）谐振，谐振频率为

$$
f_g = \frac{1}{2\pi\sqrt{L_g\,C_p}}
$$

对半径为 $$R$$ 的圆环回路，导线半径为 $$a$$（均为 m），磁常数为 $$\mu_0$$（H/m），有

$$
L_g \approx \mu_0 R \left( \ln\frac{8R}{a} - 2 \right)
$$

实际的地线并不是细导线圆环：这个结果只能相信到百分之几十。

周长 15 cm、导线半径 0.5 mm 的回路有 118 nH，与 10 pF 在 146 MHz 谐振，靠近[电路自身的振荡](switching-loops-and-pcb-layout.zh-CN.md)，于是探头把它放大了。7.0 nH 的弹簧接地针在 601 MHz 谐振。

要区分两者，就换一根地线：随地线移动的振荡属于探头。

## 参考点

![上管栅极电压的显示值；开关节点上升时，真实值始终是负 4 V：差分探头在开关沿期间显示出约 4 V 的凸起，两个通道相减的结果最终偏高约 8 V 并超过阈值，光隔离探头保持在真实值上](../../../assets/power-electronics/prototype-and-measurement/p2-reference.zh-CN.svg)

*图 4　开关节点上升时，三种测量方式对一个并不变化的栅极电压所显示的结果；抑制比为假设值的模型，不是测量值。*

上管的栅极以开关节点为参考，而开关节点要跳变一个直流母线电压。接地的参考引线夹在那里会把节点对地短路；也绝不能因此拆掉仪器的接地。

差分探头会让共模电压 $$v_{cm}$$（V）的一部分进入读数；共模抑制比 $$\mathrm{CMRR}$$ 就是这一部分被缩小的倍数。在转折频率 $$f_c$$（Hz）以上，抑制比从低频值 $$\mathrm{CMRR}_0$$ 开始下降，误差 $$e$$（V）随节点的斜率变化：

$$
e \approx \frac{1}{2\pi f_c\,\mathrm{CMRR}_0}\,\frac{\mathrm{d}v_{cm}}{\mathrm{d}t}
$$

假设抑制比在 100 kHz 以下为 80 dB，这个开关沿最陡处为 25.6 V/ns，一个并不变化的栅极就会显示出 4.1 V 的凸起。两个通道匹配到 1 % 再相减，剩下 8.0 V；假设的光隔离探头只剩 1.1 mV。

检验方法：把两个输入端接到同一点上，剩下的就是探头自己的误差。

## 同一时刻的电压和电流

![开关能量的误差随电流通道延迟（负 5 到 5 ns）的变化：关断能量每纳秒上升约 5 %，开通能量下降得略少，两者之和几乎不变](../../../assets/power-electronics/prototype-and-measurement/p2-skew.zh-CN.svg)

*图 5　由电压乘电流求得的开关能量的误差随电流通道延迟的变化；由电路模型计算。*

开关能量是端子处的 $$v\,i$$ 在一个开关沿上的积分，而电压和电流到达的延迟不同。电流变化时，电压接近直流母线电压 $$V_{dc}$$，所以电流通道的延迟 $$\delta$$（s）使能量大约偏移

$$
\Delta E \approx V_{dc}\,I_L\,\delta
$$

其中 $$I_L$$ 是负载电流（A）：这里是每纳秒 18.1 μJ，关断能量偏大，开通能量偏小。

在模型中，关断能量的读数每纳秒变化 +5.0 %（偏高），开通能量 −3.6 %（偏低），两者之和 −0.6 %。所以要先消除延迟，并用两者之和来判断损耗。在端子处，关断还计入了储存在输出电容中的能量：314 μJ，而沟道只耗散 268 μJ。

AIPE 网站上的[《双脉冲测试》](https://aipel.co.uk/zh/resources/blog/double-pulse-testing/)一文讲得更深；[效率与损耗的测量](measuring-efficiency-and-loss.zh-CN.md)一课由此继续。

## 算例

一个桥臂关断负载电流峰值；探头的所有参数都是**假设值**。

1. 开关沿在 32.0 ns 内上升，并以 109 MHz 振荡。
2. 50 MHz 的测量链显示的峰值是 818.8 V；模型的峰值是 841.6 V。
3. 周长 15 cm、导线半径 0.5 mm 的地线回路有 118 nH，与探头的 10 pF 在 146 MHz 谐振。在 40 Ω 的阻尼之后，显示的峰值是 850.1 V。
4. 弹簧接地针的谐振频率远高于振荡频率；显示的波形跟随模型。
5. 在上管的栅极上，差分探头添加了 4.1 V 的凸起。
6. 电流通道滞后一纳秒时，端子处的关断能量 314 μJ 读数偏高，变化 +5.0 %。

这是把测量模型用在模型给出的开关沿上，不是测量值。

## 动手试试

```sh
python labs/power-electronics/practice_probing.py
python labs/power-electronics/practice_probing.py --bandwidth 20e6
python labs/power-electronics/practice_probing.py --lead-loop 0.05 --no-sweep
```

脚本只需要 Python。它用独立的计算检查滤波器、回路公式和能量，有一项不符就停止。没有 AIPE 工具为探头建模，所以它没有跳过任何比较。

先预测：第二条命令把测量链收窄到 20 MHz。受影响更大的是显示的上升时间，还是过冲？

## 自测

1. 一个开关沿在 5 ns 内上升。它的频率成分到多高？100 MHz 的测量链显示的上升时间是多少？
2. 100 nH 的地线接在 12 pF 的探头上。它的谐振频率是多少？
3. 把地线缩短后，显示的振荡从 150 MHz 移到 400 MHz。这是谁的振荡？
4. 差分探头在所关心的频率下抑制 60 dB，浮在 800 V 的共模电压上。它的误差有多大？
5. 在 600 V、30 A 下，电流通道滞后 2 ns。估算每个开关能量的误差。

<details><summary>答案</summary>

1. $$0.35/5\ \mathrm{ns}$$ = 70 MHz。测量链自身的上升时间是 3.5 ns，所以显示 √(5² + 3.5²) ns = 6.1 ns。
2. $$1/(2\pi\sqrt{100\ \mathrm{nH} \times 12\ \mathrm{pF}})$$ = 145.3 MHz。
3. 探头的。电路的振荡与地线无关，最多随探头的电容略有移动。
4. 60 dB 即 1000 倍：800 V/1000 = 0.8 V，而信号只有 20 V 左右。
5. 600 V × 30 A × 2 ns = 36 μJ：关断能量偏大，开通能量偏小，两者之和几乎不变。

</details>

## AIPE 中的应用

没有 AIPE 工具为探头建模、消除通道之间的延迟或进行任何测量。AIPE Semiconductor Database 定义了一种[测量数据包](https://github.com/AIPE-Labs/AIPE-Semiconductor-Database/blob/v3.6.0/docs/measurement.md)，记录一次开关测量所用的探头、带宽和延迟校正。它的[局限性说明](https://github.com/AIPE-Labs/AIPE-Semiconductor-Database/blob/v3.6.0/docs/limitations.md)写明：其中没有实验室测量数据，也不提供延迟校正或能量积分的算法。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- H. W. Johnson and M. Graham, *High-Speed Digital Design: A Handbook of Black Magic*, Prentice Hall, 1993：上升时间与带宽，以及探头的接地回路。
- H. W. Ott, *Electromagnetic Compatibility Engineering*, Wiley, 2009：共模电压，以及会拾取磁场的回路。
- N. Mohan, T. M. Undeland and W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 3rd edition, Wiley, 2003：这里所测量的开关波形。

上一课：[电流与电压检测](current-and-voltage-sensing.zh-CN.md)。下一课：[效率与损耗的测量](measuring-efficiency-and-loss.zh-CN.md)。
