"""A small stdio MCP client. The Desk uses it to fetch the raw ground-stop output itself,
so the reviewer sees what EVENTWEFT returned and not what the agent retyped."""
from __future__ import annotations

import json
import queue
import subprocess
import threading
import time

from . import settings
from .store import now_iso

PROTOCOL_VERSION = "2025-06-18"
CACHE_SECONDS = 300
_cache: dict[str, tuple[float, dict]] = {}


class EventweftUnavailable(RuntimeError):
    pass


def eventweft_command() -> tuple[list[str], str]:
    py = settings.eventweft_python()
    if not py.exists():
        raise EventweftUnavailable(f"EVENTWEFT interpreter not found: {py}")
    return [str(py), "-m", "eventweft.mcp"], str(settings.eventweft_path())


def call_tools(tool_names: list[str], timeout: float = 90.0) -> dict[str, object]:
    """Start the EVENTWEFT MCP server, call each tool (no arguments), return {tool: parsed JSON result}."""
    cmd, cwd = eventweft_command()
    proc = subprocess.Popen(cmd, cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                            text=True, encoding="utf-8", bufsize=1)
    lines: "queue.Queue[str | None]" = queue.Queue()

    def pump() -> None:
        assert proc.stdout is not None
        for line in proc.stdout:
            lines.put(line)
        lines.put(None)

    threading.Thread(target=pump, daemon=True).start()
    deadline = time.monotonic() + timeout
    next_id = 0

    def send(msg: dict) -> None:
        assert proc.stdin is not None
        proc.stdin.write(json.dumps(msg) + "\n")
        proc.stdin.flush()

    def request(method: str, params: dict) -> object:
        nonlocal next_id
        next_id += 1
        want = next_id
        send({"jsonrpc": "2.0", "id": want, "method": method, "params": params})
        while True:
            try:
                line = lines.get(timeout=max(0.1, deadline - time.monotonic()))
            except queue.Empty:
                raise EventweftUnavailable(f"timed out waiting for {method}") from None
            if line is None:
                raise EventweftUnavailable("the EVENTWEFT MCP server exited")
            try:
                msg = json.loads(line)
            except ValueError:
                continue
            if msg.get("id") == want:
                if "error" in msg:
                    raise EventweftUnavailable(f"{method}: {msg['error'].get('message', msg['error'])}")
                return msg.get("result")

    try:
        request("initialize", {"protocolVersion": PROTOCOL_VERSION, "capabilities": {},
                               "clientInfo": {"name": "evidence-desk", "version": "0.1.0"}})
        send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        out: dict[str, object] = {}
        for name in tool_names:
            result = request("tools/call", {"name": name, "arguments": {}})
            assert isinstance(result, dict)
            if result.get("isError"):
                raise EventweftUnavailable(f"{name} returned an error")
            structured = result.get("structuredContent")
            if structured is None:
                text = "".join(c.get("text", "") for c in result.get("content", []) if c.get("type") == "text")
                structured = json.loads(text)
            out[name] = structured
        return out
    except (OSError, ValueError) as exc:
        raise EventweftUnavailable(str(exc)) from None
    finally:
        try:
            proc.kill()
        except OSError:
            pass


def ground_stop_raw(force: bool = False) -> dict:
    """The raw get_ground_stop_candidates and find_conflicts output, cached for a few minutes."""
    key = str(settings.eventweft_path())
    hit = _cache.get(key)
    if hit and not force and time.monotonic() - hit[0] < CACHE_SECONDS:
        return hit[1]
    try:
        result = call_tools(["get_ground_stop_candidates", "find_conflicts"])
        value = {**result, "fetched_at": now_iso()}
    except EventweftUnavailable as exc:
        return {"unavailable": str(exc), "fetched_at": now_iso()}
    _cache[key] = (time.monotonic(), value)
    return value
