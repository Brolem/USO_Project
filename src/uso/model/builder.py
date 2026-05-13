"""Gurobi 建模主流程。

负责创建变量、构造辅助表达式、添加约束并执行求解。
"""

from __future__ import annotations

from typing import Any

import gurobipy as gp
from gurobipy import GRB

from ..core.config import ModelConfig
from ..core.types import ModelArtifacts, ScenarioData
from ..scenarios.generator import create_scenarios


def _slice_sum(
    values: dict[tuple[int, int], Any],
    start: int,
    end: int,
    count: int,
) -> dict[int, Any]:
    """对连续设备切片按场景求和。"""

    return {
        scenario: gp.quicksum(values[index, scenario] for index in range(start, end))
        for scenario in range(count)
    }


def _variable_sum(values: Any, start: int, end: int) -> Any:
    return gp.quicksum(values[index] for index in range(start, end))


def _add_variables(
    model: gp.Model,
    config: ModelConfig,
    scenarios: ScenarioData,
) -> dict[str, Any]:
    """创建一阶段设计变量和二阶段场景变量。"""

    utility = config.utility
    periods = config.periods
    scenario_count = scenarios.count

    # 二阶段运行变量：每个场景下的燃料、蒸汽、电力和储热相关决策。
    f_fuel = model.addVars(
        periods,
        range(utility.boiler_count),
        range(scenario_count),
        vtype=GRB.CONTINUOUS,
        name="fuelFlow",
    )
    f_boiler = model.addVars(
        periods,
        range(utility.boiler_count),
        range(scenario_count),
        vtype=GRB.CONTINUOUS,
        name="boilerSteamFlow",
    )
    f_ext = model.addVars(
        periods,
        range(utility.extraction_turbine_count),
        range(scenario_count),
        vtype=GRB.CONTINUOUS,
        name="extractSTflow",
    )
    f_lv_in = model.addVars(
        periods,
        range(utility.valve_count),
        range(scenario_count),
        vtype=GRB.CONTINUOUS,
        name="inletLVflow",
    )
    p_e_imp = model.addVars(
        range(scenario_count),
        vtype=GRB.CONTINUOUS,
        name="importElectricPower",
    )
    steam_ene = model.addVars(
        range(scenario_count),
        vtype=GRB.CONTINUOUS,
        name="LSenergy",
    )
    tsk_ene = model.addVars(
        range(scenario_count),
        vtype=GRB.CONTINUOUS,
        name="TSK_energy",
    )
    tsk_re = model.addVars(
        range(scenario_count),
        lb=-GRB.INFINITY,
        vtype=GRB.CONTINUOUS,
        name="TSK_energyAfterTime",
    )
    tsk_loss = model.addVars(
        range(scenario_count),
        lb=-GRB.INFINITY,
        vtype=GRB.CONTINUOUS,
        name="TSKEnergyAfterLoss",
    )
    shc_ls = model.addVars(
        range(scenario_count),
        vtype=GRB.CONTINUOUS,
        name="import_LS_fromSHC",
    )
    tsk_ls = model.addVars(
        range(scenario_count),
        vtype=GRB.CONTINUOUS,
        name="import_LS_fromTSK",
    )
    y = model.addVars(
        range(utility.back_pressure_turbine_count),
        range(scenario_count),
        vtype=GRB.BINARY,
        name="UsingMotor",
    )

    # 一阶段设计变量：风机数量、集热面积以及蓄热水箱是否配置和配置规模。
    return {
        "f_fuel": f_fuel,
        "f_boiler": f_boiler,
        "f_ext": f_ext,
        "f_lv_in": f_lv_in,
        "p_e_imp": p_e_imp,
        "steam_ene": steam_ene,
        "tsk_ene": tsk_ene,
        "tsk_re": tsk_re,
        "tsk_loss": tsk_loss,
        "shc_ls": shc_ls,
        "tsk_ls": tsk_ls,
        "y": y,
        "n_wt": model.addVar(vtype=GRB.INTEGER, name="WT_number"),
        "s_shc": model.addVar(vtype=GRB.INTEGER, name="SHC_area"),
        "using_tsk": model.addVar(vtype=GRB.BINARY, name="UsingTSK"),
        "size_tsk": model.addVar(vtype=GRB.INTEGER, name="TSK_items"),
    }


