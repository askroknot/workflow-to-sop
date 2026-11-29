# Workflow-to-SOP Output Template (`DRAFT` — Awaiting Human Review)

> Replace bracketed placeholders with source-backed details. Mark any inference, recommendation, or missing detail explicitly as `[PROPOSAL]`, `[INFERENCE]`, or `[UNRESOLVED]`.

## 1. Workflow Draft

- **Outcome:** <outcome supported by source> (`<source> L<line>`)
- **Stages:**
  1. **<Stage Name>** — *Actor:* <actor> (`<source> L<line>`) · *Input:* <input> · *Action:* <reads/uses/produces/checks/reviews ...> · *Output:* <output> · *Handoff:* <next stage or receiver>

## 2. SOP Draft

1. **Purpose & Scope:** <who/what this governs and boundaries> (`<source> L<line>`)
2. **Preconditions, Inputs & Roles:**
   - *Preconditions / Inputs:* <required files, tools, approvals>
   - *Roles:* <human owner / operator / agent roles or `[UNRESOLVED]`>
3. **Numbered Steps & Expected Outputs:**
   1. <actionable step> → *Output:* <expected output> (`<source> L<line>`)
4. **Decision Points & Stop Conditions:**
   - **<Gate / Condition>:** <when to stop or escalate> (`<source> L<line>`)
5. **Failure Handling & Recovery:**
   - *<Failure mode>:* <source-supported recovery or `[UNRESOLVED]`>
6. **Completion Checks & Evidence:**
   - <checkable completion artifact or command output> (`<source> L<line>`)
7. **Open Questions for Owner Review:**
   - <unresolved decision, missing threshold, or approval gap>

## 3. Proposed Name

> Include the skill-name line only if the user requested a skill name.

- **Workflow / SOP Title:** *<Plain-Language Outcome Title>*
- **Proposed Skill Name:** `<lowercase-hyphenated-name>` *(If authorized, check the name against the scoped inventory and record which sources were checked.)*
