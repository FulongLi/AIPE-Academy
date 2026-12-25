# 换流回路与 PCB 布局

> 模块：`pe.emi-pcb` · EMI 与 PCB 设计，第 1 课（共 3 课）· 难度：本科 · 建议用时：50 分钟 · 实验：`labs/power-electronics/layout_commutation_loop.py`

原理图上正确的桥臂，到了电路板上仍可能让器件承受过高的电压，原因只是一个回路里的几纳亨电感。本课找出这个回路并为它布局；本课为实验室做准备，但不能代替实验室。

## 学完能做什么

- 找出开关单元的换流回路，并说明为什么它的电感很关键。
- 由几何尺寸估算一对导体的电感，并说出这个估算的适用范围。
- 预测关断时的过冲和振荡频率。

## 核心图

![电路图：左边是直流母线电容，经用虚线画出的长连线杂散电感接到去耦电容和由两只 MOSFET 组成的半桥桥臂；粗线标出经过去耦电容、上管和下管的回路，负载电感从两只器件之间的节点引出](../../../assets/power-electronics/layout-and-emi/e1-loop.zh-CN.svg)

*图 1　一个桥臂的换流回路，用粗线画出：去耦电容、上管、下管。通往直流母线电容的长路径用虚线画出。*

## 被开关的那个回路

![器件关断时两端电压的两条模型曲线：回路电感 20 纳亨时升到 842 V，随后继续以几伏的幅度振荡；96 纳亨时升到 943 V，并围绕 800 V 的直流母线电压持续振荡](../../../assets/power-electronics/layout-and-emi/e1-overshoot.zh-CN.svg)

*图 2　下管的关断，由电路模型算出：一条对应本设计的回路，一条对应器件旁没有电容的回路。*

每次开关，负载电流 $$I_L$$（单位 A）都从桥臂的一只器件换到另一只，[开关行为](../devices-and-components/conduction-and-switching-behaviour.zh-CN.md)一课已经说明。负载电感察觉不到。图 1 中的回路则不同：它的电流 $$i$$ 在几十纳秒内就变化了整整一个负载电流。

这个回路有杂散电感 $$L_\sigma$$（单位 H），它用电压来回应变化的电流。关断时，这个电压叠加在直流母线电压 $$V_{dc}$$ 之上，加在器件两端：

$$
v_{DS,peak} \approx V_{dc} + L_\sigma \left\lvert \frac{\mathrm{d}i}{\mathrm{d}t} \right\rvert_{max}
$$

起作用的是回路电流最陡的变化率，为 2.00 A/ns。电流下降过程的平均变化率 0.57 A/ns 会低估过冲。

然后，电感与已关断器件的输出电容 $$C_{oss}$$（单位 F）一起振荡：

$$
f_{ring} = \frac{1}{2\pi\sqrt{L_\sigma\,C_{oss}}}
$$

负载通路上的杂散电感只是加在负载电感上。

## 电感由几何决定

![两幅按比例绘制的截面：两条扁平导体并排、间隙 2 mm 时为 23.2 纳亨；同样两条导体上下叠放、相距 1.6 mm 时为 6.0 纳亨](../../../assets/power-electronics/layout-and-emi/e1-geometry.zh-CN.svg)

*图 3　去、回两条导体并排放置和分在两层时的截面，按比例绘制，并标出各自的电感。在 AIPE 网站上可以改变两层之间的间距。*

电感是每安培电流产生的磁通，而磁通从去程导体与回程导体之间穿过。取两条宽 $$w$$、长 $$l$$ 的导体，上下叠放，间距 $$h$$，单位都是 m。按安培定律，电流 $$I$$ 在两者之间产生磁场 $$H = I/w$$，外面几乎没有，于是磁通为 $$\mu_0 H h l$$，

$$
L \approx \mu_0\,\frac{h\,l}{w}, \qquad \mu_0 = 4\pi \times 10^{-7}\ \mathrm{H/m}
$$

短、宽、靠近：这就是规则。这个公式在宽度远大于间距时成立。实验脚本对两片电流均匀分布的薄导体的磁场能量积分，这样也能计算并排的导体。

两者给出的都是一对长导体的外电感；并排时该数值是偏大的估算，因为快速电流会挤向相对的两条边。端部、过孔、铜内部的磁场以及长宽相近的结构都没有计入：真实的电路板需要场求解器或测量。

导体下方的铜平面会自动提供这条紧贴的回流路径：快速边沿的回流就在去程电流的正下方流过，在那里所围的磁通最少。

## 器件旁的电容

![回路电感的两条堆叠条形：只有直流母线电容时为 96 纳亨，其中 80 纳亨是通往该电容的路径；器件旁加电容后为 20 纳亨](../../../assets/power-electronics/layout-and-emi/e1-decoupling.zh-CN.svg)

*图 4　没有和有去耦电容时回路电感的各个组成部分；所有数值均为假设值或按假设尺寸计算。*

直流母线电容体积大，因此离器件有一段距离。如果回路要经过它才能闭合，这段长连线就成了回路的一部分：假设它为 80 nH，回路就有 96.0 nH，此时模型中的变化率较低，模型的峰值为 943 V。

在器件旁放一只小电容，回路就提前闭合。边沿只看到这只电容、两只封装和它们之间的导体。

电容把电流的阶跃交给直流母线，这是它与长路径及电容自身的电感 $$L_{dc}$$ 之间的一次缓慢振荡。其间电容电压的变化最多为

$$
\Delta v \le I_L \sqrt{\frac{L_{dc}}{C_{dec}}}
$$

所以电容 $$C_{dec}$$（单位 F）不能太小。按假设的 100 nF，这是 20.8 V、1.74 MHz，不计阻尼。

