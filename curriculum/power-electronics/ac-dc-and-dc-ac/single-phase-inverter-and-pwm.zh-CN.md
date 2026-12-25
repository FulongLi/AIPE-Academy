# 单相半桥与全桥逆变器

> 模块：`pe.inverters` · 逆变器与滤波器，第 1 课 · 难度：本科 · 建议用时：45 分钟 · 实验：`labs/power-electronics/single_phase_inverter.py`

三相逆变桥的一个桥臂本身就是一台逆变器。在同一条直流母线上再加一个桥臂，只要开关方式得当，就能得到更好的逆变器。

## 学完能做什么

- 说出半桥和全桥能输出什么，以及它们的开关要阻断多高的电压。
- 解释全桥的双极性 PWM 和单极性 PWM。
- 比较两者的频谱，以及它们在同一只电感中引起的纹波电流。

## 核心图

![两个电路：由一个桥臂和分裂直流母线组成的半桥，以及同一直流母线上两个桥臂组成的全桥，负载都串联一只电感](../../../assets/power-electronics/rectifiers-and-inverters/v2-bridges.zh-CN.svg)

*图 1　半桥和全桥，负载都串联一只电感。*

半桥只有一个桥臂：它的输出是直流母线的顶端或底端，相对于母线中点来量。母线电压为 $$V_{dc}$$ 时，输出就是它的一半，或正或负。全桥把负载接在两个桥臂之间，于是负载两端可以得到正向或反向的整个母线电压；两个桥臂的输出接到母线的同一端时，输出为零。

输出电压相同时，全桥所需的母线电压是半桥的一半，开关要阻断的电压也是一半。

## 双极性与单极性 PWM

![四个载波周期内的三幅图：三角载波与调制波及其反相；双极性输出，每个载波周期在正负之间跳一次；单极性输出，每个载波周期在零和正之间有两个脉冲](../../../assets/power-electronics/rectifiers-and-inverters/v2-waveforms.zh-CN.svg)

*图 2　调制波峰值附近的调制波、载波和全桥输出电压。*

每个桥臂都靠调制波与三角载波的比较来开关，做法见[正弦脉宽调制（SPWM）](sine-triangle-pwm.zh-CN.md)。采用双极性 PWM 时，第二个桥臂的动作与第一个相反，输出在 $$+V_{dc}$$ 和 $$-V_{dc}$$ 之间跳变。采用单极性 PWM 时，第二个桥臂用同一个载波跟随反相的调制波。

于是两个桥臂在不同的时刻开关。在两次开关之间，两个桥臂的输出接到母线的同一端，输出为零。两种方式下基波的峰值都是

$$
\hat{V}_1 = M\,V_{dc}
$$

其中 $$M$$ 是调制比。单个桥臂相对于母线中点只给出 $$M\,V_{dc}/2$$，全桥取的是两个桥臂之差。

## 谐波去了哪里

![两幅线谱：双极性 PWM 在开关频率处有一条高谱线，其整数倍处还有几组；单极性 PWM 在开关频率处什么也没有，第一组较小，位于两倍开关频率处](../../../assets/power-electronics/rectifiers-and-inverters/v2-spectra.zh-CN.svg)

*图 3　双极性和单极性 PWM 下输出电压的谐波。*

采用双极性 PWM 时，输出是一个桥臂电压的两倍，谐波聚在开关频率附近。采用单极性 PWM 时，两个桥臂共有的谐波在相减时抵消。开关频率附近的谐波就在其中。

剩下的第一组谐波位于两倍开关频率处，而没有任何一只开关比原来动作得更快。

## 电感中的纹波

![纹波电流随调制比变化的两条曲线：双极性 PWM 的一条很高、几乎水平，单极性 PWM 的一条低得多，各有一个标记点](../../../assets/power-electronics/rectifiers-and-inverters/v2-ripple.zh-CN.svg)

*图 4　电感中纹波电流的最大峰峰值。在 AIPE 网站上可以改变调制比。*

电感 $$L$$ 把频率为 $$f_n$$、峰值为 $$\hat{V}_n$$ 的电压谐波变成电流

$$
\hat{I}_n = \frac{\hat{V}_n}{2\pi\,f_n\,L}
$$

