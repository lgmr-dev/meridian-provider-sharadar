import os
from pathlib import Path

from server.platform import config_store, runtime
from server.plugins.registry import Entry

SECRETS_FILE_NAME = ".secrets.json"
_LOCK_OWNER = "plugin-credentials"


class SecretsFileInvalid(RuntimeError):
    pass


def secrets_path(data_dir: str | Path) -> Path:
    return Path(data_dir) / SECRETS_FILE_NAME


def read_secrets(data_dir: str | Path) -> dict:
    try:
        return runtime._read_json_object(secrets_path(data_dir), "Secrets file")
    except (RuntimeError, ValueError) as exc:
        if isinstance(exc.__cause__, FileNotFoundError):
            return {}
        raise SecretsFileInvalid(type(exc).__name__) from exc


def resolve(entry: Entry, data_dir: str | Path) -> dict[str, tuple[str, str]]:
    """Return each credential that has a value, as ``name: (value, source)``. The environment comes first."""
    stored = None
    resolved = {}
    for name, spec in entry.credentials.items():
        value = os.environ.get(spec["env"], "").strip() if spec["env"] else ""
        if value:
            resolved[name] = (value, "env")
            continue
        if stored is None:
            stored = read_secrets(data_dir)
        candidate = stored.get(spec["secret"], "")
        if not isinstance(candidate, str):
            raise SecretsFileInvalid(f"secret {spec['secret']} is not a string")
        if candidate.strip():
            resolved[name] = (candidate.strip(), "file")
    return resolved


def write_secret(data_dir: str | Path, secret: str, value: str | None) -> None:
    """Set or remove one secret under the OS advisory lock of the secrets file."""
    path = secrets_path(data_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    with config_store._config_write_lock(path, _LOCK_OWNER):
        stored = read_secrets(data_dir)
        if value is None:
            if secret not in stored:
                return
            stored.pop(secret)
            if not stored:
                path.unlink()
                return
        else:
            stored[secret] = value
        config_store._atomic_write_json(path, stored, mode=0o600)
