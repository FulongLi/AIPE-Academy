# 直流调速系统：电流内环与转速外环

> 模块：`md.drive-systems` · 驱动系统，第 2 课 · 难度：本科 · 建议用时：50 分钟 · 实验：`labs/machines-and-drives/md_dc_drive.py`

电机、变换器和负载放在一起，还要有谁来决定电压，才算一套传动系统。这一课给直流电机闭合两个环路，一个管电流，一个管转速，并让它在电流限幅下起动。

## 学完能做什么

- 画出整套系统（斩波器、电机、负载和两个环路），并说明电流环为什么是内环。
- 在电枢回路上整定电流控制器，在转动惯量上整定比它慢十倍频的转速控制器，并读出两个相位裕度。
- 设置带抗饱和的电流限幅，并跟踪一次起动和一次负载阶跃。

## 核心图

![框图：转速给定进入求和点，经转速 PI 控制器和限幅器得到电流给定；第二个求和点、电流 PI 控制器和斩波器给出电枢电压，再减去反电动势；电枢把余下的电压变成电流，转动惯量把电流变成转速；电流返回第二个求和点，转速返回第一个求和点](../../../assets/machines-and-drives/drives-and-control/md07-loops.zh-CN.svg)

*图 1　直流调速系统的两个环路：转速控制器的输出限幅到 ±16 A 后，就是电流环的给定。*

电机是课程传动系统的直流电机（`labs/machines-and-drives/drive_design.py`）。它的全部参数都是有代表性的假设值，不对应任何产品。

结构就是[级联环路、限幅与抗积分饱和](../../power-electronics/modelling-and-control/cascaded-loops-limits-and-anti-windup.zh-CN.md)里的级联，这里把它整定到一台电机上。电流环做内环，是因为转矩等于 $$k\,i$$：转速控制器要的是电流，需要限幅的也是电流。电枢又是被控对象中变化快的那一部分。

## 斩波器：逆变器的两个桥臂

![电路图：直流母线电容给上下两条母线供电，两个桥臂立在母线之间，每个桥臂有两只晶体管，直流电机的电枢接在两个桥臂的中点之间；转轴把电机与代表风机的方框连在一起](../../../assets/machines-and-drives/drives-and-control/md07-drive.zh-CN.svg)

*图 2　直流电机接在课程逆变器的两个桥臂之间，直流母线电压 800 V。*

两个桥臂构成[单相半桥与全桥逆变器](../../power-electronics/ac-dc-and-dc-ac/single-phase-inverter-and-pwm.zh-CN.md)里的全桥。设调制比为 $$M$$（在 −1 和 1 之间），直流母线电压为 $$V_{dc}$$（V），电枢平均电压 $$v$$（V）为

$$
v = M\,V_{dc}
$$

额定的 400 V 需要 $$M$$ = 0.50。电压和电流都可正可负，所以这套系统能在[机械侧：负载、转动惯量与四象限运行](mechanical-load-and-four-quadrant-operation.zh-CN.md)的四个象限里运行。

## 电流环：电枢是被控对象

![两幅频率特性图：电流环的环路增益沿直线下降，在 500 Hz 附近穿过 0 dB；它的相位从负 90 度开始随频率下降，在穿越频率处留下约 63 度的裕度；电流闭环的相位在低频接近零](../../../assets/machines-and-drives/drives-and-control/md07-current.zh-CN.svg)

*图 3　电流环的环路增益，以及电流闭环的相位。*

设电阻为 $$R$$（Ω），电感为 $$L$$（H），电机常数为 $$k$$，角速度为 $$\omega$$（rad/s），电枢满足

$$
L\,\frac{di}{dt} = v - R\,i - k\,\omega
$$

从电压到电流，被控对象是 $$1/(R + sL)$$，极点在 11.9 Hz。和 [dq 坐标系与电流环](../../power-electronics/ac-dc-and-dc-ac/dq-frame-and-current-loop.zh-CN.md)一样，把 PI 控制器的零点放在这个极点上。穿越频率 $$f_{ci}$$（Hz）就同时确定了两个增益：

