# 瞬态热设计

> 模块：`pe.thermal` · 热管理，第 2 课（共 3 课）· 难度：本科 · 建议用时：45 分钟 · 实验：`labs/power-electronics/thermal_transient.py`

热阻链给出的是平均结温。结本身很小，几毫秒内就能跟上损耗的变化，所以它围绕平均值波动，过载时还会明显高出平均值。

## 学完能做什么

- 读懂瞬态热阻抗（下文简称热阻抗）曲线和 Foster 网络。
- 估算周期性损耗下结温的波动。
- 对照结温上限校核过载和零速工况。

## 核心图

![一个 50 Hz 周期内：一个位置的损耗周期性脉动，最高 34 W，结温在 119.0 °C 与 122.6 °C 之间波动，平均值为 120.3 °C](../../../assets/power-electronics/losses-and-thermal/t4-ripple.zh-CN.svg)

*图 1　一个输出周期内一个位置的损耗及其结温。*

## 热阻抗

![双对数坐标上热阻抗随时间的变化：结到壳在十毫秒时为 0.20 K/W，最终为 0.5 K/W；结到环境要持续上升几分钟，到 7.95 K/W](../../../assets/power-electronics/losses-and-thermal/t4-impedance.zh-CN.svg)

*图 2　功率阶跃之后每瓦温升随时间的变化。*

散热路径的每一部分既导热，也储热。因此，在功率阶跃 $$P$$ 之后，结温是逐渐上升的，

$$
\Delta T_j(t) = P\,Z_{th}(t)
$$

热阻抗 $$Z_{th}(t)$$ 最终趋于热阻。对十毫秒的脉冲，结只“看到”结到壳热阻的不到一半，完全看不到散热器。

## 能复现这条曲线的网络

![由四个环节组成的链，每个环节是一个热阻并联一个热容，时间常数从 0.4 ms 到 300 ms](../../../assets/power-electronics/losses-and-thermal/t4-foster.zh-CN.svg)

*图 3　结到壳用四组热阻和时间常数表示。*

数据手册把 $$Z_{th}$$ 画成曲线，或者给出几组热阻 $$R_k$$ 和时间常数 $$\tau_k$$：

$$
Z_{th}(t) = \sum_k R_k\left(1 - e^{-t/\tau_k}\right)
$$

这种 Foster 形式是拟合的结果。各组参数能复现结温，但并不对应器件的各层，网络内部的节点也没有物理意义上的温度。

壳连同绝缘垫，以及散热器，在这里作为更慢的环节接在后面。这是一种近似：它让这些部分从一开始就升温，所以几秒到几分钟内的温升算得偏快。

## 输出频率下的波动

![结温峰峰值随输出频率的变化：0.5 Hz 时 15.4 K，5 Hz 时 8.9 K，50 Hz 时 3.6 K，200 Hz 时 1.8 K](../../../assets/power-electronics/losses-and-thermal/t4-ripple-frequency.zh-CN.svg)

*图 4　损耗相同时结温波动与输出频率的关系。*

在逆变器中，每个位置的损耗每个输出周期脉动一次，如图 1 所示。网络中快的环节跟得上这个脉动，慢的环节只感受到平均值。输出频率越低，跟得上的环节越多，波动就越大。

波动要算两笔账。温度上限针对的是它的峰值，而不是平均值。它的幅值重复千百万次，会使键合线和焊层疲劳老化，幅值越大越严重。

## 零速

![电流停在最不利角度时六只器件的损耗：一只损耗 23.2 W，其余在 3.7 W 到 14.6 W 之间，而正常旋转时每只为 10.1 W](../../../assets/power-electronics/losses-and-thermal/t4-standstill.zh-CN.svg)

*图 5　零速时六只器件的损耗，电流停在使其中一只负担最重的角度。*

电机驱动装置在零速下保持转矩时，电流不再变化，输出电压几乎为零。此时有一只器件一直承受峰值电流，周期内的平均作用消失了。散热器感受到的总损耗几乎不变，所以多出来的温升落在这一只器件自身的热阻上。

电机驱动装置在低输出频率下要降额，原因就在这里；在本设计中，设计裕量足以应对。

## 过载

![125% 过载期间结温的平均值和峰值随时间的变化（对数时间轴）：10 s 后峰值为 129.6 °C，159 s 后峰值到达 150 °C 的设计上限](../../../assets/power-electronics/losses-and-thermal/t4-overload.zh-CN.svg)

*图 6　负载从额定值阶跃到 125 % 之后的结温。*

短时过载相当于在稳态之上叠加一个损耗阶跃。多出的损耗 $$\Delta P$$ 使结温升高

