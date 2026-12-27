# 交流电机的 dq 模型：把电机看成两个直流回路

> 模块：`md.machine-dq-models` · 交流电机的 dq 模型，第 1 课 · 难度：本科 · 建议用时：50 分钟 · 实验：`labs/machines-and-drives/md_machine_dq.py`

交流电机各相的量都在交变。站到固定在转子上的坐标轴上去看，它们都静止下来，电机变成两个电压、电流都恒定的回路。

## 学完能做什么

- 把逆变器各课的变换用到电机上，采用转子角，并说明所用的惯例。
- 写出永磁同步电机的 dq 电压方程，说出其中三类项，并把转矩分成永磁转矩和磁阻转矩。
- 说明感应电机有什么不同：它的磁链背后没有永磁体，要靠定子电流来建立，并按转子时间常数跟随这个电流。

## 核心图

![上下两个电路。每个电路都从两个端子出发，经过一只电阻和一只电感，接到一只把回路闭合的、突出显示的受控电压源。上面 d 轴电路的电源正号在下端，下面 q 轴电路的电源正号在上端](../../../assets/machines-and-drives/drives-and-control/md13-circuits.zh-CN.svg)

*图 1　课程传动系统中永磁同步电机的两个回路。*

这台电机是课程传动系统（`labs/machines-and-drives/drive_design.py`）的永磁同步电机：8 极，3000 rpm 时 30 N m。它的全部参数都是有代表性的假设值，不对应任何产品。

每个回路里有一个电阻、一个电感和一个随转速变化的电源；q 轴回路很像直流电机的电枢回路。这里采用电动机惯例：电流流入电机为正。

## 坐标系固定在转子上

![沿转轴方向看的定子圆环，上面有三个绕组，它们的轴线 a、b、c 画成虚线。里面是带两块突出显示的永磁体的转子。穿过 N 极的紫色箭头是 d 轴，超前它四分之一周的深色箭头是 q 轴，一段圆弧标出 a 轴与 d 轴之间的转子角](../../../assets/machines-and-drives/drives-and-control/md13-axes.zh-CN.svg)

*图 2　转子角为 50° 时定子和转子的各个坐标轴。*

[dq 坐标系与电流环](../../power-electronics/ac-dc-and-dc-ac/dq-frame-and-current-loop.zh-CN.md)一课用一个角度 $$\theta$$ 把三相的三个量 $$x_a$$、$$x_b$$、$$x_c$$ 变成了两个量。本课原样沿用那个变换；它是等幅值变换，所以 dq 各量都是峰值：

$$
x_d = \tfrac23\Bigl[x_a\cos\theta
$$

$$
{} + x_b\cos\bigl(\theta - \tfrac{2\pi}{3}\bigr)
$$

$$
{} + x_c\cos\bigl(\theta + \tfrac{2\pi}{3}\bigr)\Bigr]
$$

$$
x_q = -\tfrac23\Bigl[x_a\sin\theta
$$

$$
{} + x_b\sin\bigl(\theta - \tfrac{2\pi}{3}\bigr)
$$

$$
{} + x_c\sin\bigl(\theta + \tfrac{2\pi}{3}\bigr)\Bigr]
$$

新的只有角度：用转子的电角度代替电源电压的角度。于是 d 轴落在永磁体的磁链方向上，q 轴按电角度超前它四分之一周。极对数为 $$p$$ 时，电角度和电角速度是机械量的 $$p$$ 倍：

$$
\theta = p\,\theta_\mathrm{m}, \qquad \omega = p\,\omega_\mathrm{m}
$$

定子电流的空间矢量指明它们的磁场指向哪里（见[绕组与旋转磁场](../machine-fundamentals/windings-mmf-and-the-rotating-field.zh-CN.md)）。图 2 中它指向 q 轴，与永磁体的磁链垂直。

## 三个正弦变成两个常数

![一个周期内随时间变化的两幅曲线。上图是三个正弦相电压，彼此相差三分之一周期。下图是两条水平线：q 轴电压在零线之上，d 轴电压在零线之下](../../../assets/machines-and-drives/drives-and-control/md13-waves.zh-CN.svg)

*图 3　额定点一个周期内的相电压，以及从转子上看到的同样的电压。*

转速 3000 rpm 时，各相的量以 200 Hz 交变。实验脚本在一个周期的每个时刻，都用该时刻的转子角去变换三个相电压，它们是峰值 410.2 V 的正弦。结果一动不动：d 轴上 −251 V，q 轴上 324 V。

相电流的峰值为 20 A，变换后 q 轴上为 20 A，d 轴上没有电流。在这个坐标系里，控制器调节的是常数，和直流调速系统一样；代价是它在每个时刻都必须知道转子角。

## 三类电压

![一个平面，d 轴电压向右，q 轴电压向上。从原点出发，一个很短的箭头和一个长箭头沿 q 轴向上，第三个箭头从它们的末端指向左方，一个深色箭头把原点和末端连起来。外面是一段虚线的四分之一圆](../../../assets/machines-and-drives/drives-and-control/md13-plane.zh-CN.svg)

