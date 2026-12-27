# 永磁同步电机：磁体、磁链与反电动势

> 模块：`md.pmsm` · 永磁同步电机，第 1 课 · 难度：本科 · 建议用时：45 分钟 · 实验：`labs/machines-and-drives/md_pm_machine.py`

永磁同步电机是一种同步电机，它的磁场来自转子上的永磁体，而不是励磁绕组。永磁体与一相绕组交链的磁链这一个数，决定了它的反电动势和转矩常数，也就决定了它靠逆变器的直流母线能跑到多高的转速。

## 学完能做什么

- 区分表贴式永磁体转子和内置式永磁体转子，并说明两者对 d 轴、q 轴电感各意味着什么。
- 把磁链、极对数和转速与反电动势、转矩常数联系起来，计算 q 轴电流产生的转矩，并说明 d 轴电流又添上什么。
- 对照逆变器的直流母线电压读懂电机的额定值。

## 核心图

![一幅自左向右的示意图：带直流母线的逆变器方框，一条代表三相的线接到标有 PM 的圆形电机，转轴再接到负载方框。三行文字给出：转矩等于一个常数乘以 q 轴电流，反电动势等于一个常数乘以转轴的角速度，气隙两侧的功率相同](../../../assets/machines-and-drives/dc-and-ac-machines/md12-machine.zh-CN.svg)

*图 1　课程传动系统的永磁同步电机：q 轴上每安培电流产生 1.5 N m，3000 rpm 时反电动势为 314 V。*

这是课程传动系统的永磁同步电机（`labs/machines-and-drives/drive_design.py`）。它的所有参数都是有代表性的假设值，不对应任何产品。[同步电机](synchronous-machine-field-and-reluctance-torque.zh-CN.md)一课从端子上看这台电机，每条轴上各有一个电抗；这一课说明它的磁链和两个电感从哪里来。

本课的电流和电压，除注明有效值或线电压的以外，都是每相的峰值。转速都是转轴的转速，$$\omega_\mathrm{m}$$ 以 rad/s 计；$$\omega$$（rad/s）是电角频率。

## 永磁体贴在表面，还是埋在铁心里

![沿转轴方向看的两幅圆形转子示意图，各有八块永磁体，N 极和 S 极交替排列。第一幅的永磁体是贴在铁心表面的弧形块，第二幅的永磁体是埋在铁心内部的平直块。每幅图中，穿过一块 N 极永磁体中心的实线箭头是 d 轴，位于两块永磁体之间的虚线箭头是 q 轴](../../../assets/machines-and-drives/dc-and-ac-machines/md12-rotors.zh-CN.svg)

*图 2　两种八极转子：表贴式永磁体，以及课程电机采用的内置式永磁体。*

d 轴穿过一个 N 极的中心，顺着永磁体磁通的方向。q 轴超前它四分之一个电周期，在极对数为四的转子上就是 22.5°。这就是 [dq 坐标系与电流环](../../power-electronics/ac-dc-and-dc-ac/dq-frame-and-current-loop.zh-CN.md)一课的坐标系，只有一处不同：那里 d 轴取在电源电压上，这里 d 轴取在转子磁链上。

对定子的磁场来说，永磁体和空气差不多。永磁体贴在表面时，定子磁场在两条轴线上穿过的间隙相同，不是永磁体就是永磁体之间的空气，所以电感 $$L_\mathrm{d}$$ 和 $$L_\mathrm{q}$$（H）大致相等。永磁体埋在铁心里时，d 轴上横着一块永磁体，q 轴上却全是铁心，所以 $$L_\mathrm{d}$$ 较小：课程电机为 6 mH 和 10 mH。

## 转子转动时，每相的磁链来回摆动

![一个电周期内的两幅图，各有三条彼此相差三分之一周期的正弦曲线：上图是永磁体与三相绕组交链的磁链；下图是三相反电动势，每一相的反电动势在该相磁链最大处为零，在磁链过零处最大](../../../assets/machines-and-drives/dc-and-ac-machines/md12-linkage.zh-CN.svg)

*图 3　永磁体与三相绕组交链的磁链，以及 3000 rpm 时的三相反电动势。*

永磁体与 a 相交链的磁链为 $$\lambda_\mathrm{a} = \psi\cos\theta$$，其中 $$\psi$$ = 0.25 Wb 是它的峰值，$$\theta$$ 是 d 轴相对该相轴线的电角度。转轴转一周是 $$p$$ 个电周期（见[绕组与旋转磁场](../machine-fundamentals/windings-mmf-and-the-rotating-field.zh-CN.md)），所以 $$\theta$$ 以 $$\omega = p\,\omega_\mathrm{m}$$ 增长。磁链的变化率就是反电动势，与[力、转矩与反电动势](../machine-fundamentals/force-torque-and-back-emf.zh-CN.md)一课的单个线圈相同：

