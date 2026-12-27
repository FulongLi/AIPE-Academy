# 平均法与 Buck 变换器的小信号模型

> 模块：`pe.modelling` · 变换器建模，第 1 课 · 难度：本科 · 建议用时：60 分钟 · 实验：`labs/power-electronics/control_averaging.py`

变换器在开关，而开关电路没有传递函数。在一个开关周期内取平均之后它就有了，控制环路就是在它上面设计的。

## 学完能做什么

- 把 Buck 变换器的开关换成它们在一个周期内的平均值，并在工作点附近把结果线性化。
- 推导控制到输出的传递函数，说出它的低频增益、谐振频率、Q 值和零点。
- 用开关电路核对模型，并说出平均值略去了什么。

## 核心图

![占空比阶跃后三毫秒内的两幅图。上图：输出电压从 12 V 上升、过冲并振荡着趋向 13.2 V，开关电路与平均电路的曲线重合。下图：开关电路的电感电流是一条宽度等于纹波的带，平均电流从带的中间穿过](../../../assets/power-electronics/modelling-and-control/m1-step.zh-CN.svg)

*图 1　占空比由 0.50 阶跃到 0.55：开关电路与平均电路。*

这是 [Buck 变换器基础](../dc-dc-conversion/buck-converter-fundamentals.md)（英文）中 24 V 转 12 V 的变换器，电感 150 μH，电容 100 μF，占空比固定。慢的振荡来自电感和电容，快的纹波来自开关动作；平均值留下的是振荡。

## 在一个周期内取平均

![Buck 变换器的平均电路，用一个受控电压源代替开关，后面是电感、带串联电阻的电容和负载](../../../assets/power-electronics/modelling-and-control/m1-averaged-circuit.zh-CN.svg)

*图 2　平均电路：原来开关所在的位置换成一个受控电源。*

在开关周期 $$T$$（s）中，开关节点有 $$d$$ 这一份额（即占空比）的时间处于输入电压 $$v_{in}$$（V），其余时间为零。比开关动作慢得多的量只看得见平均值：

$$
\bar{v}_{sw} = d\,v_{in}
$$

用这样大小的一个电源代替原来的电源和开关，电路里就不再有开关。设电感为 $$L$$（H），电容为 $$C$$（F），负载为 $$R$$（Ω），电感电流为 $$i_L$$（A），电容内部的电压为 $$v_C$$（V），输出电压为 $$v_{out}$$（V），则各平均值满足

$$
L\,\frac{d\bar{i}_L}{dt} = d\,v_{in} - \bar{v}_{out}
$$

$$
C\,\frac{d\bar{v}_C}{dt} = \bar{i}_L - \frac{\bar{v}_{out}}{R}
$$

输出电压等于 $$v_C$$ 加上电容电流在其串联电阻 $$r_C$$（Ω）上的压降。令两个导数为零，得到的就是伏秒平衡和电荷平衡：$$V_{out} = D\,V_{in}$$。

## 工作点附近的小信号

![两条曲线，横轴是 0 到 50% 的相对扰动：一条直线表示两个线性项，其上方的曲线表示乘积的精确变化量；两者之间的阴影在扰动 10% 时为 0.12 V](../../../assets/power-electronics/modelling-and-control/m1-linearise.zh-CN.svg)

*图 3　占空比与输入电压按同一比例增大时两者的乘积。*

把每个量写成稳态值（大写）加上一个带“^”的小扰动量：$$d = D + \hat{d}$$，$$v_{in} = V_{in} + \hat{v}_{in}$$。平均方程除了一个乘积之外都是线性的：

$$
d\,v_{in} = D\,V_{in} + V_{in}\,\hat{d}
$$

$$
{} + D\,\hat{v}_{in} + \hat{d}\,\hat{v}_{in}
$$

第一项是工作点；后面两项是线性的，予以保留；最后一项是两个小扰动量的乘积，予以丢弃。两者都变化 10 % 时，保留的两项之和为 2.4 V，丢弃的一项为 0.12 V。

输入电压恒定时什么都不用丢：只要占空比保持在零和一之间，平均后的 Buck 变换器对占空比就是线性的。

## 控制到输出的传递函数

