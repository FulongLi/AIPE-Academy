# 稳态等效电路：计入损耗的变比

> 模块：`pe.topologies` · 变换器基础与拓扑，第 2 课 · 难度：本科 · 建议用时：45 分钟 · 实验：`labs/power-electronics/converter_equivalent_circuit.py`

第一课用两个平衡关系得到的变比，实际变换器总是差一点，达不到。把电感和开关的电阻放进同样的平衡关系里，结果可以读成一个简单的直流电路。

## 学完能做什么

- 把稳态下的变换器换成一个直流电路：一只变比等于电压变换比的理想变压器，再串联一只电阻。
- 从这个电路上读出两个功率方向的输出电压和效率。
- 说明为什么升压方向的变比有一个最大值，并把它求出来。

## 核心图

![依次连接的直流电路：高压端口的电源、变比等于占空比的理想直流变压器、一只串联电阻、低压端口的负载](../../../assets/power-electronics/dc-dc-steady-state/e1-circuit.zh-CN.svg)

*图 1　稳态下的开关单元：一只理想直流变压器和一只串联电阻。*

理想直流变压器不是买得到的元件。它只是把平衡关系画成电路的一种方式：电压乘以上管的占空比 $$D$$，电流除以它，途中没有功率损失。

## 把电阻放进平衡关系

![两组共四根柱：降压方向无损耗为 12 V、有损耗时略低，升压方向为 24 V 和略低的值，缺少的一小段标在柱顶](../../../assets/power-electronics/dc-dc-steady-state/e1-budget.zh-CN.svg)

*图 2　两个方向上无损耗和有损耗时的输出电压。*

设电感的电阻为 $$R_L$$，每只开关的导通电阻为 $$R_{on}$$。电感电流 $$I$$ 总是流过电感和两只开关中的一只，所以在两个状态下它遇到的串联电阻相同，$$r = R_L + R_{on}$$。把这个压降计入伏秒平衡，得到

$$
D\,V_{high} = V_{low} + r\,I
$$

这里 $$V_{high}$$ 和 $$V_{low}$$ 是两个端口的电压，左边和以前一样，是开关节点电压的平均值。电阻分走其中的 $$r\,I$$，剩下的到达低压端口。电荷平衡不变。

## 降压方向：带一点内阻的电压源

![一条直线，空载时为 12 V，随电流增大均匀下降；上方是 12 V 处的水平虚线](../../../assets/power-electronics/dc-dc-steady-state/e1-loadline.zh-CN.svg)

*图 3　降压方向的输出电压随负载电流的变化。*

低压端口接负载 $$R$$ 时，$$I = V_{low}/R$$，于是

$$
V_{low} = D\,V_{high}\,\frac{R}{R + r}
$$

从负载看，这一级就是电压为 $$D\,V_{high}$$、内阻为 $$r$$ 的电源。电阻两侧流过的是同一个电流，所以效率就是到达的电压与送出的电压之比：

$$
\eta = \frac{R}{R + r}
$$

它取决于负载，与占空比无关，因为这里两只开关的电阻相同。

## 升压方向：变比有上限

![随下管占空比变化的两条曲线：虚线无限上升，实线先贴着它，在变比 5 到 6 之间弯下来，最后降到零](../../../assets/power-electronics/dc-dc-steady-state/e1-ceiling.zh-CN.svg)

*图 4　升压方向的变比随下管占空比的变化，标出了占空比 0.5 的点。在 AIPE 网站上可以改变占空比。*

现在电源在低压端口，负载 $$R_h$$ 在另一端。电流方向反了过来，压降也换到另一边：$$V_{low} = (1 - D_{low})\,V_{high} + r\,I$$，其中 $$D_{low} = 1 - D$$ 是下管的占空比。高压端口的电荷平衡给出 $$(1 - D_{low})\,I = V_{high}/R_h$$，两式合起来得到

$$
V_{high} = \frac{V_{low}}{1 - D_{low}}
$$

$$
{} \cdot \frac{1}{1 + \dfrac{r}{(1 - D_{low})^2 R_h}}
$$

第一个因子是理想变比。第二个因子小于一，而且占空比越大它越小，因为电流比电压涨得更快。所以变比有一个最大值，

$$
\left(\frac{V_{high}}{V_{low}}\right)_{max} = \frac{1}{2}\sqrt{\frac{R_h}{r}}
$$

它出现在 $$1 - D_{low} = \sqrt{r/R_h}$$ 处。超过它之后，占空比越大电压反而越低。输出偏低就加大占空比的控制器，必须避开这个区域。

## 从电路上读出效率

