# 二极管整流：单相与三相

> 模块：`pe.rectifiers` · 整流与功率因数校正，第 1 课 · 难度：本科 · 建议用时：50 分钟 · 实验：`labs/power-electronics/rectifier_diode.py`

多数变换器从电网取电，插头后面的第一级就是二极管整流桥。它是最简单的变换器，对电网却很不友好。

## 学完能做什么

- 求出带电容的单相整流桥和带电感的三相整流桥后面的直流电压及其纹波。
- 描述两者的电网电流，并说出其中的谐波。
- 计算非正弦电流的功率因数。

## 核心图

![两个电路：带电容和负载的单相二极管整流桥，以及带电感和负载的三相二极管整流桥](../../../assets/power-electronics/rectifiers-and-inverters/r2-circuits.zh-CN.svg)

*图 1　本课的两种整流电路：四只二极管带电容，六只二极管带电感。*

二极管两端电压为正时导通。所以在整流桥里，电压最高的那条线接到正输出端，电压最低的那条线接到负输出端。输出是整流后的电网电压，没有任何可以控制的地方。

电网电流是什么样子，取决于整流桥后面接的是什么：是保持电压的电容，还是保持电流的电感。

## 接电容：电流成了脉冲

![一个电网周期内的两幅图：电容电压在每个峰值附近跟随整流后的电源电压，其余时间缓慢下降；电网电流是每个峰值之前一个又窄又高的脉冲](../../../assets/power-electronics/rectifiers-and-inverters/r2-single.zh-CN.svg)

*图 2　带电容和恒功率负载的单相整流桥。在 AIPE 网站上可以改变电容。*

电容充电到电网电压的峰值 $$\hat{V} = \sqrt{2}\,V$$，其中 $$V$$ 是它的有效值。电源电压低于电容电压时，所有二极管都截止，负载使电容放电。功率为 $$P$$ 的负载在电网频率 $$f$$（本课为 50 Hz）的半个周期里使电容电压下降约

$$
\Delta V \approx \frac{P}{2\,f\,C\,\hat{V}}
$$

只有到下一个峰值附近，电源电压才重新高过电容电压。电容要在这段很短的时间里把放掉的电荷全部补回来，所以电流是一个很高的脉冲。

电容越大，纹波越小，脉冲越窄，峰值越高。

## 脉冲对电网意味着什么

![第一到第十五次奇次谐波的八根柱：基波，几乎同样高的三次谐波，然后缓慢下降](../../../assets/power-electronics/rectifiers-and-inverters/r2-harmonics.zh-CN.svg)

*图 3　图 2 中电网电流的谐波。*

周期电流是各次谐波之和，见[周期波形：平均值、有效值与谐波](../../foundations/circuits/periodic-waveforms-average-rms-and-harmonics.zh-CN.md)。电压为正弦时，只有基波传输功率。谐波使有效值增大，也就使每一根导线、每一台变压器发热更多，却不传输任何功率。

功率因数说明电流中有多少是有用的：

$$
\lambda = \frac{P}{V\,I} = \frac{I_1}{I}\,\cos\varphi_1
$$

其中 $$I$$ 是电流的有效值，$$I_1$$ 是其基波的有效值，$$\varphi_1$$ 是基波与电压之间的相位角。

## 接电感：电流成了矩形波

![一个周期内的两幅图：三个相电压及其上方每周期六个波头的直流电压；一条相线的电流：一段正矩形、一段间歇、一段负矩形](../../../assets/power-electronics/rectifiers-and-inverters/r2-three.zh-CN.svg)

*图 4　带电感的三相整流桥，电感使直流电流保持不变。*

三条相线上的六只二极管在每一时刻都把电压最高的相线接到正输出端，把电压最低的相线接到负输出端。输出沿着线电压的峰顶走；线电压有效值为 $$V_{LL}$$ 时，平均值为

$$
V_d = \frac{3\sqrt{2}}{\pi}\,V_{LL}
$$

