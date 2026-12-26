# 功率变换器中的电容

> 模块：`pe.passives` · 无源与磁性元件，第 1 课 · 难度：本科 · 建议用时：45 分钟 · 实验：`labs/power-electronics/capacitor_selection.py`

在平衡关系里，电容只是一个数：电容量。到了电路板上，它还有电阻、电感、温度和寿命，而选哪只电容，通常由这些来决定。

## 学完能做什么

- 读懂电容的阻抗曲线，说出它在开关频率下相当于什么元件。
- 计算带串联电阻时的纹波电压、纹波电流引起的损耗和芯包温度。
- 按输出滤波和直流母线两种用途校核一只电容：纹波电流、寿命和电压。

## 核心图

![双对数坐标上的平底 V 形：阻抗随频率下降，在开关频率附近保持平坦，约一兆赫以上重新上升](../../../assets/power-electronics/dc-dc-steady-state/k1-impedance.zh-CN.svg)

*图 1　带串联电阻和串联电感的电容的阻抗。*

每只电容的箔、电解液和引线里都有等效串联电阻（ESR），它的几何形状还带来等效串联电感（ESL）。频率低于 $$1/(2\pi\,ESR\,C)$$ 时，起主导作用的是电容量。高于它，这只元件就是一只阻值为 ESR 的电阻；频率再高，电感开始起主导作用。

串联电阻很小的电容没有这一段平坦区：它从电容经过一个尖锐的谐振点直接过渡到电感。

## 纹波电压的两个部分

![两个周期内的三条曲线：电荷引起的平滑小波形、串联电阻引起的较大三角波，以及用粗线画出的两者之和，几乎与三角波重合](../../../assets/power-electronics/dc-dc-steady-state/k1-ripple.zh-CN.svg)

*图 2　串联电阻为 60 mΩ 时输出电容的纹波电压。在 AIPE 网站上可以改变串联电阻。*

开关单元的输出电容承载电感纹波 $$\Delta i_L$$ 这个三角波。和第一课一样，电荷使电压变化 $$\Delta i_L/(8 f C)$$，其中 $$f$$ 是开关频率。同一个电流流过串联电阻，又叠加一个三角波：

$$
\Delta v_{ESR} = ESR\,\Delta i_L
$$

这两部分不在同一时刻达到峰值：电荷部分在电流过零时最大，电阻部分在电流峰值时最大。一旦电阻部分达到另一部分的两倍左右，纹波就只由它决定。这时再加大电容量没有用，降低串联电阻才有用。

## 纹波电流：哪只电容负担重

![上面是直流母线电容的电流：在约 +1.25 A 和 −1.25 A 之间跳变的矩形波。下面按同一刻度画出输出电容的小三角波](../../../assets/power-electronics/dc-dc-steady-state/k1-currents.zh-CN.svg)

*图 3　开关单元两只电容的电流。*

输出电容在电感后面，只承受那个三角波，有效值为 $$\Delta i_L/\sqrt{12}$$。高压端口的电容，也就是直流母线电容，提供的是上管被斩波的电流减去其平均值，平均值由电源提供。纹波很小、电感电流为 $$I_L$$ 时：

$$
I_{C,rms} = I_L\,\sqrt{D\,(1 - D)}
$$

紧靠开关的那只电容，承载的电流最大可达电感电流的一半。带电感的那个端口才是安静的一侧。Boost 变换器的输出电容和逆变器的直流母线电容也是这样。

## 发热与寿命

![对数坐标上的一条直线，从 40 度时的几十万小时降到 115 度时的几千小时，上面有一个标记点](../../../assets/power-electronics/dc-dc-steady-state/k1-lifetime.zh-CN.svg)

*图 4　环境温度 65 °C 时直流母线电容的寿命随芯包温度的变化。在 AIPE 网站上可以改变环境温度。*

纹波电流通过串联电阻使电容发热，芯包比环境高出的温度等于损耗乘以热阻 $$R_{th}$$：

$$
P = I_{C,rms}^2\,ESR, \qquad T_{core} = T_{amb} + P\,R_{th}
$$

铝电解电容的电解液会慢慢干涸，温度越高干得越快。有一条经验法则，由额定温度 $$T_0$$ 下的额定寿命 $$L_0$$ 估算寿命 $$L$$；这里把额定温度当作芯包温度，结果偏于保守：

$$
L = L_0 \cdot 2^{(T_0 - T_{core})/10\,\mathrm{K}}
$$

薄膜电容和陶瓷电容不会干涸；限制它们的是电压和自身发热。

## 电压：留裕量，电容量还会缩水

