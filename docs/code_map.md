# Code Map

[original_code/MOO_tssp.py](../original_code/MOO_tssp.py)  
原始脚本版本，保留最初的全局脚本写法，不做修改，用于和后续重构版本对照。

[original_code/MOO_tssp_refactored.py](../original_code/MOO_tssp_refactored.py)  
单文件重构过渡版。这里保留了从原脚本整理出来的结构化写法，也是当前中文领域注释的主要参考来源。

[main.py](../main.py)  
工程化版本入口。负责把 `src/` 加入 Python 搜索路径，并调用默认实验脚本。

[README.md](../README.md)  
项目说明、运行方式、输出结果说明和目录结构说明。

[docs/工程化重构笔记.md](工程化重构笔记.md)  
面向学习用途的整理文档，解释如何把单文件脚本重构为分层工程结构，并说明注释为什么要按职责重分配。

[environment.yml](../environment.yml)  
Conda 环境定义文件。

[.gitignore](../.gitignore)  
Git 忽略规则，避免缓存文件和运行产物进入版本库。

[docs/git_workflow.md](git_workflow.md)  
针对本项目的 Git 提交节奏建议，帮助清晰保留版本迭代过程。

[outputs/.gitkeep](../outputs/.gitkeep)  
结果输出目录占位文件。实际运行后会在 `outputs/run_时间戳/` 下生成 `xlsx/png/json` 结果。

[src/uso/__init__.py](../src/uso/__init__.py)  
工程化包导出入口，统一暴露常用对象和函数。

[src/uso/core/config.py](../src/uso/core/config.py)  
顶层运行配置。定义 `ModelConfig`，组织模型名称、`epsilon`、`big_m`、默认时间段以及各类参数对象。

[src/uso/core/types.py](../src/uso/core/types.py)  
共享数据结构定义，包含 `ScenarioData`、`ModelArtifacts` 和导出结果对象 `ExportArtifacts`。

[src/uso/data/parameters.py](../src/uso/data/parameters.py)  
静态基础参数层。集中定义价格参数、设备参数、储热和风电参数、排放参数以及场景离散点参数。参数物理含义、设备角色和单位注释主要维护在这里。

[src/uso/scenarios/generator.py](../src/uso/scenarios/generator.py)  
场景生成层。负责把太阳辐射和风电离散分布展开成联合场景及其概率。

[src/uso/model/builder.py](../src/uso/model/builder.py)  
建模核心层。负责创建 Gurobi 模型、添加决策变量、构建表达式、加入约束、设置目标函数并执行求解。工艺流程和约束分组注释主要维护在这里。

[src/uso/analysis/metrics.py](../src/uso/analysis/metrics.py)  
分析层。负责从求解后的模型中提取成本和生命周期排放指标，例如 `cost1`、`cost2`、`cost3`、`GWP_100` 等。

[src/uso/analysis/tables.py](../src/uso/analysis/tables.py)  
结果整理层。把模型求解结果转成结构化表格数据，供 Excel 导出、图表绘制和 JSON 保存复用。

[src/uso/reporting/console.py](../src/uso/reporting/console.py)  
控制台输出层。负责打印总体指标摘要，并展示导出文件路径。

[src/uso/reporting/exporters.py](../src/uso/reporting/exporters.py)  
导出层。负责创建输出目录、保存结构化 JSON，并调用纯 Python 工作簿构建模块生成 Excel 和图像文件。

[src/uso/reporting/workbook_builder.py](../src/uso/reporting/workbook_builder.py)  
工作簿与图像构建模块。基于结构化结果生成 `optimization_results.xlsx`、`dashboard.png` 和 `scenario_overview.png`。

[src/uso/experiments/single_run.py](../src/uso/experiments/single_run.py)  
实验层。负责组织一次默认实验：调用求解、导出结果并打印摘要，是工程化版本的默认运行流程。