![负载为 4.8 Ω 时 100 Hz 到 50 kHz 的波特图：幅值在 27.6 dB 处平坦，在 1.3 kHz 附近的谐振处出现峰值后下降，过了约 32 kHz 的零点后下降变缓；相位由零降向 −180°，再回向 −90°](../../../assets/power-electronics/modelling-and-control/m1-bode.zh-CN.svg)

*图 4　负载为 4.8 Ω 时控制到输出传递函数的幅值和相位。在 AIPE 网站上可以改变负载。*

输入电压保持不动时，图 2 中的电源就是 $$V_{in}\,\hat{d}$$，它驱动一个分压器：上面是电感，下面是电容支路与负载并联。用复频率 $$s$$（rad/s）表示，这个分压器写作

$$
G_{vd}(s) = \frac{\hat{v}_{out}}{\hat{d}}
$$

$$
{} = V_{in}\,\frac{1 + s/\omega_z}{1 + \dfrac{s}{Q\,\omega_0} + \dfrac{s^2}{\omega_0^2}}
$$

$$
\omega_0 = \frac{1}{\sqrt{L\,C\,(1 + r_C/R)}}
$$

$$
Q = \frac{1}{\omega_0\,(L/R + r_C\,C)}
$$

$$
\omega_z = \frac{1}{r_C\,C}
$$

慢变化以增益 $$V_{in}$$ 通过，单位是每单位占空比的伏数。用分贝（幅值对数的二十倍）表示时，0 dB 对应每单位占空比 1 V。

在谐振频率 $$\omega_0$$（rad/s）处，电感和电容交换能量，只有负载和 $$r_C$$ 提供阻尼：品质因数 $$Q$$ 表示谐振峰有多高，负载越轻峰越高。高于 $$\omega_z$$（rad/s）时电容支路只剩它的电阻，斜率和相位都有所恢复。

## 让开关电路来回答

![模型在 500 Hz 到 50 kHz 的波特图，上面有六个从开关仿真中读出的点，位于 1、1.25、2、5、10 和 25 kHz；幅值和相位上这些点都落在曲线上](../../../assets/power-electronics/modelling-and-control/m1-measured.zh-CN.svg)

*图 5　曲线是模型，圆点是开关电路。*

实验脚本对开关电路作时间步进，在占空比上叠加一个幅值为 0.02 的正弦，再读出输出电压中与该正弦同频率的部分，既不取平均，也不用传递函数。

直到 25 kHz 的六个这样的点都落在模型的曲线上。25 kHz 处剩下的一点偏差随测试正弦减小而减小：它来自测试信号本身，而不是来自平均。

## 平均值略去了什么

![1 kHz 到 50 kHz 的两条曲线：测试频率处的响应下降很陡，开关频率减去测试频率处的回声由 −37 dB 缓慢升到 −30 dB；两者相差在 5 kHz 时为 41.9 dB，在 25 kHz 时为 13.1 dB，到 50 kHz 处相遇](../../../assets/power-electronics/modelling-and-control/m1-echo.zh-CN.svg)

*图 6　测试频率处的输出，以及它在开关频率减去测试频率处的回声；开关频率为 100 kHz。*

首先是纹波：电感中的 0.4 A，以及在电容串联电阻取假设值 0.05 Ω 时输出端的 20 mV，都不在模型里。其次，占空比每个周期只起一次作用，就在开关节点电压下跳的那一刻：它的变化使每个周期多出或少掉一小条电压，所以开关节点上带着 $$\hat{d}$$ 的一个采样副本。

频率为 $$f$$ 的信号按开关频率 $$f_s$$（单位均为 Hz）采样后，还含有 $$f_s - f$$ 的成分：这就是回声，它在开关节点上与信号本身一样大。5 kHz 时，经过滤波器后回声比响应低 41.9 dB。25 kHz 时这个差距是 13.1 dB，到 50 kHz 时两者成了同一个频率。

反馈环路会把回声送回占空比，所以这个模型只在远低于 $$f_s/2$$ 的频率上可信。模型还假设电感电流连续（CCM），元件不饱和。

## 算例

本课程的变换器：输入 24 V，占空比 0.5，电感 150 μH，电容 100 μF，其串联电阻 0.05 Ω（假设值，不对应任何产品），负载 4.8 Ω。