![一条曲线，无电压时为 100 %，到额定电压时降到 30 % 以下，上面有两个标记点；另有一条 100 % 处的水平虚线](../../../assets/power-electronics/dc-dc-steady-state/k1-voltage.zh-CN.svg)

*图 5　额定 25 V 的陶瓷电容在直流电压下的电容量，标出了开关单元两个端口的电压；曲线为假设，不代表任何产品。工作在 24 V 时，这只电容已没有任何裕量。*

直流电压、纹波和可能出现的过冲加在一起必须低于额定电压，设计时还要留出裕量。高介电常数类的陶瓷电容在直流电压下还会失去一部分电容量。代入纹波公式的应当是工作电压下的电容量，要从厂家给出的该型号曲线上读取。

## 算例

第一课的开关单元，开关频率 100 kHz，两个端口用同一种电容：100 μF，串联电阻 60 mΩ，芯包到环境的热阻 40 K/W，额定 35 V，105 °C 下寿命 5000 h。环境温度 65 °C。电容的所有参数都是假设的，不代表任何产品。

1. 输出电容：0.4 A 的三角波经电荷产生 5 mV，经串联电阻产生 0.4 A × 60 mΩ = 24 mV。纹波电压为 24 mV。
2. 直流母线电容：电流有效值 1.25 A，损耗为 (1.25 A)² × 60 mΩ = 94 mW。
3. 芯包温度：65 °C + 94 mW × 40 K/W = 68.8 °C。
4. 寿命：按经验法则，105 °C 下的 5000 h 在 68.8 °C 下变为 61600 h，即连续运行 7.0 年。实验脚本保留的位数比这里印出的多。
5. 电压：直流母线为 24 V，用到 35 V 额定值的 69 %。

以上是采用假设元件参数的计算，不是测量值，也不是从产品目录中选型。

## 动手试试

```sh
python labs/power-electronics/capacitor_selection.py
python labs/power-electronics/capacitor_selection.py --ambient 85
python labs/power-electronics/capacitor_selection.py --esr 0.01 --capacitance 47e-6
```

脚本只需要 Python，不使用任何 AIPE 工具。它从开关单元的实验中取得电流，并检查两只电容的电流平均值都为零。

先预测：环境温度从 65 °C 升到 85 °C，寿命还剩多少？

## 自测

1. 一只 470 μF 的电容，串联电阻为 30 mΩ。频率低于多少时起作用的是它的电容量？
2. 峰峰值 2 A 的三角形纹波电流流过它。纹波电压中由电阻引起的部分是多少？
3. 一个开关单元的占空比为 0.25，电感电流为 8 A。它的直流母线电容的电流有效值是多少？
4. 一只电解电容额定 105 °C 下 2000 h。芯包温度为 75 °C 时，按经验法则寿命是多少？
5. 某个输出的纹波由串联电阻决定。为什么再并联一只相同的电容有用，而换成串联电阻相同、电容量更大的电容没有用？

<details><summary>答案</summary>

1. $$1/(2\pi \times 30\ \mathrm{m\Omega} \times 470\ \mathrm{\mu F})$$ = 11.3 kHz。
2. 2 A × 30 mΩ = 60 mV。
3. $$8\ \mathrm{A} \times \sqrt{0.25 \times 0.75}$$ = 3.46 A。
4. 芯包低了 30 K，也就是三个 10 K：2000 h × 8 = 16 000 h。
5. 两只相同的电容并联后串联电阻减半，电阻引起的纹波也减半，每只电容只承载一半的电流。串联电阻不变而电容量更大，只降低了电荷引起的那一部分，而它本来就是较小的一部分。

</details>

## AIPE 中的应用

[AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/component-stress.md) 计算其三相逆变器直流母线电容的电流有效值，并写入供其他工具读取的 Component Stress 文档。这个电流的推导见[开关和直流母线承受什么](../ac-dc-and-dc-ac/inverter-device-and-dc-link-currents.zh-CN.md)。目前没有哪个 AIPE 工具为电容选型或估算寿命，所以本课的实验不依赖任何 AIPE 工具。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- J. G. Kassakian, D. J. Perreault, G. C. Verghese, M. F. Schlecht, *Principles of Power Electronics*, 第 2 版, Cambridge University Press, 2023：元件各章。
- H. Wang, F. Blaabjerg, "Reliability of capacitors for DC-link applications in power electronic converters: an overview", *IEEE Transactions on Industry Applications*, vol. 50, no. 5, 2014：失效机理与寿命模型。
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[安全工作区](safe-operating-area.zh-CN.md)。下一课：[Boost 变换器：从低电压得到高电压](../dc-dc-conversion/boost-converter-fundamentals.zh-CN.md)，它以参考课 [Buck converter fundamentals](../dc-dc-conversion/buck-converter-fundamentals.md)（英文）为基础。
