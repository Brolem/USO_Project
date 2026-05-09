# 基于两阶段随机规划的工业能源系统低碳调度优化

## 项目简介

本项目面向工业公用工程能源系统的低碳优化调度问题，综合考虑风电、太阳能集热和储热水箱等设备，在不确定的太阳辐射和风电出力场景下，建立两阶段随机规划模型。

模型重点关注两类指标：

- 年化总成本 `TAC`
- 全球变暖潜值 `GWP`

当前仓库同时保留三种形态的代码：

- 原始脚本版：用于保留最初写法
- 单文件重构版：用于学习“脚本如何先整理清楚”
- 工程化目录版：用于长期维护、扩展实验和结果分析

## 当前目录结构

```text
USO_Project/
├─ README.md
├─ code_map.md
├─ environment.yml
├─ .gitignore
├─ git_workflow.md
├─ main.py
├─ MOO_tssp.py
├─ MOO_tssp_refactored.py
├─ outputs/
│  └─ .gitkeep
└─ src/
   └─ uso/
      ├─ __init__.py
      ├─ core/
      │  ├─ config.py
      │  └─ types.py
      ├─ data/
      │  └─ parameters.py
      ├─ scenarios/
      │  └─ generator.py
      ├─ model/
      │  └─ builder.py
      ├─ analysis/
      │  └─ metrics.py
      ├─ reporting/
      │  └─ console.py
      └─ experiments/
         └─ single_run.py
```

各文件职责说明见 [code_map.md](D:/Users/Desktop/Internship%20Preparation/USO_Project/code_map.md)。

## 三种代码形态

### 1. 原始脚本版

[MOO_tssp.py](D:/Users/Desktop/Internship%20Preparation/USO_Project/MOO_tssp.py)

保留原始脚本写法，不做修改，用来对照工程化前后的差异。

### 2. 单文件重构版

[MOO_tssp_refactored.py](D:/Users/Desktop/Internship%20Preparation/USO_Project/MOO_tssp_refactored.py)

把原始全局脚本整理成函数、数据类和清晰入口，但仍保持单文件实现，适合学习第一步重构。

### 3. 工程化目录版

[main.py](D:/Users/Desktop/Internship%20Preparation/USO_Project/main.py) + [src/uso](D:/Users/Desktop/Internship%20Preparation/USO_Project/src/uso)

按职责分层：

- `core`：顶层配置和共享数据结构
- `data`：静态参数
- `scenarios`：随机场景生成
- `model`：Gurobi 建模和求解
- `analysis`：成本与排放指标汇总
- `reporting`：结果输出
- `experiments`：实验运行入口

## 环境准备

依赖定义在 [environment.yml](D:/Users/Desktop/Internship%20Preparation/USO_Project/environment.yml) 中，主要包括：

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

### 1. 运行工程化目录版

推荐使用当前主入口：

```powershell
python main.py
```

### 2. 运行单文件重构版

```powershell
python MOO_tssp_refactored.py
```

### 3. 运行原始脚本版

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

后续如果要导出表格、日志或图表，建议统一写入 [outputs](D:/Users/Desktop/Internship%20Preparation/USO_Project/outputs) 目录。

## 参数修改入口

如果要修改默认参数，优先从 [src/uso/data/parameters.py](D:/Users/Desktop/Internship%20Preparation/USO_Project/src/uso/data/parameters.py) 入手。

如果要修改求解级别的配置，例如：

- `epsilon`
- `big_m`
- 模型名称
- 默认时间段设置

优先从 [src/uso/core/config.py](D:/Users/Desktop/Internship%20Preparation/USO_Project/src/uso/core/config.py) 入手。

## 注意事项

- 运行本项目需要本机可用的 `Gurobi` 授权。
- 当前结果输出方式仍以控制台打印为主。
- `main.py` 为了支持直接运行，会把 `src/` 加入 `sys.path`，这是为了在未打包安装前保持使用简单。

## 后续建议

- 增加 `tests/` 目录，对场景生成、模型构建和指标计算做基本测试。
- 在 `experiments/` 下增加 `epsilon` 扫描、敏感性分析等脚本。
- 在 `reporting/` 或后续导出模块中增加 `csv/xlsx` 结果保存。
