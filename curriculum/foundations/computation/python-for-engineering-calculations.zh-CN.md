# 用 Python 做工程计算

> 模块：`f.computation` · 计算与数值方法，第 1 课 · 难度：入门 · 建议用时：50 分钟 · 实验：`labs/foundations/engineering_calculation.py`

本课程的每一课都配有一个小的 Python 程序，课里的数都由它算出。本课讲怎样读、怎样运行、怎样编写这样的程序，使它的结果值得信任。

## 学完能做什么

- 让计算全程使用国际单位，只在数值进入或离开程序的地方换算。
- 编写带命名参数的函数，让它返回带单位的数值。
- 加上能叫停错误结果的检查，并用容差来比较算出的数。

## 核心图

![四个用箭头相连的方框：小型变换器带单位的已知量、三个公式、带单位的结果，以及三项检查](../../../assets/foundations/computation/p1-chain.zh-CN.svg)

*图 1　小型变换器的一次计算，画成一条由数值组成的链。*

## 数带着单位，程序却不带

![对数坐标上的三根柱：按给定电感算出的纹波，以及同样的数字配上大一千倍和小一千倍的词头时算出的纹波](../../../assets/foundations/computation/p1-prefix.zh-CN.svg)

*图 2　同样的数字，三种词头。*

在 Python 看来，`150` 只是一个数，别的什么也不是。单位只存在于输入者的脑子里，词头写错了，程序一声不吭。图 2 给出这样做的代价。

防止出错的规则是：在程序内部，所有量一律使用不带词头的国际单位，例如伏、安、亨、法、秒和赫。词头只用两次：数值输入时一次，结果打印时一次。

```python
MILLI, MICRO, KILO = 1e-3, 1e-6, 1e3
inductance = 150 * MICRO      # typed as 150 μH, kept in henries
frequency = 100 * KILO        # typed as 100 kHz, kept in hertz
amps = (24 - 12) * 0.5 / (inductance * frequency)
print(f"{amps:.2f} A, or {amps / MILLI:.0f} mA")
```

```text
0.40 A, or 400 mA
```

## 参数有名字的函数，自带单位的结果

![三个方框，各有一次函数调用和它返回的纹波：全部取默认值、换一个频率、换一个电感](../../../assets/foundations/computation/p1-calls.zh-CN.svg)

*图 3　同一个函数的三次调用。*

要反复使用的计算就写成函数。它的参数有名字，也有默认值，所以调用时只需写出与设计点不同的部分，谁也不必记住五个数的先后顺序。

算例中的函数 `ripple` 就在实验脚本里。在 `labs/foundations` 文件夹中启动 Python 并导入它；本课的代码块在同一次会话里前后相接。

```python
from engineering_calculation import ripple
result = ripple(frequency=200e3)
print(result["current_ripple"])
```

```text
{'value': 0.2, 'unit': 'A'}
```

函数返回一个字典，其中每个量都是一对 `value` 和 `unit`。本课程的每个实验都按这种形式把结果打印成 JSON 文本，人和别的程序都能读。

## 一个数大约有 16 位有效数字

![对数坐标上从左到右上升的五个点：累加之和的相对误差随累加次数增大，远高于单次运算的舍入](../../../assets/foundations/computation/p1-rounding.zh-CN.svg)

*图 4　反复累加 10 μs 得到的时间，与它本应等于的乘积相比。*

Python 用二进制保存 `0.1` 这样的数（浮点数），大约有 16 位有效数字。大多数十进制小数无法精确表示，所以大多数运算都有一点舍入。

```python
import math
print(0.1 + 0.2)
print(0.1 + 0.2 == 0.3)
print(math.isclose(0.1 + 0.2, 0.3))
```

```text
0.30000000000000004
False
True
```

由此得到两个习惯。算出来的数绝不用 `==` 比较；要用 Python 自带的 `math` 模块里的 `math.isclose` 问它们在容差之内是否一致。这个容差是相对的，所以本应为零的值要另外给出 `abs_tol`。

