# 能量管理：规则调度与优化调度

> 模块：`re.energy-management` · 能量管理，第 1 课 · 难度：本科 · 建议用时：50 分钟 · 实验：`labs/renewable-energy/re_dispatch.py`

电站的电池此前按一条只看当前时刻的规则运行。电价让一些时段比另一些贵，而不会向前看的规则把电用在了便宜的时段。本课先算出这样做的代价，再去搜索最好的计划。

## 学完能做什么

- 说清调度问题：决定什么，受什么约束，代价是什么。
- 应用一条规则，并计算给定电价下一天的费用。
- 结合电价提出一个小型优化问题，用纯 Python 的搜索求解，并说出预测带来什么、预测错了要付出什么。

## 核心图

![一天中荷电状态的两条曲线和高峰时段的色带：按规则，色带开始时电池已回到一半；按最优计划，电池在整个色带内一路下降](../../../assets/renewable-energy/grid-integration-and-systems/re14-schedules.zh-CN.svg)

*图 1　一天中的荷电状态：按规则和按最优计划。*

两条曲线从同一个荷电状态开始，在同一个荷电状态结束，也都留在同一个窗口内。区别在于电什么时候用掉。规则把它用在夜里和日落后的第一个缺额上；最优计划把它留给色带，也就是从电网购电最贵的时段。

## 调度问题

![一天中的两幅图：上图是购电价格，傍晚有四个小时的色带价格更高，虚线是较低的上网电价；下图是电站的净功率，中午为正，在色带内负得最多](../../../assets/renewable-energy/grid-integration-and-systems/re14-problem.zh-CN.svg)

*图 2　事先知道的东西：电价和这一天的净功率。*

调度就是为一天中的每一步选定电池的功率。这里一步是一刻钟，所以共有 96 个决策。约束它们的是荷电状态的窗口、电池的电流、逆变器的额定功率，以及一天结束时的荷电状态，它要等于午夜时的值。

它们的代价是这一天的电费。设第 $$k$$ 步的购电价格为 $$c_k$$，上网电价为 $$c_{exp}$$，一步的时长为 $$\Delta t$$：

$$
C = \sum_k \left( p_{imp,k}\,c_k - p_{exp,k}\,c_{exp} \right) \Delta t
$$

电价是虚构的，不对应任何货币。其他参数都是假设的，这一天是合成的。

## 规则及其代价

![全天费用的三根横条：没有电池、按规则、按最优计划，一根比一根短](../../../assets/renewable-energy/grid-integration-and-systems/re14-cost.zh-CN.svg)

*图 3　电站三种运行方式下的全天费用。*

[混合电站：光伏、风电与电池共用一条直流母线](pv-storage-hybrid-system.zh-CN.md)中的规则是：有富余就充电，有缺额就放电。它从不看电价，却仍然降低了电费：本来要以很低的上网电价卖掉的电，顶替了本来要买的电。

它的弱点在时机。它放出的电量中，只有 6.8 kWh 落在高峰时段。

## 沿着一天搜索

![一天中的荷电状态图，带高峰时段的色带：规则的曲线，以及对应某一高峰电价的最优计划的曲线](../../../assets/renewable-energy/grid-integration-and-systems/re14-price.zh-CN.svg)

*图 4　对应某一高峰电价的最优计划。在 AIPE 网站上可以改变电价。*

搜索是倒着进行的。把荷电状态放到一个由若干档位组成的网格上，这里是 81 档。最后一步每个档位的代价是已知的：只允许结束在午夜荷电状态的那一档。于是对更早的每一步 $$k$$ 和每一档 $$s$$，通往终点的最便宜走法就是对下一档 $$s'$$ 的最便宜选择：

$$
J_k(s) = \min_{s'} \left[ c_k(s, s') + J_{k+1}(s') \right]
$$

其中 $$c_k(s, s')$$ 是这一步的电费。用[用 Python 做工程计算](../../foundations/computation/python-for-engineering-calculations.zh-CN.md)里的几行代码，就能从终点到起点填满这张表，再从起点到终点读出计划。

最优计划在高峰时段放电 16.3 kWh。高峰过后，它以低电价从电网充电 8.7 kWh，让一天结束在开始的地方。

## 预测值多少钱

![有云那一天费用的三根横条：规则、按晴天做的计划、按有云做的计划，一根比一根短](../../../assets/renewable-energy/grid-integration-and-systems/re14-forecast.zh-CN.svg)

*图 5　有云的那一天，三种运行方式。*

搜索事先知道了整整一天。真实的电站只有预测，而预测可能出错。在有云的那一天，按晴天做的计划花费 7.29，按有云做的计划花费 6.84。

规则完全不需要预测，那一天它花费 8.16。所以在这里，即使是按错了的天气做的计划也比它好。但这不是定律：如果预测错在傍晚，也就是钱所在的地方，损失可能比省下的还多。

## 算例

课程电站的合成日，采用虚构的电价。所有数值均为假设。

1. 17 h 到 21 h 购电每 kWh 0.30，其余时间 0.15。上网每 kWh 得 0.05。
2. 没有电池时，这一天花费 10.40。
3. 按规则花费 7.85。
4. 结束时回到一半荷电状态的最优计划花费 6.53：搜索比规则省下 1.32。
5. 办法是在高峰时段放电 16.3 kWh，而规则在这段时间只放电 6.8 kWh。
6. 如果按晴天做计划而当天有云，预测错误的代价是 0.45。

这些是带假设参数的模型的结果，不是测量值。

## 动手试试

```sh
python labs/renewable-energy/re_dispatch.py
python labs/renewable-energy/re_dispatch.py --peak-price 0.60
python labs/renewable-energy/re_dispatch.py --peak-price 0.15
```

脚本只需要 Python。它从 `plant_design.py` 取电站、这一天和电价。

先预测：把高峰电价降到与其他时段相同。最优计划还会从电网充电吗？

## 自测

1. 某一小时某地以每 kWh 0.30 购电 3 kWh；另一小时以 0.05 上网 2 kWh。这两个小时合计花费多少？
2. 一组电池能返回充入能量的 90 %。以每 kWh 0.15 买电留到以后用。放出来的每 kWh 成本是多少？
3. 按第 2 题的数字，后面那个时段的电价高于多少时，从电网充电才划算？
4. 一次搜索有 96 步、81 档，并从每一档尝试每一个下一档。它最多要算多少个单步电费？
5. 为什么搜索必须从一天的终点倒着进行？

<details><summary>答案</summary>

1. 3 × 0.30 − 2 × 0.05 = 0.80。
2. 0.15 / 0.9 = 每 kWh 0.167。
3. 高于每 kWh 0.167。
4. 96 × 81 × 81 = 629 856。电池的电流限值排除了其中的大部分。
5. 一个选择好不好，取决于它后面还能跟着什么。终点之后什么都没有，所以那里的代价是已知的；于是更早的每一步只需要知道它后面那一步。

</details>

## AIPE 中的应用

AIPE 还没有为电池排计划的工具；这些数字以实验脚本为准。它建立在上一课的实验之上，电站和电价只在 [`plant_design.py`](../../../labs/renewable-energy/plant_design.py) 中定义一次。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- MIT 15.031J — Energy Decisions, Markets, and Policies (Spring 2012), https://ocw.mit.edu/courses/15-031j-energy-decisions-markets-and-policies-spring-2012/
- MIT 6.061 — Introduction to Electric Power Systems (Spring 2011), https://ocw.mit.edu/courses/6-061-introduction-to-electric-power-systems-spring-2011/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[混合电站：光伏、风电与电池共用一条直流母线](pv-storage-hybrid-system.zh-CN.md)。
