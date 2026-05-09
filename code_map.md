# Code Map

`MOO_tssp.py`
原始脚本，保留旧版建模方式，不做修改，用于和工程化版本对照。

`MOO_tssp_refactored.py`
单文件重构过渡版，把原始全局脚本整理成函数和数据类，但仍然是单文件实现。

`main.py`
工程化版本的程序入口，负责调用包内求解流程并输出结果。

`uso_model/__init__.py`
包导出入口，统一暴露 `ModelConfig`、`build_model`、`optimize_model`、`print_results`。

`uso_model/config.py`
集中定义模型静态配置，包括价格参数、设备参数、储热与风电参数、排放参数、场景参数和顶层 `ModelConfig`。

`uso_model/scenarios.py`
负责把太阳辐射和风电离散分布展开成两阶段随机规划使用的场景集合与概率。

`uso_model/artifacts.py`
定义 `ModelArtifacts`，统一保存模型对象、配置、场景、变量和表达式，便于后续模块传递。

`uso_model/utils.py`
放建模过程中的通用小工具，例如切片求和和 Gurobi 表达式取值。

`uso_model/variables.py`
专门负责创建 Gurobi 决策变量，包含一阶段容量决策和二阶段运行决策。

`uso_model/expressions.py`
负责组装派生表达式和目标函数，包括蒸汽流量汇总、TAC 成本项、GWP 排放项以及总目标。

`uso_model/constraints.py`
负责添加所有模型约束，包括锅炉、汽轮机、减温减压阀、SHC/TSK、电力平衡和 epsilon 约束。

`uso_model/solver.py`
负责串联完整建模流程：创建模型、生成场景、添加变量、目标和约束，并执行求解。

`uso_model/results.py`
负责结果输出，把场景级变量值和总成本、总排放等摘要结果打印到控制台。
