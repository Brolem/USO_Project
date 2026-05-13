"""默认单次实验入口。"""

from __future__ import annotations

from ..core.config import ModelConfig
from ..core.types import ModelArtifacts
from ..model.builder import optimize_model
from ..reporting.exporters import export_results_bundle
from ..reporting.console import print_results


def run(config: ModelConfig | None = None) -> ModelArtifacts:
    artifacts = optimize_model(config or ModelConfig())
    export_artifacts = export_results_bundle(artifacts)
    print_results(artifacts, include_scenario_details=False, export_artifacts=export_artifacts)
    return artifacts
