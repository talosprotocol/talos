"""Cross-check the actual Kind overlay against the images staged by CI."""

import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def rendered():
    if not shutil.which("kubectl"):
        pytest.skip("kubectl is needed to render the Kind overlay")
    return subprocess.check_output(
        ["kubectl", "kustomize", "deploy/k8s/overlays/kind"], cwd=ROOT, text=True
    )


def test_kind_image_inventory(tmp_path, rendered):
    workflow = (ROOT / ".github/workflows/production-ready.yml").read_text()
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


def resource(rendered, kind, name):
    matches = [
        doc for doc in rendered.split("\n---\n")
        if f"kind: {kind}\n" in doc and f"\n  name: {name}\n" in doc
    ]
    assert len(matches) == 1, (kind, name)
    return matches[0]


def test_kind_service_accounts(rendered):
    references = set(re.findall(r"serviceAccountName: ([\w.-]+)", rendered))
    for name in references:
        assert "namespace: talos-system" in resource(rendered, "ServiceAccount", name)


def test_kind_dashboard_urls(rendered):
    dashboard = resource(rendered, "Deployment", "talos-dashboard")
    for var, name, port in [
        ("TALOS_GATEWAY_URL", "talos-ai-gateway", 8001),
        ("TALOS_CHAT_URL", "talos-chat-agent", 8090),
    ]:
        assert re.search(rf"name: {var}\s+value: http://{name}:{port}\n", dashboard)
        assert f"port: {port}\n" in resource(rendered, "Service", name)


def test_kind_proxy(rendered):
    deployment = resource(rendered, "Deployment", "talos-ingress")
    config_map = resource(rendered, "ConfigMap", "ingress-config")

    live = deployment.split("livenessProbe:", 1)[1].split("name: envoy", 1)[0]
    assert "httpGet:" not in live
    assert re.search(r"tcpSocket:\s+port: 8080", live)
    assert re.search(
        r"readinessProbe:\s+httpGet:\s+path: /health/ready\s+port: 8080", deployment
    )
    assert "address: talos-ai-gateway, port_value: 8001" in config_map
    assert re.search(r"admin:\s+address:\s+socket_address:\s+address: 127\.0\.0\.1", config_map)
