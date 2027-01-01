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
