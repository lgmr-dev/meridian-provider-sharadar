import re
from dataclasses import dataclass

PROTOCOL_VERSION = 1
JSON_TYPE = "application/json"
MAX_RESPONSE_BYTES = 20 * 1024 * 1024
SHORT_SECONDS = 30.0
MEDIUM_SECONDS = 120.0
LONG_SECONDS = 900.0


@dataclass(frozen=True)
class FamilyContract:
    family: str
    status: str
    revision: str
    minimum_major_minor: tuple[int, int]


FAMILY_CONTRACTS = {
    "tax": FamilyContract(
        family="tax",
        status="frozen",
        revision="60a84a5797825946ab0f3d203abdf3ee8b5a23999316be71117965394f927d94",
        minimum_major_minor=(1, 0),
    ),
    "market-data": FamilyContract(
        family="market-data",
        status="frozen",
        revision="68a138cae2e4d343007a45757e93c7ee2b5796834b2fd72f1e6ccf7f0666a4d8",
        minimum_major_minor=(1, 0),
    ),
}

RUNTIME_REVISION = "81f4ef8565f95dbabb16992939ce3626626450068e77dadd70dae435182d6890"

OPERATIONS: dict[str, dict[str, float]] = {
    "tax": {
        "listSources": SHORT_SECONDS,
        "putSource": MEDIUM_SECONDS,
        "deleteSource": SHORT_SECONDS,
        "getSourceContent": SHORT_SECONDS,
        "analysisForm": SHORT_SECONDS,
        "discoverAnalyses": MEDIUM_SECONDS,
        "computeChain": LONG_SECONDS,
        "computeBatch": LONG_SECONDS,
        "export": LONG_SECONDS,
        "referenceTree": SHORT_SECONDS,
        "referenceDoc": SHORT_SECONDS,
        "referenceSearch": SHORT_SECONDS,
        "listOverrides": SHORT_SECONDS,
        "putOverride": SHORT_SECONDS,
        "deleteOverride": SHORT_SECONDS,
    },
    "market-data": {
        "prices": MEDIUM_SECONDS,
        "statements": MEDIUM_SECONDS,
        "info": SHORT_SECONDS,
        "validate": SHORT_SECONDS,
        "dividends": MEDIUM_SECONDS,
        "fund_fundamentals": MEDIUM_SECONDS,
        "validateCredentials": SHORT_SECONDS,
    },
}


MEDIA_TYPES: dict[str, dict[str, tuple[str, str]]] = {
    "tax": {
        "putSource": ("multipart/form-data", JSON_TYPE),
        "getSourceContent": (JSON_TYPE, "application/pdf"),
    },
}


RESPONSE_LIMITS: dict[str, dict[str, int]] = {
    "tax": {"getSourceContent": 50 * 1024 * 1024},
}


def operation_media_types(family: str, operation: str) -> tuple[str, str]:
    return MEDIA_TYPES.get(family, {}).get(operation, (JSON_TYPE, JSON_TYPE))


def operation_response_limit(family: str, operation: str) -> int:
    return RESPONSE_LIMITS.get(family, {}).get(operation, MAX_RESPONSE_BYTES)


def operation_timeout(family: str, operation: str, body: object) -> float:
    if family == "market-data" and operation == "info" and isinstance(body, dict) and body.get("beta") is True:
        return MEDIUM_SECONDS
    return OPERATIONS[family][operation]


def operation_path(operation: str) -> str:
    return f"/v1/{operation}"


def _major_minor(version: str) -> tuple[int, int] | None:
    match = re.match(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.", version)
    return None if match is None else (int(match.group(1)), int(match.group(2)))


def contract_matches(family: str, contract_version: str, contract_revision: str) -> bool:
    """Apply the frozen match rule of ``contracts/README.md``.

    The major version must be equal and the minor version at least the host minimum. A plug-in on the host minimum
    minor version must also have the frozen revision, so that a release on an earlier draft text does not load.
    """
    host = FAMILY_CONTRACTS[family]
    version = _major_minor(contract_version)
    if version is None or version[0] != host.minimum_major_minor[0] or version < host.minimum_major_minor:
        return False
    return version != host.minimum_major_minor or contract_revision == host.revision
