#!/usr/bin/env python3
"""Deterministic Markdown format and skill-name checks for workflow-to-sop."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

MAX_INPUT_BYTES = 1_048_576
SKILL_NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
MAX_SKILL_NAME_LEN = 64

LOCATOR_RE = re.compile(
    r"(?:\bL\d+(?:[–-]\d+)?\b|:[0-9]+(?::[0-9]+)?|\b\d{2}:\d{2}(?:-\d{2}:\d{2})?\b)"
)
SECTION_RE = re.compile(
    r"^## (?:[1-3]\. )?(Workflow Draft|SOP Draft|Proposed Name)[ \t]*$",
    re.MULTILINE | re.IGNORECASE,
)
SOP_LABELS = (
    ("purpose_scope", "Purpose & Scope"),
    ("preconditions_inputs_roles", "Preconditions, Inputs & Roles"),
    ("numbered_steps", "Numbered Steps & Expected Outputs"),
    ("decisions_stop_conditions", "Decision Points & Stop Conditions"),
    ("failure_recovery", "Failure Handling & Recovery"),
    ("completion_checks", "Completion Checks & Evidence"),
    ("open_questions", "Open Questions for Owner Review"),
)
TITLE_RE = re.compile(r"^- \*\*Workflow / SOP Title:\*\*\s+\S.*$", re.MULTILINE)
SKILL_NAME_LINE_RE = re.compile(
    r"^- \*\*Proposed Skill Name:\*\*[ \t]*`([^`\r\n]+)`[ \t]*$",
    re.MULTILINE,
)


def validate_skill_name_format(name: str) -> list[str]:
    """Validate lowercase hyphenated skill naming rules."""
    errors: list[str] = []
    if not name:
        return ["Skill name is empty."]
    if len(name) > MAX_SKILL_NAME_LEN:
        errors.append(
            f"Skill name exceeds {MAX_SKILL_NAME_LEN} characters ({len(name)})."
        )
    if not SKILL_NAME_RE.fullmatch(name):
        errors.append(
            f"Skill name '{name}' must be lowercase alphanumeric with single hyphens."
        )
    return errors


def _extract_registry_names(registry_path: Path) -> set[str]:
    names: set[str] = set()
    text = registry_path.read_text(encoding="utf-8", errors="replace")
    for line in text.splitlines():
        if not line.lstrip().startswith("|"):
            continue
        cells = [c.strip() for c in line.split("|")]
        if len(cells) < 3:
            continue
        first_cell = cells[1]
        for match in re.findall(r"`/?([a-z0-9][a-z0-9-]*)`", first_cell):
            names.add(match)
    return names


def check_skill_name(
    name: str,
    repo_root: Path | None = None,
    global_dirs: list[Path] | None = None,
) -> dict[str, Any]:
    """Check a proposed skill name for format validity and local inventory collisions."""
    format_errors = validate_skill_name_format(name)
    collisions: list[dict[str, str]] = []
    checked_sources: list[str] = []
    unavailable_sources: list[str] = []
    inventories = [(path, False) for path in (global_dirs or [])]
    if repo_root is not None:
        project = repo_root / "agent-development"
        inventories.extend([
            (project / "skills" / "REGISTRY.md", True),
            (project / "candidates" / "skills", False),
        ])

    if not format_errors:
        for path, is_registry in inventories:
            try:
                if is_registry:
                    found = name in _extract_registry_names(path)
                else:
                    # Enumerate only the selected directory's immediate entries.
                    found = any(entry.name == name for entry in path.iterdir())
            except OSError:
                unavailable_sources.append(str(path))
                continue
            checked_sources.append(str(path))
            if found:
                collisions.append({"source": str(path), "match": name})

    if format_errors:
        status = "INVALID"
    elif collisions:
        status = "COLLISION"
    elif unavailable_sources or not checked_sources:
        status = "INCOMPLETE"
    else:
        status = "AVAILABLE"

    return {
        "name": name,
        "ok": status == "AVAILABLE",
        "status": status,
        "format_errors": format_errors,
        "collisions": collisions,
        "checked_sources": checked_sources,
        "unavailable_sources": unavailable_sources,
    }


def validate_sop_draft(text: str, *, require_skill_name: bool = False) -> dict[str, Any]:
    """Check template structure and locator syntax for a human-reviewed draft."""
    errors: list[str] = []
    sections: dict[str, str] = {}
    found_sop_items: list[str] = []
    locators: list[str] = []
    proposed_skill_name = None

    if len(text.encode("utf-8")) > MAX_INPUT_BYTES:
        errors.append(f"Input exceeds {MAX_INPUT_BYTES} byte limit.")
    else:
        matches = list(SECTION_RE.finditer(text))
        header = text[:matches[0].start()] if matches else text
        if not re.search(r"\b(?:DRAFT|awaiting (?:human )?review)\b", header, re.I):
            errors.append("Missing DRAFT or awaiting-review marker before the sections.")
        for index, match in enumerate(matches):
            end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
            label = match.group(1).lower()
            if label in sections:
                errors.append(f"Duplicate section: {label}.")
            sections[label] = text[match.end():end].strip()
        for label in ("workflow draft", "sop draft", "proposed name"):
            if not sections.get(label):
                errors.append(f"Missing or empty section: {label}.")
        workflow = sections.get("workflow draft", "")
        if not re.search(r"^- \*\*Outcome:\*\*[ \t]+\S", workflow, re.M):
            errors.append("Workflow Draft requires a nonempty Outcome line.")
        if not re.search(r"^  +[1-9]\d*\. +\S", workflow, re.M):
            errors.append("Workflow Draft requires a numbered stage.")

        sop = sections.get("sop draft", "")
        for number, (key, label) in enumerate(SOP_LABELS, 1):
            pattern = rf"^{number}\. \*\*{re.escape(label)}:\*\*[ \t]*(?:[^\s]|\n[ \t]+\S)"
            if re.search(pattern, sop, re.M):
                found_sop_items.append(key)
            else:
                errors.append(f"SOP Draft missing required item '{key}'.")
        locators = LOCATOR_RE.findall(workflow + "\n" + sop)
        if not locators:
            errors.append("Workflow or SOP requires a source locator such as L12 or 01:14-01:31.")

        name_section = sections.get("proposed name", "")
        if not TITLE_RE.search(name_section):
            errors.append("Proposed Name requires a Workflow / SOP Title.")
        skill_match = SKILL_NAME_LINE_RE.search(name_section)
        if skill_match:
            proposed_skill_name = skill_match.group(1)
            errors.extend(validate_skill_name_format(proposed_skill_name))
        elif require_skill_name or "Proposed Skill Name:" in name_section:
            errors.append("Missing backticked Proposed Skill Name.")

    return {
        "ok": not errors,
        "errors": errors,
        "found_sections": [label for label, body in sections.items() if body],
        "found_sop_items": found_sop_items,
        "locator_count": len(locators),
        "proposed_skill_name": proposed_skill_name,
    }


def _read_draft_input(source: str) -> str:
    if source == "-":
        raw = sys.stdin.buffer.read(MAX_INPUT_BYTES + 1)
        if len(raw) > MAX_INPUT_BYTES:
            raise ValueError(f"Stdin exceeds {MAX_INPUT_BYTES} byte limit.")
        return raw.decode("utf-8", errors="replace")
    path = Path(source)
    if not path.is_file():
        raise FileNotFoundError(f"Draft file not found: {source}")
    if path.stat().st_size > MAX_INPUT_BYTES:
        raise ValueError(f"File exceeds {MAX_INPUT_BYTES} byte limit: {source}")
    return path.read_text(encoding="utf-8", errors="replace")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Deterministic helper for workflow-to-sop drafts and skill names."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_val = sub.add_parser("validate", help="Validate a workflow-to-sop Markdown draft.")
    p_val.add_argument("source", help="Path to draft Markdown file, or '-' for stdin.")
    p_val.add_argument("--require-skill-name", action="store_true")
    p_val.add_argument("--json", action="store_true", help="Output JSON.")

    p_chk = sub.add_parser(
        "check-name", help="Validate skill name format and check local inventories."
    )
    p_chk.add_argument("name", help="Proposed lowercase-hyphenated skill name.")
    p_chk.add_argument("--repo-root", type=Path, default=None, help="Check the Agent-OS registry and candidate directory in this root.")
    p_chk.add_argument(
        "--global-dir",
        type=Path,
        action="append",
        default=None,
        help="Explicit skill directory to check (repeatable).",
    )
    p_chk.add_argument("--json", action="store_true", help="Output JSON.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "validate":
        try:
            text = _read_draft_input(args.source)
        except (OSError, ValueError) as exc:
            if args.json:
                print(json.dumps({"ok": False, "errors": [str(exc)]}, indent=2))
            else:
                print(f"ERROR: {exc}", file=sys.stderr)
            return 1
        result = validate_sop_draft(text, require_skill_name=args.require_skill_name)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            status = "FORMAT_OK" if result["ok"] else "FORMAT_ERROR"
            print(
                f"{status}: sections={len(result['found_sections'])}/3, "
                f"sop_items={len(result['found_sop_items'])}/7, "
                f"locators={result['locator_count']}, "
                f"skill_name={result['proposed_skill_name']}"
            )
            for err in result["errors"]:
                print(f"  - {err}")
        return 0 if result["ok"] else 1

    if args.command == "check-name":
        result = check_skill_name(
            args.name, repo_root=args.repo_root, global_dirs=args.global_dir
        )
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print(f"{result['status']}: {result['name']}")
            for err in result["format_errors"]:
                print(f"  - format: {err}")
            for col in result["collisions"]:
                print(f"  - collision: {col['match']} in {col['source']}")
            print(
                f"  checked={len(result['checked_sources'])}, "
                f"unavailable={len(result['unavailable_sources'])}"
            )
        if result["status"] == "INCOMPLETE":
            return 2
        return 0 if result["ok"] else 1

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
