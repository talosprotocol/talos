"""Keep checkout metadata aligned with the committed repository tree."""
import configparser
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_submodule_paths_match_gitlinks():
    modules = configparser.ConfigParser(interpolation=None)
    modules.read(ROOT / ".gitmodules")
    declared = [modules[name]["path"] for name in modules.sections()]
    tree = subprocess.check_output(
        ["git", "ls-tree", "-rz", "HEAD"], cwd=ROOT, text=True
    )
    gitlinks = {
        entry.split("\t", 1)[1]
        for entry in tree.split("\0")
        if entry.startswith("160000 ")
    }
    assert gitlinks
    assert sorted(declared) == sorted(gitlinks)