$$
e_\mathrm{a} = \frac{d\lambda_\mathrm{a}}{dt} = -\,\omega\,\psi\sin\theta, \qquad \omega = p\,\omega_\mathrm{m}
$$

它的峰值是 $$e = \omega\,\psi$$：3000 rpm 时每相 314 V。反电动势有三种给法，要先弄清是哪一种。每相有效值等于峰值除以 $$\sqrt{2}$$，为 222 V；线电压有效值再乘以 $$\sqrt{3}$$，为 385 V。

## 转矩：q 轴，以及 d 轴添上的部分

![三组柱，每组三根，对应同一电流的三个方向：永磁体的转矩、磁阻转矩以及两者之和。电流全在 q 轴时没有磁阻转矩；偏向 d 轴负方向时磁阻转矩为正，总转矩最大；偏向 d 轴正方向时磁阻转矩为负，总转矩最小](../../../assets/machines-and-drives/dc-and-ac-machines/md12-torque.zh-CN.svg)

*图 4　20 A 电流在三个方向上的转矩：全在 q 轴，以及向 d 轴负方向、正方向各偏转 15°。*

两条轴上的电流为 $$i_\mathrm{d}$$ 和 $$i_\mathrm{q}$$（A）时，转矩 $$T$$（N m）为

$$
T = 1.5\,p\,\bigl(\psi\,i_\mathrm{q} + (L_\mathrm{d} - L_\mathrm{q})\,i_\mathrm{d}\,i_\mathrm{q}\bigr)
$$

第一部分是永磁体的转矩：对 q 轴电流为 1.5 N m/A，电流按有效值计时为 2.12 N m/A。反电动势常数 $$p\,\psi$$ 为 1.0 V s/rad。三相传递的功率是 $$1.5\,e\,i_\mathrm{q}$$，它等于 $$T\,\omega_\mathrm{m}$$：把这个系数算进去，两个常数仍然是同一个数。

第二部分是磁阻转矩：$$L_\mathrm{d}$$ 小于 $$L_\mathrm{q}$$ 时，负的 $$i_\mathrm{d}$$ 使转矩增大。同样的 20 A 向 d 轴负方向偏转 15°，永磁体给出 29.0 N m，另外多出 2.4 N m；偏向另一侧时只有 26.6 N m。表贴式永磁体的电机几乎没有这一部分。

## 对照直流母线看额定值

![几行文字给出转速和反电动势；一幅图是一相反电动势在几毫秒内的波形，上下两条虚线是逆变器的极限；另一幅图中反电动势峰值随转速变化是一条直线，它与代表极限的水平虚线相交，交点以外的区域涂有底色](../../../assets/machines-and-drives/dc-and-ac-machines/md12-speed.zh-CN.svg)

*图 5　课程电机的反电动势随转速的变化，以及逆变器能给出的 461.9 V。在 AIPE 网站上可以改变转速。*

逆变器的直流母线为 800 V，在线性范围内它能给出的相电压最大为 $$V_\mathrm{dc}/\sqrt{3}$$ = 461.9 V（见[向同一条直流母线多要一点](../../power-electronics/ac-dc-and-dc-ac/third-harmonic-injection-and-svm.zh-CN.md)）。在额定转速 3000 rpm 下，反电动势是它的 68.0 %。通入额定电流时电机需要 410.2 V，即反电动势加上电阻和电感上的压降：为极限的 88.8 %。

单是反电动势，在 4411 rpm 时就达到这个极限。高于这个转速，除非用 d 轴电流削弱磁链，否则逆变器无法向电机送入电流。如果逆变器在这时停止开关，反电动势的线电压峰值高于直流母线电压，电机就经二极管向直流母线馈电。

## 算例

课程传动系统的永磁同步电机；所有数值均为假设值。

1. 转矩常数：$$1.5\,p\,\psi$$，磁链 0.25 Wb、极对数为四，得 1.5 N m/A。
2. 额定转矩 30 N m 需要 q 轴电流 20 A，即有效值 14.1 A。
3. 3000 rpm 时的反电动势：$$e = \omega\,\psi$$ = 每相 314 V。
4. 穿过气隙的功率：$$1.5\,e\,i_\mathrm{q}$$ = 9.42 kW，$$T\,\omega_\mathrm{m}$$ 给出同样的值。
5. 对照逆变器：极限为 461.9 V，额定点需要 410.2 V，单是反电动势在 4411 rpm 时达到极限。
6. 同样的电流向 d 轴负方向偏转 15°：磁阻转矩 2.4 N m，总转矩 31.4 N m。

