# 从直流到三相交流：两电平逆变桥

> 模块：`pe.inverters` · 三相逆变器与调制，第 1 课（共 4 课）· 难度：本科 · 建议用时：35 分钟 · 实验：`labs/power-electronics/inverter_switching_states.py`

六个开关加一个直流电压，就能得到三相交流。本课先不谈调制，只看逆变桥本身能输出什么。

## 学完能做什么

- 列出两电平逆变桥的八个开关状态，以及每个状态施加的电压。
- 分清桥臂电压、线电压和相电压，并能互相换算。
- 说出给定直流母线电压下能得到的最大基波电压。

## 核心图

![三个半桥桥臂接在直流母线之间，向星形负载供电；a 相接正母线，b、c 相接负母线](../../../assets/power-electronics/three-phase-inverter/l1-bridge-state.zh-CN.svg)

*图 1　直流母线 800 V、状态 (1, 0, 0) 下的两电平逆变桥。每个桥臂只能把输出接到两条母线之一，逆变桥能做的只有这件事。在 AIPE 网站上可以切换开关状态。*

## 一个桥臂，两种状态

![同一个半桥桥臂画了两次：上管闭合时输出为正的一半母线电压，下管闭合时为负的一半](../../../assets/power-electronics/three-phase-inverter/l1-pole-voltage.zh-CN.svg)

*图 2　桥臂电压：桥臂输出相对直流母线中点 O 的电压。*

同一桥臂的上下两管不会同时导通，并且（忽略很短的死区）总有一个导通，所以用一个数就能描述它：上管导通时 $$s_a = 1$$，下管导通时 $$s_a = 0$$。输出相对中点 O 的电压叫**桥臂电压**（也称极电压）：

$$
v_{aO} = (2 s_a - 1)\,\frac{V_{dc}}{2}
$$

它只有 $$\pm V_{dc}/2$$ 两个电平，“两电平”的名字由此而来。

## 三个桥臂，八个状态

![八个开关状态 V0 至 V7 的表格：各桥臂的状态以及对应的线电压和相电压](../../../assets/power-electronics/three-phase-inverter/l1-eight-states.zh-CN.svg)

*图 3　$$V_{dc}$$ = 800 V 时的全部八个状态。V0 和 V7 把三个输出接到同一条母线上，输出电压为零。*

三个桥臂各有两个位置，共 $$2^3 = 8$$ 个状态。其中六个会给负载加上电压，称为有效状态；另外两个是零状态。调制器所做的，只是决定用哪个状态、用多长时间。

## 桥臂电压、线电压与相电压

![桥臂输出 a、b、c，母线中点 O 和负载中性点 n，并用箭头标出桥臂电压、线电压、相电压和共模电压](../../../assets/power-electronics/three-phase-inverter/l1-voltage-definitions.zh-CN.svg)

*图 4　同一个输出端 a，相对三个不同的参考点测量。*

这三种电压很容易混淆。**线电压**是两个桥臂电压之差，中点 O 被消掉：

$$
v_{ab} = v_{aO} - v_{bO} = (s_a - s_b)\,V_{dc}
$$

**相电压**是相对负载中性点 n 的电压。负载对称且不接中性线时，三个相电压之和为零，由此得到

$$
v_{an} = \frac{V_{dc}}{3}\,(2 s_a - s_b - s_c)
$$

线电压有三个电平（0 和 $$\pm V_{dc}$$），相电压有五个（0、$$\pm V_{dc}/3$$、$$\pm 2V_{dc}/3$$；0 只出现在零状态）。

中性点本身相对 O 点在浮动：$$v_{nO} = (v_{aO} + v_{bO} + v_{cO})/3$$。这个共模电压不会加在负载各相上，只出现在中性点与直流母线之间。第 3 课正是利用了这一点。

## 六拍运行给出上限

![六拍运行时一个周期内的桥臂电压、线电压和相电压，以及相电压的基波](../../../assets/power-electronics/three-phase-inverter/l1-six-step.zh-CN.svg)

*图 5　每个周期把六个有效状态各走一遍，每个状态 60°。*

如果每个开关管每周期只导通一次、每次 180°，相电压就是六拍阶梯波。在输出三相对称的前提下，它的基波是该母线电压下任何调制方式所能达到的上限：

$$
\hat V_{an,1} = \frac{2}{\pi}\,V_{dc}, \qquad V_{ll,1} = \frac{\sqrt 6}{\pi}\,V_{dc} \;\;\text{（有效值）}
$$

注意两个量不同类：前者是相电压峰值，后者是线电压有效值。代价是低次谐波：所有 6k ± 1 次（5、7、11、13……）谐波都存在，幅值分别为基波的 1/5、1/7、1/11、1/13……。下一课的脉宽调制以牺牲一部分输出电压为代价，把谐波移到远离基波的高频段。

## 把状态看成矢量