纹波频率是电网频率的六倍，这里是 300 Hz。整流桥后面接电感时，每条相线在正、负两个方向上各有三分之一周期流过直流电流。这样的矩形波电流不含三次谐波；五次谐波是基波的 20 %，七次谐波是基波的 14 %。

## 三种整流电路的比较

![三根柱：带电容的单相整流桥、带电感的单相整流桥和带电感的三相整流桥的功率因数](../../../assets/power-electronics/rectifiers-and-inverters/r2-factor.zh-CN.svg)

*图 5　三种整流电路的功率因数。*

三相整流桥的矩形波电流与电压同相，有效值也接近正弦。接电容的整流桥的脉冲电流则相差很远。带电感的单相整流桥取用矩形波电流，介于两者之间。

标准限制用电设备可以注入的谐波，功率稍大，只带电容的整流桥就达不到要求。

二极管整流桥的直流电压还被电网电压定死。下一个模块的三相逆变器需要 800 V，高于整流桥从同一电网得到的 540 V。

## 算例

230 V 上的单相整流桥，带 1000 μF 电容和 1 kW 的恒功率负载；400 V 上的三相整流桥，带电感和 10 kW 负载。这些数值是假定的；二极管是理想的，电源没有内阻抗。

1. 单相：电容充电到 325 V，纹波为 28 V。上面的估算式给出的略大，因为放电在半个周期结束之前就停止了。
2. 实验算出，二极管在每半个周期里导通 1.4 ms，电流峰值为 45 A。
3. 电网电流有效值为 9.8 A，而正弦电流只需 4.3 A。功率因数为 0.44。
4. 三相：直流电压平均值为 540 V，直流电流为 18.5 A。
5. 它的功率因数为 0.955。

以上是对理想元件的计算，不是测量值，也不代表任何产品。实际电源的电感会使脉冲变宽、峰值降低。

## 动手试试

```sh
python labs/power-electronics/rectifier_diode.py
python labs/power-electronics/rectifier_diode.py --capacitance 470e-6
python labs/power-electronics/rectifier_diode.py --power 500
```

脚本只需要 Python，不使用任何 AIPE 工具。它核对半个周期内从电源取得的能量等于负载消耗的能量。

先预测：电容是 470 μF 而不是 1000 μF。纹波、电流峰值和功率因数怎样变化？

## 自测

1. 带大电容的单相整流桥接在 120 V 上。电容充电到多高的电压？
2. 它在 60 Hz 下用 1500 μF 的电容给 300 W 负载供电。估算纹波。
3. 某负载从 230 V 取用 500 W，电网电流有效值为 4.0 A。它的功率因数是多少？
4. 带电感的三相整流桥接在 480 V 上。直流电压平均值是多少？
5. 为什么三相整流桥的电网电流不含三次谐波？

<details><summary>答案</summary>

1. 充电到峰值：1.414 × 120 V = 170 V。
2. 300 W/(2 × 60 Hz × 1500 μF × 170 V) = 9.8 V。
3. 500 W/(230 V × 4.0 A) = 0.54。
4. 1.35 × 480 V = 648 V。
5. 三条相线的电流波形相同，彼此错开三分之一周期。它们的三次谐波同相，必须经第四根线流回，而整流桥没有这根线：三个电流在每一时刻之和都为零。

</details>

## AIPE 中的应用

目前没有任何 AIPE 工具计算二极管整流电路。编写本课时阅读了 [AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/tree/v0.6.0) 的 v0.6.0 版，没有运行：它包含双有源桥、三相两电平逆变器和五种 DC-DC 电路的参数计算，没有整流电路。本课的实验不使用任何 AIPE 工具。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- N. Mohan, T. M. Undeland, W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 第 3 版, Wiley, 2003：工频二极管整流电路一章。
- R. W. Erickson, D. Maksimović, *Fundamentals of Power Electronics*, 第 3 版, Springer, 2020：非正弦系统中的功率与谐波、电网换相整流器各章。
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[用 ngspice 做开关仿真](../modelling-and-control/switching-simulation-with-ngspice.zh-CN.md)。下一课：[用 Boost 整流器校正功率因数](power-factor-correction-boost-rectifier.zh-CN.md)。