$$
\Delta T_j(t) = \Delta P\,Z_{th(j-a)}(t)
$$

其中到环境的热阻抗包含散热器，并且散热器由它上面的全部器件共同加热。散热器的时间常数以分钟计，为过载赢得了时间：长期持续会过热的过载，可以允许持续若干秒。

## 算例

10 kW 逆变器的一个开关位置，散热路径与上一课相同，损耗按 150 °C 取值。Foster 参数以及壳到散热器环节（2 s）和散热器（150 s）的时间常数均为**假设值**。

1. 一个周期内的损耗，分成 144 段：平均 10.105 W，峰值 34.0 W。
2. 结到壳的热阻抗：1 ms 后 0.069 K/W，10 ms 后 0.203 K/W，100 ms 后 0.396 K/W，最终 0.5 K/W。
3. 50 Hz 时，结温在 118.98 °C 与 122.62 °C 之间波动，峰峰值 3.65 K，平均值为 120.34 °C。
4. 5 Hz 时，损耗波形不变，波动为 8.9 K，峰值 126.1 °C。0.5 Hz 时为 15.4 K 和 130.8 °C。
5. 零速，桥臂的两只器件各导通一半时间：负担最重的那只器件损耗 23.2 W，是平均值的 2.3 倍；散热器带走 61.1 W。这只器件的结温达到 130.8 °C，比旋转时的平均结温高 10.5 K。零速下负载到 112 % 就会到达设计上限。
6. 125 % 过载持续 10 s：每只器件多损耗 4.82 W。平均结温在 1 s 后升高 3.1 K，10 s 后升高 5.8 K，达到 126.2 °C；波动的峰值还要高 3.4 K，为 129.6 °C。峰值在 159 s 后越过设计上限，平均值在 209 s 后越过。过载若一直持续，平均值将达到 158.6 °C；按温度修正损耗后还会更高。

以上是采用假设参数的模型计算结果，不是测量值。这里的损耗没有随温度修正。

## 动手试试

```sh
python labs/power-electronics/thermal_transient.py
python labs/power-electronics/thermal_transient.py --f-out 5
python labs/power-electronics/thermal_transient.py --overload-time 60
```

脚本只需要 Python；如果安装了可选的 AIPE 工具，它还会把自己算出的波动与工具的结果相比较。先预测：过载 60 s 而不是 10 s，温升是六倍吗？

## 自测

1. 一只器件在 10 ms 时的热阻抗为 0.15 K/W。一个 200 W 的单脉冲持续 10 ms，起始结温 80 °C。脉冲结束时结温是多少？
2. 一个 Foster 网络只有一组参数：0.4 K/W、50 ms。50 ms 后它的热阻抗是多少？
3. 损耗不变，输出频率从 50 Hz 降到 2 Hz。结温的平均值和峰值怎么变？
4. 零速时有一只器件的结温高得多，散热器却几乎没有升温。为什么？
5. 一个散热器的热阻为 1.0 K/W，时间常数 200 s。损耗阶跃增加 50 W，20 s 后它升温多少？

<details><summary>答案</summary>

1. 80 °C + 200 W × 0.15 K/W = 110 °C。
2. 0.4 K/W × (1 − 1/e) = 0.25 K/W。
3. 平均值不变，因为平均损耗相同。峰值升高，因为网络中更慢的环节现在也跟得上脉动了。
4. 六只器件的损耗之和与输出旋转时差不多。变的只是损耗在器件之间的分配，而散热器感受到的是总和。
5. 50 W × 1.0 K/W × (1 − e^(−0.1)) = 4.8 K。

</details>

## AIPE 中的应用

[AIPE Thermal Design](https://github.com/AIPE-Labs/AIPE-Thermal-Design/blob/v0.3.2/docs/models.md) 可以由损耗曲线和 Foster 或 Cauer 热阻抗计算一个重复周期内的结温波动。安装该工具后，实验把同样的损耗曲线和网络交给它，并同时打印两个结果；结相对于壳的波动在舍入误差范围内一致。

零速工况和过载阶跃只由本实验计算，没有与工具比较过。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- N. Mohan, T. M. Undeland, W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 第 3 版, Wiley, 2003：元件温度控制一章中的瞬态热阻抗。
- J. G. Kassakian, D. J. Perreault, G. C. Verghese, M. F. Schlecht, *Principles of Power Electronics*, 第 2 版, Cambridge University Press, 2023：热建模与散热一章。
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[热网络与散热器选型](thermal-networks-and-heatsink-selection.zh-CN.md)。下一课：[电热迭代](electro-thermal-iteration.zh-CN.md)。
