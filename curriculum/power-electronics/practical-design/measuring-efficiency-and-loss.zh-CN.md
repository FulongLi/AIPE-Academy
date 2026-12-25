# 效率与损耗的测量

> 模块：`pe.practical` · 工程实践设计，第 4 课（共 6 课）· 难度：本科 · 建议用时：45 分钟 · 实验：`labs/power-electronics/practice_efficiency.py`

一台好的变换器只损失它所传输功率的百分之一左右，而设计者想知道的正是这百分之一。本课说明为什么两个功率读数给不出它，以及怎样改为按热量来测损耗。

## 学完能做什么

- 说明为什么接近 99 % 的效率不能只靠输入功率和输出功率求得。
- 给出按差值和按热量测得的损耗各自的不确定度。
- 在差值法和热量法之间作出选择。

## 核心图

![两根几乎等长的横条，分别是输入功率和输出功率，损耗只是两条末端之间的一条细缝；下方把末端放大，每个读数的不确定度区间与两者的间隔差不多宽](../../../assets/power-electronics/prototype-and-measurement/p4-difference.zh-CN.svg)

*图 1　输入功率、输出功率及其差值，按比例绘制并放大；测量的模型。*

10 kW 逆变器的[损耗预算](../losses-and-thermal/loss-breakdown-and-efficiency-curves.zh-CN.md)预测损耗为 95.7 W，效率为 99.05 %。要验证它，最直接的办法是读出输入功率 $$P_{in}$$ 和输出功率 $$P_{out}$$（单位均为 W），再相减。每个读数的不确定度是它自身的一个比例；损耗则把两者的不确定度原样全部继承下来。

这里给出的都是测量的模型：仪器是**假设**的，不对应任何产品，也没有做过任何测量。本课为实验室工作做准备，不能代替它。

## 差值的不确定度

![对数坐标下损耗的相对不确定度与效率的关系：两个各为 0.5% 的读数对应一条上升的直线，逆变器标在效率约 99% 处，为损耗的 74%；约 2% 处的虚线是按热量测得的损耗](../../../assets/power-electronics/prototype-and-measurement/p4-instrument.zh-CN.svg)

*图 2　损耗的不确定度（占损耗的比例）与效率的关系；在 AIPE 网站上可以改变仪器的不确定度。*

读数 $$x$$ 的标准不确定度 $$u(x)$$，是它合理可能取值的标准差。两个读数的误差相互独立时，它们不确定度的平方相加：

$$
u(P_{loss}) = \sqrt{u(P_{in})^2 + u(P_{out})^2}
$$

设两个读数的相对不确定度同为 $$u_r$$，效率为 $$\eta = P_{out}/P_{in}$$，则

$$
\frac{u(P_{loss})}{P_{loss}} = u_r\,\frac{\sqrt{1 + \eta^2}}{1 - \eta}
$$

两个不确定度为 0.5 % 的读数，给出的逆变器损耗有 71.0 W 的不确定度，即损耗的 74 %；0.1 % 的精密仪器仍留下 14.2 W，即 15 %。取两倍标准不确定度的区间（约 95 % 的情况下包含真值）还要更宽。

两个读数共有的误差会在差值中抵消，因此要把两个通道相互校准。

## 功率读数由什么构成

![功率误差随电压通道与电流通道间延时上升的两条平行直线：功率因数接近零的滤波电感，比功率因数为 0.9 的逆变器交流侧高出约五十倍](../../../assets/power-electronics/prototype-and-measurement/p4-phase.zh-CN.svg)

*图 3　50 Hz 下功率读数的误差与两个通道间延时的关系；计算结果。*

功率读数是电压、电流和功率因数 $$\cos\varphi$$ 的乘积。两个通道的增益各带来自己的不确定度：假设的 0.3 % 和 0.4 % 合成上面的 0.5 %。通道之间的延时 $$t_d$$（单位 s）使角度 $$\varphi$$ 偏移 $$\omega t_d$$，其中 $$\omega$$ 是角频率（rad/s）：

$$
\frac{\Delta P}{P} = -\tan\varphi\;\omega\,t_d
$$

