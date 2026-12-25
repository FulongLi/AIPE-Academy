# 电感设计：一步一步来

> 模块：`pe.magnetics` · 磁性元件设计，第 1 课 · 难度：本科 · 建议用时：50 分钟 · 实验：`labs/power-electronics/inductor_design.py`

开关单元只提出了需要多大的电感量，没有说怎么把它做出来。本课把它做出来：在给定的磁芯上确定匝数、气隙和导线，并通过校核说明它能正常工作。

## 学完能做什么

- 由峰值电流和磁芯材料允许的磁通密度选定匝数。
- 用气隙定出电感量，并说出气隙对磁芯饱和电流的影响。
- 选定导线，校核窗口填充率、铜损和温升。

## 核心图

![由两个 E 形半芯组成的磁芯剖面，绕组套在中柱上，中柱留有气隙，虚线表示磁通绕过一个窗口的路径](../../../assets/power-electronics/magnetics/i1-core.zh-CN.svg)

*图 1　电感的剖面：磁芯、绕组、气隙和磁通路径。假设的磁芯，未按比例。*

$$N$$ 匝绕组中的电流 $$i$$ 在磁芯里驱动磁通 $$\Phi = N\,i/\mathcal{R}$$。磁阻 $$\mathcal{R}$$ 之于磁通，正如电阻之于电流。这里它由串联的两部分组成，即磁芯和气隙：

$$
\mathcal{R} = \frac{l_e}{\mu_0\,\mu_r\,A_e} + \frac{l_g}{\mu_0\,A_e}, \qquad L = \frac{N^2}{\mathcal{R}}
$$

其中 $$A_e$$ 是磁芯截面积，$$l_e$$ 是磁芯中的磁路长度，$$l_g$$ 是气隙长度，$$\mu_r$$ 是材料的相对磁导率。假设的磁芯磁路长 80 mm，相对磁导率为 2000。[磁路、电感与饱和](../../foundations/electromagnetism/magnetic-circuits-and-inductance.zh-CN.md)一课就是在这个磁芯上勾画出这只电感的；这里把它完整地设计出来。

要确定的有三样：$$N$$、$$l_g$$ 和导线。

## 匝数：不能饱和

![磁通密度随电流变化的直线，到饱和磁通密度处变平；设计的峰值电流对应的点落在一条虚线表示的设计上限上](../../../assets/power-electronics/magnetics/i1-flux.zh-CN.svg)

*图 2　设计完成后，磁芯中的磁通密度随电感电流的变化。*

磁通密度是单位面积上的磁通，$$B = \Phi/A_e$$。每一匝都与磁通交链，所以 $$N\,\Phi = L\,i$$，于是

$$
B = \frac{L\,i}{N\,A_e}
$$

磁芯材料会饱和：磁通密度超过某个值以后（假设的材料为 0.35 T），它并不比空气强。设计上限取在这个值以下，电感可能遇到的最大电流下的磁通密度必须落在上限之内：

$$
N \ge \frac{L\,I_{pk}}{B_{design}\,A_e}
$$

电感量和峰值电流是给定的，所以对一个磁芯来说，这就定出了最少的匝数。匝数再多，要多用铜，在这里却得不到多少好处。

## 气隙：定出电感量

![随气隙长度变化的两条曲线：电感量先陡降后缓降，饱和电流沿直线上升；两条曲线上各有一个标记点表示所选的气隙](../../../assets/power-electronics/magnetics/i1-gap.zh-CN.svg)

*图 3　按设计的匝数，电感量和饱和电流随气隙的变化。在 AIPE 网站上可以改变气隙。*

匝数定下以后，不开气隙的磁芯给出的电感量远远过大，而且在很小的电流下就饱和。气隙增加磁阻，直到电感量等于所要求的值：

$$
l_g = \mu_0\,A_e\left(\frac{N^2}{L} - \frac{l_e}{\mu_0\,\mu_r\,A_e}\right)
$$

气隙加宽，电感量下降，饱和电流按同样的比例上升。电感必须储存的能量 $$\tfrac{1}{2}L\,i^2$$ 大部分在气隙里，而不在磁芯材料里。

## 导线：放进窗口

![按比例画出的矩形绕组窗口，圆导线分两层排在一侧，约占窗口面积的四分之一](../../../assets/power-electronics/magnetics/i1-window.zh-CN.svg)

*图 4　按比例画出的绕组窗口和设计的各匝导线。*

铜的截面积由电流有效值和散热条件允许的电流密度 $$J$$ 得出，这里取 5 A/mm²：

$$
A_{wire} = \frac{I_{rms}}{J}
$$

