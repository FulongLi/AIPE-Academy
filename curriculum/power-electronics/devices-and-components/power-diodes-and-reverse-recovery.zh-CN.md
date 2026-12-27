# 功率二极管与反向恢复

> 模块：`pe.devices` · 功率半导体器件，第 4 课 · 难度：本科 · 建议用时：45 分钟 · 实验：`labs/power-electronics/diode_recovery.py`

刚导通过的二极管不会立刻阻断。在几十纳秒内它会反向导电，而为此付出代价的是桥臂另一侧的开关。

## 学完能做什么

- 由反向恢复电荷和电流的换流速率求出反向恢复电流的峰值和恢复时间。
- 估算对侧开关增加的开通能量和峰值电流，以及恢复结束时的电压尖峰。
- 比较 PiN 二极管、肖特基二极管和 MOSFET 体二极管作为续流二极管时的表现。

## 核心图

![二极管电流从负载电流沿直线下降，过零后到达负的峰值，再回到零；零线以下的三角形画了阴影](../../../assets/power-electronics/devices-inside/d4-recovery.zh-CN.svg)

*图 1　下方开关开通时硅 PiN 二极管的电流，阴影部分是反向恢复电荷；$$t_a$$ 和 $$t_b$$ 是恢复时间的两段。*

PiN 二极管导通时，中间那一层里存着一团电荷。这些电荷必须先被抽走，结才能承受电压。在此之前二极管反向导电：零线以下的电荷就是反向恢复电荷 $$Q_{rr}$$。

## 代价由对侧开关承担

![开关电流的两条曲线：虚线升到负载电流后保持不变，实线冲过负载电流到达一个峰值，再回落到负载电流](../../../assets/power-electronics/devices-inside/d4-switch.zh-CN.svg)

*图 2　电流上升率为 1.0 kA/μs 时正在开通的开关的电流；算例采用 1.69 kA/μs。在 AIPE 网站上可以改变电流上升率。*

在一个桥臂里，二极管让出的电流就是开关接过去的电流，换流速率 $$di/dt$$ 由栅极驱动决定。反向恢复电流以同样的速率在时间 $$t_a$$ 内升到峰值 $$I_{rm}$$，再用 $$t_b$$ 回到零。定义软度 $$S = t_b/t_a$$，这个三角形满足

$$
Q_{rr} = \tfrac12\,I_{rm}\,(t_a + t_b)
$$

$$
\Rightarrow\quad I_{rm} = \sqrt{\frac{2\,Q_{rr}\,di/dt}{1 + S}}
$$

开关要同时承载负载电流和这个峰值。开通越快，峰值越高、持续越短。

## 电荷按全电压付出能量

![三根堆叠柱：每根底部是相同的开通能量，肖特基二极管没有增加，体二极管增加一小段，PiN 二极管增加一大段](../../../assets/power-electronics/devices-inside/d4-energy.zh-CN.svg)

*图 3　对着三种假设的二极管开通一次的能量。*

在 $$t_a$$ 期间二极管仍在导通，开关承受着全部直流母线电压 $$V_{dc}$$，同时承载负载电流 $$I$$ 和反向恢复电流。所以反向恢复电荷是在全电压下流过的，负载电流处于全电压下的时间也比没有反向恢复时更长：

$$
\Delta E_{on} \approx V_{dc}\,\bigl(Q_{rr} + I\,t_a\bigr)
$$

这部分能量大多耗在开关里；二极管自身只承担其中的 $$V_{dc}\,I_{rm}\,t_b/6$$。数据手册把这一小部分列为二极管的反向恢复能量，其余部分包含在开关的开通能量里。

## 软恢复与硬恢复

![面积相同的三个反向恢复电流三角形：一个很深、结束得很突然，一个居中，一个较浅、回零缓慢](../../../assets/power-electronics/devices-inside/d4-snap.zh-CN.svg)

*图 4　同样的反向恢复电荷，三种软度。*

存储电荷抽完后，反向恢复电流回落到零。它流经桥臂的换流回路，回路电感 $$L_\sigma$$ 对电流的下降作出反应，在二极管两端、直流母线电压之上叠加一个电压：

$$
\Delta v = L_\sigma\,\frac{I_{rm}}{t_b}
$$

硬恢复的二极管 $$t_b$$ 很短，尖峰大，还会激起振荡。软恢复的二极管把同样的电荷分摊到较长的回零过程里。

## 三种二极管

![正向电压随电流变化的三条直线：在负载电流下 PiN 和肖特基二极管靠得很近，都低于 2 V，体二极管则明显高于 3 V](../../../assets/power-electronics/devices-inside/d4-forward.zh-CN.svg)

