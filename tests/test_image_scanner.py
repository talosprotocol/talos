"""Both image pipelines must use the same immutable scanner action."""

import re
from pathlib import Path


def test_trivy_action_revision():
    workflows = Path(__file__).resolve().parents[1] / ".github/workflows"
    revisions = set()
    for filename in ("docker.yml", "production-ready.yml"):
        content = (workflows / filename).read_text()
        refs = re.findall(r"(?m)^\s*uses:\s+aquasecurity/trivy-action@(\S+)", content)
        assert len(refs) == 1, filename
        assert re.fullmatch("[0-9a-f]{40}", refs[0]), filename
        revisions.add(refs[0])
    assert len(revisions) == 1


def test_production_ready_cache_scopes():
    workflows = Path(__file__).resolve().parents[1] / ".github/workflows"
    content = (workflows / "production-ready.yml").read_text()
    tags = re.findall(r"(?m)^ +tags: (talos-[\w-]+):", content)
    assert len(set(tags)) == len(tags) == 4
    assert re.findall(r"(?m)^ +cache-from: type=gha,scope=([\w-]+)$", content) == tags
    exports = re.findall(
        r"(?m)^ +cache-to: type=gha,scope=([\w-]+),mode=max,ignore-error=true$", content
    )
    assert exports == tags


def test_ucp_build_uses_workspace_contracts():
    workflows = Path(__file__).resolve().parents[1] / ".github/workflows"
    content = (workflows / "production-ready.yml").read_text()
    commands = [
        line.strip()
        for line in content.splitlines()
        if line.strip().startswith("docker build -t talos-ucp-connector:")
    ]
    assert commands == [
        "docker build -t talos-ucp-connector:$VERSION "
        "-f services/ucp-connector/Dockerfile.compose ."
    ]
