import json
import math
import re
import socket
import threading
import time
from dataclasses import dataclass
from http.client import HTTPConnection, HTTPException, IncompleteRead
from urllib.parse import urlsplit

from server.plugins.contract import JSON_TYPE, MAX_RESPONSE_BYTES
from server.plugins.errors import PluginCrashed, PluginError, PluginProtocolError, PluginTimeout

_JSON_TYPES = (JSON_TYPE, "application/problem+json")
_PROBLEM_CODE = re.compile(r"[a-z][a-z0-9_]{0,63}")


class PluginProblem(PluginError):
    status_code = 502

    def __init__(self, problem: dict, http_status: int) -> None:
        code = problem.get("code")
        if not isinstance(code, str) or _PROBLEM_CODE.fullmatch(code) is None:
            code = "plugin_problem"
        super().__init__(code, f"plug-in problem {problem.get('type')!r} with status {http_status}")
        self.http_status = http_status
        self.problem_type = problem.get("type") if isinstance(problem.get("type"), str) else None


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-finite JSON constant {value}")


def _finite_float(value: str) -> float:
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("non-finite JSON number")
    return number


def loads_strict(data: bytes) -> object:
    return json.loads(data.decode("utf-8"), parse_constant=_reject_constant, parse_float=_finite_float)


def dumps_strict(value: object) -> bytes:
    return json.dumps(value, allow_nan=False, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def media_type(content_type: str) -> str:
    return content_type.split(";", 1)[0].strip().lower()


@dataclass(frozen=True)
class Endpoint:
    base_url: str
    token: str


@dataclass(frozen=True)
class Content:
    media_type: str
    data: bytes


def json_content(body: object) -> Content:
    try:
        return Content(JSON_TYPE, dumps_strict(body))
    except ValueError as exc:
        raise PluginError("invalid_request", "request body is not finite JSON", status_code=422) from exc


def json_payload(content: Content) -> object:
    try:
        return loads_strict(content.data)
    except (UnicodeDecodeError, ValueError, RecursionError) as exc:
        raise PluginProtocolError("invalid_json", "plug-in response is not finite JSON") from exc


def request_json(
    endpoint: Endpoint,
    method: str,
    path: str,
    body: object | None,
    *,
    timeout: float,
    max_bytes: int = MAX_RESPONSE_BYTES,
    cancel: threading.Event | None = None,
) -> object:
    content = None if body is None else json_content(body)
    response = request(
        endpoint, method, path, content, accept=JSON_TYPE, timeout=timeout, max_bytes=max_bytes, cancel=cancel
    )
    return json_payload(response)


def request(
    endpoint: Endpoint,
    method: str,
    path: str,
    body: Content | None,
    *,
    accept: str,
    timeout: float,
    max_bytes: int = MAX_RESPONSE_BYTES,
    cancel: threading.Event | None = None,
) -> Content:
    headers = {"Authorization": f"Bearer {endpoint.token}", "Accept": accept}
    if body is not None:
        headers["Content-Type"] = body.media_type
    if cancel is not None and cancel.is_set():
        raise PluginError("request_cancelled", "caller abandoned the request", status_code=499)
    location = urlsplit(endpoint.base_url)
    connection = HTTPConnection(location.hostname, location.port, timeout=timeout)
    finished = threading.Event()
    timed_out = threading.Event()
    deadline = time.monotonic() + timeout
    try:
        connection.connect()
    except TimeoutError as exc:
        connection.close()
        raise PluginTimeout("plug-in request timed out") from exc
    except OSError as exc:
        connection.close()
        raise PluginCrashed("plug-in connection failed") from exc
    sock = connection.sock

    def close_on_cancel_or_deadline() -> None:
        while not finished.wait(0.05):
            expired = time.monotonic() >= deadline
            if expired or (cancel is not None and cancel.is_set()):
                if expired:
                    timed_out.set()
                try:
                    sock.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
                return

    threading.Thread(target=close_on_cancel_or_deadline, daemon=True).start()
    try:
        connection.request(method, path, body=None if body is None else body.data, headers=headers)
        response = connection.getresponse()
        status = response.status
        if 300 <= status < 400:
            raise PluginProtocolError("redirect_rejected", "plug-in answered with a redirect")
        limit = max_bytes if status == 200 or accept == JSON_TYPE else min(max_bytes, MAX_RESPONSE_BYTES)
        data = response.read(limit + 1)
        if len(data) > limit:
            raise PluginProtocolError("response_too_large", "plug-in response exceeds the limit")
        if response.length:
            raise IncompleteRead(data, response.length)
        received_type = media_type(response.getheader("Content-Type") or "")
    except TimeoutError as exc:
        raise PluginTimeout("plug-in request timed out") from exc
    except (OSError, HTTPException) as exc:
        if timed_out.is_set():
            raise PluginTimeout("plug-in request timed out") from exc
        if cancel is not None and cancel.is_set():
            raise PluginError("request_cancelled", "caller abandoned the request", status_code=499) from exc
        raise PluginCrashed("plug-in connection failed") from exc
    finally:
        finished.set()
        connection.close()
    if timed_out.is_set():
        raise PluginTimeout("plug-in request timed out")
    if cancel is not None and cancel.is_set():
        raise PluginError("request_cancelled", "caller abandoned the request", status_code=499)
    if status == 401:
        try:
            problem = loads_strict(data) if received_type in _JSON_TYPES else {}
        except (UnicodeDecodeError, ValueError, RecursionError):
            problem = {}
        raise PluginProblem(problem if isinstance(problem, dict) else {}, status)
    allowed = _JSON_TYPES if status >= 400 or accept == JSON_TYPE else (accept,)
    if received_type not in allowed:
        raise PluginProtocolError("invalid_content_type", f"plug-in response is not {allowed[0]}")
    received = Content(received_type, data)
    if status == 200:
        return received
    payload = json_payload(received) if received_type in _JSON_TYPES else None
    if status >= 400:
        if not isinstance(payload, dict):
            raise PluginProtocolError("invalid_problem", "plug-in error is not an RFC 9457 object")
        raise PluginProblem(payload, status)
    raise PluginProtocolError("unexpected_status", f"plug-in answered with status {status}")
