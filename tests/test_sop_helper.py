"""Offline unit tests for workflow-to-sop scripts/sop_helper.py."""

from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
HELPER_PATH = SKILL_DIR / "scripts" / "sop_helper.py"


def _load_helper():
    spec = importlib.util.spec_from_file_location("sop_helper", HELPER_PATH)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


sop_helper = _load_helper()

VALID_DRAFT = """# Test Output (`DRAFT` — Awaiting Human Review)

## 1. Workflow Draft
- **Outcome:** Build a thing (`README.md L10`).

- **Stages:**
  1. Record the outcome and hand it to the reviewer.

## 2. SOP Draft
1. **Purpose & Scope:** Test scope (`README.md L10`).
2. **Preconditions, Inputs & Roles:** Inputs listed.
3. **Numbered Steps & Expected Outputs:** Step 1 -> output.
4. **Decision Points & Stop Conditions:** Stop if missing.
5. **Failure Handling & Recovery:** Recover cleanly.
6. **Completion Checks & Evidence:** Verify output.
7. **Open Questions for Owner Review:** None.

## 3. Proposed Name
- **Workflow / SOP Title:** *Test Workflow*
- **Proposed Skill Name:** `test-sample-loop`
"""


class SopHelperTests(unittest.TestCase):
    def test_valid_draft_passes(self) -> None:
        res = sop_helper.validate_sop_draft(VALID_DRAFT)
        self.assertTrue(res["ok"], res["errors"])
        self.assertEqual(len(res["found_sections"]), 3)
        self.assertEqual(len(res["found_sop_items"]), 7)
        self.assertEqual(res["proposed_skill_name"], "test-sample-loop")

    def test_missing_draft_marker_fails(self) -> None:
        bad = VALID_DRAFT.replace("`DRAFT` — Awaiting Human Review", "FINAL")
        res = sop_helper.validate_sop_draft(bad)
        self.assertFalse(res["ok"])
        self.assertTrue(any("DRAFT" in e for e in res["errors"]))

    def test_missing_sop_item_fails(self) -> None:
        bad = VALID_DRAFT.replace("7. **Open Questions for Owner Review:** None.", "")
        res = sop_helper.validate_sop_draft(bad)
        self.assertFalse(res["ok"])
        self.assertTrue(any("open_questions" in e for e in res["errors"]))

    def test_missing_locator_fails(self) -> None:
        bad = VALID_DRAFT.replace("(`README.md L10`)", "")
        res = sop_helper.validate_sop_draft(bad)
        self.assertFalse(res["ok"])
        self.assertTrue(any("locator" in e.lower() for e in res["errors"]))

    def test_invalid_skill_name_format_fails(self) -> None:
        bad = VALID_DRAFT.replace("`test-sample-loop`", "`Bad_Skill_Name`")
        res = sop_helper.validate_sop_draft(bad)
        self.assertFalse(res["ok"])
        self.assertTrue(any("lowercase" in e for e in res["errors"]))

    def test_check_skill_name_detects_collisions_and_available(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            reg = root / "agent-development" / "skills" / "REGISTRY.md"
            reg.parent.mkdir(parents=True)
            reg.write_text("| `/watch-playlist` | `INSTALLED` |\n", encoding="utf-8")

            cand = root / "agent-development" / "candidates" / "skills" / "workflow-to-sop"
            cand.mkdir(parents=True)

            gdir = Path(tmp) / "global-skills"
            (gdir / "pytest-testing").mkdir(parents=True)

            self.assertFalse(
                sop_helper.check_skill_name("watch-playlist", root, [gdir])["ok"]
            )
            self.assertFalse(
                sop_helper.check_skill_name("workflow-to-sop", root, [gdir])["ok"]
            )
            self.assertFalse(
                sop_helper.check_skill_name("pytest-testing", root, [gdir])["ok"]
            )
            avail = sop_helper.check_skill_name("brand-new-skill", root, [gdir])
            self.assertTrue(avail["ok"], avail)
            self.assertEqual(avail["status"], "AVAILABLE")

    def test_state_resume_draft_validates(self) -> None:
        sample = """# State Verification (`DRAFT` — Awaiting Human Review)

## 1. Workflow Draft
- **Outcome:** Resume paused or blocked work safely (`STATE-AND-RESUME.md` L15).

- **Stages:**
  1. Record the outcome and hand it to the reviewer.

## 2. SOP Draft
1. **Purpose & Scope:** Governs resuming and handing off work (`L15-40`).
2. **Preconditions, Inputs & Roles:** Root `STATE.md`, `AGENTS.md`, `CONTEXT.md`.
3. **Numbered Steps & Expected Outputs:** Reconcile receipts before edits (`L38`).
4. **Decision Points & Stop Conditions:** Stop on conflicting evidence (`L33`).
5. **Failure Handling & Recovery:** Log failures in existing register (`L40`).
6. **Completion Checks & Evidence:** Pre-edit resume statement (`L34`).
7. **Open Questions for Owner Review:** Canonical register for local workspaces.

## 3. Proposed Name
- **Workflow / SOP Title:** *State Verification, Pause & Interrupted-Work Recovery*
- """
        res = sop_helper.validate_sop_draft(sample)
        self.assertTrue(res["ok"], res["errors"])
        self.assertIsNone(res["proposed_skill_name"])
        self.assertFalse(sop_helper.validate_sop_draft(sample, require_skill_name=True)["ok"])

    def test_keyword_paragraph_cannot_replace_template(self) -> None:
        draft = """# DRAFT
## 1. Workflow Draft
## 2. SOP Draft
Purpose inputs roles steps decisions stop conditions recovery completion open questions L12.
## 3. Proposed Name
"""
        self.assertFalse(sop_helper.validate_sop_draft(draft)["ok"])

    def test_missing_inventory_is_incomplete(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            known = Path(tmp)
            missing = known / "missing"
            for dirs in ([], [missing], [known, missing]):
                result = sop_helper.check_skill_name("new-skill", global_dirs=dirs)
                self.assertEqual(result["status"], "INCOMPLETE")
                self.assertFalse(result["ok"])
            self.assertEqual(sop_helper.main(["check-name", "new-skill"]), 2)

    def test_cli_json_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "draft.md"
            p.write_text(VALID_DRAFT, encoding="utf-8")
            rc = sop_helper.main(["validate", str(p), "--json"])
            self.assertEqual(rc, 0)
            rc_bad = sop_helper.main(["check-name", "Invalid_Name", "--json"])
            self.assertEqual(rc_bad, 1)


if __name__ == "__main__":
    unittest.main()
