"""Cross-check the actual Kind overlay against the images staged by CI."""

import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_kind_image_inventory(tmp_path):
    workflow = (ROOT / ".github/workflows/production-ready.yml").read_text()
    if not shutil.which("kubectl"):
        pytest.skip("kubectl is needed to render the Kind overlay")
    rendered = subprocess.check_output(
        ["kubectl", "kustomize", "deploy/k8s/overlays/kind"], cwd=ROOT, text=True
    )
    refs = set(re.findall(r"image: ((?:ghcr.io/talosprotocol/)?talos-[\w-]+):", rendered))
    assert refs
    targets = dict(re.findall(r"([\w./-]+)=(talos-[\w-]+):\$VERSION", workflow))
    assert set(targets) == refs
    for ref, local in targets.items():
        assert local == ref.split("/")[-1]
        assert f"kind load docker-image {local}:$VERSION " in workflow
        assert f" -t {local}:$VERSION " in workflow or f"tags: {local}:" in workflow
    assert "job/gateway-migrations-v1" not in workflow


    # Model the entries produced by kustomize edit set image in a private copy.
    overlay = tmp_path / "k8s/overlays/kind"
    shutil.copytree(ROOT / "deploy/k8s/base", tmp_path / "k8s/base")
    shutil.copytree(ROOT / "deploy/k8s/overlays/kind", overlay)
    with (overlay / "kustomization.yaml").open("a") as config:
        config.write("\nimages:\n")
        for ref, local in targets.items():
            config.write(f"- name: {ref}\n  newName: {local}\n  newTag: ci-test\n")
    output = subprocess.check_output(["kubectl", "kustomize", str(overlay)], text=True)
    assert "v-0.0.0" not in output
    for local in targets.values():
        assert f"image: {local}:ci-test" in output
