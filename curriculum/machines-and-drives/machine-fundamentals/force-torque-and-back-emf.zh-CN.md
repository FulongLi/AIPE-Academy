# 力、转矩与反电动势：磁场中的一个线圈

> 模块：`md.electromechanics` · 机电能量转换，第 1 课 · 难度：本科 · 建议用时：45 分钟 · 实验：`labs/machines-and-drives/md_force_torque.py`

每一台电机都同时做两件事：使磁场中的载流导体受力，并在穿过磁场运动的导体中感应出电压。这一课用一个线圈说明，这两件事是同一个性质的两个侧面，所以同一台电机既能当电动机，也能当发电机。

## 学完能做什么

- 计算导体受到的力、线圈的转矩和线圈中感应的电压，并说明转矩常数和反电动势常数是同一个数。
- 根据功率的方向区分电动机和发电机。
- 计算电感随角度变化时产生的转矩。

## 核心图

![一幅电路图：直流电源给直流电机的电枢供电，电机画成带两个电刷的圆；转轴把电机与代表负载的方框连在一起。两行文字给出电气侧的功率（反电动势乘以电流）和机械侧的功率（转矩乘以角速度），两者相等](../../../assets/machines-and-drives/machine-fundamentals/md01-machine.zh-CN.svg)

*图 1　课程传动系统的直流电机：每安培 2.4 N m，每弧度每秒 2.4 V。*

这台电机是课程传动系统中的直流电机，本课程的每一课都用这套设计来计算（`labs/machines-and-drives/drive_design.py`）。它的全部参数都是有代表性的假设值，不对应任何产品。

## 磁场中的电流受到侧向的力

![沿转轴方向看的示意图：左侧为北极，右侧为南极，中间是圆形转子，一个线圈横跨转子并与磁场成一个角度。电流流向读者的一边受力向上，电流流离读者的一边受力向下](../../../assets/machines-and-drives/machine-fundamentals/md01-force.zh-CN.svg)

*图 2　两个磁极之间的一个线圈，沿转轴方向看。*

长度为 $$l$$（m）的导体通有电流 $$i$$（A），横穿磁通密度为 $$B$$（T）的磁场时，受到的力是 $$B\,i\,l$$（N），方向与两者都垂直。$$N$$ 匝线圈的一边就是 $$N$$ 根这样的导体，所以它受到的力是 $$F = N B\,i\,l$$。线圈两边的电流方向相反，所以两个力组成一对，使线圈转动。

线圈绕在半径为 $$r$$（m）的转子上，线圈平面与磁场方向的夹角为 $$\theta$$ 时，转矩 $$T$$（N m）为

$$
T = 2\,N B\,l\,r\,\cos\theta \cdot i
$$

$$
{} = K\cos\theta \cdot i
$$

$$K = 2NBlr$$ 是线圈磁链的最大值，单位 Wb：匝数乘以磁通密度，再乘以线圈的面积 $$2rl$$。

## 转动的线圈中感应出电压

![线圈转一圈内的两条曲线：线圈的磁链是正弦，线圈平面顺着磁场方向时为零；它的斜率是余弦，磁链为零处最大](../../../assets/machines-and-drives/machine-fundamentals/md01-linkage.zh-CN.svg)

*图 3　线圈的磁链及其斜率随角度的变化。*

线圈的磁链为 $$\lambda = K\sin\theta$$。线圈以角速度 $$\omega$$（rad/s）转动时，由法拉第定律得到线圈两端的电压 $$e$$（V）：

$$
e = \frac{d\lambda}{dt} = K\cos\theta \cdot \omega
$$

式中的 $$K\cos\theta$$ 就是转矩公式里的那个因子。单位电流的转矩（N m/A）和单位角速度的电压（V s/rad）是同一个数，所以在任何角度都有 $$e\,i = T\,\omega$$。在电动机里，$$e$$ 与驱动电流的电压方向相反，因此叫作反电动势。