## 回路短，才能开关得快

![两种栅极电阻下峰值电压随回路电感（5 到 120 纳亨）的变化：两条曲线都上升；快的一条在 60 纳亨附近越过 960 V 的设计限值，慢的一条在 110 纳亨附近](../../../assets/power-electronics/layout-and-emi/e1-speed.zh-CN.svg)

*图 5　关断峰值电压随回路电感的变化，一条对应较快的栅极电阻，一条对应选定的栅极电阻，由电路模型算出。*

[栅极驱动必须做到什么](gate-drive-requirements.zh-CN.md)一课用栅极电阻放慢了边沿，代价是开关损耗。当限制速度的是过冲时，边沿要放多慢就由布局决定；栅极回路服从同样的几何规律。

20.0 nH 时，即使栅极只用 5 Ω，峰值也只有 862 V，每次关断在沟道中耗能 46 μJ，而不是 268 μJ。96.0 nH 时，同样快的边沿达到 1027 V，超过那一课假设的 960 V 限值。

## 算例

桥臂经选定的栅极电阻关断负载电流峰值。所有布局尺寸以及封装和电容的电感都是**假设值**，不对应任何产品。

1. 电路板：两条导体宽 10 mm、长 36 mm，分在两层，相距 1.6 mm。平板公式给出 7.2 nH；实验脚本的薄片模型计入边缘向外鼓出的磁场，给出 6.0 nH。
2. 回路：两只封装各 5 nH，加上电路板的电感和电容内部的 4.0 nH，共 20.0 nH，即器件几课中的数值。
3. 过冲：20.0 nH × 2.00 A/ns = 40.0 V。再加上回路电阻上的压降，模型的峰值为 842 V，低于假设的 960 V 设计限值。
4. 振荡：20.0 nH 与器件在直流母线电压下的 106 pF 给出 109 MHz。
5. 若在同一层上并排放置，同样两条导体为 23.2 nH，峰值升到 868 V。

这是假设布局的模型，不是测量值：真实电路板的过冲要靠测量，那是[开关波形的探测](probing-switching-waveforms.zh-CN.md)一课的内容。本课内容不构成绝缘距离或 EMC 合规方面的指导。

## 动手试试

```sh
python labs/power-electronics/layout_commutation_loop.py
python labs/power-electronics/layout_commutation_loop.py --spacing 0.2e-3
python labs/power-electronics/layout_commutation_loop.py --dc-link-inductance 150e-9 --no-sweep
```

脚本只需要 Python。它用数值求和核对闭式结果，用栅极驱动实验核对默认回路。没有 AIPE 工具计算回路电感，因此它没有跳过任何比较。

先预测：第二条命令把两层的间距缩小到原来的八分之一。过冲也会降这么多吗？

## 自测

1. 在开关单元一课的 Buck 变换器中，哪些元件构成换流回路？
2. 两个铜平面宽 20 mm、长 50 mm，相距 0.5 mm。估算它们的电感。
3. 30 nH 的回路与 120 pF 的输出电容一起振荡，频率是多少？
4. 把算例中两层的间距减半，为什么过冲的下降远不到一半？
5. 47 nF 的去耦电容承受 20 A 的电流阶跃；通往直流母线的路径为 100 nH。它的电压最多变化多少？

<details><summary>答案</summary>

1. 电源（在电路板上是它的输入电容）、上管，以及下管或二极管。电感和输出电容中的电流在开关瞬间不变。
2. $$\mu_0 h l / w$$ = 4π × 10⁻⁷ H/m × 0.5 mm × 50 mm/20 mm = 1.57 nH。
3. $$1/(2\pi\sqrt{30\ \mathrm{nH} \times 120\ \mathrm{pF}})$$ = 83.9 MHz。
4. 电路板不到回路的三分之一。封装和电容的电感不变，所以回路只从 20.0 nH 降到 17.2 nH。
5. 20 A × √(100 nH/47 nF) = 29.2 V。

</details>

## AIPE 中的应用

[AIPE PCB Agent](https://github.com/AIPE-Labs/AIPE-PCB-Agent/blob/v0.4.1/docs/pcb-design-rules.md) 把这些规则作为其电路板的评审规则：高频电容紧靠半桥、换流回路最小。它的[回路几何工具](https://github.com/AIPE-Labs/AIPE-PCB-Agent/blob/v0.4.1/automation/kicad_tools/loop_geometry.py)测量回路的长度、换层次数和面积，作为替代指标；判断仍由人工评审完成。

它不提取电感，其[适用范围与局限](https://github.com/AIPE-Labs/AIPE-PCB-Agent/blob/v0.4.1/docs/scope-and-limits.md)写明了这一点。[AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/three-phase-inverter.md) 用理想开关描述逆变器。本实验中的纳亨数不来自任何 AIPE 工具。

AIPE 网站上的[《双脉冲测试》](https://aipel.co.uk/zh/resources/blog/double-pulse-testing/)介绍了测量过冲的那个试验。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- C. R. Paul, *Inductance: Loop and Partial*, Wiley-IEEE Press, 2010：回路电感，以及本课没有计入的部分电感。
- H. W. Ott, *Electromagnetic Compatibility Engineering*, Wiley, 2009：回流路径与电路板布局。
- N. Mohan, T. M. Undeland, W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 第 3 版, Wiley, 2003：杂散电感与关断过电压。
- MIT 6.013 — Electromagnetics and Applications (Fall 2005), https://ocw.mit.edu/courses/6-013-electromagnetics-and-applications-fall-2005/
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[死区、米勒误导通与保护](dead-time-miller-turn-on-and-protection.zh-CN.md)。下一课：[传导 EMI 与滤波器设计](conducted-emi-and-filter-design.zh-CN.md)。