以上是用磁链和电感都不变的模型做的计算，不是测量值。

## 动手试试

```sh
python labs/machines-and-drives/md_pm_machine.py
python labs/machines-and-drives/md_pm_machine.py --speed 6000
python labs/machines-and-drives/md_pm_machine.py --angle 30
```

脚本只需要 Python。本课的数值在 `back_emf`、`constants`、`d_axis`、`limits` 和 `against_speed` 各段。

先预测：转速为 6000 rpm、q 轴电流不变时，转矩会怎样？反电动势与逆变器的极限相比又会怎样？

## 自测

1. 一台电机的极对数为 3，永磁体与每相交链的磁链峰值为 0.1 Wb。它的转矩常数是多少？q 轴电流峰值为 10 A 时转矩是多少？
2. 第 1 题的电机以 2000 rpm 旋转。电频率、每相反电动势的峰值和线电压有效值各是多少？
3. 它的逆变器直流母线为 300 V。线性范围内最大的相电压是多少？单是反电动势在什么转速下达到它？
4. 这台电机采用内置式永磁体，d 轴电感 2 mH，q 轴电感 5 mH。d 轴电流为 −4 A、q 轴电流为 8 A 时转矩是多少？如果是表贴式永磁体、两个电感相等，转矩又是多少？
5. 转速为 8000 rpm 时，第 3 题的逆变器停止开关。反电动势的线电压峰值是多少？接着会发生什么？

<details><summary>答案</summary>

1. $$1.5\,p\,\psi$$ = 1.5 × 3 × 0.1 Wb = 0.45 N m/A，所以 10 A 给出 4.5 N m。
2. 转轴的角速度为 209.4 rad/s，所以 $$\omega$$ = 3 × 209.4 rad/s = 628.3 rad/s，即 100 Hz。峰值为 $$\omega\,\psi$$ = 每相 62.8 V，线电压有效值为 62.8 V × √3 / √2 = 77.0 V。
3. 300 V / √3 = 173.2 V。反电动势达到它时 $$\omega$$ = 173.2 V / 0.1 Wb = 1732 rad/s，转轴的角速度为 577.4 rad/s：5513 rpm。
4. 永磁体给出 0.45 N m/A × 8 A = 3.60 N m。磁阻转矩为 1.5 × 3 × (0.002 H − 0.005 H) × (−4 A) × 8 A = 0.43 N m，所以转矩为 4.03 N m。两个电感相等时第二部分为零，转矩为 3.60 N m。
5. $$\omega$$ = 3 × 837.8 rad/s = 2513 rad/s，所以每相峰值为 251.3 V，线电压峰值是它的 √3 倍，为 435.3 V。它高于 300 V 的直流母线：逆变器的二极管导通，电机作为发电机向直流母线馈电。

</details>

## AIPE 中的应用

本课的磁链、极对数和两个电感，就是课程传动系统中永磁同步电机的参数，电压极限则来自讲逆变器的各课。本课不需要任何 AIPE 工具。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- A. E. Fitzgerald, C. Kingsley, S. D. Umans, *Electric Machinery*, 第 6 版, McGraw-Hill, 2003：同步电机和永磁电机各章。
- R. Krishnan, *Permanent Magnet Synchronous and Brushless DC Motor Drives*, CRC Press, 2010：永磁同步电机的结构和模型各章。
- MIT 6.685 — Electric Machines (Fall 2013), https://ocw.mit.edu/courses/6-685-electric-machines-fall-2013/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

本课以[同步电机：与旋转磁场同步的转子](synchronous-machine-field-and-reluctance-torque.zh-CN.md)、[向同一条直流母线多要一点：三次谐波注入与空间矢量调制](../../power-electronics/ac-dc-and-dc-ac/third-harmonic-injection-and-svm.zh-CN.md)和 [dq 坐标系与电流环](../../power-electronics/ac-dc-and-dc-ac/dq-frame-and-current-loop.zh-CN.md)为基础。上一课：[同步电机：与旋转磁场同步的转子](synchronous-machine-field-and-reluctance-torque.zh-CN.md)。下一课：[交流电机的 dq 模型：把电机看成两个直流回路](../drives-and-control/space-vectors-and-machine-dq-equations.zh-CN.md)。
