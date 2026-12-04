"""The Desk's settings. The EVENTWEFT location lives here and nowhere else in code."""
from __future__ import annotations

import json
import os
from pathlib import Path

APP_NAME = "evidence-desk"
DEFAULT_EVENTWEFT_PATH = r"C:\Projects\eventweft"  # the one default; the README documents it
EVIDENCE_RELPATH = ("data", "seed", "evidence.yaml")
EVIDENCE_PATCH_PATH = "data/seed/evidence.yaml"  # path inside the EVENTWEFT repo, for the patch headers
INTERPRETER_RELPATH = ("backend", ".venv", "Scripts", "python.exe")


def data_dir() -> Path:
    """Desk storage: <Crew home>/apps/evidence-desk/data (EVIDENCE_DESK_DATA overrides, for tests)."""
    override = os.environ.get("EVIDENCE_DESK_DATA")
    if override:
        base = Path(override)
    else:
        home = os.environ.get("KIROCREW_HOME") or str(Path.home() / ".kiro" / "crew")
        base = Path(home) / "apps" / APP_NAME / "data"
    base.mkdir(parents=True, exist_ok=True)
    return base


def _settings_file() -> Path:
    return data_dir() / "settings.json"


def load_settings() -> dict[str, str]:
    values = {"eventweft_path": DEFAULT_EVENTWEFT_PATH}
    try:
        stored = json.loads(_settings_file().read_text(encoding="utf-8"))
        if isinstance(stored, dict) and isinstance(stored.get("eventweft_path"), str) and stored["eventweft_path"].strip():
            values["eventweft_path"] = stored["eventweft_path"].strip()
    except (OSError, ValueError):
        pass
    env = os.environ.get("EVENTWEFT_PATH")
    if env:
        values["eventweft_path"] = env
    return values


def save_settings(eventweft_path: str) -> dict[str, str]:
    p = Path(eventweft_path.strip())
    if not p.is_absolute():
        raise ValueError("eventweft_path must be an absolute path")
    _settings_file().write_text(json.dumps({"eventweft_path": str(p)}, indent=2), encoding="utf-8")
    return load_settings()


def eventweft_path() -> Path:
    return Path(load_settings()["eventweft_path"])


def evidence_file() -> Path:
    return eventweft_path().joinpath(*EVIDENCE_RELPATH)


def eventweft_python() -> Path:
    return eventweft_path().joinpath(*INTERPRETER_RELPATH)