![效率随下管占空比变化的曲线：从接近 100 % 开始，先缓慢下降，然后急剧下降，在变比上限处经过 50 %；97 % 附近的水平虚线是降压方向](../../../assets/power-electronics/dc-dc-steady-state/e1-efficiency.zh-CN.svg)

*图 5　两个方向的效率随下管占空比的变化。*

升压变比的第二个因子就是效率本身：

$$
\eta = \frac{1}{1 + \dfrac{r}{(1 - D_{low})^2 R_h}}
$$

从高压端口看，$$r$$ 被除以 $$(1 - D_{low})^2$$，任何电阻经过变压器折算都是这样。在变比上限处，折算后的电阻正好等于负载，电阻消耗的功率和负载得到的一样多。实际设计远离这一点。

这个电路只包含导通损耗。开关损耗不是电感电流路径上的电阻，[导通损耗与开关损耗的估算](../losses-and-thermal/conduction-and-switching-loss-estimation.zh-CN.md)一课再把它加进来。

## 算例

第一课的开关单元：高压端口 24 V，占空比 0.5，负载 4.8 Ω。电感电阻 0.1 Ω，每只开关 0.05 Ω；两个数值都是假设的，不代表任何产品。

1. 串联电阻：0.1 Ω + 0.05 Ω = 0.15 Ω。
2. 降压方向：无损耗时为 12 V；有损耗时为 12 V × 4.8/(4.8 + 0.15) = 11.64 V，电流 2.42 A。
3. 效率：4.8/(4.8 + 0.15) = 97.0 %。
4. 升压方向，输入 12 V，占空比相同，负载 19.2 Ω：输出 23.27 V，而不是 24 V。效率同样是 97.0 %。
5. 升压方向要重新得到 24 V，下管的占空比需要 0.516。
6. 升压方向的变比上限：5.66，此时效率为 50 %。

以上是采用假设电阻的模型结果，不是测量值。

## 动手试试

```sh
python labs/power-electronics/converter_equivalent_circuit.py
python labs/power-electronics/converter_equivalent_circuit.py --inductor-resistance 0.4
python labs/power-electronics/converter_equivalent_circuit.py --duty 0.2 --no-simulation
```

脚本只需要 Python。它把等效电路与带同样电阻的开关电路的周期稳态解对比，后者不用任何平衡关系。装有 AIPE Electrical Design 时，它还把降压方向的损耗与该工具的估算对比；没有安装时，它会说明跳过了哪一部分。

先预测：电感电阻为 0.4 Ω 时，升压变比的上限更高还是更低？

## 自测

1. 一个降压级输入 48 V，占空比 0.25，串联电阻 0.2 Ω，负载 2 Ω。输出电压是多少？
2. 它的效率是多少？
3. 一个升压级的负载为 50 Ω，串联电阻为 0.5 Ω。它的最大变比是多少？
4. 在这个变比下，输入功率中有多大比例到达负载？
5. 为什么等效电路里没有代表开关损耗的元件？

<details><summary>答案</summary>

1. 0.25 × 48 V × 2/(2 + 0.2) = 10.91 V。
2. 2/(2 + 0.2) = 90.9 %。
3. $$\tfrac12\sqrt{50/0.5}$$ = 5。
4. 50 %：在变比上限处，从负载看过去的串联电阻正好等于负载。
5. 等效电路来自两个平衡关系，它们只包含两个状态下的电压和电流。开关损耗产生于两个状态之间的过渡过程，平衡关系没有计入这一段，而且它随开关频率增大。它作为单独的一项功率加进来，而不是电流路径上的一只电阻。

</details>

## AIPE 中的应用

[AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/models.md) 有一个降压级的一阶损耗估算：两只开关和电感的导通损耗，以及按电压电流重叠估算的开关损耗。按发布标签安装后，把本实验得到的输出电压和电流交给它，并把它的上升和下降时间设为零，它给出相同的导通损耗和相同的 97.0 %。它不把损耗反馈到输出电压上，也没有升压方向的这类估算。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- R. W. Erickson, D. Maksimović, *Fundamentals of Power Electronics*, 第 3 版, Springer, 2020：稳态等效电路建模、损耗与效率一章。
- J. G. Kassakian, D. J. Perreault, G. C. Verghese, M. F. Schlecht, *Principles of Power Electronics*, 第 2 版, Cambridge University Press, 2023：DC-DC 变换器各章。
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[开关单元：Buck、Boost 与半桥](switching-cells-and-steady-state-balance.zh-CN.md)。下一课：[理想开关与逼近它的实际器件](../devices-and-components/the-ideal-switch-and-real-devices.zh-CN.md)。
