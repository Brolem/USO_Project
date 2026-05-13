"""结果整理层。

把求解结果整理成稳定的结构化表格，供 JSON、Excel 和绘图共用。
"""

from __future__ import annotations

from typing import Any

from ..core.types import ModelArtifacts


def _value(expression: Any) -> float:
    """从 Gurobi 变量、表达式或普通数值中取出数值结果。"""

    if hasattr(expression, "X"):
        return expression.X
    if hasattr(expression, "getValue"):
        return expression.getValue()
    return float(expression)


def _rounded(value: float, digits: int = 6) -> float:
    return round(float(value), digits)


def extract_design_rows(artifacts: ModelArtifacts) -> list[dict[str, Any]]:
    """提取一阶段设计决策摘要。"""

    variables = artifacts.variables
    expressions = artifacts.expressions

    return [
        {"decision": "WT_number", "value": int(round(variables["n_wt"].X)), "unit": "count"},
        {"decision": "SHC_area", "value": int(round(variables["s_shc"].X)), "unit": "m2"},
        {"decision": "UsingTSK", "value": int(round(variables["using_tsk"].X)), "unit": "binary"},
        {
            "decision": "TSK_volume",
            "value": _rounded(_value(expressions["volume_tsk"]), 3),
            "unit": "m3",
        },
    ]


def extract_summary_rows(artifacts: ModelArtifacts) -> list[dict[str, Any]]:
    """提取总成本、总排放等汇总指标。"""

    from .metrics import extract_summary_metrics

    metrics = extract_summary_metrics(artifacts)
    units = {
        "objective": "CNY/year",
        "cost1": "CNY/year",
        "cost2": "CNY/year",
        "cost3": "CNY/year",
        "investment_factor": "-",
        "gwp_100": "tCO2-eq/year",
        "gwp_back": "kgCO2-eq/year",
        "gwp_real": "kgCO2/year",
        "gwp_shc": "kgCO2-eq/year",
        "gwp_wt": "kgCO2-eq/year",
        "gwp_tsk": "kgCO2-eq/year",
        "gwp_e": "kgCO2-eq/year",
        "gwp_water": "kgCO2-eq/year",
        "gwp_fuel": "kgCO2-eq/year",
        "fuel_year": "kg/year",
        "volume_tsk": "m3",
    }

    return [
        {"metric": key, "value": _rounded(value), "unit": units.get(key, "-")}
        for key, value in metrics.items()
    ]


def extract_scenario_overview_rows(artifacts: ModelArtifacts) -> list[dict[str, Any]]:
    """将每个联合场景的关键结果压平成一行。"""

    config = artifacts.config
    scenarios = artifacts.scenarios
    variables = artifacts.variables

    f_fuel = variables["f_fuel"]
    f_boiler = variables["f_boiler"]
    p_e_imp = variables["p_e_imp"]
    steam_ene = variables["steam_ene"]
    tsk_ene = variables["tsk_ene"]
    tsk_re = variables["tsk_re"]
    tsk_loss = variables["tsk_loss"]
    shc_ls = variables["shc_ls"]
    tsk_ls = variables["tsk_ls"]
    y = variables["y"]

    rows: list[dict[str, Any]] = []
    for scenario_id, (radiation, wind_power) in enumerate(scenarios.scenarios):
        # 先把锅炉等重复设备的结果汇总到场景级别，
        # 这样总览表不会因为设备维度太细而难以阅读。
        day_fuel_total = sum(
            f_fuel["daytime", boiler, scenario_id].X
            for boiler in range(config.utility.boiler_count)
        )
        night_fuel_total = sum(
            f_fuel["nighttime", boiler, scenario_id].X
            for boiler in range(config.utility.boiler_count)
        )
        day_boiler_total = sum(
            f_boiler["daytime", boiler, scenario_id].X
            for boiler in range(config.utility.boiler_count)
        )
        night_boiler_total = sum(
            f_boiler["nighttime", boiler, scenario_id].X
            for boiler in range(config.utility.boiler_count)
        )
        motor_on_count = sum(
            int(round(y[turbine, scenario_id].X))
            for turbine in range(config.utility.back_pressure_turbine_count)
        )

        rows.append(
            {
                "scenario_id": scenario_id,
                "label": f"S{scenario_id:02d}",
                "radiation": _rounded(radiation, 4),
                "wind_power": _rounded(wind_power, 4),
                "probability": _rounded(scenarios.probabilities[scenario_id], 6),
                "import_electricity": _rounded(p_e_imp[scenario_id].X),
                "steam_ene": _rounded(steam_ene[scenario_id].X),
                "tsk_ene": _rounded(tsk_ene[scenario_id].X),
                "tsk_re": _rounded(tsk_re[scenario_id].X),
                "tsk_loss": _rounded(tsk_loss[scenario_id].X),
                "shc_ls": _rounded(shc_ls[scenario_id].X),
                "tsk_ls": _rounded(tsk_ls[scenario_id].X),
                "motor_on_count": motor_on_count,
                "day_fuel_total": _rounded(day_fuel_total),
                "night_fuel_total": _rounded(night_fuel_total),
                "day_boiler_total": _rounded(day_boiler_total),
                "night_boiler_total": _rounded(night_boiler_total),
            }
        )

    return rows


