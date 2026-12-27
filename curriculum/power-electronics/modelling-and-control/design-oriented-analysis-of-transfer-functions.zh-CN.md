# 面向设计的传递函数分析

> 模块：`pe.modelling` · 变换器建模，第 2 课 · 难度：本科 · 建议用时：50 分钟 · 实验：`labs/power-electronics/control_corners.py`

上一课得到了一个公式，描述输出电压怎样响应占空比。设计者想看出它的曲线在哪里转折，以及哪个元件能移动哪个转折。本课把这个公式改写成能这样读的形式。

## 学完能做什么

- 把变换器的传递函数写成因式形式：增益、零点和极点。
- 用直线画出它的波特图幅值，并说出直线与精确曲线相差多少。
- 说出每个转折频率和每个阻尼由哪些元件决定。

## 核心图

![对数频率轴上的幅值图：精确曲线先平坦，在谐振处出现峰值，然后下降；三段直线跟随它，在标出的两个转折频率处相接](../../../assets/power-electronics/modelling-and-control/m2-bode.zh-CN.svg)

*图 1　24 V 转 12 V 变换器的控制到输出幅值及其三段直线。在 AIPE 网站上可以改变电容值。*

这张图给出以分贝表示的增益（幅值取 20 log）随对数频率轴的变化。曲线有三个特征：一段平坦段，谐振频率 $$f_0$$ 处带峰值的转折，以及 $$f_z$$ 处的第二个转折（两者单位都是 Hz），此后下降变缓。每个特征对应公式里的一个因子。

## 三个因子

![四条随频率变化的曲线：增益是一条水平线，零点因子向上弯，极点对因子先出现峰值再陡降，还有三者之和](../../../assets/power-electronics/modelling-and-control/m2-factors.zh-CN.svg)

*图 2　传递函数的三个因子及其乘积，以分贝表示。*

上一课的控制到输出传递函数 $$G_{vd}$$（单位是每单位占空比的伏数）可以写成乘积：

$$
G_{vd}(s) = G_0\,\frac{1 + \dfrac{s}{\omega_z}}{1 + \dfrac{s}{Q\,\omega_0} + \dfrac{s^2}{\omega_0^2}}
$$

其中 $$s$$ 是复频率，单位 rad/s；$$G_0$$ 是增益，单位 V；$$\omega_z = 2\pi f_z$$ 是零点的转折角频率，$$\omega_0 = 2\pi f_0$$ 是极点对的谐振角频率，单位都是 rad/s；$$Q$$ 是品质因数，没有单位。用分贝表示时，乘积变成三个简单形状之和。

输入电压 $$V_{in}$$（V）、电感 $$L$$（H）、电容 $$C$$（F）、负载电阻 $$R$$ 和电容串联电阻 $$r_C$$（Ω）与上一课相同：

$$
G_0 = V_{in}
$$

$$
\omega_0 = \frac{1}{\sqrt{L\,C\,(1 + r_C/R)}}
$$

$$
\omega_z = \frac{1}{r_C\,C}
$$

$$
\frac{1}{Q} = \frac{\omega_0 L}{R} + \omega_0\,r_C\,C
$$

## 转折出现在两个阻抗相等的地方

![频率轴上的五行，每行有一个表示谐振的点和一个表示零点的点：原设计，以及依次把电感、电容、负载电阻和串联电阻加倍；点移动过的地方，用圆环标出它原来的位置](../../../assets/power-electronics/modelling-and-control/m2-who.zh-CN.svg)

*图 3　原设计以及每次把一个元件加倍时的谐振频率、零点和 Q。*

这几段直线也可以直接从电路读出。低频时电感近似短路、电容近似开路，输出就是开关节点的平均值：这是高度为 $$V_{in}$$ 的平坦直线。

高于谐振频率时，电感的阻抗 $$\omega L$$ 大（$$\omega$$ 是角频率，单位 rad/s），电容的阻抗 $$1/(\omega C)$$ 小，在这里比负载还小。两者构成分压比 $$1/(\omega^2 L C)$$，这是一条每十倍频程下降 40 dB 的直线。它与平坦直线相交于 $$\omega L = 1/(\omega C)$$ 处，所以 $$f_0$$ 由电感和电容决定。

