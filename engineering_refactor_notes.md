# 从单文件脚本到工程化项目：这次重构的思路与过程

## 这份文档是做什么的

这份文档不是在讲“标准软件工程理论”，而是在结合你当前这个项目，解释一件更实际的事：

**一个原本全部写在单文件脚本里的优化模型，怎么一步步整理成更清晰、更适合维护的工程化结构。**

你之前的代码方式是很典型的科研和课程项目写法：

- 所有参数写在一个文件里
- 所有变量、约束、目标函数都写在一个脚本里
- 求解、打印结果、参数修改都混在一起

这种方式在“先把模型跑起来”阶段完全正常，但当项目开始进入下面这些情况时，就会变得越来越难维护：

- 需要频繁改参数
- 需要增加新的实验
- 需要修改输出形式
- 需要区分“建模代码”和“分析代码”
- 需要保留清晰的版本迭代过程

所以这次重构的目标，不是为了“看起来专业”，而是为了让代码更容易继续做下去。

## 原始脚本为什么会难维护

原始 [MOO_tssp.py](D:/Users/Desktop/Internship%20Preparation/USO_Project/MOO_tssp.py) 的核心问题，不是代码能不能跑，而是**职责混在一起**。

在一个文件里同时做了这些事：

- 定义价格参数、设备参数、排放参数
- 构造风电和太阳辐射场景
- 创建 Gurobi 变量
- 构造中间表达式
- 添加约束
- 设置目标函数
- 调用求解器
- 打印结果

这会带来几个具体问题：

### 1. 找东西很难

比如你想改 `epsilon`，你要在整个文件里找。

比如你想看风电和辐射场景是怎么生成的，也要在整个文件里找。

比如你想知道 `GWP_100` 是怎么计算的，也在同一个大文件里。

代码还能运行，但人读起来很累。

### 2. 修改一个地方时，容易误伤别处

如果所有逻辑都写在一起，那么：

- 改参数时可能碰到模型结构
- 改输出时可能不小心改到求解逻辑
- 改场景时可能影响成本和排放表达式

这种风险不是因为模型错了，而是因为结构没有边界。

### 3. 很难扩展实验

优化模型项目后面通常不会只跑一次。

你后面可能会做：

- 改不同的 `epsilon`
- 做敏感性分析
- 比较不同参数组合
- 导出不同格式的结果

如果这些都继续堆在一个脚本里，文件会越来越长，而且每次改动都不清晰。

## 这次重构没有一步到位，而是分阶段做

这次不是直接从脚本跳到复杂工程，而是分成了几个阶段。

### 阶段 1：保留原始脚本

我们先保留了 [MOO_tssp.py](D:/Users/Desktop/Internship%20Preparation/USO_Project/MOO_tssp.py) 不动。

这样做的原因很重要：

- 原始代码是最直接的参照物
- 后面每次重构都能对照验证
- 学习时可以清楚看到“改之前”和“改之后”

这一步的原则是：

**原始脚本不是要删掉，而是要保存。**

### 阶段 2：先做单文件重构

我们先做了 [MOO_tssp_refactored.py](D:/Users/Desktop/Internship%20Preparation/USO_Project/MOO_tssp_refactored.py)。

这个阶段还没有拆成很多文件，只做了这些整理：

- 用数据类整理参数
- 把场景生成抽成函数
- 把建模过程抽成函数
- 把结果输出抽成函数
- 增加 `main()` 入口

这个阶段的目标不是工程化，而是先把“混乱的单文件”整理成“结构清楚的单文件”。

这是很重要的一步，因为如果你直接从混乱脚本拆成很多文件，往往会变成：

- 原来的混乱逻辑被复制到多个文件里
- 文件变多了，但结构并没有真的清楚

所以正确顺序通常是：

1. 先整理单文件内部结构
2. 再拆成多文件

### 阶段 3：拆成第一版工程化文件

之后我们把单文件内容拆到了多个 `.py` 文件中。

最初那版拆法是偏“技术动作”导向的，比如：

- `variables.py`
- `constraints.py`
- `expressions.py`
- `solver.py`

这种拆法的优点是：

- 每个文件只做一种建模动作
- 技术上比较清楚

但它有一个问题：对于建模项目来说，不一定最符合人的理解方式。

因为你读项目时，通常不会先问：

- 变量在哪个文件？
- 约束在哪个文件？

你更常问的是：

- 参数在哪？
- 场景怎么来的？
- 模型在哪建？
- 成本和 GWP 怎么算？
- 实验入口在哪？

所以后面我们继续优化了结构。

## 为什么最后采用现在这套“中等复杂度结构”

现在的工程化主结构在 [src/uso](D:/Users/Desktop/Internship%20Preparation/USO_Project/src/uso)。

目录是：

```text
src/uso/
├─ core/
├─ data/
├─ scenarios/
├─ model/
├─ analysis/
├─ reporting/
└─ experiments/
```

