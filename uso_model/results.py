"""Console reporting for solved optimization results."""

from __future__ import annotations

from gurobipy import GRB

from .artifacts import ModelArtifacts
from .utils import value


def print_scenario_results(artifacts: ModelArtifacts) -> None:
    config = artifacts.config
    variables = artifacts.variables
    scenario_count = artifacts.scenarios.count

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
    y = variables["y"]

    for scenario in range(scenario_count):
        print(" ------  scenario   ", scenario, "  ------- ")
        for period in config.periods:
            for boiler in range(config.utility.boiler_count):
                var = f_fuel[period, boiler, scenario]
                print(var.VarName, " = ", var.X)

        for period in config.periods:
            for boiler in range(config.utility.boiler_count):
                var = f_boiler[period, boiler, scenario]
                print(var.VarName, " = ", var.X)

        for period in config.periods:
            for turbine in range(config.utility.extraction_turbine_count):
                var = f_ext[period, turbine, scenario]
                print(var.VarName, " = ", var.X)

        for period in config.periods:
            for valve in range(config.utility.valve_count):
                var = f_lv_in[period, valve, scenario]
                print(var.VarName, " = ", var.X)

        print(p_e_imp[scenario].VarName, " = ", p_e_imp[scenario].X)
        print(steam_ene[scenario].VarName, " = ", steam_ene[scenario].X)
        print(tsk_ene[scenario].VarName, " = ", tsk_ene[scenario].X)
        print(tsk_re[scenario].VarName, " = ", tsk_re[scenario].X)
        print(tsk_loss[scenario].VarName, " = ", tsk_loss[scenario].X)
        print(shc_ls[scenario].VarName, " = ", round(shc_ls[scenario].X, 2))
        print(tsk_ls[scenario].VarName, " = ", round(tsk_ls[scenario].X, 2))

        for turbine in range(config.utility.back_pressure_turbine_count):
            var = y[turbine, scenario]
            print(var.VarName, " = ", var.X)
        print("\n")


def print_summary(artifacts: ModelArtifacts) -> None:
    model = artifacts.model
    variables = artifacts.variables
    expressions = artifacts.expressions
    renewable = artifacts.config.renewable

    print(variables["n_wt"].VarName, " = ", variables["n_wt"].X)
    print(variables["s_shc"].VarName, " = ", variables["s_shc"].X)
    print(variables["using_tsk"].VarName, " = ", variables["using_tsk"].X)
    print("volume_TSK =", round(value(expressions["volume_tsk"])))

    print("\nCost analysis")
    print("Obj= %.3f" % model.objVal)
    print("cost1 =", round(value(expressions["cost1"])))
    print("cost2 =", round(value(expressions["cost2"])))
    print("cost3 =", round(value(expressions["cost3"])))
    print("investment_factor =", round(renewable.investment_factor(), 4))
    print("GWP_100 =", round(value(expressions["gwp_100"])))
    print("background_process_GWP =", round(value(expressions["gwp_back"])))
    print("direct_process_GWP =", round(value(expressions["gwp_real"])))
    print("GWP_SHC =", round(value(expressions["gwp_shc"])))
    print("GWP_WT =", round(value(expressions["gwp_wt"])))
    print("GWP_TSK =", round(value(expressions["gwp_tsk"])))
    print("GWP_e =", round(value(expressions["gwp_e"])))
    print("GWP_water =", round(value(expressions["gwp_water"])))
    print("GWP_fuel =", round(value(expressions["gwp_fuel"])))
    print("fuel_year =", round(value(expressions["fuel_year"])))


def print_results(artifacts: ModelArtifacts) -> None:
    if artifacts.model.Status != GRB.OPTIMAL:
        print(f"Optimization finished with status {artifacts.model.Status}.")
        return

    print_scenario_results(artifacts)
    print_summary(artifacts)
