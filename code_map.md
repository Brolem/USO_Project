# Code Map

`MOO_tssp.py`  
原始脚本版本，保留最初的全局脚本写法，不做修改，用于和后续重构版本对照。

`MOO_tssp_refactored.py`  
单文件重构过渡版，把原始脚本整理成函数和数据类，但仍保持单文件实现。

`main.py`  
工程化目录版入口。负责把 `src/` 加入 Python 搜索路径，并调用默认实验脚本。

`README.md`  
项目说明、环境准备、运行方式和目录结构说明。

`environment.yml`  
Conda 环境定义文件。

`.gitignore`  
Git 忽略规则，避免缓存文件和运行产物进入版本库。

`git_workflow.md`  
针对本项目的 Git 提交节奏建议，帮助清晰保留版本迭代过程。

`outputs/.gitkeep`  
结果输出目录占位文件，后续导出的表格、日志和图可统一放在 `outputs/`。

`src/uso/__init__.py`  
工程化包导出入口，统一暴露常用对象和函数。

`src/uso/core/config.py`  
顶层运行配置。定义 `ModelConfig`，组织模型名称、`epsilon`、`big_m`、默认时间段以及各类参数对象。

`src/uso/core/types.py`  
共享数据结构定义，包含 `ScenarioData` 和 `ModelArtifacts`，用于在不同模块之间传递模型对象、场景、变量和表达式。

`src/uso/data/parameters.py`  
静态基础参数层。集中定义价格参数、设备参数、储热和风电参数、排放参数以及场景离散点参数。

`src/uso/scenarios/generator.py`  
场景生成层。负责把太阳辐射和风电离散分布展开成联合场景及其概率。

`src/uso/model/builder.py`  
建模核心层。负责创建 Gurobi 模型、添加决策变量、构建表达式、加入约束、设置目标函数并执行求解。

`src/uso/analysis/metrics.py`  
分析层。负责从求解后的模型中提取成本和生命周期排放指标，例如 `cost1`、`cost2`、`cost3`、`GWP_100` 等。

`src/uso/reporting/console.py`  
输出层。负责把场景级变量结果和总体指标摘要打印到控制台。

`src/uso/experiments/single_run.py`  
实验层。负责组织一次默认实验：调用求解并输出结果，是工程化目录版的默认运行流程。

`uso_model/`  
旧的第一版工程化目录，已经被 `src/uso/` 取代。完成验证后建议删除，避免后续维护时出现两套工程结构并存。
