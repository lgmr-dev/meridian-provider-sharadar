import hashlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PROVIDER_COMMIT = "aa5d0cbc4d0baef662e91cc087d8a15e97a76e3e"
CONTRACT_COMMIT = "4191c434ad3ec704d086d29033a3f7ac87127555"
SOURCE_COMMITS = {
    "tests/reference": [PROVIDER_COMMIT, CONTRACT_COMMIT],
    "contracts": [CONTRACT_COMMIT],
}


def git_blob_id(path: Path) -> str:
    data = path.read_bytes()
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def pinned_files(root: Path) -> list[str]:
    return sorted(
        path.relative_to(root).as_posix()
        for path in root.rglob("*")
        if path.is_file() and path.name != "SOURCE.json" and "__pycache__" not in path.parts
    )


@pytest.mark.parametrize("bundle", sorted(SOURCE_COMMITS))
def test_bundle_holds_the_meridian_files_of_its_source_commits(bundle: str) -> None:
    root = ROOT / bundle
    sources = json.loads((root / "SOURCE.json").read_text(encoding="utf-8"))["sources"]

    assert [source["meridian_commit"] for source in sources] == SOURCE_COMMITS[bundle]
    assert sorted(relative for source in sources for relative in source["files"]) == pinned_files(root)
    for source in sources:
        for relative, blob_id in source["files"].items():
            assert git_blob_id(root / relative) == blob_id, relative