1. 低频增益：每单位占空比 24 V，即 27.6 dB。
2. 极点对：谐振频率 1.29 kHz，Q 为 3.40，谐振峰比低频增益高 10.7 dB。
3. 电容支路的零点：31.8 kHz。
4. 把占空比提高 0.05：两个电路的输出都经过 13.95 V 的峰值后稳定在 13.2 V。
5. 从开关仿真中读出的六个点与模型最多相差 0.006 dB 和 0.001°。

这些是平均模型和理想元件仿真的结果，不是测量值。

## 动手试试

```sh
python labs/power-electronics/control_averaging.py
python labs/power-electronics/control_averaging.py --load 48
python labs/power-electronics/control_averaging.py --duty-step 0.2 --no-simulation
```

脚本只需要 Python，不使用任何 AIPE 工具。它用两种方法推导图 4 的传递函数，并与自己的开关仿真作比较；加上 `--no-simulation` 时，它会说明跳过了哪些部分。先预测：负载为 48 Ω 时，谐振峰是升高还是降低，低频增益会不会变？

## 自测

1. 一个 Buck 变换器由 48 V 供电。它的控制到输出传递函数的低频增益是多少伏、多少 dB？
2. 一个 Buck 变换器的电感为 100 μH，电容为 100 μF 且没有串联电阻，负载为 10 Ω。谐振频率在哪里？Q 是多少？
3. 占空比为 0.4、输入为 20 V 时，两者都增大 5 %。开关节点平均值的两个线性项和被丢弃的一项各是多少？
4. 为什么负载改变谐振峰，却不改变低频增益？
5. 一个变换器的开关频率为 200 kHz，占空比上叠加了 80 kHz 的正弦扰动。回声在哪里？平均模型对它怎么说？

<details><summary>答案</summary>

1. 每单位占空比 48 V；20 log(48) = 33.6 dB。
2. $$\omega_0 = 1/\sqrt{LC}$$ = 10 000 rad/s，即 1.59 kHz。没有串联电阻时 $$Q = R/\sqrt{L/C}$$ = 10 Ω/1 Ω = 10。
3. 扰动量分别是 0.02 和 1 V。线性项：20 V × 0.02 = 0.4 V 和 0.4 × 1 V = 0.4 V。丢弃项：0.02 × 1 V = 0.02 V。
4. 低频时电感相当于短路、电容相当于开路，所以不论负载多大，输出都等于电源 $$V_{in}\,\hat{d}$$。在谐振处，负载是从电感和电容中取走能量的主要通路：它取走得越少，峰就越高。
5. 在 200 kHz − 80 kHz = 120 kHz 处。平均模型对它无话可说：模型只给出 80 kHz 处的输出。所以在接近开关频率一半的地方，回声与响应相比并不小。

</details>

## AIPE 中的应用

目前没有哪个 AIPE 工具推导或核对 Buck 变换器的小信号模型。最接近的是 AIPE Simulation Skills 中的原型技能 [pe-python-control-analysis](https://github.com/AIPE-Labs/AIPE-Simulation-Skills/blob/v0.3.1/pe-python-control-analysis/SKILL.md)，它所附的脚本用自带的示例数值计算理想传递函数，不含串联电阻，也不与开关电路核对。[AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/models.md) 为 Buck 变换器选定电感和电容，但没有它的传递函数。

Boost 变换器及其右半平面零点，见 AIPE 文章 [《从第一性原理建立小信号模型：Boost 变换器推导》](https://aipel.co.uk/zh/resources/blog/small-signal-modelling-boost-converter/)。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- R. W. Erickson, D. Maksimović, *Fundamentals of Power Electronics*, 第 3 版, Springer, 2020：交流等效电路建模和变换器传递函数各章。
- J. G. Kassakian, D. J. Perreault, G. C. Verghese, M. F. Schlecht, *Principles of Power Electronics*, 第 2 版, Cambridge University Press, 2023：动态与控制部分。

上一课：[通过电路板为贴片器件散热](../losses-and-thermal/pcb-cooling-of-surface-mount-devices.zh-CN.md)；本课以 [Buck 变换器基础](../dc-dc-conversion/buck-converter-fundamentals.md)（英文）和[传递函数与波特图](../../foundations/signals/transfer-functions-and-bode-plots.zh-CN.md)为前提。下一课：[面向设计的传递函数分析](design-oriented-analysis-of-transfer-functions.zh-CN.md)。
