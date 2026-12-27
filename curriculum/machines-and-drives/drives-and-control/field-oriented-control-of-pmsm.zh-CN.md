# 永磁同步电机的磁场定向控制

> 模块：`md.foc` · 磁场定向控制，第 1 课 · 难度：本科 · 建议用时：55 分钟 · 实验：`labs/machines-and-drives/md_foc_pmsm.py`

站在转子上看，永磁同步电机就是两个直流回路，其中一个产生转矩。这一课按这个思路搭出整套传动系统：转子坐标系里的两个电流环，外面套一个转速环，并让它起动。

## 学完能做什么

- 画出结构：转子角度、变换、带解耦的两个电流环、调制器和转速环。
- 整定电流控制器和穿越频率比它们低一个十倍频程的转速控制器，加上解耦和反电动势前馈，并设置带抗饱和的转矩限幅。
- 仿真一次起动和一次转矩阶跃，并读出两个电流。

## 核心图

![框图：转速给定进入求和点，经转速 PI 控制器和限幅器得到 q 轴电流给定；随后是第二个求和点、两个电流 PI 控制器、从 dq 到三相的变换、逆变器和电机；电流经过从三相到 dq 的变换返回第二个求和点，转子角度和转速经过位置传感器返回第一个求和点](../../../assets/machines-and-drives/drives-and-control/md14-structure.zh-CN.svg)

*图 1　磁场定向控制：转速控制器给出 q 轴电流给定，限幅为 ±22.7 A（峰值）。位置传感器给出两个变换共用的角度。图 2 把同一结构画成硬件，图 3 画出带解耦的两个电流环。*

电机是课程传动系统的永磁同步电机（`labs/machines-and-drives/drive_design.py`）。它的全部参数都是有代表性的假设值，不对应任何产品。

在电机的 dq 模型里，d 轴取在永磁体磁链 $$\psi$$（Wb）的方向上。极对数为 $$p$$、d 轴电流为零时，转矩 $$T$$（N m）跟随 q 轴电流 $$i_q$$（A）：

$$
T = K_t\,i_q, \qquad K_t = 1.5\,p\,\psi
$$

这里 $$K_t$$ 为 1.5 N m/A。可见 $$i_q$$ 相当于电枢电流，整个结构就是[直流调速系统：电流内环与转速外环](dc-drive-with-cascaded-control.zh-CN.md)里的级联。

## 转子角度决定坐标系

![示意图：逆变器方框用一条线接到画成圆的电机；转轴一侧通到位置传感器方框，另一侧通到风机方框；箭头把相电流和转子角度向下送到控制器方框，把开关信号向上送到逆变器](../../../assets/machines-and-drives/drives-and-control/md14-drive.zh-CN.svg)

*图 2　传动系统：逆变器、电机、位置传感器和控制器。*

d 轴随转子一起转，所以控制器必须知道转子角度。本课由位置传感器测出这个角度。电角度 $$\theta$$ 是转轴角度的 $$p$$ 倍。

有了 $$\theta$$，[dq 坐标系与电流环](../../power-electronics/ac-dc-and-dc-ac/dq-frame-and-current-loop.zh-CN.md)里的 Park 变换就把测得的相电流变成 $$i_d$$ 和 $$i_q$$。反变换把两个电压指令变成相电压，交给调制器。所有 dq 量都是每相的峰值。

本课中 $$i_d$$ 的给定为零。$$i_d$$ 取多大对电机最有利，是另一个问题。

## 两个电流环

![上下两行的框图，上面是 d 轴，下面是 q 轴：每一行都有电流给定、求和点、PI 控制器、第二个求和点和方框 1/(R + sL)；每个电流既返回本轴的第一个求和点，又通到另一轴的第二个求和点](../../../assets/machines-and-drives/drives-and-control/md14-loops.zh-CN.svg)

*图 3　两个电流环，以及控制器加上去的各项。*

设电阻为 $$R$$（Ω），电感为 $$L_d$$ 和 $$L_q$$（H），电角频率为 $$\omega = p\,\omega_\mathrm{m}$$（rad/s），$$\omega_\mathrm{m}$$ 是转轴的角速度，则电压（V）为

$$
v_d = R\,i_d + L_d\,\frac{di_d}{dt} - \omega L_q\,i_q, \qquad
v_q = R\,i_q + L_q\,\frac{di_q}{dt} + \omega\,(L_d\,i_d + \psi)
$$

去掉含 $$\omega$$ 的各项，每个轴就是 dq 一课里的被控对象 $$1/(R + sL)$$，按那一课的规则，由穿越频率 $$f_{ci}$$（Hz）得到增益：

$$
K_{p,d} = 2\pi f_{ci}\,L_d, \qquad K_{p,q} = 2\pi f_{ci}\,L_q, \qquad K_i = 2\pi f_{ci}\,R
$$