假设的 10 μs 延时在 50 Hz 下只有 0.18°。在功率因数为 0.9 的交流侧，它使功率读数偏差 0.15 %：15.2 W，即所求损耗的 16 %。对于功率因数为 0.042 的滤波电感，同样的延时使它的损耗读数偏差 7.5 %。

在 10.05 kHz 的开关频率下，同样的延时是 36.2°。在模型中纹波只对应 0.12 W 的损耗，但仪器仍须跟得上开关电压。

## 改为测量热量

![散热器温升随所带损耗变化的一条过原点的直线；虚线从 72.8 K 的温升引到 60.6 W 的损耗](../../../assets/power-electronics/prototype-and-measurement/p4-heat.zh-CN.svg)

*图 4　把散热器当作标定过的损耗温度计；测量的模型。*

所有损耗都变成热。热流过已知的热阻 $$R_{th}$$（K/W），在其两端产生温升 $$\Delta T$$（K）：

$$
P_{loss} = \frac{\Delta T}{R_{th}}
$$

逆变器散热器的热阻为 1.2 K/W，所以相对环境 72.8 K 的温升意味着 60.6 W，即结温取 150 °C 时损耗预算中六个开关位置的损耗。假设热阻的不确定度为 2 %、每个温度读数的不确定度为 0.5 K，结果的不确定度为 1.3 W：即损耗的 2.2 %，与流过的功率大小无关。