各匝连同绝缘和骨架都要放进窗口（这里是 16 mm × 3.2 mm），所以铜只能占窗口面积的一部分。导线的长度（平均每匝 50 mm）和截面积决定绕组电阻，也就决定了铜损。

损耗乘以热阻就是温升，这只元件的热阻假设为 30 K/W。这类数值的来历见[热网络与散热器选型](../losses-and-thermal/thermal-networks-and-heatsink-selection.zh-CN.md)。

## 饱和是什么样子

![一个开关周期内的电感电流：虚线是小三角波，实线除了周期中间的一个尖峰以外略低于虚线](../../../assets/power-electronics/magnetics/i1-saturation.zh-CN.svg)

*图 5　负载超过电感的饱和电流时，开关单元的电感电流。*

电流一旦超过饱和电流，电感量就跌到空心线圈的水平。同样的电压于是以快许多倍的速度推高电流，电流在同一个开关周期内就冲出尖峰。所以决定匝数的是可能出现的最大电流，而不是额定电流。

## 算例

开关单元的电感：150 μH，平均电流 2.5 A，纹波峰峰值 0.4 A。磁芯是假设的，截面积 50 mm²，设计上限 0.27 T；它不代表任何产品。

1. 峰值电流：2.7 A。
2. 匝数：30，峰值电流正好落在设计上限上。
3. 气隙：0.34 mm。此时磁芯在 3.50 A 饱和。
4. 导线：直径 0.80 mm。各匝分两层排列，铜占窗口的 29 %。
5. 校核：绕组电阻 69 mΩ，铜损 0.43 W，温升 13.0 K。

以上是不计气隙边缘磁通的磁阻模型的结果，不是测量值。磁芯损耗留到下一课。

## 动手试试

```sh
python labs/power-electronics/inductor_design.py
python labs/power-electronics/inductor_design.py --current 3.5
python labs/power-electronics/inductor_design.py --gap 0.6e-3
```

脚本只需要 Python，不使用任何 AIPE 工具。电流和纹波取自开关单元的实验；脚本还核对设计出的气隙确实给出所要求的电感量。

先预测：同一个磁芯要承载 3.5 A 的平均电流。匝数、气隙和铜损是上升还是下降？

## 自测

1. 磁芯截面积为 100 mm²。一只 200 μH 的电感要在不超过 0.25 T 的条件下承载 5 A 的峰值电流。它至少需要多少匝？
2. 磁芯的磁阻可以忽略。用 40 匝得到这个电感量，气隙应是多少？
3. 这只电感在多大电流下达到 0.35 T 的饱和磁通密度？
4. 气隙加倍，匝数不变。电感量和饱和电流怎样变化？
5. 为什么导线按电流有效值选取，而匝数按峰值电流选取？

<details><summary>答案</summary>

1. 200 μH × 5 A/(0.25 T × 100 mm²) = 40 匝。
2. 气隙为 μ₀ A N²/L = 1.2566 μH/m × 100 mm² × 1600/200 μH = 1.01 mm。
3. 磁通密度与电流成正比：5 A × 0.35/0.25 = 7.0 A。
4. 磁芯磁阻可以忽略时，电感量减半，饱和电流加倍。电感能够储存的能量加倍。
5. 发热取决于电流平方对时间的平均，也就是有效值。饱和发生在某一瞬间，所以要看最大的瞬时电流。

</details>

## AIPE 中的应用

[AIPE Magnetics Design](https://github.com/AIPE-Labs/AIPE-Magnetics-Design/tree/v0.8.0) 用 AIPE Magnetics Database 中的磁芯和材料设计电感。编写本课时安装了 v0.8.0 版，并用目录中的一种材料运行了它的 `design inductor` 命令。给定所需的电感量和电流，它逐个评估目录中的磁芯，为每个磁芯选定匝数和气隙，估算磁芯损耗和绕组损耗，并按损耗给候选方案排序。

它需要目录中的磁芯和材料，所以无法把本课假设的磁芯交给它，它的结果也没有与本课的数值比较。它不会先把列表缩小到尺寸合适的磁芯，也不是热模型或工艺模型。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- R. W. Erickson, D. Maksimović, *Fundamentals of Power Electronics*, 第 3 版, Springer, 2020：磁学基础和电感设计各章。
- W. G. Hurley, W. H. Wölfle, *Transformers and Inductors for Power Electronics*, Wiley, 2013：电感设计。
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[死区、米勒误导通与保护](../practical-design/dead-time-miller-turn-on-and-protection.zh-CN.md)。下一课：[磁芯损耗与绕组损耗](core-loss-and-winding-loss.zh-CN.md)。