取 502.5 Hz 时，它们是 18.9 Ω、31.6 Ω 和 1579 Ω/s。积分环节本有 90° 的裕度，采样和 PWM 的延时过后，两个轴都剩 62.8°。

控制器用测得的电流和转速算出含 $$\omega$$ 的各项，加到自己的指令上。含电流的两项是解耦。$$\omega\psi$$ 一项是反电动势，额定转速下为 314.2 V，作为前馈加入。

## 转速对电流的影响

![几行文字和两幅时间曲线图：3000 rpm、没有解耦时转矩给定阶跃之后，d 轴电流从零升到 2 A 以上再缓慢衰减；q 轴电流上升将近 4 A，然后缓慢靠近给定](../../../assets/machines-and-drives/drives-and-control/md14-coupling.zh-CN.svg)

*图 4　3000 rpm、没有解耦时 6 N m 的转矩阶跃。在 AIPE 网站上可以改变转速。*

图 4 中转速保持不变，转矩给定上跳额定转矩的 20 %。3000 rpm 时风机负载需要 16.0 A，所以 $$i_q$$ 阶跃到 20.0 A。解耦已关掉；反电动势前馈仍然保留。

这个阶跃在 d 轴上加了 $$\omega L_q\,\Delta i_q$$ = 50.3 V，$$i_d$$ 升到 2.27 A。PI 的零点在对象的极点上，所以这个偏差只能按 $$L_d/R$$ = 12 ms 衰减。到图的右端，$$i_d$$ 仍有 1.05 A；$$i_q$$ 在第一个峰值之后曾跌到给定以下 0.56 A。

静止时没有任何耦合；500 rpm 时 $$i_d$$ 达到 0.43 A。

## 解耦缩短扰动的时间

![3000 rpm 下同一阶跃的两幅时间曲线图，有解耦画粗线，没有解耦画细线：有解耦时 d 轴电流升到约 1 A，一毫秒后回到零，q 轴电流到达给定并保持](../../../assets/machines-and-drives/drives-and-control/md14-decoupled.zh-CN.svg)

*图 5　同一阶跃：有解耦（粗线）和没有解耦（细线）。*

有解耦时 $$i_d$$ 的峰值只减半，为 1.08 A，但约一毫秒内就回到零。偏差不为零：这些项由采样值算出，晚一个开关周期才起作用。它们还假定 $$L_d$$、$$L_q$$ 和 $$\psi$$ 准确已知。

在 3000 rpm 下，这次阶跃要的电压还超过逆变器所能给出的峰值 461.9 V。有 0.4 ms 的时间，电压矢量被缩回到这个长度，方向不变，积分器停下来等待。

## 转速环、限幅与起动

![从静止起动的三幅时间曲线图：转速在不到十分之一秒内升到 3000 rpm，没有超调；q 轴电流在升速期间停在限幅值上，随后降到 16 A，d 轴电流保持为零；电压随转速上升，始终低于逆变器的限值](../../../assets/machines-and-drives/drives-and-control/md14-start.zh-CN.svg)

*图 6　起动：转速给定由静止阶跃到 3000 rpm。*

设转动惯量为 $$J$$（kg m²），负载转矩为 $$T_L$$（N m），转轴满足 $$J\,d\omega_\mathrm{m}/dt = K_t\,i_q - T_L$$。与直流调速系统一样，增益由穿越频率 $$f_{c\omega}$$（Hz）决定：

$$
K_{p\omega} = \frac{2\pi f_{c\omega}\,J}{K_t}
$$

取 50.25 Hz 时为 1.26 A s/rad，零点在穿越频率的五分之一处，即 10.05 Hz。只看惯量，这个零点从 90° 中留下 78.7°。在实际的穿越频率处，风机的阻尼把它抬到 83.45°，闭合的 q 轴电流环滞后 5.82°，裕度剩 77.6°。

它的输出是 $$i_q$$ 的给定，限幅为逆变器的 ±22.7 A，也就是 34.0 N m 的转矩限幅。限幅起作用期间，[级联环路、限幅与抗积分饱和](../../power-electronics/modelling-and-control/cascaded-loops-limits-and-anti-windup.zh-CN.md)讲过的停止积分让积分器停下来。

负载是风机，转矩随转速的平方增大，3000 rpm 时为额定转矩的 80 %，设计中没有摩擦转矩。0.072 s 后给定离开限幅，按运动方程、电流恒为限幅值计算是 0.071 s。最初一瞬间，q 轴控制器要 720 V，只得到 461.9 V。

转速到达给定时没有超调，电流为 16.0 A，电压为 379.8 V；还剩 82.1 V。

## 算例

课程传动系统的永磁同步电机；所有数值都是假设值，电流和电压都是每相的峰值。

