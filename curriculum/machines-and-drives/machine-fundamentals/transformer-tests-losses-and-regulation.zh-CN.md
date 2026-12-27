# 电力变压器：试验、损耗与电压调整率

> 模块：`md.transformers` · 变压器原理，第 1 课 · 难度：本科 · 建议用时：45 分钟 · 实验：`labs/machines-and-drives/md_transformer_tests.py`

评价一台电力变压器看两件事：它损耗多少功率，以及从空载到满载它的输出电压变化多少。这一课用两个简单的试验求出它的等效电路，再从这个电路读出这两个答案。

## 学完能做什么

- 把变压器的等效电路折算到一个绕组，用额定值的百分数表示，并由空载试验和短路试验求出它的参数。
- 计算效率随负载的变化，找出效率最高的负载。
- 计算给定功率因数下的电压调整率。

## 核心图

![一个电路：高压绕组的端子接到理想变压器；其后串联着一只电阻和一只电感，再后面一只电阻和一只电感并排跨接在两线之间，最后是低压绕组的端子](../../../assets/machines-and-drives/machine-fundamentals/md03-circuit.zh-CN.svg)

*图 1　T1 的等效电路，一相，折算到 400 V 绕组。*

这台变压器是课程电网的 T1：100 kVA，11 kV / 400 V，三相，电路画的是星形等效的一相。电压按线电压给出，功率按三相给出，所以每相的电压是 400 V / $$\sqrt{3}$$ = 231 V。它的全部参数都是有代表性的假设值，不对应任何产品。

[变换器中的变压器](../../power-electronics/isolated-and-resonant/transformer-design-for-converters.zh-CN.md)一课讲过理想变压器加励磁电感和漏感的模型。电力变压器还要加上两个电阻：$$R$$ 代表绕组的铜耗，$$R_c$$ 代表铁心中的损耗。

折算就是把所有元件都移到理想变压器的同一侧；阻抗在移动时要乘以或除以电压比的平方。把每个阻抗除以它所在一侧的基准阻抗 $$Z_\text{base} = V_r^2/S$$（$$V_r$$ 为额定电压，$$S$$ 为额定视在功率），两侧得到的结果相同。所以无论从哪个绕组看，T1 都是 $$R$$ = 1.0 %、$$X$$ = 3.87 %。

## 空载试验求出铁心支路

![一个电路：交流电源接在低压端子上；铁耗电阻和励磁电抗跨接在电源两端，电流流过它们；串联的电阻和电抗通向两个开路的端子，画成虚线](../../../assets/machines-and-drives/machine-fundamentals/md03-open.zh-CN.svg)

*图 2　T1 的空载试验，在 400 V 绕组上进行。*

给一个绕组加额定电压，让另一个绕组开路。此时只有铁心需要的电流，为额定电流的 1.5 %，所以 $$R$$ 和 $$X$$ 中几乎没有电流，功率表读到的只是铁耗。由额定线电压 $$V_r$$、电流 $$I_0$$ 和功率 $$P_0$$ 得到：

$$
R_c = \frac{V_r^2}{P_0}
$$

$$
\lvert Y_0 \rvert = \frac{\sqrt{3}\,I_0}{V_r}
$$

$$
X_m = \frac{1}{\sqrt{\lvert Y_0 \rvert^2 - 1/R_c^2}}
$$

试验在低压绕组上进行，因为在那里更容易提供额定电压。

## 短路试验求出绕组支路

![一个电路：交流电源经串联的电阻和电抗接到高压端子；一根导线把低压端子短接；铁耗电阻和励磁电抗被这根导线短接，画成虚线](../../../assets/machines-and-drives/machine-fundamentals/md03-short.zh-CN.svg)

*图 3　T1 的短路试验，从 11 kV 绕组供电。*

把一个绕组短接，升高另一个绕组上的电压，直到流过额定电流 $$I_r$$。所需的电压 $$V_k$$ 只有额定电压的 4 %，所以铁心几乎没有被磁化，功率表读到的只是绕组中的损耗：负载损耗 $$P_k$$。

