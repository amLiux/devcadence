import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
import pace

TZ = timezone(timedelta(hours=-6))
MONDAY_2210 = datetime(2026, 12, 7, 22, 10, tzinfo=TZ)
TUESDAY_0100 = datetime(2026, 12, 8, 1, 0, tzinfo=TZ)
MONDAY_2300 = datetime(2026, 12, 7, 23, 0, tzinfo=TZ)
TUESDAY_NOON = datetime(2026, 12, 8, 12, 0, tzinfo=TZ)


def config(**overrides):
    data = {
        "paceMode": "auto",
        "paceDefault": "deep",
        "paceRules": [],
        "paceSignals": True,
        "paceFatigue": {"turns": 12, "minutes": 45},
    }
    data.update(overrides)
    return data


def test_defaults_to_deep():
    result = pace.resolve(config(), MONDAY_2210)
    assert result["level"] == "deep"
    assert result["reason"] == "paceDefault"


def test_explicit_beats_everything():
    result = pace.resolve(
        config(), MONDAY_2210, explicit="pingpong", signal="tired",
        turns=99, minutes=999, short_turns=5,
    )
    assert result["level"] == "pingpong"
    assert result["reason"] == "explicit command"


def test_project_fixed_mode_beats_signals():
    result = pace.resolve(config(paceMode="deep"), MONDAY_2210, signal="tired", turns=99)
    assert result["level"] == "deep"
    assert result["reason"] == "project paceMode"


def test_explain_signal_wins_over_fatigue():
    result = pace.resolve(config(), MONDAY_2210, signal="explain", turns=99)
    assert result["level"] == "deep"


def test_tired_signal_switches_to_compact():
    assert pace.resolve(config(), MONDAY_2210, signal="tired")["level"] == "compact"


def test_three_short_turns_switch_to_compact():
    assert pace.resolve(config(), MONDAY_2210, short_turns=2)["level"] == "deep"
    result = pace.resolve(config(), MONDAY_2210, short_turns=3)
    assert result["level"] == "compact"
    assert "3 short turns" in result["reason"]


def test_session_fatigue_by_turns_and_minutes():
    assert pace.resolve(config(), MONDAY_2210, turns=12)["level"] == "compact"
    assert pace.resolve(config(), MONDAY_2210, minutes=45)["level"] == "compact"
    assert pace.resolve(config(), MONDAY_2210, turns=11, minutes=44)["level"] == "deep"


def test_signals_can_be_disabled():
    result = pace.resolve(config(paceSignals=False), MONDAY_2210, signal="tired", turns=99)
    assert result["level"] == "deep"


def test_after_only_window():
    rules = [{"days": ["mon"], "after": "21:30", "level": "compact"}]
    assert pace.resolve(config(paceRules=rules), MONDAY_2210)["level"] == "compact"
    assert pace.resolve(config(paceRules=rules), TUESDAY_NOON)["level"] == "deep"


def test_before_only_window():
    rules = [{"days": ["tue"], "before": "10:00", "level": "pingpong"}]
    early = datetime(2026, 12, 8, 9, 0, tzinfo=TZ)
    assert pace.resolve(config(paceRules=rules), early)["level"] == "pingpong"


def test_cross_midnight_uses_starting_day():
    rules = [{"days": ["mon"], "after": "22:00", "before": "06:00", "level": "compact"}]
    assert pace.resolve(config(paceRules=rules), MONDAY_2300)["level"] == "compact"
    # 01:00 Tuesday belongs to Monday's window
    assert pace.resolve(config(paceRules=rules), TUESDAY_0100)["level"] == "compact"
    # noon Tuesday does not
    assert pace.resolve(config(paceRules=rules), TUESDAY_NOON)["level"] == "deep"


def test_first_matching_rule_wins():
    rules = [
        {"days": ["mon"], "after": "21:00", "level": "compact"},
        {"days": ["mon"], "after": "00:00", "level": "pingpong"},
    ]
    result = pace.resolve(config(paceRules=rules), MONDAY_2210)
    assert result["level"] == "compact"
    assert result["reason"] == "schedule rule 1"


def test_changed_flag():
    result = pace.resolve(config(), MONDAY_2210, previous="compact")
    assert result["level"] == "deep"
    assert result["changed"] is True


def test_invalid_config_is_rejected():
    with pytest.raises(pace.PaceError):
        pace.validate(config(paceMode="turbo"))
    with pytest.raises(pace.PaceError):
        pace.validate(config(paceRules=[{"after": "22:00", "level": "loud"}]))
    with pytest.raises(pace.PaceError):
        pace.validate(config(paceRules=[{"after": "25:00", "level": "deep"}]))


def test_load_config_reads_progress_and_falls_back(tmp_path):
    progress = tmp_path / "progress.json"
    progress.write_text(json.dumps({
        "paceMode": "auto",
        "paceDefault": "pingpong",
        "paceRules": [{"days": ["mon"], "after": "21:30", "level": "compact"}],
    }))
    loaded = pace.load_config(progress)
    assert loaded["paceDefault"] == "pingpong"
    assert loaded["paceRules"][0]["level"] == "compact"
    assert loaded["paceFatigue"]["turns"] == 12

    missing = pace.load_config(tmp_path / "nope.json")
    assert missing["paceMode"] == "auto"
    assert missing["paceDefault"] == "deep"


def test_cli_json_output(tmp_path, capsys):
    progress = tmp_path / "progress.json"
    progress.write_text(json.dumps({"paceMode": "auto"}))
    code = pace.main([
        "--progress", str(progress), "--now", "2026-12-07T22:10:00-06:00",
        "--signal", "tired", "--json",
    ])
    assert code == 0
    out = json.loads(capsys.readouterr().out)
    assert out["level"] == "compact"
    assert out["reason"] == "signal: fatigue"


def test_cli_rejects_bad_config(tmp_path, capsys):
    progress = tmp_path / "progress.json"
    progress.write_text(json.dumps({"paceMode": "turbo"}))
    code = pace.main(["--progress", str(progress), "--json"])
    assert code == 2
    assert "paceMode must be" in capsys.readouterr().err
