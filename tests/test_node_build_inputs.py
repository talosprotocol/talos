"""The node builder needs local package sources before pip resolves requirements."""

import shlex
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def editable_paths():
    for line in (ROOT / "requirements.txt").read_text().splitlines():
        fields = shlex.split(line, comments=True)
        if fields and fields[0] in {"-e", "--editable"} and fields[1].startswith("./"):
            yield Path(fields[1])


@pytest.mark.parametrize("editable_path", list(editable_paths()))
def test_node_builder_copies_editable_package(editable_path):
    dockerfile = (ROOT / "docker/Dockerfile.talos-node").read_text()
    builder = dockerfile.split("FROM base AS builder", 1)[1]
    before, wheel, _ = builder.partition("RUN pip wheel")
    assert wheel
    copies = {
        tuple(Path(part) for part in shlex.split(line)[1:])
        for line in before.splitlines()
        if line.startswith("COPY ")
    }
    assert (editable_path / "pyproject.toml", editable_path) in copies
    assert (editable_path / "src", editable_path / "src") in copies
