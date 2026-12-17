#!/usr/bin/env python3
"""DevCadence pace resolver.

Decides how much the agent should say on the next turn:

    off | compact | pingpong | deep

`paceMode: auto` resolves from explicit overrides, user signals, session
fatigue, optional schedule windows and a default. The agent reads the SKILL
rules; this script makes the decision deterministic and testable.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

LEVELS = ("off", "compact", "pingpong", "deep")
MODES = ("auto",) + LEVELS
DEFAULT_LEVEL = "deep"
SHORT_TURN_SIGNAL = 3
DEFAULT_FATIGUE_TURNS = 12
DEFAULT_FATIGUE_MINUTES = 45
DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")

DEFAULTS: Dict[str, Any] = {
    "paceMode": "auto",
    "paceDefault": DEFAULT_LEVEL,
    "paceRules": [],
    "paceSignals": True,
    "paceFatigue": {"turns": DEFAULT_FATIGUE_TURNS, "minutes": DEFAULT_FATIGUE_MINUTES},
}


class PaceError(Exception):
    """Invalid pace configuration."""


def find_progress() -> Optional[Path]:
    override = os.environ.get("PROGRESS_JSON", "")
    if override and Path(override).expanduser().exists():
        return Path(override).expanduser()
    home = Path.home() / "docs" / "devcadence" / "progress.json"
    if home.exists():
        return home
    local = Path("progress.json")
    if local.exists():
        return local
    return None


def load_config(progress_path: Optional[Path] = None) -> Dict[str, Any]:
    config = dict(DEFAULTS)
    config["paceFatigue"] = dict(DEFAULTS["paceFatigue"])
    path = progress_path or find_progress()
    if not path or not path.exists():
        return config
    try:
        data = json.loads(Path(path).read_text())
    except (OSError, json.JSONDecodeError):
        return config
    for key in ("paceMode", "paceDefault", "paceSignals"):
        if key in data:
            config[key] = data[key]
    if isinstance(data.get("paceRules"), list):
        config["paceRules"] = data["paceRules"]
    if isinstance(data.get("paceFatigue"), dict):
        config["paceFatigue"].update(data["paceFatigue"])
    validate(config)
    return config


def validate(config: Dict[str, Any]) -> None:
    mode = config.get("paceMode", "auto")
    if mode not in MODES:
        raise PaceError(f"paceMode must be one of {', '.join(MODES)} (got {mode!r})")
    if config.get("paceDefault", DEFAULT_LEVEL) not in LEVELS:
        raise PaceError("paceDefault must be off|compact|pingpong|deep")
    for index, rule in enumerate(config.get("paceRules", [])):
        if not isinstance(rule, dict):
            raise PaceError(f"paceRules[{index}] must be an object")
        if rule.get("level") not in LEVELS:
            raise PaceError(f"paceRules[{index}].level must be off|compact|pingpong|deep")
        _parse_clock(rule.get("after"), f"paceRules[{index}].after")
        _parse_clock(rule.get("before"), f"paceRules[{index}].before")


def _parse_clock(value: Any, label: str) -> Optional[Any]:
    if value is None:
        return None
    try:
        return datetime.strptime(str(value), "%H:%M").time()
    except ValueError:
        raise PaceError(f"{label} must be HH:MM (got {value!r})")


def _parse_days(value: Any) -> Optional[List[str]]:
    if value is None:
        return None
    if not isinstance(value, list):
        raise PaceError("rule.days must be a list")
    days = []
    for day in value:
        key = str(day).lower()[:3]
        if key not in DAYS:
            raise PaceError(f"unknown day {day!r} (use mon..sun)")
        days.append(key)
    return days


def _in_window(now_time, after, before) -> bool:
    if after and before:
        if after <= before:
            return after <= now_time < before
        return now_time >= after or now_time < before  # crosses midnight
    if after:
        return now_time >= after
    if before:
        return now_time < before
    return True


def rule_matches(rule: Dict[str, Any], now: datetime) -> bool:
    after = _parse_clock(rule.get("after"), "after")
    before = _parse_clock(rule.get("before"), "before")
    days = _parse_days(rule.get("days"))
    effective_day = now.strftime("%a").lower()
    if after and before and after > before and now.time() < before:
        effective_day = (now - timedelta(days=1)).strftime("%a").lower()
    if days and effective_day not in days:
        return False
    return _in_window(now.time(), after, before)


def resolve(
    config: Dict[str, Any],
    now: datetime,
    *,
    explicit: Optional[str] = None,
    signal: Optional[str] = None,
    short_turns: int = 0,
    turns: int = 0,
    minutes: int = 0,
    previous: Optional[str] = None,
) -> Dict[str, Any]:
    def decision(level: str, reason: str) -> Dict[str, Any]:
        return {
            "level": level,
            "reason": reason,
            "changed": level != previous if previous else False,
            "at": now.isoformat(timespec="minutes"),
        }

    if explicit and explicit != "auto":
        if explicit not in LEVELS:
            raise PaceError(f"explicit level must be off|compact|pingpong|deep (got {explicit!r})")
        return decision(explicit, "explicit command")

    mode = config.get("paceMode", "auto")
    if mode != "auto":
        return decision(mode, "project paceMode")

    signals_on = bool(config.get("paceSignals", True))
    if signals_on:
        if signal in ("explain", "detail", "deeper"):
            return decision("deep", "signal: explain")
        if signal in ("tired", "shorter", "resume", "brief"):
            return decision("compact", "signal: fatigue")
        if short_turns >= SHORT_TURN_SIGNAL:
            return decision("compact", f"signal: {short_turns} short turns")

        fatigue = config.get("paceFatigue") or {}
        max_turns = int(fatigue.get("turns", DEFAULT_FATIGUE_TURNS))
        max_minutes = int(fatigue.get("minutes", DEFAULT_FATIGUE_MINUTES))
        if turns >= max_turns:
            return decision("compact", f"session fatigue: {turns} turns")
        if minutes >= max_minutes:
            return decision("compact", f"session fatigue: {minutes} min")

    for index, rule in enumerate(config.get("paceRules", [])):
        if rule_matches(rule, now):
            return decision(rule["level"], f"schedule rule {index + 1}")

    default = config.get("paceDefault", DEFAULT_LEVEL)
    return decision(default, "paceDefault")


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Resolve the DevCadence pace level")
    parser.add_argument("--now", help="ISO timestamp (default: local now)")
    parser.add_argument("--progress", help="progress.json path")
    parser.add_argument("--explicit", choices=MODES, help="Session override")
    parser.add_argument("--signal", choices=["tired", "shorter", "resume", "brief", "explain", "detail", "deeper"])
    parser.add_argument("--short-turns", type=int, default=0)
    parser.add_argument("--turns", type=int, default=0, help="Turns in this session")
    parser.add_argument("--minutes", type=int, default=0, help="Minutes in this session")
    parser.add_argument("--previous", choices=LEVELS, help="Previous level, to report changes")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    try:
        config = load_config(Path(args.progress) if args.progress else None)
        now = datetime.fromisoformat(args.now) if args.now else datetime.now().astimezone()
        result = resolve(
            config, now, explicit=args.explicit, signal=args.signal,
            short_turns=args.short_turns, turns=args.turns, minutes=args.minutes,
            previous=args.previous,
        )
    except (PaceError, ValueError) as exc:
        print(f"pace: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        suffix = f" (was {args.previous})" if result["changed"] else ""
        print(f"pace: {result['level']} — {result['reason']}{suffix}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
