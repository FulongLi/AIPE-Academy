# 磁芯损耗与绕组损耗

> 模块：`pe.magnetics` · 磁性元件设计，第 2 课 · 难度：本科 · 建议用时：50 分钟 · 实验：`labs/power-electronics/magnetic_losses.py`

磁性元件在两个地方损耗功率：磁芯里，因为磁通在变化；绕组里，因为有电流流过。磁通摆幅和电流不变时，两者都随频率迅速上升，而且都不符合人们最先想到的规律。

## 学完能做什么

- 用 Steinmetz 模型估算正弦磁通和三角波磁通下的磁芯损耗。
- 求出集肤深度，并说出绕组对交流电流的电阻为什么更高。
- 把磁芯损耗和绕组损耗加起来得到温升，并说出在给定的元件里哪一项更要紧。

## 核心图

![双对数坐标上三条平行上升的直线，表示三个频率下单位体积损耗随磁通密度的变化，另有两个标记点](../../../assets/power-electronics/magnetics/m1-steinmetz.zh-CN.svg)

*图 1　假设材料的单位体积磁芯损耗随磁通密度幅值的变化。*

磁通每变化一个周期，磁芯材料就把一部分能量变成热。在有限的范围内，实测的损耗符合一个以 Steinmetz 命名的幂函数：

$$
P_v = k\,f^{\alpha}\,\hat{B}^{\beta}
$$

$$P_v$$ 是单位体积的损耗，$$f$$ 是频率，$$\hat{B}$$ 是正弦磁通密度的幅值。两个指数由测量数据拟合得到；这里 $$\alpha$$ 取 1.4，$$\beta$$ 取 2.5。

假设的材料在 100 kHz、100 mT 下的损耗为 100 kW/m³，即图中的参考点，$$k$$ 由此确定。按这组指数，磁通密度加倍时损耗乘以 5.66，频率加倍时乘以 2.64。

## 波形有影响

![用一条下降曲线连起来的五个点：三角形磁通的损耗与正弦损耗之比，随磁通上升时间占周期比例的变化](../../../assets/power-electronics/magnetics/m1-waveform.zh-CN.svg)

*图 2　三角形磁通的磁芯损耗与同幅值、同频率正弦时之比。*

变换器里的磁通是三角波，不是正弦波。改进的广义 Steinmetz 方程按磁通变化率加权，把拟合结果推广到这类波形。若三角波在周期的 $$D$$ 部分上升，从最低值到最高值的摆幅为 $$\Delta B$$，则

$$
P_v = k_i\,f^{\alpha}\,(\Delta B)^{\beta}\bigl[D^{\,1-\alpha}
$$

$$
{} + (1-D)^{\,1-\alpha}\bigr]
$$

其中常数 $$k_i$$ 由 $$k$$、$$\alpha$$ 和 $$\beta$$ 得出。对称三角波的损耗比正弦略小，是它的 0.93 倍。磁通用十分之一个周期上升、再缓慢下降时，损耗是正弦的 1.26 倍。

## 电流贴着表面走

![双对数坐标上一条下降的直线：集肤深度随频率的变化，100 kHz 处有一个标记点，一条水平虚线表示导线半径](../../../assets/power-electronics/magnetics/m1-skin.zh-CN.svg)

*图 3　约 100 °C 时铜的集肤深度随频率的变化。*

交流电流在自己的导体里感应出涡流，把电流挤向表面。电流密度在集肤深度的尺度上衰减：

$$
\delta = \sqrt{\frac{\rho}{\pi\,f\,\mu_0}}
$$

其中 $$\rho$$ 是导体的电阻率。100 kHz 时铜的集肤深度为 0.24 mm，小于电感所用导线的半径。

## 导线并不是越粗越好

![损耗随导线直径变化的两条曲线：虚线对应直流，持续下降；实线对应交流，有一个最小值，然后回升](../../../assets/power-electronics/magnetics/m1-diameter.zh-CN.svg)

*图 4　分两层绕制的绕组通过 100 kHz、2.5 A 交流电流时的损耗。在 AIPE 网站上可以改变导线直径。*

在绕组里，每根导体还处在其他所有导体的磁场中，这个磁场同样感应出涡流。这种邻近效应随层数增加而加剧，很快就超过集肤效应。两者合起来用系数 $$F_R$$ 表示，即交流电阻与直流电阻之比：

$$
P_{cu} = I_{dc}^2\,R_{dc} + I_{ac}^2\,F_R\,R_{dc}
$$

$$I_{ac}$$ 是交流分量的有效值；这里只计入它在开关频率上的分量。导线变粗，$$R_{dc}$$ 下降，$$F_R$$ 上升。对纯交流电流来说存在一个最佳直径，与集肤深度同一量级；导线再粗，损耗不降反升。

## 加起来

![三根柱：平均电流的铜损很高，纹波的铜损和磁芯损耗都很小](../../../assets/power-electronics/magnetics/m1-budget.zh-CN.svg)

