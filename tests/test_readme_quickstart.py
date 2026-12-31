"""Execute the published A2A example verbatim against an installed package."""

import subprocess
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

import pytest


def test_readme_quickstart(tmp_path):
    try:
        version("talosprotocol-a2a")
    except PackageNotFoundError:
        pytest.skip("Install talosprotocol-a2a to exercise the standalone example")

    readme = (Path(__file__).resolve().parents[1] / "README.md").read_text(encoding="utf-8")
    section = readme.split("### 4.1 ", 1)[1].split("### 4.2 ", 1)[0]
    code = section.split("```python\n", 1)[1].split("\n```", 1)[0]
    result = subprocess.run(
        [sys.executable, "-I", "-c", code],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode == 0, result.stderr
    assert "TASK_STATE_COMPLETED" in result.stdout
    assert "Telemetry analyzed" in result.stdout
