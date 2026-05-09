"""Constraint assembly for the optimization model."""

from __future__ import annotations

from typing import Any

import gurobipy as gp

from .config import ModelConfig
from .scenarios import ScenarioData


def add_constraints(
    model: gp.Model,
    config: ModelConfig,
    scenarios: ScenarioData,
    variables: dict[str, Any],
    expressions: dict[str, Any],
) -> None:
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
        model.addConstr(
            n_wt * scenarios.scenarios[scenario][1] + p_e_imp[scenario]
            >= sum_motor_power[scenario],
            name=f"electricBalance[{scenario}]",
        )