频率再高，电容的阻抗降到它自身的串联电阻以下，分压比变成 $$r_C/(\omega L)$$：每十倍频程下降 20 dB，而且其中不再有电容。转折位于 $$1/(\omega C) = r_C$$ 处，所以 $$f_z$$ 由电容及其串联电阻决定。图 3 印证了这一点：每个元件只移动与它有关的转折（误差在百分之一以内），而四个元件都会改变 $$Q$$。

## 阻尼有两个来源

![对数坐标下品质因数随负载电阻的变化：只有负载时是一条上升的直线，只有串联电阻时是一条水平线，实际曲线在两者之下，圆点标出本设计](../../../assets/power-electronics/modelling-and-control/m2-damping.zh-CN.svg)

*图 4　极点对的 Q 随负载电阻的变化；圆点是本设计。*

谐振时能量在电感和电容之间来回交换，每个电阻在每个周期里取走一点。此时两个元件的阻抗相同，称为特征阻抗 $$R_0$$，单位 Ω。负载的阻尼作用与 $$R_0/R$$ 成正比，串联电阻的阻尼作用与 $$r_C/R_0$$ 成正比，两者相加：

$$
\frac{1}{Q} \approx \frac{R_0}{R} + \frac{r_C}{R_0}, \qquad R_0 = \sqrt{\frac{L}{C}}
$$

即使完全空载，$$Q$$ 也不会无限增大：仅串联电阻就把它限制在 $$R_0/r_C$$，这里是 24.5。$$Q$$ 低于 0.5 时，极点对分裂成两个实极点，一个转折变成两个。

## 直线的误差有多大

![一条随频率变化的曲线，即精确幅值减去直线：低频时接近零，谐振处有尖峰，零点处有一个小鼓包](../../../assets/power-electronics/modelling-and-control/m2-error.zh-CN.svg)

*图 5　本设计的精确曲线减去直线。*

在 $$s = j\omega_0$$ 处（$$j$$ 是虚数单位），分母的第一项和最后一项相互抵消，只剩下 $$j/Q$$。所以在谐振处，曲线的数值是直线转折点处的 $$Q$$ 倍：

$$
20\log_{10} Q
$$

以分贝计，这里是 10.6 dB；曲线的最高点在谐振频率略低处，还要稍高一点。在零点处，这个因子是 $$\lvert 1 + j \rvert = \sqrt{2}$$，即 3.0 dB。

离开转折后误差很快消失：在谐振频率以下十倍频程处只有 0.08 dB。在谐振频率以下一个倍频程处仍有 2.3 dB，所以草图就是几段直线，再在每个转折处加一个修正。

## 用同样的方法读输出阻抗

![对数坐标下的四条曲线：电感的阻抗上升，电容连同其串联电阻的阻抗先下降再变平，负载是一条水平线；输出阻抗先跟随电感，在电感线与电容线相交处出现峰值，然后跟随电容支路](../../../assets/power-electronics/modelling-and-control/m2-impedance.zh-CN.svg)

*图 6　本设计的开环输出阻抗以及它的三条支路各自的阻抗。*

输出阻抗 $$Z_{out}$$（单位 Ω）是占空比固定时，负载电流的变化所遇到的阻抗。从输出端看，有三条支路并联：电感、电容连同其串联电阻、负载。离开谐振频率后，其中最小的一条起决定作用：先是电感，然后是电容支路，它最终停在串联电阻上。

$$
Z_{out}(s) = s\,L\,\frac{1 + \dfrac{s}{\omega_z}}{1 + \dfrac{s}{Q\,\omega_0} + \dfrac{s^2}{\omega_0^2}}
$$

分母与 $$G_{vd}$$ 的相同。这个电路的每个传递函数都有这些极点，不同的只是增益和零点。

## 算例

本课程的变换器：输入 24 V，150 μH，100 μF，负载 4.8 Ω，电容串联电阻 0.05 Ω（假设值，不代表任何产品）。

1. 增益：$$G_0$$ = 24 V（每单位占空比），即 27.6 dB。
2. 谐振：$$f_0$$ = 1.29 kHz，由电感和电容决定。
3. 阻尼：只有负载时 $$Q = R/R_0$$ = 3.92；加上串联电阻后 $$Q$$ = 3.40。在谐振处曲线比转折点高 10.6 dB。
4. 零点：$$f_z = 1/(2\pi r_C C)$$ = 31.8 kHz。
5. 草图：到 1.29 kHz 为止平坦，高度 27.6 dB，然后沿陡的直线下降。在 10 kHz 处直线读数为 −7.9 dB，精确曲线为 −7.4 dB。
6. 输出阻抗：谐振处的峰值约为 $$Q R_0$$，即 4.14 Ω，低于负载电阻。