*图 4　3000 rpm 时 dq 平面上的电压，由各项依次相加而成。在 AIPE 网站上可以改变转速。*

每一相都有 $$v = R\,i + d\lambda/dt$$，其中 $$\lambda$$ 是磁链。在转子的两个轴上，d 轴的磁链是 $$L_d i_d + \psi$$（$$\psi$$ 是永磁体的磁链），q 轴的磁链是 $$L_q i_q$$。因为坐标轴在旋转，求导时每个方程里都会多出另一个轴的磁链乘以 $$\omega$$：

$$
v_d = R\,i_d + L_d\frac{di_d}{dt} - \omega L_q i_q
$$

$$
v_q = R\,i_q + L_q\frac{di_q}{dt} + \omega\,(L_d i_d + \psi)
$$

方程里有三类项：电阻压降 $$R\,i$$；电流变化引起的电压 $$L\,di/dt$$，稳态时为零；以及速度电压。速度电压中，$$-\omega L_q i_q$$ 和 $$\omega L_d i_d$$ 是交叉耦合项，每个轴由此感受到另一个轴的电流。$$\omega\psi$$ 是反电动势，只出现在 q 轴上。

图 4 中，速度电压随转速增大，电阻压降则保持 10 V。它们的和必须留在 461.9 V（峰值）的圆内，这是课程逆变器所能给出的最大相电压。

## 转矩：永磁体与磁阻

![随 d 轴电流变化的三条线。永磁转矩是一条水平线。磁阻转矩是过零点的直线，d 轴电流为负时它为正。两者之和从左向右下降](../../../assets/machines-and-drives/drives-and-control/md13-torque.zh-CN.svg)

*图 5　q 轴电流为 20 A 时，转矩及其两个部分随 d 轴电流的变化。*

电功率是 $$\tfrac32\,(v_d i_d + v_q i_q)$$。稳态下，电阻压降对应铜耗，速度电压对应穿过气隙的功率。把这部分功率除以机械角速度 $$\omega_\mathrm{m} = \omega/p$$，就得到转矩：

$$
T = \tfrac32\,p\,\bigl(\psi\,i_q + (L_d - L_q)\,i_d\,i_q\bigr)
$$

第一部分是永磁转矩：它只需要 $$i_q$$，这里是 1.5 N m/A。第二部分是[力、转矩与反电动势：磁场中的一个线圈](../machine-fundamentals/force-torque-and-back-emf.zh-CN.md)里的磁阻转矩：它之所以存在，是因为 $$L_d$$（6 mH）不等于 $$L_q$$（10 mH），没有 $$i_d$$ 它就是零。d 轴上加 −10 A 时，它在永磁体的 30.0 N m 之上再添 4.8 N m，合计 34.8 N m。

## 感应电机：磁链要靠电流建立

![一幅随时间变化的曲线图。虚线在零时刻从 0 跳到 1。一条曲线从零上升，起初很快，随后越来越慢，逐渐贴近虚线；两个圆点标出一个和三个时间常数之后的位置](../../../assets/machines-and-drives/drives-and-control/md13-flux.zh-CN.svg)

*图 6　课程传动系统的感应电机在 d 轴电流阶跃之后的转子磁链。*

[感应电机：转差率与等效电路](../dc-and-ac-machines/induction-machine-slip-and-equivalent-circuit.zh-CN.md)里的那台电机没有永磁体。把 d 轴放在它的转子磁链 $$\psi_r$$ 上；记转子电感为 $$L_r = L_m + L_{lr}'$$，那么 d 轴电流建立磁链，q 轴电流产生转矩：

$$
\psi_r = L_m\,i_d
$$

$$
T = \tfrac32\,p\,\frac{L_m}{L_r}\,\psi_r\,i_q
$$