## 换向器使转矩保持同一方向

![两个磁极之间线圈的示意图和两边受到的力，几行文字给出该角度下的转矩和电压，还有一圈内的曲线：单个线圈的常数是余弦，有半圈为负；有换向器时，负的半圈被向上翻折](../../../assets/machines-and-drives/machine-fundamentals/md01-angle.zh-CN.svg)

*图 4　一个线圈随角度的变化，电流 16 A，角速度 156.7 rad/s。在 AIPE 网站上可以改变角度。*

只有线圈本身时，它半圈向前推，另半圈向后推。换向器是装在转轴上的一圈换向片，固定的电刷在上面滑动：每当 $$\cos\theta$$ 变号，它就把线圈的接法反过来。于是转矩方向不变，电刷上的电压也只有一种极性。

一个线圈的转矩仍然脉动：它的常数峰值为 3.77 N m/A，一圈内的平均值为 2.4 N m/A。实际的电枢有许多线圈，沿转子圆周分布。有 16 个线圈时，它们的和只在平均值的 0.5 % 范围内变化，于是用一个常数 $$k$$ 就能描述整台电机：

$$
T = k\,i, \qquad e = k\,\omega
$$

## 电动机还是发电机：看功率的流向

![一条过原点的直线：转速不变时，穿过气隙的功率随电枢电流的变化。电流为正时转矩为正，功率送往转轴，是电动机；电流为负时转矩为负，功率来自转轴，是发电机](../../../assets/machines-and-drives/machine-fundamentals/md01-power.zh-CN.svg)

*图 5　转速不变时，穿过气隙的功率随电枢电流的变化。*

规定电流从反电动势的正端流入为正。这样 $$e\,i$$ 就是离开电气侧的功率，它以 $$T\,\omega$$ 的形式到达转轴。这个功率为正时，电机是电动机。

转速不变而把电流反向，转矩也随之反向。这时转矩阻碍转动，功率从转轴流向端子：电机成了发电机。电机内部什么都不用改接。

## 没有永磁体也有转矩：磁阻转矩

![转子在一个方向比另一个方向长，图为它转半圈内的两条曲线：转子长轴与线圈轴线一致时线圈电感最大，再转四分之一圈时最小；转矩在这两个位置为零，在两者正中间最大](../../../assets/machines-and-drives/machine-fundamentals/md01-reluctance.zh-CN.svg)

*图 6　电感随转子角度变化的线圈。*

线圈还能转动一块既不通电流、也没有永磁体的铁。如果转子在一个方向比另一个方向长，线圈的电感 $$L$$（H）就随转子长轴与线圈轴线的夹角 $$\theta$$ 变化。线圈储存的能量是 $$\tfrac12 L\,i^2$$，电流恒定时，转子被拉向能使电感增大的方向，转矩为

$$
T = \tfrac12\, i^2\,\frac{dL}{d\theta}
$$

不论电流的方向如何，它都把转子拉向电感最大的位置。电感在 6 mH 和 10 mH 之间变化、电流为 20 A 时，转矩的峰值为 0.8 N m，出现在偏离该位置 45° 处。这就是磁阻转矩。

## 算例

课程传动系统的直流电机；所有数值均为假设值。

1. 常数：$$k$$ = 2.4 V s/rad，也就是 2.4 N m/A。
2. 额定电流 16 A 时的转矩：$$T = k\,i$$ = 38.4 N m。
3. 额定转速 156.7 rad/s（即 1496 rpm）时的反电动势：$$e = k\,\omega$$ = 376 V。
4. 功率：$$e\,i$$ = 6.0 kW 离开电气侧，$$T\,\omega$$ = 6.0 kW 到达转轴。
5. 平均值相同的单个线圈，峰值为 3.77 N m/A。在 30° 时它给出 52.2 N m 和 511 V。
6. 发电机：转速不变而电流为 −16 A 时，转矩为 −38.4 N m，同样大小的功率反向流回。

