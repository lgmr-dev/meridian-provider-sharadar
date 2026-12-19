import json
import re
import shlex
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RENOVATE_HEADER_OPTIONS = ["--universal", "--python-version=3.12", "--generate-hashes"]


def lock_files():
    config = json.loads((ROOT / "renovate.json").read_text())
    tracked = subprocess.run(
        ["git", "ls-files"], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.splitlines()
    matches = {}
    for pattern in config["pip-compile"]["managerFilePatterns"]:
        assert pattern.startswith("/") and pattern.endswith("/"), pattern
        regex = re.compile(pattern[1:-1])
        matches[pattern] = [name for name in tracked if regex.search(name)]
    return matches


def test_each_pip_compile_pattern_matches_a_tracked_lock_file():
    for pattern, files in lock_files().items():
        assert files, f"{pattern} matches no tracked file"


def test_each_lock_header_has_only_options_that_renovate_reads():
    for files in lock_files().values():
        for name in files:
            command = (ROOT / name).read_text().splitlines()[1].lstrip("# ")
            words = shlex.split(command)
            assert words[:3] == ["uv", "pip", "compile"], name
            assert words[4:] == [*RENOVATE_HEADER_OPTIONS, f"--output-file={name}"], name