$$
\tau_r = \frac{L_r}{R_r'}
$$

第一个式子在稳态成立。$$i_d$$ 变化时，磁链按一阶惯性跟随它，时间常数是转子时间常数 $$\tau_r$$：0.224 s 后达到 63.2 %，0.672 s 后达到 95.0 %。此外，坐标系并不固定在转子上：它以定子频率旋转，也就是转子转速对应的频率加上转差频率，额定点为 48.58 Hz + 1.42 Hz = 50 Hz。

在额定点，等效电路给出 d 轴 8.9 A、q 轴 17.8 A（峰值，绕组电流），转矩公式算回的正是电路的气隙转矩 49.6 N m。

## 算例

额定点；所有数值均为假设值。

1. 电流：按 1.5 N m/A，30 N m 需要 q 轴上 20 A，$$i_d$$ = 0。
2. 转速：3000 rpm、4 对极，对应 $$\omega$$ = 1257 rad/s。
3. d 轴：$$R\,i_d$$ 为零，所以 $$v_d = -\omega L_q i_q$$ = −251 V，全部来自交叉耦合。
4. q 轴：$$R\,i_q$$ = 10 V，加上反电动势 $$\omega\psi$$ = 314 V，得 $$v_q$$ = 324 V。
5. 合计：$$\sqrt{v_d^2 + v_q^2}$$ = 410.2 V（每相峰值），是逆变器 461.9 V 的 88.8 %。
6. 功率：$$\tfrac32\,v_q i_q$$ = 9725 W：300 W 为铜耗，9425 W 穿过气隙。

以上是用恒定的假设参数所作的计算，不是测量值。

## 动手试试

```sh
python labs/machines-and-drives/md_machine_dq.py
python labs/machines-and-drives/md_machine_dq.py --speed 1500
python labs/machines-and-drives/md_machine_dq.py --id -10
```

脚本只需要 Python；本课的数值在 `rated`、`waves`、`against_speed`、`torque` 和 `induction_machine` 中。

先预测：转速降到额定转速的一半、转矩不变时，两个电压里哪些项减半，哪一项不变？

## 自测

1. 一台 3 对极的电机以 2000 rpm 旋转。它的电角速度和电流的频率各是多少？
2. 一台电机的 $$R$$ = 0.2 Ω，$$L_d$$ = 2 mH，$$L_q$$ = 5 mH，$$\psi$$ = 0.1 Wb。稳态下 $$\omega$$ = 500 rad/s，$$i_d$$ = 0，$$i_q$$ = 30 A。求 $$v_d$$、$$v_q$$ 和相电压峰值。
3. 第 2 题的电机有 2 对极。求这组电流下的转矩，以及 $$i_q$$ 不变、$$i_d$$ = −20 A 时的转矩。
4. 稳态下电压方程里哪一项为零？哪一项在没有电流时也存在？
5. 一台感应电机的 $$L_m$$ = 80 mH，转子漏感 4 mH，转子电阻 0.3 Ω，后两者均已折算到定子。求转子时间常数，以及 $$i_d$$ 阶跃之后磁链达到终值的 95 % 所需的时间。

<details><summary>答案</summary>

1. $$\omega$$ = 3 × 2000 rpm × 2π/60 = 628.3 rad/s，频率为 $$\omega/2\pi$$ = 100 Hz。
2. $$v_d$$ = −500 rad/s × 5 mH × 30 A = −75 V。$$v_q$$ = 0.2 Ω × 30 A + 500 rad/s × 0.1 Wb = 6 V + 50 V = 56 V。相电压峰值是两者平方和的平方根，93.6 V。
3. $$i_d$$ = 0 时只有永磁体起作用：$$T$$ = 1.5 × 2 × 0.1 Wb × 30 A = 9.0 N m。d 轴上为 −20 A 时，再加上磁阻转矩 1.5 × 2 × (2 mH − 5 mH) × (−20 A) × 30 A = 5.4 N m，合计 14.4 N m。
4. $$L\,di/dt$$ 为零，因为稳态下的 dq 电流是常数。反电动势 $$\omega\psi$$ 在没有电流时也存在：只要转子在转，永磁体就会感应出它。
5. $$L_r$$ = 80 mH + 4 mH = 84 mH，所以 $$\tau_r$$ = 84 mH / 0.3 Ω = 0.28 s。磁链在三个时间常数之后达到 95 %，即 0.84 s。

</details>

## AIPE 中的应用

[dq 坐标系与电流环](../../power-electronics/ac-dc-and-dc-ac/dq-frame-and-current-loop.zh-CN.md)里的电流环，在变换中改用转子角之后，调节的就是电机的 $$i_d$$ 和 $$i_q$$；本课的速度电压正是它的前馈项要抵消的量。本课不需要任何 AIPE 工具。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- P. C. Krause, O. Wasynczuk, S. D. Sudhoff, *Analysis of Electric Machinery and Drive Systems*, 第 2 版, Wiley-IEEE Press, 2002：讲参考坐标系理论和永磁交流电机的各章。
- N. Mohan, *Advanced Electric Drives: Analysis, Control, and Modeling Using MATLAB/Simulink*, Wiley, 2014：讲 dq 绕组和感应电机动态模型的各章。

本课以[dq 坐标系与电流环](../../power-electronics/ac-dc-and-dc-ac/dq-frame-and-current-loop.zh-CN.md)、[绕组与旋转磁场](../machine-fundamentals/windings-mmf-and-the-rotating-field.zh-CN.md)和[感应电机：转差率与等效电路](../dc-and-ac-machines/induction-machine-slip-and-equivalent-circuit.zh-CN.md)为基础。上一课：[永磁同步电机：磁体、磁链与反电动势](../dc-and-ac-machines/pmsm-construction-flux-and-back-emf.zh-CN.md)。下一课：[永磁同步电机的磁场定向控制](field-oriented-control-of-pmsm.zh-CN.md)。