这套结构比之前更清楚，原因是它按**工作流职责**拆，而不是只按“代码技术动作”拆。

### `core/`

放项目运行时的顶层配置和共享类型。

这里解决的是：

- 这个项目怎么组织运行
- 模块之间传什么数据结构

当前文件：

- [src/uso/core/config.py](D:/Users/Desktop/Internship%20Preparation/USO_Project/src/uso/core/config.py)
- [src/uso/core/types.py](D:/Users/Desktop/Internship%20Preparation/USO_Project/src/uso/core/types.py)

### `data/`

放静态参数。

这里解决的是：

- 价格是多少
- 设备参数是多少
- 排放因子是多少
- 场景离散点是多少

当前文件：

- [src/uso/data/parameters.py](D:/Users/Desktop/Internship%20Preparation/USO_Project/src/uso/data/parameters.py)

这一步很关键，因为它把“参数”从“建模动作”里剥离出来了。

### `scenarios/`

放随机场景生成逻辑。

这里解决的是：

- 风电和太阳辐射怎么组合
- 场景概率怎么计算

当前文件：

- [src/uso/scenarios/generator.py](D:/Users/Desktop/Internship%20Preparation/USO_Project/src/uso/scenarios/generator.py)

这样以后如果你想改成别的采样方法，只需要动这一层。

### `model/`

放 Gurobi 建模核心。

这里解决的是：

- 变量怎么建
- 表达式怎么构造
- 约束怎么加
- 目标函数怎么设
- 模型怎么求解

当前文件：

- [src/uso/model/builder.py](D:/Users/Desktop/Internship%20Preparation/USO_Project/src/uso/model/builder.py)

这里目前仍然只有一个文件，这是有意的。

原因是当前项目还不算大到必须再拆成：

- `variables.py`
- `constraints.py`
- `objective.py`

如果现在继续细拆，文件数量会增多，但学习成本也会明显增加。

所以这次我们做的是“中等复杂度结构”，不是“最大程度细拆”。

### `analysis/`

放模型结果指标分析。

这里解决的是：

- `cost1`、`cost2`、`cost3`
- `GWP_100`
- 各种 GWP 分项
- 汇总结果如何组织

当前文件：

- [src/uso/analysis/metrics.py](D:/Users/Desktop/Internship%20Preparation/USO_Project/src/uso/analysis/metrics.py)

把这部分单独拿出来很重要，因为：

**建模不等于分析。**

模型负责“求”，分析负责“怎么看求出来的结果”。

### `reporting/`

放输出逻辑。

这里解决的是：

- 怎么把结果打印到终端

当前文件：

- [src/uso/reporting/console.py](D:/Users/Desktop/Internship%20Preparation/USO_Project/src/uso/reporting/console.py)

这一步的意义是把“结果怎么显示”从“结果怎么算”里分开。

### `experiments/`

放实验入口。

这里解决的是：

- 默认单次运行怎么组织

当前文件：

- [src/uso/experiments/single_run.py](D:/Users/Desktop/Internship%20Preparation/USO_Project/src/uso/experiments/single_run.py)

以后你要增加：

- `epsilon` 扫描
- 敏感性分析
- 多组实验

都应该继续放在这一层。

## 这次重构具体做了哪些动作

从操作角度看，这次重构做的事可以概括成下面几步。

### 第一步：识别脚本里的职责块

先不急着拆文件，而是先问：

原始脚本里有哪些天然的职责块？

我们识别出的块包括：

- 参数
- 场景
- 模型构建
- 成本与排放指标
- 结果输出
- 运行入口

这一步非常重要。

如果你不先做职责识别，而是直接“看到一段代码就拆一个文件”，最后结构往往会很碎。

### 第二步：决定哪些要单独成层，哪些先合并

不是每个职责都值得马上单独拆成很多文件。

我们这次的判断是：

- 参数：单独成层
- 场景：单独成层
- 模型：单独成层
- 分析：单独成层
- 输出：单独成层
- 实验：单独成层

但在 `model/` 层内部，没有继续拆成更多文件，而是先集中在 `builder.py`。

这是工程化里的一个很重要的原则：

**分层要清楚，但文件粒度要适中。**

### 第三步：调整入口

新的工程化结构不再直接依赖旧的 `uso_model/`，而是改成：

- [main.py](D:/Users/Desktop/Internship%20Preparation/USO_Project/main.py)
- [src/uso/experiments/single_run.py](D:/Users/Desktop/Internship%20Preparation/USO_Project/src/uso/experiments/single_run.py)

`main.py` 的职责变得很简单：

- 把 `src/` 加进 `sys.path`
- 调用默认实验入口 `run()`

这种写法比“把所有代码都堆在 main.py 里”清楚很多。

### 第四步：同步更新文档

