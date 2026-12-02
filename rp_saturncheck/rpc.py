"""Read-only JSON-RPC client with fixture recording/playback.

Only ``eth_call``, ``eth_blockNumber`` and ``eth_getBalance`` are used.
There is no signing, no key handling and no transaction submission
anywhere in this package, by design.

Fixture mode: a fixture is a JSON file mapping a request fingerprint
(method + params) to the recorded result, plus the block number the
recording was taken at. Tests replay fixtures so the whole suite runs
offline and every number can be re-derived from public chain data.
"""

import hashlib
import json
import time
import urllib.error
import urllib.request


class RpcError(Exception):
    pass


def _fingerprint(method: str, params: list) -> str:
    payload = json.dumps({"method": method, "params": params}, sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


class RpcClient:
    """Minimal JSON-RPC 2.0 client over HTTP(S) using only the stdlib."""

    def __init__(self, url: str, timeout: int = 30, retries: int = 3):
        self.url = url
        self.timeout = timeout
        self.retries = retries
        self._next_id = 1
        self.recording = None  # dict when recording fixtures
        self._record_path = None
        self._record_block = None
        self._record_note = ""

    def call(self, method: str, params: list):
        request = {
            "jsonrpc": "2.0",
            "id": self._next_id,
            "method": method,
            "params": params,
        }
        self._next_id += 1
        body = json.dumps(request).encode("utf-8")
        last_error = None
        for attempt in range(self.retries):
            try:
                http_request = urllib.request.Request(
                    self.url, data=body, headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(http_request, timeout=self.timeout) as response:
                    payload = json.loads(response.read().decode("utf-8"))
                break
            except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
                last_error = error
                if attempt + 1 < self.retries:
                    time.sleep(2 ** attempt)
        else:
            raise RpcError(f"{method} failed after {self.retries} attempts: {last_error}")
        if "error" in payload:
            raise RpcError(f"{method} failed: {payload['error']}")
        result = payload["result"]
        if self.recording is not None:
            key = _fingerprint(method, params)
            self.recording[key] = {"method": method, "params": params, "result": result}
            self._flush_recording()
        return result

    def block_number(self) -> int:
        return int(self.call("eth_blockNumber", []), 16)

    def eth_call(self, to: str, data: bytes, block: int) -> bytes:
        result = self.call("eth_call", [
            {"to": to, "data": "0x" + data.hex()}, hex(block)])
        return bytes.fromhex(result[2:])

    def get_balance(self, address: str, block: int) -> int:
        return int(self.call("eth_getBalance", [address, hex(block)]), 16)

    def start_recording(self, path: str = None, block: int = None, note: str = "") -> None:
        self.recording = {}
        self._record_path = path
        self._record_block = block
        self._record_note = note

    def _flush_recording(self) -> None:
        # Flush after every call so an interrupted recording run still
        # leaves a usable partial fixture on disk.
        if self._record_path:
            fixture = {"block": self._record_block, "note": self._record_note,
                       "calls": self.recording or {}}
            with open(self._record_path, "w", encoding="utf-8") as handle:
                json.dump(fixture, handle, indent=2, sort_keys=True)

    def save_recording(self, path: str, block: int, note: str = "") -> None:
        fixture = {"block": block, "note": note, "calls": self.recording or {}}
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(fixture, handle, indent=2, sort_keys=True)


class FixtureRpcClient:
    """Replays a recorded fixture; raises on any unrecorded request."""

    def __init__(self, path: str):
        with open(path, encoding="utf-8") as handle:
            self.fixture = json.load(handle)
        self.calls = self.fixture["calls"]

    def call(self, method: str, params: list):
        key = _fingerprint(method, params)
        if key not in self.calls:
            raise RpcError(f"fixture has no recording for {method} {params}")
        return self.calls[key]["result"]

    def block_number(self) -> int:
        return int(self.fixture["block"])

    def eth_call(self, to: str, data: bytes, block: int) -> bytes:
        result = self.call("eth_call", [
            {"to": to, "data": "0x" + data.hex()}, hex(block)])
        return bytes.fromhex(result[2:])

    def get_balance(self, address: str, block: int) -> int:
        return int(self.call("eth_getBalance", [address, hex(block)]), 16)