$$
K_{pi} = 2\pi f_{ci}\,L, \qquad K_{ii} = 2\pi f_{ci}\,R
$$

取 502.5 Hz 时，它们是 63.1 Ω 和 4736 Ω/s。环路增益成了一个纯积分环节，单看它会留下 90° 的相位裕度。采样和 PWM 的延时要占去一部分：剩下 62.8°。

对电流环来说，反电动势 $$k\,\omega$$ 是一个缓慢的扰动，由积分器消除。

## 转速环：转动惯量是被控对象

![负载阶跃后随时间变化的两幅图，上方有四行文字：转速上升约 0.2 rad/s，在约 50 ms 内回到额定转速；电枢电流由 12.8 A 降到 9.6 A](../../../assets/machines-and-drives/drives-and-control/md07-speed.zh-CN.svg)

*图 4　额定转速下从轴上卸去 7.68 N m 的负载转矩，转速环在 50.25 Hz 处穿越。在 AIPE 网站上可以改变转速环的穿越频率。*

设转动惯量为 $$J$$（kg m²），负载转矩为 $$T_L$$（N m），运动方程是

$$
J\,\frac{d\omega}{dt} = k\,i - T_L
$$

在远低于电流环穿越频率的地方，电流闭环把给定原样传过去，所以转速控制器看到的是 $$k/(Js)$$。它的比例增益 $$K_{p\omega}$$ 由转速环的穿越频率 $$f_{c\omega}$$（Hz）决定：

$$
K_{p\omega} = \frac{2\pi f_{c\omega}\,J}{k}
$$

它的单位是 A s/rad：控制器把转速误差变成电流给定。取 50.25 Hz 时为 13.2 A s/rad。零点和级联一课一样，放在穿越频率的五分之一处：10.05 Hz。

只看控制器和转动惯量，裕度是 79.6°。电流闭环在穿越频率处滞后 5.8°，剩下 73.8°。

图 4 的负载阶跃取额定转矩与风机负载之间的余量，即额定转矩的 20 %。转速最多上升 0.19 rad/s，电流由 12.8 A 降到 9.6 A。

穿越频率取 5 Hz 时，转速会变化 1.72 rad/s。取 150 Hz 时只有 0.07 rad/s，裕度还有 61.8°。两个环路之间隔开的十倍频，是留给模型没有计入的因素的余量，例如转速测量的延时和滤波。

## 限幅与起动

![从静止起动时随时间变化的三幅图：转速在约三分之二秒内升到给定，没有超调；电枢电流在升速期间停在 16 A，随后降到 12.8 A；电枢电压随转速升到约 400 V](../../../assets/machines-and-drives/drives-and-control/md07-start.zh-CN.svg)

*图 5　起动：转速给定由静止阶跃到 156.7 rad/s。*

阶跃的一瞬间，转速控制器要的电流远超电机允许的值，限幅把电流给定保持在 16 A。这时传动系统是一个电流源，转速按运动方程允许的速度上升。0.665 s 后给定离开限幅；按运动方程、电流恒为 16 A 计算，是 0.656 s。

此时反电动势是一条斜坡，所以电流比给定低 0.12 A。在最初的一瞬间，电流控制器要 1010 V，而全桥只能给出 800 V。

级联一课讲过的停止积分，在限幅起作用期间让转速控制器的积分器停下来。转速到达给定时没有超调，电流为 12.8 A，电压为 395.2 V。没有抗饱和时积分器会饱和：转速一直冲到 175.7 rad/s，并在给定之上停留 2.40 s。

## 算例

课程传动系统的直流电机接在全桥上；所有数值都是假设值。

1. 斩波器：母线电压 800 V 时，额定的 400 V 需要 $$M$$ = 0.50。
2. 电流环取 502.5 Hz，$$L$$ = 20 mH：$$K_{pi} = 2\pi f_{ci} L$$ = 63.1 Ω。相位裕度：62.8°。
3. 转速环取 50.25 Hz，$$J$$ = 0.10 kg m²，$$k$$ = 2.4 N m/A：$$K_{p\omega} = 2\pi f_{c\omega} J/k$$ = 13.2 A s/rad。相位裕度：73.8°。
4. 在 16 A 的限幅下起动：0.665 s 后给定离开限幅；运动方程给出 0.656 s。

