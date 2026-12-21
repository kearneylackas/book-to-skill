"""Copy Required contract: generated skills of copyrighted works check possession
when used, and Step 11 re-checks possession before publishing."""

import importlib.util
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SKILL_MD = ROOT / "SKILL.md"


@pytest.fixture(scope="module")
def skill():
    if not SKILL_MD.exists():
        pytest.skip("SKILL.md not present (e.g. installed sdist)")
    return SKILL_MD.read_text(encoding="utf-8")


def _section(text, start, end):
    i = text.index(start)
    return text[i:text.index(end, i + len(start))]


def _template(skill):
    return _section(skill, "## Step 9 — Generate the master SKILL.md", "## Step 9.5")


def _step_11(skill):
    return _section(skill, "## Step 11", "\n## Update / Fold-in Workflow")


def test_template_has_copy_required_before_usage_guide(skill):
    template = _template(skill)
    assert "## Copy Required" in template
    # Compaction truncates from the end, so the check must come first.
    assert template.index("## Copy Required") < template.index("## How to Use This Skill")


def test_template_asks_once_per_session_and_stops_without_a_copy(skill):
    block = _section(_template(skill), "## Copy Required", "## How to Use This Skill")
    assert "The first time this skill is used in a session" in block
    assert "physical or digital, in your possession right now" in block
    assert "Continue only after a yes" in block
    assert "stop" in block


def test_template_omits_the_check_only_for_non_copyrighted_sources(skill):
    template = _template(skill)
    assert "omit the Copy Required section only if this run's possession answer was option 2" in template
    assert "Mode 3 included" in template


def test_fold_in_keeps_or_adds_the_check(skill):
    regen = _section(skill, "### 5. Re-generate the Master SKILL.md", "### 6.")
    assert "**Copy Required**: Keep the section if the skill has one" in regen
    assert "option 1" in regen
    step6 = _section(skill, "### 6. Scan, Cleanup, and Report", "## Quality Rules")
    assert "after Step 11's possession re-check" in step6


def test_publish_rechecks_possession_before_repo_create(skill):
    step11 = _step_11(skill)
    assert "**Possession re-check" in step11
    assert "even if the user answered the possession question earlier in this run" in step11
    assert "Anything but yes → do not create or push the repo" in step11
    first_create = step11.index("gh repo create <repo_name>")
    assert step11.index("**Possession re-check") < first_create


def test_publish_readme_states_a_copy_is_required(skill):
    assert "using it requires your own copy of the book" in _step_11(skill)


def _render_copy_required_skill(skill, root: Path) -> Path:
    """Fill the template's Copy Required block for a fictional book."""
    block = _section(_template(skill), "## Copy Required", "## How to Use This Skill")
    block = block.replace("<Full Title>", "The Imaginary Handbook")
    assert not re.search(r"<[^>]+>", block), "unfilled placeholder in Copy Required block"
    (root / "chapters").mkdir(parents=True)
    (root / "SKILL.md").write_text(
        "---\nname: imaginary-handbook\ndescription: Test skill.\n---\n\n"
        "# The Imaginary Handbook\n\n" + block + "## How to Use This Skill\n\n- Ask.\n",
        encoding="utf-8",
    )
    (root / "chapters" / "ch01-intro.md").write_text("# Intro\n\nSynthetic.\n", encoding="utf-8")
    return root


def test_rendered_check_passes_the_generated_skill_scanner(skill, tmp_path):
    spec = importlib.util.spec_from_file_location(
        "scan_generated_skill", ROOT / "tools" / "scan_generated_skill.py"
    )
    scanner = importlib.util.module_from_spec(spec)
    sys.modules.setdefault("scan_generated_skill", scanner)
    spec.loader.exec_module(scanner)
    skill_dir = _render_copy_required_skill(skill, tmp_path / "imaginary-handbook")
    assert scanner.scan_generated_skill(skill_dir) == []
