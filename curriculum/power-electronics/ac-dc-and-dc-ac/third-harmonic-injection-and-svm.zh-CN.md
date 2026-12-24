# 向同一条直流母线多要一点：三次谐波注入与空间矢量调制

> 模块：`pe.inverters` · 三相逆变器与调制，第 3 课（共 5 课）· 难度：本科 · 建议用时：40 分钟 · 实验：`labs/power-electronics/inverter_zero_sequence.py`

正弦三角波 PWM（即 SPWM） 的直流电压利用率只有六拍基波的 78.5 %。加上一个负载根本看不到的信号，就能把剩下的一半以上拿回来。

## 学完能做什么

- 解释为什么同时加到三相调制波上的信号不改变任何线电压。
- 说出新的线性调制区上限，以及此时一个工作点所需的母线电压。
- 说明基于载波的零序注入法与空间矢量调制（SVPWM）得到的是同一种开关序列。

## 核心图

![幅值 1.08 的纯正弦调制波在峰值附近超出载波范围；加入三次谐波后波顶被压平，回到范围之内](../../../assets/power-electronics/three-phase-inverter/l3-references.zh-CN.svg)

*图 1　$$M$$ = 1.08 时，加入六分之一的三次谐波前后的同一个基波。*

## 公共信号在桥臂之间抵消

![加入注入信号后 a、b 两相的调制波都发生畸变，但两者之差与不注入时是同一条纯正弦](../../../assets/power-electronics/three-phase-inverter/l3-line-unchanged.zh-CN.svg)

*图 2　两条畸变的调制波，一条不畸变的差值。*

给三相调制波加上同一个信号 $$z(t)$$：$$m_x = M\cos(\theta - \theta_x) + z$$。每个桥臂电压都变化 $$z\,V_{dc}/2$$。

线电压是两个桥臂电压之差，$$z$$ 被消掉。负载中性点没有引出，所以这个**零序**电压只让中性点浮动，不产生电流。

## 两种常用的选择

![一个周期内的注入信号：三倍频的正弦波，以及三倍频的近似三角波](../../../assets/power-electronics/three-phase-inverter/l3-zero-sequence.zh-CN.svg)

*图 3　$$M$$ = 1 时的三次谐波注入信号和 min-max（最大最小值法）信号。*

有用的 $$z$$ 要把三相调制波的峰都往下压，所以这里用到的对称信号每个周期重复三次：

$$
z_{thi} = -\frac{M}{6}\cos 3\theta, \qquad z_{mm} = -\frac{\max(m_a, m_b, m_c) + \min(m_a, m_b, m_c)}{2}
$$

两者都把调制波的峰值从 $$M$$ 降到 $$\tfrac{\sqrt 3}{2}M$$，峰的位置也从 0° 移到 ±30°。于是调制波在下面的范围内不会超出载波：

$$
M_{max} = \frac{2}{\sqrt 3} \approx 1.155, \qquad V_{ll,1,max} = \frac{V_{dc}}{\sqrt 2}
$$

同一条母线多出 15.5 % 的电压；或者说，同样的电压可以用更低的母线。

## 从矢量的角度看

![六个有效矢量构成的六边形，以及SPWM 所能到达的圆和与六边形各边相切的更大的圆](../../../assets/power-electronics/three-phase-inverter/l3-hexagon-limits.zh-CN.svg)

*图 4　旋转的电压矢量能到多远。*

在第 1 课的平面上，对称三相电压是一个长度不变、匀速旋转的矢量。按载波周期平均来看，逆变桥可以合成六边形内的任意矢量。

六边形里能容下的最大的圆，半径为 $$V_{dc}/\sqrt 3$$，正是刚才得到的上限。SPWM 只能到 $$V_{dc}/2$$，两个圆之间的部分被浪费了。

## 空间矢量调制是同一回事

![一个载波周期：三条调制波依次与载波相交，得到状态序列 000、100、110、111、110、100、000](../../../assets/power-electronics/three-phase-inverter/l3-dwell-times.zh-CN.svg)

*图 5　$$\theta$$ = 20°、采用 min-max 注入时的一个载波周期。*

空间矢量调制用参考矢量两侧相邻的两个有效矢量来合成它。设 $$\gamma$$ 为参考矢量沿旋转方向离开其中第一个矢量的角度；在 0° 到 60° 之间，这两个矢量是 100 和 110。它们占载波周期的比例 $$d_1$$、$$d_2$$ 为

$$
d_1 = \frac{\sqrt 3}{2}M\sin(60^\circ - \gamma), \qquad d_2 = \frac{\sqrt 3}{2}M\sin\gamma, \qquad d_0 = 1 - d_1 - d_2
$$

