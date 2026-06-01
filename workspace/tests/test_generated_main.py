"""Auto-generated tests for main.py"""
import pytest

import importlib.util
from pathlib import Path

def test_module_importable():
    path = Path(__file__).resolve().parents[1] / "workspace" / "main.py"
    spec = importlib.util.spec_from_file_location("main", path)
    assert spec is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod is not None