所有谐波合起来形成纹波：双极性 PWM 时，它的峰峰值最大为 $$V_{dc}/(2\,L\,f_{sw})$$；单极性 PWM 时，只要 $$M$$ 大于一半，最大为 $$V_{dc}/(8\,L\,f_{sw})$$。单极性 PWM 两头得利：电压台阶矮一半，出现的次数多一倍。

代价在于两个输出端的平均电位，相对于直流母线来量。双极性 PWM 使它保持不动，因为两个输出端总是接在母线相反的两端。单极性 PWM 使它以开关频率跳变；直流侧对地电容很大的场合，这一点就要紧了。

## 开关承受什么

![半桥、双极性全桥和单极性全桥的三组柱：开关的阻断电压和输出电压的台阶](../../../assets/power-electronics/rectifiers-and-inverters/v2-compare.zh-CN.svg)

*图 5　得到同样输出的三种做法：阻断电压和输出台阶。*

桥臂上的每只开关都要阻断该桥臂的母线电压。所以半桥需要能承受整个母线电压的开关，还需要带中点的母线，它的两只电容要流过负载电流。全桥用两倍数量的开关，每只承受一半的电压。

## 算例

400 V 母线上的全桥输出 50 Hz、有效值 231 V 的电压，开关频率为 10.05 kHz。这就是前面各课三相逆变器的相电压，电感也是那几课的 2.5 mH。这些数值是假定的；开关是理想的，没有死区。

1. 调制比：0.82，对应峰值 327 V 的基波。三相各课需要的调制比略高，因为那里逆变桥还要提供电感上的电压。
2. 双极性 PWM：输出每次跳 800 V，最大谐波为 320 V。
3. 单极性 PWM：最大谐波为 122 V，成对出现在 20.05 kHz 和 20.15 kHz。
4. 纹波电流峰峰值：双极性 PWM 为 7.96 A，单极性 PWM 为 1.99 A。

以上是对理想开关的计算，不是测量值，也不代表任何产品。

## 动手试试

```sh
python labs/power-electronics/single_phase_inverter.py
python labs/power-electronics/single_phase_inverter.py --pulses 51
python labs/power-electronics/single_phase_inverter.py --v-out 150
```

脚本只需要 Python，不使用任何 AIPE 工具。它求出每一个开关时刻，并用含贝塞尔函数的闭式表达式核对载波谐波。

先预测：每个输出周期有 51 个载波周期，而不是 201 个。单极性 PWM 的第一组谐波现在在哪里？纹波电流怎样变化？

## 自测

1. 全桥接在 350 V 的母线上。用这种调制，它能输出的正弦电压有效值最大是多少？
2. 半桥要得到同样的输出，需要多高的母线电压？
3. 全桥以 16 kHz 开关，采用单极性 PWM。它的第一组谐波在什么频率附近？
4. 峰值 100 V、32 kHz 的谐波加在 1 mH 的电感上。它引起多大的电流？
5. 为什么采用单极性 PWM 时，开关频率附近的谐波消失了？

<details><summary>答案</summary>

1. 调制比为 1 时，峰值等于母线电压：350 V/1.414 = 247 V。
2. 两倍：700 V。
3. 在两倍开关频率附近：32 kHz。
4. 100 V/(6.283 × 32 kHz × 1 mH) = 0.50 A（峰值）。
5. 两个桥臂用同一个载波，调制波大小相等、方向相反。开关频率附近的谐波在两个桥臂里是一样的，而输出是两个桥臂电压之差，所以它们相互抵消。

</details>

## AIPE 中的应用

[AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/three-phase-inverter.md) 为采用正弦脉宽调制的三相两电平逆变器建了模型，前面几课逆变器的实验都与它作了比较。v0.6.0 版没有单相桥，也没有单极性 PWM；编写本课时阅读了这个版本，没有运行。本课实验的开关时刻取自与那几课相同的公共代码，不使用任何 AIPE 工具。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- N. Mohan, T. M. Undeland, W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 第 3 版, Wiley, 2003：开关型 DC-AC 逆变器一章。
- D. G. Holmes, T. A. Lipo, *Pulse Width Modulation for Power Converters: Principles and Practice*, Wiley-IEEE Press, 2003：单相桥的调制。
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[开关和直流母线承受什么](inverter-device-and-dc-link-currents.zh-CN.md)。下一课：[输出滤波器：L、LC 与 LCL](output-filters-l-lc-lcl.zh-CN.md)。
