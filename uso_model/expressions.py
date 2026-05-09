"""Derived algebraic expressions for the optimization model."""

from __future__ import annotations

from typing import Any

import gurobipy as gp

from .config import ModelConfig
from .scenarios import ScenarioData
from .utils import slice_sum, variable_sum


def build_expressions(
    config: ModelConfig,
    scenarios: ScenarioData,
    variables: dict[str, Any],
) -> dict[str, Any]:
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

    f_st_hs = slice_sum(f_st, 0, 6, scenario_count)
    f_st_ms = slice_sum(f_st, 6, 12, scenario_count)
    f_st_ls = slice_sum(f_st, 2, 12, scenario_count)
    tsk_ls_sum = variable_sum(tsk_ls, 0, scenario_count)

    q_shc = {
        scenario: scenarios.scenarios[scenario][0] / renewable.time_day * s_shc
        for scenario in range(scenario_count)
    }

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

    volume_tsk = size_tsk * renewable.tsk_volume_per_item
    gwp_shc = emission.weighted_gwp(emission.shc) * s_shc
    gwp_wt = emission.weighted_gwp(emission.wind) * wp_energy
    gwp_tsk = using_tsk * emission.weighted_gwp(emission.tsk) * size_tsk
    gwp_e = emission.weighted_gwp(emission.electricity) * import_electricity
    gwp_water = emission.weighted_gwp(emission.water) * water_lv
    gwp_fuel = emission.weighted_gwp(emission.fuel) * fuel_year
    gwp_back = gwp_shc + gwp_wt + gwp_tsk + gwp_e + gwp_water + gwp_fuel
    gwp_real = 3.667 * 0.75 * fuel_year * emission.gwp_co2
    gwp_100 = (gwp_back + gwp_real) / 1000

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
    objective = cost1 + cost2 + cost3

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
        "objective": objective,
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
