"""跨模块共享的数据结构。"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import gurobipy as gp

from .config import ModelConfig


@dataclass(frozen=True)
class ScenarioData:
    """联合场景及其概率。"""

    scenarios: tuple[tuple[float, float], ...]
    probabilities: tuple[float, ...]

    @property
    def count(self) -> int:
        """场景数量。"""

        return len(self.probabilities)


@dataclass
class ModelArtifacts:
    """一次模型构建/求解后需要继续传递的对象集合。"""

    model: gp.Model
    config: ModelConfig
    scenarios: ScenarioData
    variables: dict[str, Any]
    expressions: dict[str, Any]


@dataclass(frozen=True)
class ExportArtifacts:
    """单次导出生成的文件路径集合。"""

    output_dir: Path
    workbook_path: Path
    dashboard_image_path: Path
    scenario_image_path: Path
    payload_path: Path