def extract_fuel_flow_rows(artifacts: ModelArtifacts) -> list[dict[str, Any]]:
    """提取锅炉燃料流量与锅炉蒸汽流量明细。"""

    config = artifacts.config
    variables = artifacts.variables
    rows: list[dict[str, Any]] = []

    for scenario_id in range(artifacts.scenarios.count):
        for period in config.periods:
            for boiler in range(config.utility.boiler_count):
                rows.append(
                    {
                        "scenario_id": scenario_id,
                        "period": period,
                        "boiler_id": boiler,
                        "fuel_flow": _rounded(variables["f_fuel"][period, boiler, scenario_id].X),
                        "boiler_steam_flow": _rounded(
                            variables["f_boiler"][period, boiler, scenario_id].X
                        ),
                    }
                )

    return rows


def extract_turbine_flow_rows(artifacts: ModelArtifacts) -> list[dict[str, Any]]:
    """提取抽汽凝汽式蒸汽轮机流量明细。"""

    config = artifacts.config
    expressions = artifacts.expressions
    variables = artifacts.variables
    rows: list[dict[str, Any]] = []

    for scenario_id in range(artifacts.scenarios.count):
        for period in config.periods:
            for turbine in range(config.utility.extraction_turbine_count):
                inlet_flow = _value(expressions["f_in"][period, turbine, scenario_id])
                extract_flow = variables["f_ext"][period, turbine, scenario_id].X
                rows.append(
                    {
                        "scenario_id": scenario_id,
                        "period": period,
                        "turbine_id": turbine,
                        "inlet_flow": _rounded(inlet_flow),
                        "extract_flow": _rounded(extract_flow),
                        "exhaust_flow": _rounded(inlet_flow - extract_flow),
                    }
                )

    return rows


def extract_valve_flow_rows(artifacts: ModelArtifacts) -> list[dict[str, Any]]:
    """提取减温减压阀流量明细。"""

    config = artifacts.config
    variables = artifacts.variables
    rows: list[dict[str, Any]] = []

    for scenario_id in range(artifacts.scenarios.count):
        for period in config.periods:
            for valve in range(config.utility.valve_count):
                rows.append(
                    {
                        "scenario_id": scenario_id,
                        "period": period,
                        "valve_id": valve,
                        "inlet_flow": _rounded(variables["f_lv_in"][period, valve, scenario_id].X),
                    }
                )

    return rows


def extract_motor_rows(artifacts: ModelArtifacts) -> list[dict[str, Any]]:
    """提取背压式蒸汽轮机/电机启停状态明细。"""

    config = artifacts.config
    expressions = artifacts.expressions
    variables = artifacts.variables
    rows: list[dict[str, Any]] = []

    for scenario_id in range(artifacts.scenarios.count):
        for turbine in range(config.utility.back_pressure_turbine_count):
            rows.append(
                {
                    "scenario_id": scenario_id,
                    "motor_id": turbine,
                    "using_motor": int(round(variables["y"][turbine, scenario_id].X)),
                    "steam_flow_if_back_pressure": _rounded(
                        _value(expressions["f_st"][turbine, scenario_id])
                    ),
                }
            )

    return rows


def extract_dashboard_payload(artifacts: ModelArtifacts) -> dict[str, list[dict[str, Any]]]:
    """提取总览图和 Dashboard 工作表需要的数据子集。"""

    config = artifacts.config
    scenario_overview = extract_scenario_overview_rows(artifacts)
    probabilities = artifacts.scenarios.probabilities
    variables = artifacts.variables

    expected_fuel_by_boiler: list[dict[str, Any]] = []
    for boiler in range(config.utility.boiler_count):
        day_value = 0.0
        night_value = 0.0
        # Dashboard 展示的是期望运行水平，
        # 因此这里按场景概率加权，而不是展示某一个单独场景。
        for scenario_id, probability in enumerate(probabilities):
            day_value += probability * variables["f_fuel"]["daytime", boiler, scenario_id].X
            night_value += probability * variables["f_fuel"]["nighttime", boiler, scenario_id].X
        expected_fuel_by_boiler.append(
            {
                "boiler": f"B{boiler + 1}",
                "daytime_fuel": _rounded(day_value),
                "nighttime_fuel": _rounded(night_value),
            }
        )

    top_scenarios = sorted(
        scenario_overview,
        key=lambda item: item["probability"],
        reverse=True,
    )[:12]

    return {
        "cost_breakdown": [
            row for row in extract_summary_rows(artifacts) if row["metric"] in {"cost1", "cost2", "cost3"}
        ],
        "expected_fuel_by_boiler": expected_fuel_by_boiler,
        "top_scenario_ls_supply": top_scenarios,
        "wind_vs_import_power": scenario_overview,
    }


def build_report_payload(artifacts: ModelArtifacts) -> dict[str, Any]:
    """组装统一导出载荷。

    这份 payload 是 JSON、Excel 和图片三类产物的共同上游，
    用来保证不同输出之间口径一致。
    """

    return {
        "metadata": {
            "model_name": artifacts.config.name,
            "scenario_count": artifacts.scenarios.count,
            "periods": list(artifacts.config.periods),
        },
        "design_summary": extract_design_rows(artifacts),
        "summary_metrics": extract_summary_rows(artifacts),
        "scenario_overview": extract_scenario_overview_rows(artifacts),
        "fuel_flows": extract_fuel_flow_rows(artifacts),
        "turbine_flows": extract_turbine_flow_rows(artifacts),
        "valve_flows": extract_valve_flow_rows(artifacts),
        "motor_states": extract_motor_rows(artifacts),
        "dashboard": extract_dashboard_payload(artifacts),
    }
