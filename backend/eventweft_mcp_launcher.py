"""Starts EVENTWEFT's MCP server for the Scout.

The agent config names this file, not an EVENTWEFT path. The path comes from the Desk's single
`eventweft_path` setting (backend/desk/settings.py), so changing it in the UI changes where the server starts.
This runs <eventweft_path>/backend/.venv/Scripts/python.exe -m eventweft.mcp with stdio passed straight through.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from desk import settings  # noqa: E402


def main() -> int:
    py = settings.eventweft_python()
    if not py.exists():
        sys.stderr.write(f"evidence-desk: EVENTWEFT interpreter not found at {py}. Set eventweft_path in the Desk settings.\n")
        return 2
    return subprocess.call([str(py), "-m", "eventweft.mcp"], cwd=str(settings.eventweft_path()))


if __name__ == "__main__":
    raise SystemExit(main())