工程化不是只改代码结构，还要同步改说明文件。

这次同步更新了：

- [README.md](D:/Users/Desktop/Internship%20Preparation/USO_Project/README.md)
- [code_map.md](D:/Users/Desktop/Internship%20Preparation/USO_Project/code_map.md)

这是一个很值得养成的习惯。

因为如果目录结构改了，但 README 和 code_map 还是旧的，项目表面上“工程化了”，实际上别人还是看不懂。

### 第五步：删除旧结构，避免两套结构并存

之前存在一套旧的 `uso_model/`。

如果新结构已经确认可用，但旧结构还一直保留，就会出现一个坏处：

- 目录里同时存在两套工程化实现
- 后面自己都会搞不清该改哪一套

所以这次在确认新的 `src/uso/` 跑通之后，把旧的 `uso_model/` 移除了。

这里的前提是：

**旧结构不是原始脚本。**

原始脚本需要保留，旧的中间结构不一定需要永远保留。

## 这次重构里最重要的判断，不是“怎么写”，而是“怎么分”

很多人第一次学工程化时，会把注意力放在：

- Python 包怎么写
- `__init__.py` 是干什么的
- 怎么 import

这些当然重要，但对你这个阶段来说，真正更重要的是：

**先学会怎么判断职责边界。**

这次最核心的判断，其实是下面这些：

- 参数属于 `data`
- 场景属于 `scenarios`
- Gurobi 求解属于 `model`
- 成本和排放口径属于 `analysis`
- 打印属于 `reporting`
- 单次实验入口属于 `experiments`

只要你能把这些边界想清楚，技术实现反而是后面的事。

## 以后你自己重构时，可以按这个步骤做

以后如果你再遇到一个脚本项目，可以按下面这套顺序做。

### 1. 先保留原始脚本

不要上来就覆盖原文件。

先保留一份最原始代码，这样：

- 能对照
- 能回退
- 能学习前后变化

### 2. 先做单文件整理

先问：

- 参数能不能集中
- 场景能不能抽函数
- 模型能不能抽函数
- 输出能不能抽函数
- 能不能有 `main()`

这一步是为了让逻辑先清楚。

### 3. 再识别职责层

问自己：

- 哪些是数据
- 哪些是模型
- 哪些是分析
- 哪些是输出
- 哪些是实验入口

### 4. 按职责建目录，不要一开始拆太碎

先做成：

- `data`
- `scenarios`
- `model`
- `analysis`
- `reporting`
- `experiments`

如果以后某一层变大，再继续细拆。

### 5. 每次重构后都验证

这次我们每一阶段都做了验证：

- `py_compile`
- 实际运行 `python main.py`
- 确认目标值没变

这是工程化里非常关键的一步：

**结构改了，不代表行为不能变。**

重构最重要的要求之一，就是“整理结构，但尽量不改计算结果”。

### 6. 同步更新文档

目录结构一改，至少同步改：

- README
- code_map

否则后面的自己会先被文档误导。

## 这次重构中，你最值得记住的三个原则

### 原则 1：先整理，再拆分

不要从混乱脚本直接拆成很多文件。

先把单文件内部逻辑整理清楚，再拆。

### 原则 2：按职责分层，不按长度切文件

不是“超过 300 行就拆一个文件”，而是：

- 这是参数吗
- 这是建模吗
- 这是分析吗
- 这是输出吗

职责不同，就该分开。

### 原则 3：拆到刚刚好，不要过度设计

这次没有把所有内容拆成十几个极细文件，就是因为当前项目还没有大到那一步。

工程化不是拆得越细越好，而是：

**当前规模下，最清楚、最稳定、最容易继续做下去。**

## 现在这套结构以后还可以怎么继续升级

如果这个项目继续做大，下一步最自然的升级方向是：

### 升级 1：把 `model/builder.py` 再拆细

如果 `builder.py` 以后继续变长，可以拆成：

- `variables.py`
- `constraints.py`
- `objective.py`
- `builder.py`

### 升级 2：增加更多实验脚本

在 `experiments/` 下增加：

- `epsilon_scan.py`
- `sensitivity_analysis.py`

### 升级 3：增加结果导出

在 `reporting/` 下增加：

- `csv_export.py`
- `excel_export.py`

### 升级 4：增加测试

增加：

```text
tests/
```

去验证：

- 场景生成结果
- 参数装配
- 模型能否成功构建
- 关键指标是否可提取

## 最后一句最实用的话

工程化的本质，不是把项目变复杂，而是把**原本混在一起的东西分开**。

你这次项目里，最重要的进步不是多了多少目录，而是开始学会区分：

- 什么是参数
- 什么是场景
- 什么是建模
- 什么是分析
- 什么是输出
- 什么是实验入口

只要这个判断能力建立起来，以后你再写任何优化模型、数据分析项目，都会更容易往工程化方向走。
