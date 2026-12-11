import hashlib
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PROVIDER_COMMIT = "aa5d0cbc4d0baef662e91cc087d8a15e97a76e3e"
CONTRACT_COMMIT = "4191c434ad3ec704d086d29033a3f7ac87127555"
SOURCE_COMMITS = {
    "tests/reference": [PROVIDER_COMMIT, CONTRACT_COMMIT],
    "contracts": [CONTRACT_COMMIT],
}
MERIDIAN_LOCKS = {
    "aa5d0cbc4d0baef662e91cc087d8a15e97a76e3e": {
        "certifi": "2026.10.19",
        "charset-normalizer": "3.4.7",
        "idna": "3.17",
        "inflection": "0.5.1",
        "more-itertools": "11.1.0",
        "nasdaq-data-link": "1.0.4",
        "numpy": "2.4.6",
        "pandas": "3.0.3",
        "python-dateutil": "2.9.0.post0",
        "requests": "2.34.2",
        "six": "1.17.0",
        "tzdata": "2026.2",
        "urllib3": "2.8.0",
    },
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


def pinned_versions(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    return dict(re.findall(r"^([A-Za-z0-9._-]+)==([^\s;\\]+)", text, flags=re.MULTILINE))


@pytest.mark.parametrize("name", ["requirements.txt", "requirements.lock"])
def test_runtime_pins_equal_the_meridian_lock_of_the_provider_commit(name: str) -> None:
    assert pinned_versions(ROOT / name) == MERIDIAN_LOCKS[PROVIDER_COMMIT]


def test_dev_lock_installs_the_meridian_lock_of_the_provider_commit() -> None:
    lock = MERIDIAN_LOCKS[PROVIDER_COMMIT]
    pins = pinned_versions(ROOT / "requirements-dev.lock")

    assert {package: pins.get(package) for package in lock} == lock