def _build_expressions(
    config: ModelConfig,
    scenarios: ScenarioData,
    variables: dict[str, Any],
) -> dict[str, Any]:
    """集中构造可复用的流量、成本和排放表达式。"""

    utility = config.utility
    renewable = config.renewable
    emission = config.emission
    price = config.price
    periods = config.periods
    scenario_count = scenarios.count

    f_fuel = variables["f_fuel"]
    f_boiler = variables["f_boiler"]
    f_ext = variables["f_ext"]
    f_lv_in = variables["f_lv_in"]
    p_e_imp = variables["p_e_imp"]
    shc_ls = variables["shc_ls"]
    tsk_ls = variables["tsk_ls"]
    y = variables["y"]
    n_wt = variables["n_wt"]
    s_shc = variables["s_shc"]
    using_tsk = variables["using_tsk"]
    size_tsk = variables["size_tsk"]

    # 这些辅助表达式对应原脚本中的热工关系。
    # 先集中构造出来，后续约束和结果提取都可以直接复用。
    f_in = {
        (period, turbine, scenario): (
            utility.a_st[turbine] * f_ext[period, turbine, scenario]
            + utility.b_st[turbine]
        )
        for period in periods
        for turbine in range(utility.extraction_turbine_count)
        for scenario in range(scenario_count)
    }
    f_st = {
        (turbine, scenario): (
            (1 - y[turbine, scenario]) * utility.back_pressure_flow[turbine]
        )
        for turbine in range(utility.back_pressure_turbine_count)
        for scenario in range(scenario_count)
    }
    sum_motor_power = {
        scenario: gp.quicksum(
            y[turbine, scenario] * utility.motor_power[turbine]
            for turbine in range(utility.back_pressure_turbine_count)
        )
        for scenario in range(scenario_count)
    }
    sum_lv = {
        (period, scenario): gp.quicksum(
            (utility.c_lv[valve] - 1) * f_lv_in[period, valve, scenario]
            for valve in range(utility.valve_count)
        )
        for period in periods
        for scenario in range(scenario_count)
    }
    sum_fuel = {
        (period, scenario): gp.quicksum(
            f_fuel[period, boiler, scenario]
            for boiler in range(utility.boiler_count)
        )
        for period in periods
        for scenario in range(scenario_count)
    }
    sum_boiler = {
        (period, scenario): gp.quicksum(
            f_boiler[period, boiler, scenario]
            for boiler in range(utility.boiler_count)
        )
        for period in periods
        for scenario in range(scenario_count)
    }

    f_st_hs = _slice_sum(f_st, 0, 6, scenario_count)
    f_st_ms = _slice_sum(f_st, 6, 12, scenario_count)
    f_st_ls = _slice_sum(f_st, 2, 12, scenario_count)
    tsk_ls_sum = _variable_sum(tsk_ls, 0, scenario_count)

    q_shc = {
        scenario: scenarios.scenarios[scenario][0] / renewable.time_day * s_shc
        for scenario in range(scenario_count)
    }
    volume_tsk = size_tsk * renewable.tsk_volume_per_item

    # 年化成本和年化排放按场景概率加权，
    # 因为一阶段设计面对的是期望运行水平，而不是某单个场景。
    wp_energy = gp.quicksum(
        scenarios.probabilities[scenario]
        * n_wt
        * scenarios.scenarios[scenario][1]
        * 24
        * renewable.days_per_year
        for scenario in range(scenario_count)
    )
    import_electricity = gp.quicksum(
        scenarios.probabilities[scenario]
        * p_e_imp[scenario]
        * 24
        * renewable.days_per_year
        for scenario in range(scenario_count)
    )
    water_lv = gp.quicksum(
        scenarios.probabilities[scenario]
        * (
            sum_lv["daytime", scenario] * renewable.time_day
            + sum_lv["nighttime", scenario] * renewable.time_night
        )
        * 1000
        * renewable.days_per_year
        for scenario in range(scenario_count)
    )
    fuel_year = gp.quicksum(
        scenarios.probabilities[scenario]
        * (
            sum_fuel["daytime", scenario] * renewable.time_day
            + sum_fuel["nighttime", scenario] * renewable.time_night
        )
        * 1000
        * renewable.days_per_year
        for scenario in range(scenario_count)
    )

    # 背景过程排放包括 SHC、WT、TSK、购电、工业水和燃料链条排放。
    gwp_shc = emission.weighted_gwp(emission.shc) * s_shc
    gwp_wt = emission.weighted_gwp(emission.wind) * wp_energy
    gwp_tsk = using_tsk * emission.weighted_gwp(emission.tsk) * size_tsk
    gwp_e = emission.weighted_gwp(emission.electricity) * import_electricity
    gwp_water = emission.weighted_gwp(emission.water) * water_lv
    gwp_fuel = emission.weighted_gwp(emission.fuel) * fuel_year
    gwp_back = gwp_shc + gwp_wt + gwp_tsk + gwp_e + gwp_water + gwp_fuel
    gwp_real = 3.667 * 0.75 * fuel_year * emission.gwp_co2
    gwp_100 = (gwp_back + gwp_real) / 1000

    # 成本项按“投资年化 + 运行成本 + 碳税成本”拆开，便于后续分析与导出。
    size = n_wt * renewable.wind_rated_power
    cost1 = (
        renewable.investment_factor()
        * (
            price.exchange_rate * renewable.wind_investment_per_kw_usd * size
            + price.exchange_rate * renewable.shc_investment_per_m2_usd * s_shc
            + using_tsk
            * price.exchange_rate
            * renewable.tsk_investment_per_m3_usd
            * volume_tsk
        )
        * (1 + renewable.maintenance_ratio)
    )
    cost2 = gp.quicksum(
        scenarios.probabilities[scenario]
        * (
            (
                price.fuel * sum_fuel["daytime", scenario]
                + price.water * sum_lv["daytime", scenario]
                + price.electricity * p_e_imp[scenario]
            )
            * renewable.time_day
            + (
                price.fuel * sum_fuel["nighttime", scenario]
                + price.water * sum_lv["nighttime", scenario]
                + price.electricity * p_e_imp[scenario]
            )
            * renewable.time_night
        )
        * renewable.days_per_year
        for scenario in range(scenario_count)
    )
    cost3 = gp.quicksum(
        scenarios.probabilities[scenario]
        * (
            (
                emission.fuel_factor * 1000 * sum_fuel["daytime", scenario]
                + emission.electricity_factor * p_e_imp[scenario]
            )
            * renewable.time_day
            * renewable.days_per_year
            / 1000
            * price.carbon_tax
            + (
                emission.fuel_factor * 1000 * sum_fuel["nighttime", scenario]
                + emission.electricity_factor * p_e_imp[scenario]
            )
            * renewable.time_night
            * renewable.days_per_year
            / 1000
            * price.carbon_tax
        )
        for scenario in range(scenario_count)
    )

    return {
        "f_in": f_in,
        "f_st": f_st,
        "sum_motor_power": sum_motor_power,
        "sum_lv": sum_lv,
        "sum_fuel": sum_fuel,
        "sum_boiler": sum_boiler,
        "f_st_hs": f_st_hs,
        "f_st_ms": f_st_ms,
        "f_st_ls": f_st_ls,
        "tsk_ls_sum": tsk_ls_sum,
        "q_shc": q_shc,
        "volume_tsk": volume_tsk,
        "cost1": cost1,
        "cost2": cost2,
        "cost3": cost3,
        "objective": cost1 + cost2 + cost3,
        "gwp_100": gwp_100,
        "gwp_back": gwp_back,
        "gwp_real": gwp_real,
        "gwp_shc": gwp_shc,
        "gwp_wt": gwp_wt,
        "gwp_tsk": gwp_tsk,
        "gwp_e": gwp_e,
        "gwp_water": gwp_water,
        "gwp_fuel": gwp_fuel,
        "fuel_year": fuel_year,
    }


