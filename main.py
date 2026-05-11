"""Top-level CLI entry point for the engineered project layout."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
SRC_DIR = PROJECT_ROOT / "src"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from src.uso.experiments.single_run import run


def main() -> None:
    run()


if __name__ == "__main__":
    main()