*图 5　开关单元电感的损耗按来源分解。*

哪一项损耗要紧，取决于元件承载的是什么。开关单元的电感承载很大的平均电流和很小的纹波：它的磁通几乎不摆动，损耗几乎全是直流铜损。对称驱动的变压器没有平均电流，磁芯损耗和交流铜损就是全部损耗。

## 算例

上一课的电感：30 匝、0.80 mm 的导线，电阻 69 mΩ，在 100 kHz 下承载 2.5 A 的平均电流和峰峰值 0.4 A 的纹波。磁芯和材料是假设的，不代表任何产品。

1. 磁通摆幅：纹波使磁通密度围绕平均值变化，幅值为 20.0 mT。
2. 磁芯损耗：这个对称三角波对应 1.67 kW/m³，磁芯体积为 4.0 cm³，损耗 6.7 mW。
3. 绕组中的纹波：有效值 0.115 A，涡流使它遇到的电阻升高，损耗 6.5 mW。
4. 绕组中的平均电流：431 mW。
5. 合计 0.44 W。按上一课的热阻，温升为 13.3 K。

以上是参数为假设值的模型结果，不是测量值。这类拟合只在它所依据的频率、磁通密度和温度范围内成立，并且认为平均磁通密度没有影响。

## 动手试试

```sh
python labs/power-electronics/magnetic_losses.py
python labs/power-electronics/magnetic_losses.py --frequency 400e3
python labs/power-electronics/magnetic_losses.py --wire-diameter 0.5e-3
```

脚本只需要 Python。它核对广义方程对正弦波给出的正是 Steinmetz 损耗，并核对铜损与设计实验一致。如果安装了 AIPE Magnetics Design，脚本还把自己的损耗密度与该工具的结果比较。

先预测：开关单元用同一只电感在 400 kHz 下工作，纹波变为原来的四分之一。磁芯损耗上升还是下降？

## 自测

1. 某材料的指数与本课相同。频率不变，磁通密度减半。磁芯损耗变为原来的多少倍？
2. 变压器由固定的电压供电。匝数不变，频率加倍，于是磁通密度减半。它的磁芯损耗变为原来的多少倍？
3. 某导体在 100 kHz 时的集肤深度为 0.24 mm。400 kHz 时是多少？
4. 某绕组的直流电阻为 50 mΩ，系数 $$F_R$$ 为 4。它承载 3 A 的直流电流和有效值 0.5 A 的交流电流。损耗是多少？
5. 为什么通交流电流时，较粗的导线损耗可能更大？

<details><summary>答案</summary>

1. 0.5 的 2.5 次方 = 0.177。
2. 2 的 1.4 次方乘以 0.5 的 2.5 次方 = 2.639 × 0.177 = 0.467。损耗降到不足原来的一半，所以提高频率可以用更小的磁芯。
3. 集肤深度与频率的平方根成反比：0.24 mm/2 = 0.12 mm。
4. 9 A² × 50 mΩ = 0.45 W，0.25 A² × 4 × 50 mΩ = 0.05 W：合计 0.50 W。
5. 相邻导体的交变磁场在导线里感应出涡流，涡流随导线变粗迅速增大。超过大约一个集肤深度以后，多出来的铜几乎不承载有用的电流，却承载大量涡流。

</details>

## AIPE 中的应用

[AIPE Magnetics Design](https://github.com/AIPE-Labs/AIPE-Magnetics-Design/blob/v0.8.0/docs/models.md) 包含 Steinmetz 模型、改进的广义 Steinmetz 方程和 Dowell 绕组损耗模型，并把它们用于 AIPE Magnetics Database 中的材料，同时给出每组拟合的适用范围。编写本课时安装并运行了 v0.8.0 版。把本课假设的指数交给它，它对三角波磁通的闭式表达式给出的损耗密度与实验一致；安装了该软件包时，实验会做这项比较。

它的绕组损耗模型只是读过，没有比较；本课也没有使用目录中的任何材料。该工具说明自己不考虑平均磁通密度，本课也是如此；它不是热模型。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- K. Venkatachalam, C. R. Sullivan, T. Abdallah, H. Tacca, "Accurate prediction of ferrite core loss with nonsinusoidal waveforms using only Steinmetz parameters", IEEE Workshop on Computers in Power Electronics, 2002.
- P. L. Dowell, "Effects of eddy currents in transformer windings", Proceedings of the IEE, vol. 113, 1966.
- R. W. Erickson, D. Maksimović, *Fundamentals of Power Electronics*, 第 3 版, Springer, 2020：磁学基础和变压器设计各章。
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[电感设计：一步一步来](inductor-design-step-by-step.zh-CN.md)。下一课：[用 ngspice 做开关仿真](../modelling-and-control/switching-simulation-with-ngspice.zh-CN.md)。
