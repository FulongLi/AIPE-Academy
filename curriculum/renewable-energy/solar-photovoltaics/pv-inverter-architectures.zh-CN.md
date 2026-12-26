# 从阵列到电网：系统结构与直流母线

> 模块：`re.pv-systems` · 光伏系统、逆变器与并网接口，第 2 课 · 难度：本科 · 建议用时：50 分钟 · 实验：`labs/renewable-energy/re_pv_inverter_sizing.py`

组件与电网之间有一台或多台变换器，它们放在哪里，决定了遮挡的代价和阵列的容量配置。其中最后一台是逆变器，它还有一项容易被忽略的任务：来多少功率，就必须送出多少。

## 学完能做什么

- 比较集中式、组串式和组件级变换：各自跟踪什么，遮挡在其中各损失多少。
- 按逆变器配置阵列：电压窗口、电流、两个额定功率之比和限功率。
- 解释直流母线的电压环，并列出并网侧逆变器除了送出功率之外还要做什么。

## 核心图

![同一条交流母线上的三幅单线图：两个组串并联后接一台逆变器；两个组串各经一台变换器接到直流母线，再接一台逆变器；两块组件各接一台逆变器](../../../assets/renewable-energy/solar-photovoltaics/re05-architectures.zh-CN.svg)

*图 1　跟踪器可以放的三个位置：阵列、组串、组件。*

[最大功率点跟踪](maximum-power-point-tracking.zh-CN.md)已经说明，一个跟踪器保持一个电压。集中式结构里所有组串共用这个电压。

每个组串配一台变换器时，每个组串有自己的电压。组件级结构里，每块组件有自己的变换器和自己的最大功率点。

课程电站用一台 Boost 变换器带两个组串，后面接一台逆变器。它的所有参数都是假设的。

## 遮挡在各种结构中的代价

![四根水平条，横轴从 8 千瓦起：无遮挡的阵列，然后是有一块组件被遮挡时的组件级、组串式和集中式变换，一根比一根短](../../../assets/renewable-energy/solar-photovoltaics/re05-shade.zh-CN.svg)

*图 2　有一块组件被遮挡时，跟踪器放在三个位置上的阵列功率。*

取[组件、组串与遮挡](pv-modules-strings-and-partial-shading.zh-CN.md)里那块被遮挡的组件，处于 500 W/m²，位于两个组串之一。

组件级结构里只有被遮挡的组件自己少发电：8.72 kW。每个组串一个跟踪器时，被遮挡的组串旁路这块组件，另一个组串不受影响：8.60 kW。整个阵列只有一个跟踪器时，它必须找一个对两个组串都凑合、对哪个都不合适的电压：8.55 kW。

这里差别不大，因为 36 块组件中只有一块被遮挡。遮挡越多差别越大，而这些差别是用变换器换来的：组件级要 36 台，每台都有自己的损耗和成本，这个比较没有把它们算进去。

## 按逆变器配置阵列

![直流母线处阵列功率的 24 小时曲线，像一座正午最高的山；一条水平虚线表示逆变器能接受的功率](../../../assets/renewable-energy/solar-photovoltaics/re05-ratio.zh-CN.svg)

*图 3　合成日中阵列在直流母线处的功率与逆变器的对比。在 AIPE 网站上可以改变组串数。*

配置阵列要做三项检查。电压：低温下组串的开路电压 749 V 低于 800 V 的母线，组串并联不改变它。电流：每加一个组串电流就增大，变换器和电缆必须承受得住。功率，用两个额定功率之比表示：

$$
r = \frac{P_{array,rated}}{P_{inverter,rated}}
$$

这个比值大于 1 很常见，因为阵列很少达到额定功率，[阵列上的阳光](solar-resource-and-array-yield.zh-CN.md)已经说明了这一点。当阵列提供的功率确实超过逆变器能接受的功率时，跟踪器离开最大功率点，多余的部分就不再收取。这就是限功率。

## 直流母线和它的电压环

![一幅框图：直流电压的误差经过 PI 控制器，给出有功电流的给定值；电流环给出送入电网的功率，阵列的功率减去它，差值给电容充电](../../../assets/renewable-energy/solar-photovoltaics/re05-link.zh-CN.svg)

*图 4　直流母线的电压环。*

直流母线的电容 $$C$$ 是一个储能元件，而且很小。它的电压 $$v_{dc}$$ 随流入功率 $$p_{in}$$ 与流出功率 $$p_{out}$$ 之差变化：

$$
C\,v_{dc}\,\frac{dv_{dc}}{dt} = p_{in} - p_{out}
$$