*图 5　三种假设二极管的正向电压。*

硅 PiN 二极管靠存储电荷获得较低的正向压降，而这些电荷正是它的反向恢复电荷。碳化硅肖特基二极管只靠多数载流子导电：它不存储电荷，关断时只需给自身的电容充电，这一小份电荷算在开通能量的容性部分里。碳化硅 MOSFET 的体二极管存储的电荷很少，但压降大得多，所以只在死区时间里承载电流，随后沟道开通。

硅 MOSFET 的体二极管存储的电荷多得多，硬开关桥臂里要避免用它续流。

## 算例

前几课逆变器的一个桥臂：800 V，负载电流 22.7 A，采用电路模型的开通过程，电流上升率为 1.69 kA/μs。续流二极管是硅 PiN 二极管，反向恢复电荷 1.5 μC。二极管的所有参数都是假设的，不代表任何产品。

1. 软度取 0.5 时，反向恢复电流峰值为 58.1 A，在二极管电流过零后 34 ns 达到。
2. 开关的峰值电流：22.7 A + 58.1 A = 80.8 A。
3. 这次换流的能量：800 V × (1.5 μC + 22.7 A × 34 ns) = 1.82 mJ。没有反向恢复时，同样的开通只需 0.61 mJ。
4. 恢复结束时的尖峰：二极管两端在直流母线电压之上叠加 68 V。
5. 在相电流的一个周期内平均，反向恢复使一个开关位置增加约 5.6 W，而没有它时的开关损耗约为 2.8 W。
6. 换成 MOSFET 的体二极管，这次换流的能量为 0.32 mJ。换成肖特基二极管则没有反向恢复；给它的电容充电需要 0.06 mJ。

以上是采用直线波形和假设电荷的模型结果，不是测量值。实际二极管的反向恢复电荷本身会随电流上升率、电流和温度增大。

## 动手试试

```sh
python labs/power-electronics/diode_recovery.py
python labs/power-electronics/diode_recovery.py --di-dt 5e8
python labs/power-electronics/diode_recovery.py --softness 0.2
```

脚本只需要 Python，不使用任何 AIPE 工具。桥臂、开通过程和没有反向恢复时的损耗取自器件和损耗各课的实验；脚本还检查三角形的面积等于电荷、各部分能量加起来等于总能量。

先预测：把开通放慢到 0.5 kA/μs。开关电流的峰值会降低吗？这次换流的能量也跟着降低吗？

## 自测

1. 一只二极管的反向恢复电荷为 0.5 μC，软度为 1，换流速率为 400 A/μs。反向恢复电流的峰值是多少？
2. 过零后多久达到这个峰值？
3. 桥臂工作在 400 V，负载电流 10 A。这次换流的能量是多少？
4. 桥臂的开关频率为 20 kHz，每次开通都消耗这么多能量。对应的功率是多少？
5. 放慢开通可以降低峰值电流。为什么它不能降低这次换流的能量？

<details><summary>答案</summary>

1. $$\sqrt{2 \times 0.5\ \mathrm{\mu C} \times 400\ \mathrm{A/\mu s}/2}$$ = 14.1 A。
2. $$t_a$$ = 14.1 A/(400 A/μs) = 35 ns。
3. 400 V × (0.5 μC + 10 A × 35 ns) = 0.34 mJ。
4. 0.34 mJ × 20 kHz = 6.8 W。
5. 无论抽走得多快，电荷 $$Q_{rr}$$ 都是在全电压下流过的。开通放慢后 $$t_a$$ 变长，负载电流处于全电压下的时间更长，这一部分能量反而增大。

</details>

## AIPE 中的应用

[AIPE Semiconductor Database](https://github.com/AIPE-Labs/AIPE-Semiconductor-Database/blob/v3.6.0/docs/loss-evaluation.md) 可以计算已收录器件的导通损耗和开关损耗。它在该标签下的文档说明：反向恢复没有计算，因为器件记录里没有反向恢复能量；这些换流事件会被计数，并作为缺口报告出来。目前没有哪个 AIPE 工具计算反向恢复损耗，所以本课的实验不依赖任何 AIPE 工具。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- N. Mohan, T. M. Undeland, W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 第 3 版, Wiley, 2003：功率二极管及其开关特性。
- B. J. Baliga, *Fundamentals of Power Semiconductor Devices*, 第 2 版, Springer, 2019：PiN 整流器和肖特基整流器。
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[MOSFET 与 IGBT 的导通和开关行为](conduction-and-switching-behaviour.zh-CN.md)。下一课：[功率 MOSFET 与 IGBT 的内部结构](mosfet-and-igbt-structure.zh-CN.md)。