这是理想元件上的模型结果，不是测量值。它所依据的平均模型只在远低于开关频率时成立。

## 动手试试

```sh
python labs/power-electronics/control_corners.py
python labs/power-electronics/control_corners.py --capacitance 220e-6
python labs/power-electronics/control_corners.py --esr 0.1 --no-simulation
```

脚本只需要 Python，不使用任何 AIPE 工具。它在九个频率上把因式形式与电路的分压关系相互核对，并把曲线上的两个点与 `labs/power-electronics/control_core.py` 的开关仿真作比较，后者不含任何平均；使用 `--no-simulation` 时，它会说明跳过了这一部分。先预测：电容加倍时，三段直线中哪一段会移动？

## 自测

1. 一台 Buck 变换器输入 48 V，22 μH，47 μF，负载 2 Ω，电容串联电阻 20 mΩ。求以分贝表示的 $$G_0$$、$$f_0$$ 和 $$f_z$$。
2. 求这台变换器的 $$R_0$$ 和 $$Q$$。在谐振处曲线比直线的转折点高多少？
3. 这台变换器的直线在 50 kHz 处读数是多少？
4. 把这台变换器的负载拿掉。此时 $$Q$$ 是多少，由什么决定？
5. 把电容换成容量相同、串联电阻只有四分之一的电容。哪些转折和哪些直线会移动？

<details><summary>答案</summary>

1. $$G_0$$ = 48 V，即 20 log 48 = 33.6 dB。$$f_0 = 1/(2\pi\sqrt{L C (1 + r_C/R)})$$ = 4.92 kHz。$$f_z = 1/(2\pi r_C C)$$ = 169 kHz。
2. $$R_0 = \sqrt{22/47}$$ Ω = 0.684 Ω。$$1/Q \approx 0.684/2$$ $${} + 0.02/0.684$$ = 0.371，所以 $$Q$$ ≈ 2.7，曲线比转折点高 20 log 2.7 = 8.6 dB。
3. 50 kHz 位于两个转折之间，是谐振频率的 50/4.92 = 10.2 倍：陡的直线已下降 40 log 10.2 = 40.3 dB，到 33.6 dB − 40.3 dB = −6.7 dB。
4. 只剩串联电阻提供阻尼：$$Q = R_0/r_C$$ = 0.684/0.02 = 34。峰值会比转折点高 31 dB；实际中不会让变换器这样既不闭环又不带负载地运行。
5. $$f_z$$ 升高到四倍；$$f_0$$ 和 $$G_0$$ 不变。$$Q$$ 略有升高，因为阻尼中较小的那一部分变小了。最后一段直线 $$r_C/(\omega L)$$ 下降 12 dB；平坦直线和陡的直线不动。

</details>

## AIPE 中的应用

目前没有 AIPE 工具给出转折频率或画出直线近似。最接近的是 AIPE Simulation Skills 中的流程 [`pe-python-control-analysis`](https://github.com/AIPE-Labs/AIPE-Simulation-Skills/blob/v0.3.1/pe-python-control-analysis/SKILL.md)，它用数值方法计算理想 Buck 变换器的控制到输出函数。其中没有串联电阻，因而没有零点，也不给出任何转折频率。

网站文章[《从第一性原理建立小信号模型：Boost 变换器推导》](https://aipel.co.uk/zh/resources/blog/small-signal-modelling-boost-converter/)推导了 Boost 变换器的传递函数，它们同样可以按转折来读。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- R. W. Erickson, D. Maksimović, *Fundamentals of Power Electronics*, 第 3 版, Springer, 2020：变换器传递函数一章。“面向设计的分析”这一说法出自 R. D. Middlebrook。
- J. G. Kassakian, D. J. Perreault, G. C. Verghese, M. F. Schlecht, *Principles of Power Electronics*, 第 2 版, Cambridge University Press, 2023：动态与控制各章。
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[平均法与 Buck 变换器的小信号模型](averaging-and-the-buck-small-signal-model.zh-CN.md)。下一课：[电压模式控制与补偿器设计](voltage-mode-control-and-compensator-design.zh-CN.md)，它把补偿器的零点和极点放在本课求出的转折上。
