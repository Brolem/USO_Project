# 基于两阶段随机规划的工业能源系统低碳调度优化

## 项目简介

本项目面向工业公用工程能源系统的低碳优化调度问题，综合考虑风电、太阳能集热和储热水箱等设备，在不确定的太阳辐射和风电出力场景下建立两阶段随机规划模型。

当前仓库保留三种代码形态，分别用于保留原始脚本、学习单文件重构，以及维护工程化版本：

- 原始脚本版：[original_code/MOO_tssp.py](original_code/MOO_tssp.py)
- 单文件重构版：[original_code/MOO_tssp_refactored.py](original_code/MOO_tssp_refactored.py)
- 工程化版本：[main.py](main.py) + [src/uso](src/uso)

## 当前目录结构

```text
USO_Project/
├─ README.md
├─ environment.yml
├─ main.py
├─ .gitignore
├─ docs/
│  ├─ code_map.md
│  ├─ git_workflow.md
│  └─ 工程化重构笔记.md
├─ original_code/
│  ├─ MOO_tssp.py
│  └─ MOO_tssp_refactored.py
├─ outputs/
│  └─ run_YYYYMMDD_HHMMSS/
│     ├─ optimization_results.xlsx
│     ├─ optimization_results.json
│     ├─ dashboard.png
│     └─ scenario_overview.png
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
      │  ├─ metrics.py
      │  └─ tables.py
      ├─ reporting/
      │  ├─ console.py
      │  ├─ exporters.py
      │  └─ workbook_builder.py
      └─ experiments/
         └─ single_run.py
```

各文件职责见 [docs/code_map.md](docs/code_map.md)。

## 工程化结果输出

当前工程化版本在每次求解后会同时生成三类结果：

1. 控制台摘要  
   输出目标值、成本分项、排放分项和关键一阶段决策。

2. Excel 工作簿  
   文件位置：`outputs/run_*/optimization_results.xlsx`  
   主要工作表包括：
   - `Dashboard`：总览面板，包含 KPI 和图表
   - `SummaryMetrics`：目标值、成本、GWP 等汇总指标
   - `DesignSummary`：风机、集热面积、储热配置等一阶段决策
   - `ScenarioOverview`：各场景总览
   - `FuelFlows`、`TurbineFlows`、`ValveFlows`、`MotorStates`：分场景明细

3. 图像文件  
   - `dashboard.png`：适合快速汇报的结果总览图
   - `scenario_overview.png`：场景汇总表图像

同时会输出 `optimization_results.json`，作为结构化中间结果，供后续绘图、导出或二次分析复用。

### 输出文件之间的关系

| 文件 | 作用 | 上游来源 | 下游用途 |
| --- | --- | --- | --- |
| `optimization_results.json` | 结构化中间结果 | Python 求解结果 + `src/uso/analysis/tables.py` | 供 Excel、图像和后续二次分析复用 |
| `optimization_results.xlsx` | 完整结果工作簿 | `optimization_results.json` + `src/uso/reporting/workbook_builder.py` | 结果归档、表格查看、论文附表整理 |
| `dashboard.png` | 总览图 | `optimization_results.xlsx` 中的 `Dashboard` 工作表渲染 | 快速汇报、PPT、文档插图 |
| `scenario_overview.png` | 场景总览图 | `optimization_results.xlsx` 中的 `ScenarioOverview` 工作表渲染 | 展示各场景关键变量和概率 |

这四个文件会一起保存在同一个 `outputs/run_时间戳/` 目录下，便于按单次实验归档。

## 环境准备

依赖定义在 [environment.yml](environment.yml) 中，主要包括：

- `python 3.13`
- `gurobipy`
- `openpyxl`
- `matplotlib`
- `numpy`
- `rsome`

如果使用 Conda：

```powershell
conda env create -f environment.yml
conda activate gurobi_env
```

运行 Excel/图像导出功能不再依赖 Codex 桌面环境。当前版本使用纯 Python 导出链路：

- `openpyxl`：生成 Excel 工作簿
- `matplotlib`：生成总览图和场景总览图

## 运行方式

### 1. 运行工程化版本

```powershell
python main.py
```

### 2. 运行单文件重构版

```powershell
python original_code/MOO_tssp_refactored.py
```

### 3. 运行原始脚本版

```powershell
python original_code/MOO_tssp.py
```

## 参数修改入口

如果要修改基础参数，优先看 [src/uso/data/parameters.py](src/uso/data/parameters.py)。

如果要修改求解配置，例如：

- `epsilon`
- `big_m`
- 模型名称
- 时间段设置

优先看 [src/uso/core/config.py](src/uso/core/config.py)。

如果要修改导出表格结构、图表布局或图片内容，优先看：

- [src/uso/analysis/tables.py](src/uso/analysis/tables.py)
- [src/uso/reporting/exporters.py](src/uso/reporting/exporters.py)
- [src/uso/reporting/workbook_builder.py](src/uso/reporting/workbook_builder.py)

## 注意事项

- 运行本项目需要本机可用的 `Gurobi` 授权。
- `main.py` 会把 `src/` 加入 `sys.path`，目的是在未打包安装前保持入口简单。
- `outputs/` 属于运行产物目录，不建议提交具体结果文件到 Git。

## 后续建议

- 增加 `tests/` 目录，对场景生成、表格提取和模型构建做基本测试。
- 在 `experiments/` 下增加 `epsilon` 扫描、敏感性分析等批量实验脚本。
- 在 `reporting/` 下继续增加 CSV、图表分主题导出，或者单独增加 `visualization/` 模块。
