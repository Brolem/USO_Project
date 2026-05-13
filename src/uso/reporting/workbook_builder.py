"""纯 Python 的工作簿和图像构建模块。

这里不依赖 Excel 软件或 Node 运行时，直接使用 openpyxl 和 matplotlib
生成工作簿与图像结果。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference, ScatterChart, Series
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

matplotlib.use("Agg")
import matplotlib.pyplot as plt


HEADER_FILL = PatternFill("solid", fgColor="16324F")
SECTION_FILL = PatternFill("solid", fgColor="EAF2F8")
VALUE_FILL = PatternFill("solid", fgColor="F8FBFD")
HEADER_FONT = Font(bold=True, color="FFFFFF")
SECTION_FONT = Font(bold=True, color="16324F")
VALUE_FONT = Font(bold=True, color="0B1F33")


def _style_header_row(sheet, row: int, col_count: int) -> None:
    for col in range(1, col_count + 1):
        cell = sheet.cell(row=row, column=col)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center")


def _style_section_title(sheet, row: int, start_col: int, end_col: int, title: str) -> None:
    sheet.merge_cells(start_row=row, start_column=start_col, end_row=row, end_column=end_col)
    cell = sheet.cell(row=row, column=start_col)
    cell.value = title
    cell.fill = SECTION_FILL
    cell.font = SECTION_FONT
    cell.alignment = Alignment(horizontal="left", vertical="center")


def _write_dict_rows(sheet, start_row: int, start_col: int, rows: list[dict[str, Any]]) -> tuple[int, int]:
    if not rows:
        sheet.cell(row=start_row, column=start_col, value="No data")
        return 1, 1

    keys = list(rows[0].keys())
    for offset, key in enumerate(keys):
        sheet.cell(row=start_row, column=start_col + offset, value=key)

    for row_offset, data in enumerate(rows, start=1):
        for col_offset, key in enumerate(keys):
            sheet.cell(row=start_row + row_offset, column=start_col + col_offset, value=data[key])

    return len(rows) + 1, len(keys)


def _autofit_columns(sheet) -> None:
    widths: dict[int, int] = {}
    for row in sheet.iter_rows():
        for cell in row:
            if cell.value is None:
                continue
            widths[cell.column] = max(widths.get(cell.column, 0), len(str(cell.value)))

    for column, width in widths.items():
        sheet.column_dimensions[get_column_letter(column)].width = min(max(width + 2, 10), 24)


def _build_dashboard_sheet(workbook: Workbook, payload: dict[str, Any]) -> None:
    """构建结果总览工作表。"""

    dashboard = workbook.active
    dashboard.title = "Dashboard"
    dashboard.sheet_view.showGridLines = False

    dashboard.merge_cells("A1:H1")
    dashboard["A1"] = "Industrial Utility System Optimization Results"
    dashboard["A1"].fill = HEADER_FILL
    dashboard["A1"].font = HEADER_FONT

    dashboard.merge_cells("A2:H2")
    dashboard["A2"] = f"Model: {payload['metadata']['model_name']} | Scenarios: {payload['metadata']['scenario_count']}"
    dashboard["A2"].fill = SECTION_FILL

    _style_section_title(dashboard, 4, 1, 3, "Summary KPIs")
    summary = payload["summary_metrics"]
    summary_map = {row["metric"]: row for row in summary}
    summary_rows = [
        ["Metric", "Value", "Unit"],
        ["Objective", summary_map["objective"]["value"], summary_map["objective"]["unit"]],
        ["Cost1", summary_map["cost1"]["value"], summary_map["cost1"]["unit"]],
        ["Cost2", summary_map["cost2"]["value"], summary_map["cost2"]["unit"]],
        ["Cost3", summary_map["cost3"]["value"], summary_map["cost3"]["unit"]],
        ["GWP_100", summary_map["gwp_100"]["value"], summary_map["gwp_100"]["unit"]],
        ["Fuel Year", summary_map["fuel_year"]["value"], summary_map["fuel_year"]["unit"]],
    ]
    for row_idx, row_values in enumerate(summary_rows, start=5):
        for col_idx, value in enumerate(row_values, start=1):
            dashboard.cell(row=row_idx, column=col_idx, value=value)
    _style_header_row(dashboard, 5, 3)
    for row in range(6, 12):
        dashboard.cell(row=row, column=2).fill = VALUE_FILL
        dashboard.cell(row=row, column=2).font = VALUE_FONT

    _style_section_title(dashboard, 4, 5, 7, "Design Decisions")
    design = payload["design_summary"]
    design_map = {row["decision"]: row for row in design}
    design_rows = [
        ["Decision", "Value", "Unit"],
        ["WT_number", design_map["WT_number"]["value"], design_map["WT_number"]["unit"]],
        ["SHC_area", design_map["SHC_area"]["value"], design_map["SHC_area"]["unit"]],
        ["UsingTSK", design_map["UsingTSK"]["value"], design_map["UsingTSK"]["unit"]],
        ["TSK_volume", design_map["TSK_volume"]["value"], design_map["TSK_volume"]["unit"]],
    ]
    for row_idx, row_values in enumerate(design_rows, start=5):
        for col_idx, value in enumerate(row_values, start=5):
            dashboard.cell(row=row_idx, column=col_idx, value=value)
    _style_header_row(dashboard, 5, 7)
    for row in range(6, 10):
        dashboard.cell(row=row, column=6).fill = VALUE_FILL
        dashboard.cell(row=row, column=6).font = VALUE_FONT

    # 把图表源数据和图表都放在同一张表里，
    # 这样工作簿离开 Python 环境后仍然是自包含的。
    cost_table = [["Cost Component", "Value"]] + [
        [row["metric"], row["value"]] for row in payload["dashboard"]["cost_breakdown"]
    ]
    fuel_table = [["Boiler", "Daytime Fuel", "Nighttime Fuel"]] + [
        [row["boiler"], row["daytime_fuel"], row["nighttime_fuel"]]
        for row in payload["dashboard"]["expected_fuel_by_boiler"]
    ]
    ls_table = [["Scenario", "SHC LS", "TSK LS"]] + [
        [row["label"], row["shc_ls"], row["tsk_ls"]]
        for row in payload["dashboard"]["top_scenario_ls_supply"]
    ]
    wind_table = [["Wind Power", "Imported Electricity"]] + [
        [row["wind_power"], row["import_electricity"]]
        for row in payload["dashboard"]["wind_vs_import_power"]
    ]

    def write_matrix(start_row: int, start_col: int, matrix: list[list[Any]]) -> tuple[int, int]:
        for r_offset, row_values in enumerate(matrix):
            for c_offset, value in enumerate(row_values):
                dashboard.cell(row=start_row + r_offset, column=start_col + c_offset, value=value)
        _style_header_row(dashboard, start_row, len(matrix[0]))
        return len(matrix), len(matrix[0])

    write_matrix(2, 10, cost_table)
    write_matrix(8, 10, fuel_table)
    ls_rows, _ = write_matrix(16, 10, ls_table)
    wind_rows, _ = write_matrix(32, 10, wind_table)

    cost_chart = BarChart()
    cost_chart.title = "Cost Breakdown"
    cost_chart.height = 7
    cost_chart.width = 10
    cost_data = Reference(dashboard, min_col=11, min_row=2, max_row=2 + len(cost_table) - 1)
    cost_labels = Reference(dashboard, min_col=10, min_row=3, max_row=2 + len(cost_table) - 1)
    cost_chart.add_data(cost_data, titles_from_data=True)
    cost_chart.set_categories(cost_labels)
    dashboard.add_chart(cost_chart, "I2")

    fuel_chart = BarChart()
    fuel_chart.title = "Expected Fuel by Boiler"
    fuel_chart.height = 7
    fuel_chart.width = 10
    fuel_data = Reference(dashboard, min_col=11, max_col=12, min_row=8, max_row=8 + len(fuel_table) - 1)
    fuel_labels = Reference(dashboard, min_col=10, min_row=9, max_row=8 + len(fuel_table) - 1)
    fuel_chart.add_data(fuel_data, titles_from_data=True)
    fuel_chart.set_categories(fuel_labels)
    dashboard.add_chart(fuel_chart, "I18")

    ls_chart = BarChart()
    ls_chart.title = "LS Supply for Top Probability Scenarios"
    ls_chart.height = 7
    ls_chart.width = 10
    ls_data = Reference(dashboard, min_col=11, max_col=12, min_row=16, max_row=16 + ls_rows - 1)
    ls_labels = Reference(dashboard, min_col=10, min_row=17, max_row=16 + ls_rows - 1)
    ls_chart.add_data(ls_data, titles_from_data=True)
    ls_chart.set_categories(ls_labels)
    dashboard.add_chart(ls_chart, "I34")

    scatter_chart = ScatterChart()
    scatter_chart.title = "Imported Electricity vs Wind Power"
    scatter_chart.height = 7
    scatter_chart.width = 10
    xvalues = Reference(dashboard, min_col=10, min_row=33, max_row=31 + wind_rows)
    yvalues = Reference(dashboard, min_col=11, min_row=33, max_row=31 + wind_rows)
    scatter_chart.series.append(Series(yvalues, xvalues, title="Imported Electricity"))
    dashboard.add_chart(scatter_chart, "I50")

    dashboard.freeze_panes = "A5"
    _autofit_columns(dashboard)


def _build_table_sheet(workbook: Workbook, title: str, rows: list[dict[str, Any]]) -> None:
    sheet = workbook.create_sheet(title)
    _, col_count = _write_dict_rows(sheet, 1, 1, rows)
    _style_header_row(sheet, 1, col_count)
    sheet.freeze_panes = "A2"
    _autofit_columns(sheet)


def build_workbook(payload: dict[str, Any], workbook_path: Path) -> None:
    """写出完整 Excel 工作簿，包括总览和各类明细表。"""

    workbook = Workbook()
    _build_dashboard_sheet(workbook, payload)
    _build_table_sheet(workbook, "SummaryMetrics", payload["summary_metrics"])
    _build_table_sheet(workbook, "DesignSummary", payload["design_summary"])
    _build_table_sheet(workbook, "ScenarioOverview", payload["scenario_overview"])
    _build_table_sheet(workbook, "FuelFlows", payload["fuel_flows"])
    _build_table_sheet(workbook, "TurbineFlows", payload["turbine_flows"])
    _build_table_sheet(workbook, "ValveFlows", payload["valve_flows"])
    _build_table_sheet(workbook, "MotorStates", payload["motor_states"])
    workbook.save(workbook_path)


def _render_metric_table(ax, title: str, rows: list[list[Any]]) -> None:
    ax.axis("off")
    ax.set_title(title, fontsize=12, fontweight="bold", loc="left")
    table = ax.table(cellText=rows[1:], colLabels=rows[0], loc="center", cellLoc="center")
    table.auto_set_font_size(False)
    table.set_fontsize(10)
    table.scale(1, 1.5)


def render_dashboard_figure(payload: dict[str, Any], image_path: Path) -> None:
    """渲染独立的总览图像。"""

    summary = payload["summary_metrics"]
    design = payload["design_summary"]
    summary_map = {row["metric"]: row for row in summary}
    design_map = {row["decision"]: row for row in design}

    summary_rows = [
        ["Metric", "Value", "Unit"],
        ["Objective", summary_map["objective"]["value"], summary_map["objective"]["unit"]],
        ["Cost1", summary_map["cost1"]["value"], summary_map["cost1"]["unit"]],
        ["Cost2", summary_map["cost2"]["value"], summary_map["cost2"]["unit"]],
        ["Cost3", summary_map["cost3"]["value"], summary_map["cost3"]["unit"]],
        ["GWP_100", summary_map["gwp_100"]["value"], summary_map["gwp_100"]["unit"]],
        ["Fuel Year", summary_map["fuel_year"]["value"], summary_map["fuel_year"]["unit"]],
    ]
    design_rows = [
        ["Decision", "Value", "Unit"],
        ["WT_number", design_map["WT_number"]["value"], design_map["WT_number"]["unit"]],
        ["SHC_area", design_map["SHC_area"]["value"], design_map["SHC_area"]["unit"]],
        ["UsingTSK", design_map["UsingTSK"]["value"], design_map["UsingTSK"]["unit"]],
        ["TSK_volume", design_map["TSK_volume"]["value"], design_map["TSK_volume"]["unit"]],
    ]

    # 图像版 Dashboard 沿用工作簿总览的逻辑：
    # 上方先放摘要表，再放最适合快速阅读的四张图。
    fig = plt.figure(figsize=(18, 12), constrained_layout=True)
    grid = fig.add_gridspec(3, 2, height_ratios=[1.1, 1.2, 1.2])

    fig.suptitle(
        f"Industrial Utility System Optimization Results\n"
        f"Model: {payload['metadata']['model_name']} | Scenarios: {payload['metadata']['scenario_count']}",
        fontsize=16,
        fontweight="bold",
    )

    ax_summary = fig.add_subplot(grid[0, 0])
    _render_metric_table(ax_summary, "Summary KPIs", summary_rows)

    ax_design = fig.add_subplot(grid[0, 1])
    _render_metric_table(ax_design, "Design Decisions", design_rows)

    cost_rows = payload["dashboard"]["cost_breakdown"]
    ax_cost = fig.add_subplot(grid[1, 0])
    ax_cost.bar([row["metric"] for row in cost_rows], [row["value"] for row in cost_rows], color="#2A6F8F")
    ax_cost.set_title("Cost Breakdown")
    ax_cost.grid(axis="y", linestyle="--", alpha=0.4)

    fuel_rows = payload["dashboard"]["expected_fuel_by_boiler"]
    ax_fuel = fig.add_subplot(grid[1, 1])
    labels = [row["boiler"] for row in fuel_rows]
    x = range(len(labels))
    ax_fuel.bar([v - 0.18 for v in x], [row["daytime_fuel"] for row in fuel_rows], width=0.36, label="Daytime")
    ax_fuel.bar([v + 0.18 for v in x], [row["nighttime_fuel"] for row in fuel_rows], width=0.36, label="Nighttime")
    ax_fuel.set_xticks(list(x), labels)
    ax_fuel.set_title("Expected Fuel by Boiler")
    ax_fuel.legend()
    ax_fuel.grid(axis="y", linestyle="--", alpha=0.4)

    ls_rows = payload["dashboard"]["top_scenario_ls_supply"]
    ax_ls = fig.add_subplot(grid[2, 0])
    labels = [row["label"] for row in ls_rows]
    x = range(len(labels))
    ax_ls.bar([v - 0.18 for v in x], [row["shc_ls"] for row in ls_rows], width=0.36, label="SHC LS")
    ax_ls.bar([v + 0.18 for v in x], [row["tsk_ls"] for row in ls_rows], width=0.36, label="TSK LS")
    ax_ls.set_xticks(list(x), labels, rotation=45)
    ax_ls.set_title("LS Supply for Top Probability Scenarios")
    ax_ls.legend()
    ax_ls.grid(axis="y", linestyle="--", alpha=0.4)

    scatter_rows = payload["dashboard"]["wind_vs_import_power"]
    ax_scatter = fig.add_subplot(grid[2, 1])
    ax_scatter.scatter(
        [row["wind_power"] for row in scatter_rows],
        [row["import_electricity"] for row in scatter_rows],
        s=24,
        color="#2A6F8F",
    )
    ax_scatter.set_title("Imported Electricity vs Wind Power")
    ax_scatter.set_xlabel("Wind Power")
    ax_scatter.set_ylabel("Imported Electricity")
    ax_scatter.grid(True, linestyle="--", alpha=0.4)

    fig.savefig(image_path, dpi=200, bbox_inches="tight")
    plt.close(fig)


def render_scenario_overview_figure(payload: dict[str, Any], image_path: Path, rows_to_show: int = 22) -> None:
    """把场景总览表的首页渲染成可读的图片。"""

    rows = payload["scenario_overview"][:rows_to_show]
    if not rows:
        fig, ax = plt.subplots(figsize=(8, 3))
        ax.axis("off")
        ax.text(0.5, 0.5, "No scenario data", ha="center", va="center")
        fig.savefig(image_path, dpi=200, bbox_inches="tight")
        plt.close(fig)
        return

    headers = list(rows[0].keys())
    table_rows = [[row[key] for key in headers] for row in rows]
    fig_height = max(6, rows_to_show * 0.33)
    fig, ax = plt.subplots(figsize=(24, fig_height))
    ax.axis("off")
    ax.set_title("Scenario Overview", fontsize=14, fontweight="bold", pad=12)
    table = ax.table(cellText=table_rows, colLabels=headers, loc="center", cellLoc="center")
    table.auto_set_font_size(False)
    table.set_fontsize(8)
    table.scale(1, 1.35)
    fig.savefig(image_path, dpi=200, bbox_inches="tight")
    plt.close(fig)