也不要靠反复累加步长来得到时间，因为舍入会像图 4 那样越积越多；用计数器乘以步长，只舍入一次。

## 能叫停错误结果的检查

![两组柱：按正确公式，电流的上升量和下降量相等；按带一处错误的公式，上升量大于下降量](../../../assets/foundations/computation/p1-balance.zh-CN.svg)

*图 5　一个周期内电感电流的上升量和下降量，分别按正确公式和带一处错误的公式计算。*

能运行的程序还不一定是正确的程序。有三类检查，各只需一两行代码，后两类的做法都是用两条途径算同一个量。

检查输入：电感为负，或者输出电压高于输入电压，程序就抛出 `ValueError`。断言平衡：一个周期里电流降多少就升多少。试一个极限情形：频率提高到 1000 倍，纹波必须变成原来的 1/1000。

`assert` 用来发现程序自身的错误，用 `-O` 启动 Python 时它会被去掉；使用者可能输错的内容，要用 `raise ValueError` 拒绝。

图 5 显示一项平衡检查怎样起作用。函数的一个变体让电流在整个周期里都上升，这是很容易犯的错，断言把它拦了下来：

```text
AssertionError: balance broken: up 0.8 A, down 0.4 A
```

## 参数扫描，再把它画出来

![上图是某一开关频率下围绕平均值的三角波电感电流；下图是八个频率下的纹波，随频率升高而下降](../../../assets/foundations/computation/p1-sweep.zh-CN.svg)

*图 6　某一开关频率下的电感电流，以及整个扫描得到的纹波；频率在 AIPE 网站上可调。*

函数可以放在循环里调用。对一串数值计算同一个量叫作参数扫描，它能显示出单个数显示不了的趋势。

```python
for kilohertz in (50, 100, 200):
    amps = ripple(frequency=kilohertz * KILO)["current_ripple"]["value"]
    print(f"{kilohertz:4d} kHz  {amps:.2f} A  " + "#" * round(amps * 20))
```

```text
  50 kHz  0.80 A  ################
 100 kHz  0.40 A  ########
 200 kHz  0.20 A  ####
```

一行行的 `#` 已经是一幅图了。本课程的实验只打印数；画图是可选的，要加 `--plot` 选项，它需要 matplotlib 这个软件包，没有安装时会明确告知。图 6 是本仓库的一个脚本用同样这几行数画出来的。

## 算例

小型变换器：输入 24 V，输出 12 V，150 μH，100 μF，负载 4.8 Ω，开关频率 100 kHz。纹波由实验里的一个函数算出；负载电流、功率以及电荷和功率这两项平衡，由实验的 `analyse` 在它外面计算：

```python
def ripple(v_in=24.0, v_out=12.0, inductance=150e-6, capacitance=100e-6, frequency=100e3):
    """Peak-to-peak ripple of the inductor current and of the capacitor voltage."""
    if not all(math.isfinite(x) and x > 0 for x in (v_in, v_out, inductance, capacitance, frequency)):
        raise ValueError("every input must be positive and finite")
    if v_out >= v_in:
        raise ValueError("the output voltage must be below the input voltage")
    duty = v_out / v_in
    rise = (v_in - v_out) * duty / (inductance * frequency)
    fall = v_out * (1.0 - duty) / (inductance * frequency)
    assert math.isclose(rise, fall), f"balance broken: up {rise:.3g} A, down {fall:.3g} A"
    return {"current_ripple": {"value": rise, "unit": "A"},
            "voltage_ripple": {"value": rise / (8.0 * frequency * capacitance), "unit": "V"}}
```

1. 已知量：默认值就是这台变换器，用的是国际单位。第一条 `if` 语句拒绝不是正的有限值的输入，第二条拒绝不低于输入电压的输出电压。
2. 工作点：占空比为 0.5，周期为 10 μs。
3. 电流纹波：电流上升 0.40 A，下降 0.40 A，断言通过。
4. 电压纹波：函数的最后一行给出 5.0 mV。
5. 相对于 2.5 A 的负载电流，纹波为 16 %，电流峰值为 2.70 A。
6. 功率平衡：电源送出 30 W，负载得到 30 W。
7. 带错误的变体算出上升 0.80 A，而下降是 0.40 A，于是被拒绝。

