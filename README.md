# 基于两阶段随机规划的工业能源系统低碳调度优化

## 项目简介

本项目面向工业公用工程能源系统的低碳优化调度问题，综合考虑风电、太阳能集热和储热水箱等设备，在不确定的太阳辐射和风电出力场景下，建立两阶段随机规划模型。

模型同时关注以下两类目标：

- 年化总成本 `TAC`
- 全球变暖潜值 `GWP`

当前工程化版本使用 `Gurobi` 建模与求解，并将原始单文件脚本整理为更清晰的包结构，便于后续维护、扩展和测试。

## 项目结构

```text
USO_Project/
├─ main.py
├─ MOO_tssp.py
├─ MOO_tssp_refactored.py
├─ code_map.md
├─ environment.yml
├─ README.md
└─ uso_model/
   ├─ __init__.py
   ├─ artifacts.py
   ├─ config.py
   ├─ constraints.py
   ├─ expressions.py
   ├─ results.py
   ├─ scenarios.py
   ├─ solver.py
   ├─ utils.py
   └─ variables.py
```

各文件职责说明见 [code_map.md](D:/Users/Desktop/Internship%20Preparation/USO_Project/code_map.md)。

## 文件说明

- [MOO_tssp.py](D:/Users/Desktop/Internship%20Preparation/USO_Project/MOO_tssp.py)：原始脚本，保留不动，用于对照。
- [MOO_tssp_refactored.py](D:/Users/Desktop/Internship%20Preparation/USO_Project/MOO_tssp_refactored.py)：单文件重构版，是从脚本到工程化结构的过渡版本。
- [main.py](D:/Users/Desktop/Internship%20Preparation/USO_Project/main.py)：工程化版本入口。
- [uso_model](D:/Users/Desktop/Internship%20Preparation/USO_Project/uso_model)：工程化后的核心模型包。

## 环境准备

项目依赖写在 [environment.yml](D:/Users/Desktop/Internship%20Preparation/USO_Project/environment.yml) 中，主要包括：

- `python 3.10`
- `gurobipy`
- `numpy`
- `rsome`

如果使用 Conda，可按下面方式创建环境：

```powershell
conda env create -f environment.yml
conda activate gurobi_env
```

## 运行方式

### 1. 运行工程化版本

推荐使用新的包结构入口：

```powershell
python main.py
```

### 2. 运行单文件重构版

如果需要查看单文件实现：

```powershell
python MOO_tssp_refactored.py
```

### 3. 运行原始脚本

如果需要和旧代码对照：

```powershell
python MOO_tssp.py
```

## 运行结果

程序运行后会在控制台输出：

- 每个场景下的锅炉、汽轮机、减温减压阀、电力购入等变量结果
- 一阶段容量决策结果
- 总目标值 `Obj`
- `cost1`、`cost2`、`cost3`
- `GWP_100` 及相关排放分项

## 注意事项

- 运行本项目需要本机可用的 `Gurobi` 授权。
- 当前输出方式为控制台打印，尚未拆分为文件保存、图表绘制或实验批处理接口。
- 模型默认参数直接写在 [uso_model/config.py](D:/Users/Desktop/Internship%20Preparation/USO_Project/uso_model/config.py) 中，如需修改场景、成本或设备参数，可从该文件入手。

## 后续建议

- 增加 `tests/` 目录，对场景生成、模型构建和关键表达式做基本测试。
- 增加结果导出模块，将求解结果保存为 `csv` 或 `xlsx`。
- 增加多组 `epsilon` 扫描入口，用于生成成本与排放之间的 Pareto 前沿。