热阻用替代法求得：在同一散热器上装一个直流加热器，它的 60.6 W 用普通仪器测量，不确定度只有 0.3 W。关于[热阻测量](https://aipel.co.uk/zh/resources/blog/steady-state-thermal-resistance/)和[结温测量](https://aipel.co.uk/zh/resources/blog/junction-temperature-measurement/)的两篇文章讲得更深入。

## 代价是时间

![散热器温升随时间变化的曲线，起初上升很快，随后趋平，接近 72.8 K；在 150 秒时间常数的整数倍处作了标记，并标出此时读数所报出的损耗，从 38.3 W 到 60.2 W](../../../assets/power-electronics/prototype-and-measurement/p4-waiting.zh-CN.svg)

*图 5　接通损耗后散热器的温升，以及过早读数会报出什么；模型。*

散热器会储热，所以它的温升按时间常数 $$\tau$$（单位 s）跟随损耗的阶跃：

$$
\Delta T(t) = \Delta T_{\infty}\left(1 - e^{-t/\tau}\right)
$$

这里 $$\tau$$ 为 150 s。300 s 后的读数报出 52.4 W；要到 750 s 之后，读数才进入最终值的 0.7 % 以内。这段时间内负载和环境温度必须保持不变。

经引线、电路板或空气散走的热没有被计入；用加热器做校准，可以找出这些漏热。

## 全部损耗与效率

![损耗（W）坐标轴上的三个区间，中心都在 95.7 W：两个普通功率读数给出正负 71.0 W，两个精密读数给出正负 14.2 W，冷却液带走的热量给出正负 2.0 W](../../../assets/power-electronics/prototype-and-measurement/p4-compare.zh-CN.svg)

*图 6　用三种方法得到的逆变器损耗及各自的标准不确定度；三种测量的模型。*

量热计把整台变换器罩起来，用质量流量为 $$\dot m$$（kg/s）、比热容为 $$c_p$$（J/(kg·K)）的冷却液带走全部热量：

$$
P_{loss} = \dot m\,c_p\,\Delta T
$$

假设：水的比热容为 4180 J/(kg·K)，流量的不确定度为 1 %，每个温度读数的不确定度为 0.05 K，漏热的不确定度为 1 W。于是损耗的不确定度为 2.1 %，效率再由损耗和一个功率读数得到，后者的不确定度几乎无关紧要：

$$
\eta = 1 - \frac{P_{loss}}{P_{in}}
$$

即使量热计一直停留在 2.1 %，效率高于 93.5 % 时它也胜过精密仪器；要测的损耗更大时，它还会更准。

## 算例

逆变器工作在额定负载，每个功率读数用 0.5 % 的普通仪器（**假设**）。

1. 读数：输入 10095.7 W，输出 10000.0 W，所以损耗为 95.7 W。
2. 损耗的不确定度：√((50.5 W)² + (50.0 W)²) = 71.0 W。
3. 验证：对这样的读数做固定种子的仿真，其标准差为 70.9 W。按正态分布，其中 8.9 % 的损耗应为负值，仿真结果与此相符。
4. 按热量测：5 g/s 的水流过量热计，温升 4.58 K，损耗的不确定度为 2.0 W。
5. 效率：由两个读数得到 0.9905 ± 0.0070，由热量和输入功率得到 0.9905 ± 0.0002。

以上是采用假设仪器的模型结果，不是测量值。

## 动手试试

```sh
python labs/power-electronics/practice_efficiency.py
python labs/power-electronics/practice_efficiency.py --u-power 0.001
python labs/power-electronics/practice_efficiency.py --correlation 0.9
python labs/power-electronics/practice_efficiency.py --delay 1e-6
```

脚本只需要 Python。没有哪个 AIPE 工具计算测量不确定度，所以它用自己的固定种子蒙特卡罗仿真来检验公式，并在 `cross_check` 中说明跳过了什么。先预测：如果两个读数的误差以 0.9 的系数相关，损耗的不确定度仍是 71.0 W，还是更大或更小？

## 自测

1. 一台 2 kW 变换器的效率为 96 %。每个功率读数的不确定度为 0.2 %，彼此独立。损耗是多少？它的标准不确定度是多少？
2. 一台变换器的两个功率读数都偏高同样的 0.5 %。由它们算出的损耗错了多少？这对仪器意味着什么？
3. 电压通道和电流通道的延时相差 2 μs。功率因数为 0.5 时，50 Hz 的功率被读错多少？
4. 一个 0.8 K/W 的散热器（不确定度 3 %）温升 40 K（不确定度 0.5 K）。它带走多少损耗？它的不确定度是多少？
5. 接通 50 W 的损耗后，在两个时间常数时读取散热器温升。这个读数报出的损耗是多少？

<details><summary>答案</summary>

1. 输入 2000 W / 0.96 = 2083.3 W，损耗 83.3 W。不确定度 0.002 × √(2083.3² + 2000²) W = 5.8 W，即损耗的 6.9 %。
2. 损耗也只偏高它自身的 0.5 %，可以忽略。共有的误差会抵消，所以两个通道相互匹配比它们各自的绝对精度更重要。
3. tan φ = 1.732，ω t = 2π × 50 Hz × 2 μs = 0.000628 rad，所以误差为功率的 0.11 %。
4. 40 K / 0.8 K/W = 50 W。相对不确定度 √(0.03² + (0.5/40)²) = 3.25 %，即 1.6 W。
5. 1 − e⁻² = 最终温升的 86.5 %，所以读数报出 43.2 W。

</details>

## AIPE 中的应用

没有哪个 AIPE 工具进行测量或计算测量的不确定度。测量结果要与之比较的数据来自三个工具：[AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/component-stress.md) 计算各元件的电流，[AIPE Semiconductor Database](https://github.com/AIPE-Labs/AIPE-Semiconductor-Database/blob/v3.6.0/docs/loss-evaluation.md) 把开关管的电流变成计算出的损耗，[AIPE Thermal Design](https://github.com/AIPE-Labs/AIPE-Thermal-Design/blob/v0.3.2/docs/models.md) 把损耗变成散热器温度和结温。

Semiconductor Database 还定义了一种[测量记录格式](https://github.com/AIPE-Labs/AIPE-Semiconductor-Database/blob/v3.6.0/docs/measurement.md)，并说明，目前还没有任何损耗有实验室测量作为依据。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- Joint Committee for Guides in Metrology, *Evaluation of measurement data — Guide to the expression of uncertainty in measurement*, JCGM 100:2008：标准不确定度、不确定度传播律和包含因子。
- J. R. Taylor, *An Introduction to Error Analysis*, 2nd edition, University Science Books, 1997：不确定度传播一章。
- R. W. Erickson and D. Maksimović, *Fundamentals of Power Electronics*, 3rd edition, Springer, 2020：损耗与效率各章。

上一课：[开关波形的探测](probing-switching-waveforms.zh-CN.md)；本课建立在[损耗预算与效率曲线](../losses-and-thermal/loss-breakdown-and-efficiency-curves.zh-CN.md)之上。下一课：[预充电与变换器保护](precharge-and-converter-protection.zh-CN.md)。