![六个有效矢量指向六边形的六个顶点，相隔 60 度；两个零矢量位于中心](../../../assets/power-electronics/three-phase-inverter/l1-space-vectors.zh-CN.svg)

*图 6　$$\alpha\beta$$ 平面上的八个状态（等幅值变换）。*

三个电压之和为零，就只剩两个独立量，可以画在一个平面上。取 $$v_\alpha = (2v_a - v_b - v_c)/3$$、$$v_\beta = (v_b - v_c)/\sqrt 3$$（代入桥臂电压或相电压结果相同），每个有效状态都是一个长度为 $$2V_{dc}/3$$ 的矢量。

六拍运行就是在这个六边形的顶点之间跳变。这张图在第 3 课还会用到。

## 算例

直流母线 $$V_{dc}$$ = 800 V，状态 V2 = (1, 1, 0)。

1. 桥臂电压：$$v_{aO} = v_{bO}$$ = +400 V，$$v_{cO}$$ = −400 V。
2. 线电压：$$v_{ab}$$ = 0 V，$$v_{bc}$$ = +800 V，$$v_{ca}$$ = −800 V，三者之和为零。
3. 相电压：$$v_{an} = v_{bn}$$ = 800 × (2 − 1 − 0)/3 = +267 V，$$v_{cn}$$ = 800 × (0 − 1 − 1)/3 = −533 V。
4. 共模电压：$$v_{nO}$$ = (400 + 400 − 400)/3 = +133 V。验算：$$v_{an} + v_{nO}$$ = 267 + 133 = 400 V = $$v_{aO}$$。

六拍运行时，在该母线电压下相电压基波峰值为 509.3 V，线电压基波有效值为 623.8 V。线电压总有效值为 653.2 V，总谐波畸变率（THD，谐波相对基波）为 31.1 %；仅 5 次谐波就有 124.8 V（有效值）。

以上是理想开关模型的计算结果，不是测量值。

## 动手试试

```sh
python labs/power-electronics/inverter_switching_states.py
python labs/power-electronics/inverter_switching_states.py --v-dc 600
```

脚本以 JSON 输出上面的状态表和六拍运行数据，只需要 Python 3.10 或更高版本。先预测：母线电压从 800 V 降到 600 V，所有电压各变为原来的多少倍？

## 自测

1. 哪些状态使 $$v_{ab}$$ = +$$V_{dc}$$？
2. 已知某桥臂 $$s_a = 1$$，不知道另外两个桥臂的状态，能确定 $$v_{an}$$ 吗？
3. $$V_{dc}$$ = 600 V、状态 (1, 0, 0) 时，$$v_{an}$$ 和 $$v_{bn}$$ 各是多少？
4. 六拍运行时桥臂电压是方波，为什么相电压里没有 3 次谐波？
5. 用六拍方式给一台 400 V（线电压有效值）的电机供电，需要多大的直流母线电压？

<details><summary>答案</summary>

1. $$s_a = 1$$ 且 $$s_b = 0$$ 的状态：V1 (1, 0, 0) 和 V6 (1, 0, 1)。
2. 不能。$$v_{aO}$$ 确定为 +$$V_{dc}/2$$，但 $$v_{an}$$ 取决于三个桥臂，可能是 $$2V_{dc}/3$$、$$V_{dc}/3$$ 或 0。
3. $$v_{an}$$ = 600 × 2/3 = +400 V，$$v_{bn}$$ = 600 × (−1)/3 = −200 V。
4. 三个方波的 3 次谐波彼此同相。三个桥臂电压中相同的部分是共模电压：它只让中性点浮动，在线电压和相电压中相互抵消。
5. 由 $$V_{ll,1} = \sqrt 6\,V_{dc}/\pi$$ 得 $$V_{dc}$$ = 400 × π/√6 = 513 V。

</details>

## AIPE 中的应用

[AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/three-phase-inverter.md) 的三相逆变器单元建模的就是这个逆变桥：同样的开关状态 $$s \in \{0, 1\}$$、同样的相电压表达式，驱动着它的开关模型和它生成的 ngspice 电路。后面几课会用这个软件包来核对数值。它只实现了 SPWM：第 3 课的零序注入和空间矢量调制，目前不在 AIPE 工具之内。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息（卷、期、年份）尚未联网核对。

- N. Mohan, T. M. Undeland, W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 第 3 版, Wiley, 2003：开关型 DC-AC 逆变器一章。
- D. G. Holmes, T. A. Lipo, *Pulse Width Modulation for Power Converters: Principles and Practice*, Wiley-IEEE Press, 2003。
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/
- MIT 6.334 — Power Electronics (Spring 2007), https://ocw.mit.edu/courses/6-334-power-electronics-spring-2007/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一节已写成的课：[死区、米勒误导通与保护](../practical-design/dead-time-miller-turn-on-and-protection.zh-CN.md)。下一课：[正弦脉宽调制（SPWM）](sine-triangle-pwm.zh-CN.md)。
