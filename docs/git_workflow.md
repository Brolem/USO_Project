# Git 提交节奏建议

## 目标

这个项目更适合用“按阶段留痕”的方式提交，而不是等全部改完再一次性提交。

你现在的核心需求不是团队协作，而是：

- 能看清代码是怎么一步步演化的
- 能回退到某个中间版本
- 能对照学习“脚本代码如何变成工程化项目”

因此，提交应该围绕“结构变化”和“认知阶段”来划分，而不是只围绕“今天写了多少代码”。

## 推荐的版本演化顺序

建议按下面的顺序提交。

### 1. 原始脚本入库

先把最原始的脚本版本单独提交一次。

这个提交的意义是：

- 固定最初版本
- 以后所有工程化修改都有参照物

提交信息建议：

```text
init: add original optimization script
```

### 2. 单文件重构版入库

把 `MOO_tssp_refactored.py` 单独作为第二次提交。

这个阶段先不追求多文件，只做：

- 参数结构化
- 入口函数化
- 建模流程模块化

提交信息建议：

```text
refactor: reorganize original script into single-file structured version
```

### 3. 工程化目录结构第一次落地

当你开始拆成 `src/`、`data/`、`model/`、`analysis/` 这类目录时，单独做一次提交。

这个提交关注的是“目录结构变化”，不是实验结果。

提交信息建议：

```text
refactor: introduce project package structure
```

### 4. 核心模块分层完成

当参数、场景、模型、分析、输出这些职责已经分别放到合适目录后，再做一次提交。

这个提交关注的是“职责边界清晰化”。

提交信息建议：

```text
refactor: separate data scenario model analysis and reporting layers
```

### 5. README 和 code_map 完善

文档更新最好单独提交，不要混在大段代码修改里。

因为文档本身也是版本演化的一部分。

提交信息建议：

```text
docs: document project structure and usage
```

### 6. 注释迁移与文档同步

当你把原始脚本或单文件重构版里的领域注释迁移到工程化文件时，建议单独提交一次。

这类提交本质上属于“可读性增强”和“知识迁移”，不应该混到功能修改里。

提交信息建议：

```text
docs: migrate domain comments into engineered modules
refactor: improve domain comments across engineered code
```

### 7. 新实验入口或新分析功能

以后如果加：

- `epsilon` 扫描
- 敏感性分析
- 结果导出
- 图表生成

尽量一项功能一个提交。

提交信息建议：

```text
feat: add epsilon scan experiment
feat: export optimization results to csv
feat: add lifecycle emission summary
```

### 8. 纯修复单独提交

如果只是修 bug，不要和结构调整混在一起。

提交信息建议：

```text
fix: correct GWP aggregation logic
fix: handle zero remaining storage energy
```

## 适合这个项目的提交原则

### 原则 1：一次提交只表达一个明确意图

例如：

- 这次是在“保留原始脚本”
- 这次是在“把单文件整理清楚”
- 这次是在“拆成工程化目录”
- 这次是在“增加实验脚本”

不要把这些混成一个提交。

### 原则 2：结构调整和功能调整分开

比如：

- “移动文件、改目录”是结构调整
- “新增 GWP 计算口径”是功能调整

这两种修改混在一起，后面很难看提交历史。

### 原则 3：文档单独提交

`README.md`、`docs/code_map.md`、学习记录，最好单独提交。

这样以后查看提交历史时，你能立刻看出：

- 哪次改的是代码
- 哪次补的是说明

### 原则 4：每到一个“可运行状态”就提交一次

只要代码到了下面这种状态，就值得提交：

- 能运行
- 结构比之前更清晰
- 即使后面继续改，这一版也有保留价值

工程化学习时，这一点特别重要。

## 推荐提交信息风格

建议统一使用这种格式：

```text
type: short summary
```

常用的 `type`：

- `init`：初始化版本
- `refactor`：结构整理，不改业务含义
- `feat`：新增功能
- `fix`：修复问题
- `docs`：文档修改
- `test`：测试相关

例子：

```text
init: add original optimization script
refactor: reorganize script into structured single-file model
refactor: introduce src-based project layout
docs: document package structure and run commands
feat: add epsilon scan experiment
fix: correct storage energy loss calculation
```

## 推荐的近期提交路线

结合你这个项目，比较合适的近期路线是：

1. `init: add original optimization script`
2. `refactor: add structured single-file refactor version`
3. `refactor: introduce engineered package layout`
4. `docs: add project readme and code map`
5. `refactor: reorganize package into domain-oriented structure`
6. `docs: add engineering notes for refactoring process`
7. `docs: migrate domain comments into engineered modules`

这样以后回头看历史，你能非常清楚地看到项目是怎样一步步演化的。

## 一个不推荐的做法

不建议这样提交：

```text
update
change files
final version
modify project
```

这些提交信息几乎没有学习价值，过一周就看不出来当时改了什么。

## 你接下来怎么用

后面每次准备提交前，先问自己两个问题：

1. 这次修改的核心意图是什么？
2. 这次修改是否已经形成一个独立、可理解的阶段？

如果这两个问题都能回答清楚，就适合单独提交。
