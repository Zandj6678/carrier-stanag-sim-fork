"""Scenario files: named command timelines for the demo and CUCS layers.

A scenario is a small JSON document::

    {
      "name": "nominal_landing",
      "description": "...",
      "initial": "final",
      "duration_s": 130.0,
      "steps": [{"at": 0.0, "command": "REQUEST_LANDING", "params": {}}]
    }
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

from .messages import INITIAL_STATES, CommandType


class ScenarioError(ValueError):
    """A scenario file could not be found, parsed or validated."""


@dataclass(frozen=True)
class ScenarioStep:
    """One scheduled command."""

    at: float
    command: CommandType
    params: Mapping[str, Any]


@dataclass(frozen=True)
class Scenario:
    """A validated scenario description."""

    name: str
    description: str
    initial: str
    duration_s: float
    steps: tuple[ScenarioStep, ...]

    def pending_at(self, sim_time: float) -> bool:
        """Return True if at least one step is due at ``sim_time``."""

        return any(step.at <= sim_time for step in self.steps)


def _project_scenarios_dir() -> Path:
    # scenario.py -> carrier_sim -> src -> project root
    return Path(__file__).resolve().parents[2] / "scenarios"


def _with_json_suffix(path: Path) -> Path:
    return path if path.suffix else path.with_suffix(".json")


def _resolve_path(
    name_or_path: str,
    scenario_dir: Path | None,
) -> Path:
    raw = Path(name_or_path)

    # 1. An explicit existing file (with or without .json appended).
    direct = _with_json_suffix(raw)
    if direct.is_file():
        return direct

    # 2. Search well-known scenario directories by file name.
    search_dirs: list[Path] = []
    if scenario_dir is not None:
        search_dirs.append(Path(scenario_dir))
    search_dirs.append(_project_scenarios_dir())
    search_dirs.append(Path.cwd() / "scenarios")

    target = _with_json_suffix(Path(raw.name))
    for directory in search_dirs:
        candidate = directory / target
        if candidate.is_file():
            return candidate

    raise ScenarioError(f"scenario not found: {name_or_path!r}")


def _require_number(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ScenarioError(f"scenario field {field!r} must be a number")
    number = float(value)
    if not math.isfinite(number):
        raise ScenarioError(f"scenario field {field!r} must be finite")
    return number


def _parse_scenario(raw: Any, source: Path) -> Scenario:
    if not isinstance(raw, Mapping):
        raise ScenarioError(f"{source}: top-level JSON value must be an object")

    name = raw.get("name")
    if not isinstance(name, str) or not name.strip():
        raise ScenarioError(f"{source}: 'name' must be a non-empty string")

    description = raw.get("description", "")
    if not isinstance(description, str):
        raise ScenarioError(f"{source}: 'description' must be a string")

    initial = raw.get("initial")
    if not isinstance(initial, str) or initial not in INITIAL_STATES:
        allowed = ", ".join(sorted(INITIAL_STATES))
        raise ScenarioError(
            f"{source}: 'initial' must be one of [{allowed}], got {initial!r}"
        )

    if "duration_s" not in raw:
        raise ScenarioError(f"{source}: missing 'duration_s'")
    duration_s = _require_number(raw["duration_s"], "duration_s")
    if duration_s <= 0:
        raise ScenarioError(f"{source}: 'duration_s' must be positive")

    raw_steps = raw.get("steps", [])
    if not isinstance(raw_steps, list):
        raise ScenarioError(f"{source}: 'steps' must be a list")

    steps: list[ScenarioStep] = []
    previous_at = 0.0
    for index, item in enumerate(raw_steps):
        if not isinstance(item, Mapping):
            raise ScenarioError(f"{source}: step {index} must be an object")
        if "at" not in item:
            raise ScenarioError(f"{source}: step {index} is missing 'at'")
        at = _require_number(item["at"], f"steps[{index}].at")
        if at < 0:
            raise ScenarioError(f"{source}: step {index} 'at' must be >= 0")
        if at < previous_at:
            raise ScenarioError(f"{source}: steps must be sorted by 'at'")
        previous_at = at

        command_name = item.get("command")
        try:
            command = CommandType(command_name)
        except (ValueError, TypeError) as exc:
            raise ScenarioError(
                f"{source}: step {index} has an unknown command {command_name!r}"
            ) from exc

        params = item.get("params", {})
        if params is None:
            params = {}
        if not isinstance(params, Mapping):
            raise ScenarioError(f"{source}: step {index} 'params' must be an object")

        steps.append(ScenarioStep(at=at, command=command, params=dict(params)))

    return Scenario(
        name=name,
        description=description,
        initial=str(initial),
        duration_s=duration_s,
        steps=tuple(steps),
    )


def load_scenario(
    name_or_path: str,
    scenario_dir: Path | None = None,
) -> Scenario:
    """Load and validate a scenario by name or path."""

    path = _resolve_path(name_or_path, scenario_dir)
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ScenarioError(f"cannot read scenario {path}: {exc}") from exc

    try:
        raw = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ScenarioError(f"{path}: invalid JSON: {exc}") from exc

    return _parse_scenario(raw, path)
