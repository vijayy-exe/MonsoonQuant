"""Tests marked `needs_data` use the rainfall files and market quotes, which are not in the
repository (docs/VERIFY.md, V12). They run on a machine that has them and are reported as
skipped anywhere else, CI included."""

from __future__ import annotations

from pathlib import Path

import pytest

RAIN = Path(__file__).parents[2] / "data" / "parquet" / "rain_grid"


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    if RAIN.exists():
        return
    skip = pytest.mark.skip(reason="needs the rainfall files, which are not in the repository")
    for item in items:
        if item.get_closest_marker("needs_data"):
            item.add_marker(skip)