1. 电流环取 502.5 Hz：$$K_{p,d} = 2\pi f_{ci} L_d$$ = 18.9 Ω，$$K_{p,q} = 2\pi f_{ci} L_q$$ = 31.6 Ω。相位裕度：62.8°。
2. 转速环取 50.25 Hz：$$K_{p\omega} = 2\pi f_{c\omega} J/K_t$$ = 1.26 A s/rad。相位裕度：77.6°（只有 PI 和惯量时为 78.7°）。
3. 在 22.7 A 的限幅下起动到 3000 rpm：0.072 s 后离开限幅；运动方程给出 0.071 s。
4. 结束时：16.0 A 和 379.8 V，在逆变器的 461.9 V 以内。

以上是环路增益和平均模型的仿真结果，不是测量值：没有纹波，角度的测量没有误差。

## 动手试试

```sh
python labs/machines-and-drives/md_foc_pmsm.py
python labs/machines-and-drives/md_foc_pmsm.py --speed 1500
python labs/machines-and-drives/md_foc_pmsm.py --torque-step 0.1
```

脚本只需要 Python；加上 `--traces` 还会输出曲线。

先预测：在 1500 rpm 下，耦合到 d 轴的电压、没有解耦时最大的 $$i_d$$，以及电压停在限值上的时间，各会怎样变化？

## 自测

1. 一台电机的 $$L_d$$ = 2 mH，$$L_q$$ = 5 mH，电阻为 0.2 Ω。哪些增益能让两个电流环都在 800 Hz 处穿越？
2. 这台电机有 3 对极，磁链为 0.1 Wb，运行在 2000 rpm，$$i_q$$ = 30 A，$$i_d$$ 为零。控制器在两个电压指令上各加哪一项？
3. 它的转动惯量为 0.002 kg m²。转矩常数是多少？哪个增益能让转速环在 40 Hz 处穿越？40 A 的限幅允许多大的转矩？
4. 在这个限幅下、没有负载转矩时，起动到 2000 rpm 需要多长时间？
5. 没有解耦时，这台电机里 $$i_d$$ 的扰动在 10 ms 后还剩多少？

<details><summary>答案</summary>

1. $$K_{p,d}$$ = 2π × 800 Hz × 0.002 H = 10.1 Ω，$$K_{p,q}$$ = 2π × 800 Hz × 0.005 H = 25.1 Ω，两个轴的 $$K_i$$ = 2π × 800 Hz × 0.2 Ω = 1005 Ω/s。
2. $$\omega$$ = 3 × 2000 rpm × π/30 = 628.3 rad/s。d 轴加 $$-\omega L_q i_q$$ = −628.3 rad/s × 0.005 H × 30 A = −94.2 V。q 轴加 $$\omega\psi$$ = 628.3 rad/s × 0.1 Wb = 62.8 V；含 $$i_d$$ 的一项为零。
3. $$K_t = 1.5\,p\,\psi$$ = 1.5 × 3 × 0.1 Wb = 0.45 N m/A。$$K_{p\omega}$$ = 2π × 40 Hz × 0.002 kg m² / 0.45 N m/A = 1.12 A s/rad。限幅允许 0.45 N m/A × 40 A = 18 N m。
4. $$d\omega_\mathrm{m}/dt$$ = 18 N m / 0.002 kg m² = 9000 rad/s²。转速为 2000 rpm × π/30 = 209.4 rad/s，所以起动需要 209.4 rad/s / 9000 rad/s² = 0.023 s。
5. 偏差按 $$L_d/R$$ = 0.002 H / 0.2 Ω = 10 ms 衰减。过了一个时间常数，还剩 $$e^{-1}$$：37 %。

</details>

## AIPE 中的应用

本课的两个电流环就是以电机为被控对象的[逆变器的 dq 电流环](../../power-electronics/ac-dc-and-dc-ac/dq-frame-and-current-loop.zh-CN.md)。本课不需要任何 AIPE 工具。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- N. Mohan, *Advanced Electric Drives: Analysis, Control, and Modeling Using MATLAB/Simulink*, Wiley, 2014：永磁同步电机驱动的矢量控制一章。
- R. Krishnan, *Permanent Magnet Synchronous and Brushless DC Motor Drives*, CRC Press, 2010：永磁同步电机的控制以及电流、转速控制器设计各章。

本课以[直流调速系统：电流内环与转速外环](dc-drive-with-cascaded-control.zh-CN.md)、[dq 坐标系与电流环](../../power-electronics/ac-dc-and-dc-ac/dq-frame-and-current-loop.zh-CN.md)和[级联环路、限幅与抗积分饱和](../../power-electronics/modelling-and-control/cascaded-loops-limits-and-anti-windup.zh-CN.md)为基础。上一课：[交流电机的 dq 模型：把电机看成两个直流回路](space-vectors-and-machine-dq-equations.zh-CN.md)。下一课：[最大转矩电流比与弱磁控制](mtpa-and-field-weakening.zh-CN.md)。
