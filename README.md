# Workflow to SOP

Turn supplied notes or guides into a workflow, an operator SOP, and a proposed
title. You can also request a reusable skill name. Start with [the skill
instructions](SKILL.md) and use the [draft template](references/DRAFT-TEMPLATE.md)
to record decisions, stop conditions, and evidence for review.

## Want help documenting a recurring process?

Tell me which process you want to document and where people get stuck.
I’ll turn your existing notes into a workflow and SOP, walk through the draft
with your team, and revise it based on what we find.

Email [askroknot@gmail.com](mailto:askroknot@gmail.com?subject=SOP%20project%20inquiry) with a brief description of the process.

## Local helper

The helper requires Python 3.10+ and uses only the standard library. Run these
commands from the package root when the local check is authorized.

```sh
python3 scripts/sop_helper.py validate draft.md
python3 scripts/sop_helper.py validate - --require-skill-name < draft.md
python3 scripts/sop_helper.py check-name studio-knowledge-retrieval --global-dir ./skills
python3 -B -m unittest discover -s tests -v
```

Use `--require-skill-name` when the requested draft includes a skill name.
`FORMAT_OK` means the Markdown matched the helper's structural checks.
A reviewer must verify the sources, claims, and operational steps.

`check-name` checks only explicitly selected inventories. Use repeatable
`--global-dir` options for skill directories or `--repo-root` for an Agent-OS
registry and candidate directory. `AVAILABLE` means no collision was observed
in the selected inventories. A missing or unreadable inventory, or a call
with no inventory selected, returns `INCOMPLETE` with exit code 2. Invalid
names and known collisions return exit code 1.


## License

Workflow-to-SOP is licensed under the [PolyForm Noncommercial License 1.0.0](LICENSE).
Required Notice: Copyright 2026 Askroknot.