以上是对理想元件的计算，不是测量值。

## 动手试试

```sh
python labs/foundations/engineering_calculation.py
python labs/foundations/engineering_calculation.py --frequency 200e3
python labs/foundations/engineering_calculation.py --inductance 150e-3
```

脚本只需要 Python。输出是 JSON：本课的数值在 `operating_point`、`ripple` 和 `checks` 各段，被拒绝的变体在 `wrong_formula`，参数扫描在 `against_frequency`。

第三条命令就是图 2 的词头错误。脚本照常运行并打印结果，因为没有哪项检查能知道你的本意。先预测：第二条命令打印出的电流纹波是多少？

## 自测

1. 一只 470 nF 的电容被输入成 `470e-6`。数值错了多少倍，偏大还是偏小？
2. `0.1 + 0.2 == 0.3` 在 Python 里得到什么？这个比较应该怎样写？
3. `ripple(inductance=300e-6)` 返回的电流纹波和电压纹波各是多少？
4. 一个没有检查的函数给小型变换器算出 0.8 A 的电流纹波。哪一项平衡本可以发现它？这项平衡比较的是什么？
5. 一次仿真需要 一百万步、每步 10 μs 之后的时间。为什么用计数器乘以步长比把步长累加 一百万次好？

<details><summary>答案</summary>

1. 470 nF 以法为单位是 `470e-9`。输入的值大了 1000 倍。
2. `False`，因为这个和被存成一个打印出来是 `0.30000000000000004` 的数。应写成 `math.isclose(0.1 + 0.2, 0.3)`，结果是 `True`。
3. 电感是原来的两倍，所以是 0.20 A；电压纹波为 0.20 A/(8 × 100 kHz × 100 μF) = 2.5 mV。
4. 伏秒平衡：导通时间内电流的上升量，对比周期其余时间内的下降量。正确的值是 0.4 A 和 0.4 A；上升 0.8 A 就降不回来。
5. 每次加法都有舍入，舍入越积越多：累加 一百万次后，实验得到的相对误差约为 `2e-11`，而一次乘法只舍入一次，约为 `1e-16`。

</details>

## AIPE 中的应用

本课程的每个实验都遵守[课程编写指南](../../../docs/curriculum-guide.md)第 4 节的约定，[`labs/buck_open.py`](../../../labs/buck_open.py) 是它的范例：国际单位、带单位的结果、拒绝无效输入、JSON 输出。[开关单元](../../power-electronics/dc-dc-conversion/switching-cells-and-steady-state-balance.zh-CN.md)一课的实验用同样的平衡计算本课的纹波。

逆变器各课的实验，例如[正弦脉宽调制](../../power-electronics/ac-dc-and-dc-ac/sine-triangle-pwm.zh-CN.md)，在装有 AIPE 工具时还会把自己的结果与该工具的结果对比，没有安装时则说明跳过了哪一部分。本课不需要任何 AIPE 工具。

## 参考资料

延伸阅读；本课没有转载以下任何内容。书目信息尚未联网核对。

- A. B. Downey, *Think Python: How to Think Like a Computer Scientist*, 第 2 版, O'Reilly Media, 2015：变量、函数和字典各章。
- H. P. Langtangen, *A Primer on Scientific Programming with Python*, 第 5 版, Springer, 2016：用公式计算、函数和循环各章。
- D. Goldberg, "What every computer scientist should know about floating-point arithmetic", *ACM Computing Surveys*, 第 23 卷第 1 期, 1991：舍入及其后果。

上一课：[相量、阻抗与交流功率](../circuits/phasors-impedance-and-ac-power.zh-CN.md)。下一课：[电路方程的数值积分](numerical-integration-of-circuit-equations.zh-CN.md)。