def _add_constraints(
    model: gp.Model,
    config: ModelConfig,
    scenarios: ScenarioData,
    variables: dict[str, Any],
    expressions: dict[str, Any],
) -> None:
    """添加工艺、储热、排放与电平衡约束。"""

    utility = config.utility
    renewable = config.renewable
    periods = config.periods
    scenario_count = scenarios.count

    f_fuel = variables["f_fuel"]
    f_boiler = variables["f_boiler"]
    f_ext = variables["f_ext"]
    f_lv_in = variables["f_lv_in"]
    p_e_imp = variables["p_e_imp"]
    steam_ene = variables["steam_ene"]
    tsk_ene = variables["tsk_ene"]
    tsk_re = variables["tsk_re"]
    tsk_loss = variables["tsk_loss"]
    shc_ls = variables["shc_ls"]
    tsk_ls = variables["tsk_ls"]
    n_wt = variables["n_wt"]
    s_shc = variables["s_shc"]
    using_tsk = variables["using_tsk"]
    size_tsk = variables["size_tsk"]

    f_in = expressions["f_in"]
    f_st = expressions["f_st"]
    sum_motor_power = expressions["sum_motor_power"]
    sum_boiler = expressions["sum_boiler"]
    f_st_hs = expressions["f_st_hs"]
    f_st_ms = expressions["f_st_ms"]
    f_st_ls = expressions["f_st_ls"]
    tsk_ls_sum = expressions["tsk_ls_sum"]
    q_shc = expressions["q_shc"]

    # SHC 白天收集的热量需要在“直接供低压蒸汽”和“给蓄热水箱充热”之间分配。
    for scenario in range(scenario_count):
        model.addConstr(
            q_shc[scenario] >= steam_ene[scenario] + tsk_ene[scenario],
            name=f"energyAllocation[{scenario}]",
        )

    model.addConstr(
        s_shc <= size_tsk * renewable.shc_area_per_tsk_item,
        name="TSK_size_upper",
    )
    model.addConstr(
        s_shc >= size_tsk * renewable.shc_area_per_tsk_item - renewable.shc_area_per_tsk_item,
        name="TSK_size_lower",
    )
    model.addConstr(tsk_ls_sum <= config.big_m * using_tsk, name="z_TSK")
    model.addConstr(expressions["gwp_100"] <= config.epsilon, name="epsilon_GWP")

    # 锅炉约束：用原脚本中的仿射锅炉效率关系，把燃料流量映射为蒸汽产量。
    for period in periods:
        for boiler in range(utility.boiler_count):
            for scenario in range(scenario_count):
                model.addConstr(
                    (
                        utility.a_boiler[boiler] * utility.f_max_b[boiler]
                        + (utility.b_boiler[boiler] + 1)
                        * f_boiler[period, boiler, scenario]
                    )
                    * (utility.h_ss - utility.h_fw)
                    == utility.q_fuel * f_fuel[period, boiler, scenario],
                    name=f"boilerModel[{period},{boiler},{scenario}]",
                )

    # 蒸汽网络平衡：分别在 SS、HS、MS 三个压力等级上满足工艺蒸汽需求。
    for period in periods:
        for scenario in range(scenario_count):
            model.addConstr(
                sum_boiler[period, scenario]
                >= (
                    f_in[period, 0, scenario]
                    + f_in[period, 1, scenario]
                    + f_in[period, 2, scenario]
                    + f_lv_in[period, 0, scenario]
                ),
                name=f"SS_balance[{period},{scenario}]",
            )
            model.addConstr(
                (
                    f_ext[period, 0, scenario]
                    + f_ext[period, 1, scenario]
                    + utility.c_lv[0] * f_lv_in[period, 0, scenario]
                )
                >= (
                    utility.demand_sh[0]
                    + f_in[period, 3, scenario]
                    + f_lv_in[period, 1, scenario]
                    + f_st_hs[scenario]
                ),
                name=f"HS_balance[{period},{scenario}]",
            )
            model.addConstr(
                (
                    f_ext[period, 2, scenario]
                    + f_ext[period, 3, scenario]
                    + f_st[0, scenario]
                    + f_st[1, scenario]
                    + utility.c_lv[1] * f_lv_in[period, 1, scenario]
                )
                >= (
                    utility.demand_sh[1]
                    + f_lv_in[period, 2, scenario]
                    + f_st_ms[scenario]
                ),
                name=f"MS_balance[{period},{scenario}]",
            )

    # LS 平衡区分昼夜：白天可直接使用 SHC 供汽，夜间则由 TSK 放热补充。
    for scenario in range(scenario_count):
        model.addConstr(
            (
                f_st_ls[scenario]
                + utility.c_lv[2] * f_lv_in["daytime", 2, scenario]
                + shc_ls[scenario]
            )
            >= utility.demand_sh[2],
            name=f"LS_balance_daytime[{scenario}]",
        )
        model.addConstr(
            (
                f_st_ls[scenario]
                + utility.c_lv[2] * f_lv_in["nighttime", 2, scenario]
                + tsk_ls[scenario]
            )
            >= utility.demand_sh[2],
            name=f"LS_balance_nighttime[{scenario}]",
        )

    # 设备运行上下限：蒸汽轮机进汽、抽汽、排汽，以及减温减压阀和锅炉上限。
    for period in periods:
        for turbine in range(utility.extraction_turbine_count):
            for scenario in range(scenario_count):
                exhaust_flow = (
                    f_in[period, turbine, scenario] - f_ext[period, turbine, scenario]
                )
                model.addConstr(
                    exhaust_flow <= utility.f_max_exh[turbine],
                    name=f"exhaustSTflowUpper[{period},{turbine},{scenario}]",
                )
                model.addConstr(
                    exhaust_flow >= utility.f_min_exh[turbine],
                    name=f"exhaustSTflowLower[{period},{turbine},{scenario}]",
                )
                model.addConstr(
                    f_in[period, turbine, scenario] <= utility.f_max_in[turbine],
                    name=f"inletSTflowUpper[{period},{turbine},{scenario}]",
                )
                model.addConstr(
                    f_in[period, turbine, scenario] >= utility.f_min_in[turbine],
                    name=f"inletSTflowLower[{period},{turbine},{scenario}]",
                )
                model.addConstr(
                    f_ext[period, turbine, scenario] <= utility.f_max_ext[turbine],
                    name=f"extractSTflowUpper[{period},{turbine},{scenario}]",
                )
                model.addConstr(
                    f_ext[period, turbine, scenario] >= utility.f_min_ext[turbine],
                    name=f"extractSTflowLower[{period},{turbine},{scenario}]",
                )

    for period in periods:
        for valve in range(utility.valve_count):
            for scenario in range(scenario_count):
                model.addConstr(
                    f_lv_in[period, valve, scenario] <= utility.lv_max[valve],
                    name=f"inletLVflowUpper[{period},{valve},{scenario}]",
                )

    for period in periods:
        for boiler in range(utility.boiler_count):
            for scenario in range(scenario_count):
                model.addConstr(
                    f_boiler[period, boiler, scenario] <= utility.f_max_b[boiler],
                    name=f"boilerSteamFlowUpper[{period},{boiler},{scenario}]",
                )

    # TSK 约束：白天充热、考虑热损失后保留剩余能量，夜间按剩余能量放热供汽。
    # max_ 约束用于保证扣除损失后的可用能量不为负。
    for scenario in range(scenario_count):
        model.addConstr(
            steam_ene[scenario] == shc_ls[scenario] * renewable.ls_generation_heat,
            name=f"LS_generation_SHC[{scenario}]",
        )
        model.addConstr(
            tsk_loss[scenario]
            == (
                tsk_ene[scenario] * renewable.time_day
                - renewable.loss_tsk
                * renewable.tsk_surface_area
                * (renewable.storage_temperature - renewable.t_ambient)
                * renewable.storage_time
            ),
            name=f"TSK_lossModel[{scenario}]",
        )
        model.addConstr(
            tsk_re[scenario] == gp.max_(tsk_loss[scenario], constant=0),
            name=f"actuallyRemainEnergy[{scenario}]",
        )
        model.addConstr(
            tsk_re[scenario] / renewable.time_night
            == tsk_ls[scenario] * renewable.ls_generation_heat,
            name=f"LS_generation_TSK[{scenario}]",
        )
        model.addConstr(
            shc_ls[scenario] <= utility.demand_sh[2],
            name=f"shc_ls_upper[{scenario}]",
        )
        model.addConstr(
            tsk_ls[scenario] <= utility.demand_sh[2],
            name=f"tsk_ls_upper[{scenario}]",
        )
        # 电平衡：风机发电和购电共同覆盖电机用电。
        model.addConstr(
            n_wt * scenarios.scenarios[scenario][1] + p_e_imp[scenario]
            >= sum_motor_power[scenario],
            name=f"electricBalance[{scenario}]",
        )


def build_model(config: ModelConfig | None = None) -> ModelArtifacts:
    """构建完整模型，但不立即求解。"""

    resolved_config = config or ModelConfig()
    scenarios = create_scenarios(resolved_config.scenario)
    model = gp.Model(resolved_config.name)

    variables = _add_variables(model, resolved_config, scenarios)
    expressions = _build_expressions(resolved_config, scenarios, variables)
    model.setObjective(expressions["objective"], GRB.MINIMIZE)
    _add_constraints(model, resolved_config, scenarios, variables, expressions)

    return ModelArtifacts(model, resolved_config, scenarios, variables, expressions)


def optimize_model(config: ModelConfig | None = None) -> ModelArtifacts:
    """构建并求解模型，返回完整结果对象。"""

    artifacts = build_model(config)
    artifacts.model.optimize()
    return artifacts
