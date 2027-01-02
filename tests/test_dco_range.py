"""Run the DCO workflow against a local history unrelated to the PR checkout."""

import os
import subprocess
from pathlib import Path
from textwrap import dedent


def test_dco_range(tmp_path):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=tmp_path, text=True).strip()

    git("init", "-q")
    git("config", "user.name", "Test User")
    git("config", "user.email", "test@example.com")
    git("config", "commit.gpgsign", "false")
    git("commit", "--allow-empty", "-m", "Unsigned baseline")
    base = git("rev-parse", "HEAD")
    git("commit", "--allow-empty", "-s", "-m", "Signed change")
    signed = git("rev-parse", "HEAD")
    git("commit", "--allow-empty", "-m", "Missing signoff")
    unsigned = git("rev-parse", "HEAD")

    workflow = (Path(__file__).resolve().parents[1] / ".github/workflows/dco.yml").read_text()
    assert "BASE_SHA: ${{ github.event.pull_request.base.sha }}" in workflow
    assert "HEAD_SHA: ${{ github.event.pull_request.head.sha }}" in workflow
    script = dedent(workflow.split("run: |\n", 1)[1].split("\n        env:", 1)[0])

    def check(head):
        return subprocess.run(
            ["bash", "-e", "-c", script],
            cwd=tmp_path,
            env={**os.environ, "BASE_SHA": base, "HEAD_SHA": head},
            capture_output=True,
            text=True,
            check=False,
        )

    assert check(signed).returncode == 0
    rejected = check(unsigned)
    assert rejected.returncode != 0
    assert unsigned in rejected.stdout
    assert base not in rejected.stdout
    assert check(base).returncode != 0
    assert check("0" * 40).returncode != 0