$$
R = \frac{P_k}{3\,I_r^2}, \qquad \lvert Z \rvert = \frac{V_k}{\sqrt{3}\,I_r}, \qquad X = \sqrt{\lvert Z \rvert^2 - R^2}
$$

用欧姆表示时，试验给出 11 kV 绕组上的 $$R$$ = 12.1 Ω。除以变比 27.5 的平方，就是 400 V 绕组上的 16.0 mΩ，两者都是各自一侧基准阻抗的 1.0 %。

用百分数表示时，试验读数直接就是电路参数：$$V_k/V_r$$ 就是 $$\lvert Z \rvert$$，$$P_k/S$$ 就是 $$R$$。

## 效率：一种损耗不变，一种随负载增大

![几行文字给出当前负载下的效率和损耗，还有两幅随负载变化的曲线图：效率先迅速上升，在不到半载处达到最高，然后缓慢下降；空载损耗是一条水平线，负载损耗是一条抛物线，两者在效率最高处相交](../../../assets/machines-and-drives/machine-fundamentals/md03-load.zh-CN.svg)

*图 4　功率因数 0.9 时 T1 的效率和两种损耗随负载的变化。在 AIPE 网站上可以改变负载。*

只要变压器接通电源，铁耗 $$P_0$$ 就存在。负载损耗与电流的平方成正比。负载为额定视在功率的 $$x$$ 倍、功率因数为 $$\cos\varphi$$ 时，效率为

$$
\eta = \frac{x\,S\cos\varphi}{x\,S\cos\varphi + P_0 + x^2 P_k}
$$

两种损耗相等时效率最高，即 $$x = \sqrt{P_0/P_k}$$。对 T1 来说，这是额定值的 45 %，此时效率达到 99.0 %。

## 电压调整率：沿电压方向的压降

![只画电压降的相量图：电阻上的压降沿电流方向，电抗上的压降接在它的末端并与它垂直，两者之和又分解为沿参考轴的部分和垂直于参考轴的部分](../../../assets/machines-and-drives/machine-fundamentals/md03-phasors.zh-CN.svg)

*图 5　T1 在满载、功率因数 0.9（滞后）时的电压降。*

电压调整率是在一次电压不变的条件下，卸去负载后二次电压的升高量占额定电压的份额。取额定的二次电压为参考相量（[相量、阻抗与交流功率](../../foundations/circuits/phasors-impedance-and-ac-power.zh-CN.md)），电流相量 $$I$$ 用标幺值表示，大小为 $$x$$，滞后于它 $$\varphi$$。$$R$$ 和 $$X$$ 也用标幺值，于是电压调整率 $$\varepsilon$$ 为

$$
\varepsilon = \lvert 1 + (R + jX)\,I \rvert - 1
$$

$$
{} \approx x\,(R\cos\varphi + X\sin\varphi)
$$

近似公式只保留压降中沿二次电压方向的部分。垂直于它的部分在这里是 3.05 %，它使一次电压转过一个角度，却几乎不使它变长。T1 的精确值是 2.63 %，近似公式给出 2.59 %。

## 电流超前（容性）的负载可以使电压升高

![满载电压调整率随负载功率因数角变化的曲线，从电流超前到电流滞后：电流明显超前时为负，略微超前时为零，功率因数为 1 以及电流滞后时为正](../../../assets/machines-and-drives/machine-fundamentals/md03-power-factor.zh-CN.svg)

*图 6　T1 的满载电压调整率随负载功率因数角的变化。*

电流超前于电压时，$$\sin\varphi$$ 为负，$$X$$ 上的压降与 $$R$$ 上的压降部分抵消。功率因数为 1 时，T1 的电压调整率是 1.07 %。功率因数为 0.96（超前）时它为零，功率因数为 0.9（超前）时是 −0.71 %：带负载时的二次电压比空载时还高。

## 算例

课程电网的 T1；所有数值都是假设值。

