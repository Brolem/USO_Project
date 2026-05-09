"""Default experiment entry point for a single optimization run."""

from __future__ import annotations

from ..core.config import ModelConfig
from ..core.types import ModelArtifacts
from ..model.builder import optimize_model
from ..reporting.console import print_results


def run(config: ModelConfig | None = None) -> ModelArtifacts:
    artifacts = optimize_model(config or ModelConfig())
    print_results(artifacts)
    return artifacts
