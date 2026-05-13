"""结果导出协调层。

负责把同一份结构化结果同时导出为 JSON、Excel 和 PNG。
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from ..analysis.tables import build_report_payload
from ..core.types import ExportArtifacts, ModelArtifacts
from .workbook_builder import build_workbook, render_dashboard_figure, render_scenario_overview_figure


def _project_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _create_output_dir(project_root: Path) -> Path:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = project_root / "outputs" / f"run_{timestamp}"
    output_dir.mkdir(parents=True, exist_ok=False)
    return output_dir


def export_results_bundle(artifacts: ModelArtifacts) -> ExportArtifacts:
    """为单次求解保存一整套结果文件。"""

    project_root = _project_root()
    output_dir = _create_output_dir(project_root)

    # 先统一构造一份结构化 payload，再分发给 JSON、工作簿和图像导出。
    # 这样三类产物的字段口径和数值来源保持一致。
    payload = build_report_payload(artifacts)
    payload_path = output_dir / "optimization_results.json"
    workbook_path = output_dir / "optimization_results.xlsx"
    dashboard_image_path = output_dir / "dashboard.png"
    scenario_image_path = output_dir / "scenario_overview.png"

    with payload_path.open("w", encoding="utf-8") as file:
        json.dump(payload, file, ensure_ascii=False, indent=2)

    build_workbook(payload, workbook_path)
    render_dashboard_figure(payload, dashboard_image_path)
    render_scenario_overview_figure(payload, scenario_image_path)

    return ExportArtifacts(
        output_dir=output_dir,
        workbook_path=workbook_path,
        dashboard_image_path=dashboard_image_path,
        scenario_image_path=scenario_image_path,
        payload_path=payload_path,
    )