1. 空载试验，在 400 V 绕组上加额定电压：仪表读到额定电流的 1.5 % 和 200 W。
2. 短路试验，从 11 kV 绕组供电，电流为额定值：440 V，即额定电压的 4 %，以及 1000 W。
3. 电路：负载损耗是额定容量的 1 %，这就是 $$R$$；$$X = \sqrt{\lvert Z \rvert^2 - R^2}$$ = 3.87 %。
4. 满载、功率因数 0.9：变压器送出 90 kW，损耗为 200 W + 1000 W = 1200 W，效率为 98.7 %。
5. 最高效率：负载为额定值的 45 % 时负载损耗等于 200 W，此时效率为 99.0 %。
6. 满载、功率因数 0.9（滞后）时的电压调整率：2.6 %，精确值和近似公式都是这个结果。

以上是用假设参数对线性电路的计算，不是测量值：实际试验还要按绕组温度修正测得的负载损耗。

## 动手试试

```sh
python labs/machines-and-drives/md_transformer_tests.py
python labs/machines-and-drives/md_transformer_tests.py --load 0.5
python labs/machines-and-drives/md_transformer_tests.py --leading
```

脚本只需要 Python。本课的数值在 `circuit`、`open_circuit_test`、`short_circuit_test`、`recovered`、`operation` 和 `regulation` 各段。

先预测：负载减半而功率因数不变时，哪一种损耗会变化，变化多少？效率是升高还是降低？

## 自测

1. 一台 500 kVA 的变压器，一个绕组短接时，需要额定电压的 5 % 才能流过额定电流，功率表读数为 5000 W。用百分数表示的 $$R$$ 和 $$X$$ 各是多少？
2. 同一台变压器的空载试验读数为 800 W。它在多大负载下效率最高？
3. 它在满载、功率因数 0.8 时的效率是多少？
4. 估算它在满载、功率因数 0.8（滞后）和功率因数 0.8（超前）时的电压调整率。
5. 它的低压绕组额定电压为 400 V，高压绕组为 10 kV。它的串联阻抗在两侧各是多少欧姆（只求大小）？

<details><summary>答案</summary>

1. $$R$$ = 5000 W / 500 kVA = 1 %。$$\lvert Z \rvert$$ = 5 %，所以 $$X = \sqrt{5^2 - 1^2}$$ % = 4.90 %。
2. 负载损耗等于空载损耗时：$$x = \sqrt{800/5000}$$ = 0.4，即额定值的 40 %。
3. 输出 500 kVA × 0.8 = 400 kW；损耗 800 W + 5000 W = 5.8 kW；$$\eta$$ = 400 kW / 405.8 kW = 98.57 %。
4. $$\sin\varphi$$ = 0.6。滞后：1 % × 0.8 + 4.90 % × 0.6 = 3.74 %。超前：1 % × 0.8 − 4.90 % × 0.6 = −2.14 %；带负载时电压升高。
5. 低压侧：$$Z_\text{base}$$ = (400 V)² / 500 kVA = 0.32 Ω，它的 5 % 是 16 mΩ。高压侧：$$Z_\text{base}$$ = (10 kV)² / 500 kVA = 200 Ω，它的 5 % 是 10 Ω。

</details>

## AIPE 中的应用

T1 是课程电网的变压器，它用百分数表示的电路就是 [Three-phase system fundamentals: balanced operation, power and the per-unit system](../../power-systems/ac-power-networks/three-phase-fundamentals.md)（英文）一课中的标幺值模型。感应电机也用同类的电路描述，只是其中二次侧的电阻随转速变化。本课不需要任何 AIPE 工具。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- A. E. Fitzgerald, C. Kingsley, S. D. Umans, *Electric Machinery*, 第 6 版, McGraw-Hill, 2003：变压器一章。
- S. J. Chapman, *Electric Machinery Fundamentals*, 第 5 版, McGraw-Hill, 2012：变压器一章。

本课以[变换器中的变压器：模型与设计](../../power-electronics/isolated-and-resonant/transformer-design-for-converters.zh-CN.md)和[相量、阻抗与交流功率](../../foundations/circuits/phasors-impedance-and-ac-power.zh-CN.md)为基础。上一课：[损耗、效率与额定值：铭牌承诺了什么](losses-efficiency-and-ratings-of-machines.zh-CN.md)。下一课：[绕组与旋转磁场](windings-mmf-and-the-rotating-field.zh-CN.md)。
