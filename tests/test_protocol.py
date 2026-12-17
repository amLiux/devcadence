from pathlib import Path

ROOT = Path(__file__).parent.parent
SKILL = (ROOT / "skills" / "devcadence" / "SKILL.md").read_text()
COMMANDS = (ROOT / "commands" / "devcadence.md").read_text()
README = (ROOT / "README.md").read_text()


def test_pragmatic_mode_is_documented():
    assert "## Pragmatic Mode" in SKILL
    assert '"pragmaticMode": "full"' in SKILL
    assert "/devcadence pragmatic [off|lite|full|ultra]" in SKILL


def test_pragmatic_ladder_has_all_rungs():
    for rung in (
        "Does it need to exist?",
        "Already in this repo?",
        "Standard library or native platform feature?",
        "An installed dependency?",
        "Can it be one clear line?",
        "Otherwise:",
    ):
        assert rung in SKILL


def test_pragmatic_protects_non_negotiables():
    assert "Never cut" in SKILL
    assert "acceptance criteria" in SKILL.lower()
    assert "Validation at trust boundaries" in SKILL
    assert "security" in SKILL.lower()
    assert "accessibility" in SKILL.lower()


def test_pragmatic_requires_tests_and_shortcut_comments():
    assert "shortcut: <the limit>, <when to upgrade>" in SKILL
    assert "leaves one small test" in SKILL
    assert "`skipped:` and `risk:`" in SKILL


def test_pragmatic_levels_and_default():
    assert "| `off` |" in SKILL
    assert "| `lite` |" in SKILL
    assert "| `full` |" in SKILL
    assert "| `ultra` |" in SKILL
    assert "**Default.**" in SKILL


def test_review_is_pinned_to_lite_and_huddle_is_exempt():
    assert "always pinned to `lite`" in SKILL
    assert "huddle` — exempt unless pragmatic is invoked explicitly" in SKILL


def test_pragmatic_is_in_the_command_dispatcher():
    assert "/devcadence pragmatic" in COMMANDS
    assert "Pragmatic mode" in README


def test_inspirations_are_credited_with_links_and_licenses():
    for url in (
        "github.com/JuliusBrussee/caveman",
        "github.com/dietrichgebert/ponytail",
        "github.com/ayghri/i-have-adhd",
    ):
        assert url in README
    assert "Apache-2.0" in README
    assert "MIT" in README
    assert "No code or prompt text is copied" in README
    assert "github.com/JuliusBrussee/caveman" in SKILL


def test_pace_mode_is_documented_with_diagrams():
    assert "## Pace Mode" in SKILL
    assert "```mermaid" in SKILL
    assert SKILL.count("```mermaid") >= 2
    for level in ("| `off` |", "| `compact` |", "| `pingpong` |", "| `deep` |"):
        assert level in SKILL
    assert "paceFatigue" in SKILL
    assert "paceRules" in SKILL
    assert "Safety override" in SKILL
    assert "scripts/pace.py" in SKILL
    assert "/devcadence pace" in COMMANDS
    assert "Pace mode" in README
    assert "```mermaid" in README


def test_pace_precedence_is_explicit():
    assert "1. **Explicit command**" in SKILL
    assert "paceSignals" in SKILL
    assert "never mid-answer" in SKILL
    assert "single \"dale\"" in SKILL