以上是对无损耗理想电机的计算，不是测量值：这些是气隙两侧的功率。

## 动手试试

```sh
python labs/machines-and-drives/md_force_torque.py
python labs/machines-and-drives/md_force_torque.py --current -16
python labs/machines-and-drives/md_force_torque.py --angle 60
```

脚本只需要 Python。本课的数值在 `machine`、`coil`、`coils` 和 `reluctance` 各段。

先预测：转速减半而电流不变时，转矩、反电动势和功率各会怎样变化？

## 自测

1. 一根 0.2 m 长的导体通有 30 A 电流，横穿 0.8 T 的磁场。它受到多大的力？
2. 一个 50 匝的线圈绕在半径 0.05 m、长 0.2 m 的转子上，磁场为 0.8 T。线圈电流为 5 A，线圈平面顺着磁场方向。转矩是多少？
3. 第 2 题的线圈以 100 rad/s 转动。在该位置线圈中感应的电压是多少？再转过 60° 后是多少？
4. 一台电机的常数为 0.5 V s/rad，转速为 200 rad/s。以从反电动势的正端流入为正方向，电流为 −10 A。转矩和功率各是多少？它是电动机还是发电机？
5. 某线圈的电感为 35 mH + 15 mH × cos 2θ，电流为 4 A。转子受到的最大转矩是多少？在哪些角度转矩为零？

<details><summary>答案</summary>

1. 一根导体：$$B\,i\,l$$ = 0.8 T × 30 A × 0.2 m = 4.8 N。
2. $$K = 2NBlr$$ = 2 × 50 × 0.8 T × 0.2 m × 0.05 m = 0.8 Wb。线圈平面顺着磁场时 $$\cos\theta$$ = 1，所以 $$T$$ = 0.8 Wb × 5 A = 4 N m。
3. $$e = K\omega\cos\theta$$ = 0.8 Wb × 100 rad/s = 80 V；再转 60° 后为 80 V × cos 60° = 40 V。
4. $$e$$ = 0.5 V s/rad × 200 rad/s = 100 V，$$T$$ = 0.5 N m/A × (−10 A) = −5 N m。功率 $$e\,i$$ = −1000 W 为负：电机是发电机，向端子送出 1 kW。
5. $$dL/d\theta$$ = −30 mH × sin 2θ，所以 $$T$$ = ½ × (4 A)² × (−0.03 H) × sin 2θ = −0.24 N m × sin 2θ。45° 时转矩为 −0.24 N m，135° 时为 +0.24 N m：符号相反，但都把转子拉向最近的电感最大位置（0° 或 180°）。在 0° 和 90° 处转矩为零。

</details>

## AIPE 中的应用

本课的常数就是课程传动系统中直流电机的电机常数，本课程所有讲传动的课都从 $$T = k\,i$$ 和 $$e = k\,\omega$$ 出发。[损耗、效率与额定值](losses-efficiency-and-ratings-of-machines.zh-CN.md)一课补上端子与转轴之间损失的部分。本课不需要任何 AIPE 工具。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- A. E. Fitzgerald, C. Kingsley, S. D. Umans, *Electric Machinery*, 第 6 版, McGraw-Hill, 2003：机电能量转换原理和旋转电机基础各章。
- N. Mohan, *Electric Machines and Drives: A First Course*, Wiley, 2012：机电能量转换基本原理各章。
- MIT 6.685 — Electric Machines (Fall 2013), https://ocw.mit.edu/courses/6-685-electric-machines-fall-2013/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

本课以[电场、磁场、磁通与电磁感应](../../foundations/electromagnetism/fields-flux-and-induction.zh-CN.md)和[磁路、电感与饱和](../../foundations/electromagnetism/magnetic-circuits-and-inductance.zh-CN.md)为基础。下一课：[损耗、效率与额定值：铭牌承诺了什么](losses-efficiency-and-ratings-of-machines.zh-CN.md)。