流入多少由跟踪器决定。所以逆变器必须送出恰好能让电压不动的功率：电压误差经过 PI 控制器，给出 [dq 坐标系与电流环](../../power-electronics/ac-dc-and-dc-ac/dq-frame-and-current-loop.zh-CN.md)里有功电流 $$i_d$$ 的给定值。设电网相电压的峰值为 $$\hat V$$，则

$$
p_{out} = \tfrac{3}{2}\,\hat V\,i_d
$$

这是套在内环外面的外环，与[级联环路、限幅与抗积分饱和](../../power-electronics/modelling-and-control/cascaded-loops-limits-and-anti-windup.zh-CN.md)里的结构相同。电站的直流母线储存 320 J，只够额定功率用 32 ms，所以这个环没有时间可以浪费。

## 逆变器还要做什么

![一幅单线图：从直流母线经逆变器、滤波器和断路器到电网；控制器取得电流和电压，给出开关信号和给断路器的指令](../../../assets/renewable-energy/solar-photovoltaics/re05-duties.zh-CN.svg)

*图 5　电站的并网侧和它的控制器。*

送出功率只是三项任务之一。逆变器必须同步：它的电流要跟随它所测得的电网电压的频率和相位。它必须限制电流，因为开关器件只能承受设计允许的电流；到了限值，电压环再也送不出更多功率，跟踪器就得让步。

电网的电压或频率离开允许的工作范围时，或者电网消失时，它还必须脱网。什么时候脱、多快脱，由并网规范规定。各地的规范不同，这里不转载。

## 算例

课程电站的阵列接在它的 10 kW 逆变器上，取合成日。所有数值均为假设。

1. 两个组串额定 8.84 kW，比值为 0.88。它们在直流母线处的峰值是 7.77 kW，没有限功率，送入电网 52.4 kWh。
2. 三个组串额定 13.3 kW，比值为 1.33。它们最多提供 11.65 kW，而逆变器只能接受 10.12 kW。
3. 这时逆变器在 3.5 h 里舍弃 3.6 kWh，是阵列所提供能量的 4.5 %，送入电网 75.1 kWh。
4. 1 mF、800 V 的直流母线储存 320 J。

以上是对一座假设的电站和一个合成日的计算，不是测量值。

## 动手试试

```sh
python labs/renewable-energy/re_pv_inverter_sizing.py
python labs/renewable-energy/re_pv_inverter_sizing.py --strings 3
python labs/renewable-energy/re_pv_inverter_sizing.py --strings 4
```

脚本只需要 Python。阵列、逆变器和合成日取自 `plant_design.py`，被遮挡的组串取自遮挡那一课的实验。

先预测：第四个组串使三个组串的阵列增大三分之一。送入电网的能量也增加三分之一吗？

## 自测

1. 额定 6 kW 的阵列接在额定 5 kW 的逆变器上。两个额定功率之比是多少？
2. 晴天里这个阵列在直流母线处最多提供 5.3 kW，逆变器能接受 5.1 kW。有没有限功率？
3. 2 mF 的直流母线处于 700 V，流入比流出多 2.8 kW。电压上升得多快？
4. 给阵列并联一个组串。三项检查中哪些会变？
5. 为什么组件级变换在遮挡下损失最小？它的代价是什么？

<details><summary>答案</summary>

1. 6 kW/5 kW = 1.2。
2. 有，在正午前后：阵列提供的功率中最多有 0.2 kW 没有收取。
3. $$dv/dt = \Delta p/(C\,v)$$ = 2800 W/(0.002 F × 700 V) = 2000 V/s，即每毫秒 2 V。
4. 电流和额定功率之比增大。电压不变：并联的组串共用一个电压。
5. 每块组件都工作在自己的最大功率点，被遮挡的组件拖不住别的组件。代价是每块组件要一台变换器。

</details>

## AIPE 中的应用

目前还没有 AIPE 工具按逆变器配置阵列；这些数以本实验为准。逆变器就是电力电子课程里的那一台（`inverter_core.py`），电站的额定功率、直流母线和电网电压都取自那里。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- MIT EC.S07 — Photovoltaic Solar Energy Systems (Fall 2004), https://ocw.mit.edu/courses/ec-s07-photovoltaic-solar-energy-systems-fall-2004/
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

本课由 AIPE Academy 参照上述课程的学术范围独立编写。MIT OpenCourseWare 是外部教育资源，按其自身许可发布（一般为 CC BY-NC-SA 4.0）。AIPE Academy 与 MIT 没有隶属关系，也未获其背书。

上一课：[阵列上的阳光：资源、温度与发电量](solar-resource-and-array-yield.zh-CN.md)。下一课：[储能：能量、功率与循环次数](../energy-storage/storage-technologies-and-sizing.zh-CN.md)。