剩下的时间 $$d_0$$ 分给零矢量。把它在 000 和 111 之间平分，得到的正是 min-max 注入的开关序列，如图 5 所示。这两种方法是同一个调制器的两种说法。

## 算例

第 2 课的 10 kW 工作点需要桥侧相电压峰值 334.7 V。

1. $$V_{dc}$$ = 800 V 时，各种调制方式都是 $$M$$ = 0.837。注入后调制波峰值只有 0.866 × 0.837 = 0.725。
2. 这个工作点所需的最低母线电压：SPWM 为 2 × 334.7 = 669.5 V，注入后为 $$\sqrt 3$$ × 334.7 = 579.8 V。
3. 假设母线跌到 620 V，则 $$M$$ = 334.7/310 = 1.080。SPWM 已超出线性范围；注入后调制波峰值为 0.935，该工作点仍可实现。
4. 800 V 母线的线电压上限：不注入 489.9 V，注入后 565.7 V。
5. 母线 800 V、$$\gamma$$ = 20° 时的作用时间占比：$$d_1$$ = 0.466，$$d_2$$ = 0.248，$$d_0$$ = 0.286。载波比较法得到同样的三个数。

实验脚本还对三种调制方式分别求解了开关电路。线电压基波相同，均为 410.0 V。

桥臂电压中有峰值 55.8 V（三次谐波注入）或 69.2 V（min-max）的三次谐波，线电压中没有。在这个工作点上，电流纹波有效值从 0.74 A 降到 0.66 A 和 0.65 A。

以上为理想开关模型的计算结果，不是测量值。

## 动手试试

```sh
python labs/power-electronics/inverter_zero_sequence.py
python labs/power-electronics/inverter_zero_sequence.py --sag-v-dc 570
```

只用 Python 标准库。AIPE Electrical Design v0.6.0 没有带注入的调制器，所以脚本会说明这项对照被跳过。先预测：母线 570 V 时，10 kW 工作点还能实现吗？

## 自测

1. 三个桥臂共有的任何信号都会在线电压中抵消。为什么有用的注入信号是三倍基波频率的？
2. $$V_{dc}$$ = 700 V。线性范围内基波线电压有效值的最大值，不注入和注入时各是多少？
3. 桥臂电压里明明有三次谐波，为什么没有三次谐波电流？
4. 什么情况下会有？
5. $$M$$ = 1，$$\gamma$$ = 30°，求 $$d_1$$、$$d_2$$ 和 $$d_0$$。

<details><summary>答案</summary>

1. 需要压低的峰每隔 60° 出现一次，正负交替（a+、c−、b+、a−、c+、b−）。信号在每个正峰处要为负、在每个负峰处要为正，所以它每 120° 重复一次：3、9、15…… 次。
2. 不注入：0.612 × 700 = 429 V。注入：700/√2 = 495 V。
3. 它在三个桥臂中相同，所以出现在中性点与母线中点之间，而不在各相负载两端。
4. 中性点接到母线中点时（四线制），或存在其他零序通路时，例如两台逆变器共用同一条直流母线和同一条交流母线并联运行。
5. $$d_1 = d_2$$ = 0.866 × sin 30° = 0.433，$$d_0$$ = 0.134。

</details>

## AIPE 中的应用

[AIPE Electrical Design v0.6.0](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/three-phase-inverter.md) 只实现了SPWM，并在其局限说明中写明了这一点。它的文档指出了改成空间矢量调制需要改动的地方：只需改一个函数，即生成调制波的那个函数。本课的实验脚本就是这个变体的教学模型，它不属于 AIPE 工具。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息（卷、期、年份）尚未联网核对。

- H. W. van der Broeck, H.-C. Skudelny, G. V. Stanke, "Analysis and realization of a pulsewidth modulator based on voltage space vectors", *IEEE Transactions on Industry Applications*, vol. 24, no. 1, 1988。
- J. A. Houldsworth, D. A. Grant, "The use of harmonic distortion to increase the output voltage of a three-phase PWM inverter", *IEEE Transactions on Industry Applications*, vol. IA-20, no. 5, 1984。
- D. G. Holmes, T. A. Lipo, *Pulse Width Modulation for Power Converters: Principles and Practice*, Wiley-IEEE Press, 2003。
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[正弦脉宽调制（SPWM）](sine-triangle-pwm.zh-CN.md)。下一课：[开关和直流母线承受什么](inverter-device-and-dc-link-currents.zh-CN.md)。