以上是环路增益和平均模型的仿真结果，不是测量值：全桥没有纹波，转速测量没有延时。

## 动手试试

```sh
python labs/machines-and-drives/md_dc_drive.py
python labs/machines-and-drives/md_dc_drive.py --speed-crossover 150
python labs/machines-and-drives/md_dc_drive.py --load-step -0.8
```

脚本只需要 Python；加上 `--traces` 还会输出曲线。

先预测：转速环取 150 Hz 时，它的增益、负载阶跃后的最大偏差，以及起动时停在限幅上的时间，各会怎样变化？

## 自测

1. 一个电枢的电阻为 0.5 Ω，电感为 5 mH。PI 的零点放在被控对象的极点上，哪两个增益能让电流环在 1 kHz 处穿越？
2. 一套传动系统的转动惯量为 0.02 kg m²，电机常数为 0.8 N m/A。哪个比例增益能让转速环在 80 Hz 处穿越？转速误差为 0.5 rad/s 时，它要多大的电流？
3. 只看转速控制器和转动惯量，相位裕度为 78°。电流闭环在穿越频率处滞后 9°。裕度是多少？
4. 第 2 题的传动系统电流限幅为 20 A，没有负载转矩。从静止升到 300 rad/s 需要多长时间？
5. 直流母线为 600 V 的全桥要在电枢两端加上 −150 V 的平均电压，电枢电流为 +10 A。需要多大的调制比？功率流向哪里？

<details><summary>答案</summary>

1. $$K_{pi} = 2\pi f_{ci} L$$ = 2π × 1000 Hz × 0.005 H = 31.4 Ω，$$K_{ii} = 2\pi f_{ci} R$$ = 2π × 1000 Hz × 0.5 Ω = 3142 Ω/s。
2. $$K_{p\omega} = 2\pi f_{c\omega} J/k$$ = 2π × 80 Hz × 0.02 kg m² / 0.8 N m/A = 12.6 A s/rad。误差为 0.5 rad/s 时，比例部分要 12.6 A s/rad × 0.5 rad/s = 6.3 A。
3. 78° − 9° = 69°。
4. 转矩为 0.8 N m/A × 20 A = 16 N m，所以 $$d\omega/dt$$ = 16 N m / 0.02 kg m² = 800 rad/s²。起动需要 300 rad/s / 800 rad/s² = 0.375 s。
5. $$M = v/V_{dc}$$ = −150 V / 600 V = −0.25。功率 $$v\,i$$ = −150 V × 10 A = −1500 W 为负：1.5 kW 流回直流母线。

</details>

## AIPE 中的应用

本课的穿越频率 502.5 Hz 和 50.25 Hz 就是课程传动系统的穿越频率。交流传动保留这一结构，只把内环换成[逆变器的 dq 电流环](../../power-electronics/ac-dc-and-dc-ac/dq-frame-and-current-loop.zh-CN.md)。本课不需要任何 AIPE 工具。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- N. Mohan, *Electric Machines and Drives: A First Course*, Wiley, 2012：电机传动反馈控制器设计一章。
- W. Leonhard, *Control of Electrical Drives*, 第 3 版, Springer, 2001：他励直流电机控制各章。

本课以[级联环路、限幅与抗积分饱和](../../power-electronics/modelling-and-control/cascaded-loops-limits-and-anti-windup.zh-CN.md)和[单相半桥与全桥逆变器](../../power-electronics/ac-dc-and-dc-ac/single-phase-inverter-and-pwm.zh-CN.md)为基础。上一课：[机械侧：负载、转动惯量与四象限运行](mechanical-load-and-four-quadrant-operation.zh-CN.md)。下一课：[感应电机：转差率与等效电路](../dc-and-ac-machines/induction-machine-slip-and-equivalent-circuit.zh-CN.md)。
