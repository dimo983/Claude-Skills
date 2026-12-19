---
name: grant-section-writer
description: >
  Draft the core sections of any grant proposal one at a time: requirements
  checklist from the call, statement of need, project design, evaluation plan,
  organisational capacity and sustainability, budget justification. Marks
  unknown facts as [NEEDS INPUT] instead of inventing them. Use when drafting
  or rewriting a proposal section, including mapped Erasmus+ KA220 fields.
license: MIT
metadata:
  version: 1.0.0
  author: Daryl Lim (darylalim), adapted by dimo983
  category: research
  domain: research
  updated: 2026-12-19
  source: https://github.com/darylalim/grant-writer-agent
  upstream_commit: b31f87d08e06d6f3d4b3954d77c3628a795ff73d
  tags: [grants, proposal-writing, statement-of-need, logic-model, evaluation-plan, budget, erasmus]
---

# Grant Section Writer

Six section-writing playbooks from
[darylalim/grant-writer-agent](https://github.com/darylalim/grant-writer-agent)
(MIT, (c) 2026 Daryl Lim; see `LICENSE` in this folder). The upstream project
is a LangChain Deep Agents app with a database, a web UI and API keys; only
its portable Markdown skills are included here, unchanged, under
`references/`. This file adds the order of use and a mapping to Erasmus+ KA220
form fields.

## Order of use

1. `references/rfp-decomposition.md`: turn the call (Programme Guide section,
   call document, form) into a requirements checklist before writing anything.
2. `references/statement-of-need.md`: the problem, with sourced evidence.
3. `references/project-design.md`: need -> goal -> objectives -> activities
   -> outputs -> outcomes; SMART objectives and a logic model.
4. `references/evaluation-plan.md`: how each promised outcome is measured.
5. `references/organizational-capacity.md`: track record, key people,
   management, sustainability.
6. `references/budget-justification.md`: why each cost is needed and how it
   was derived.

## Rules that apply to every section

- Never invent a statistic, name, past project or figure. Write
  `[NEEDS INPUT: <precise question>]` instead. (Erasmus+ projects in this repo
  use `[DATA NEEDED: ...]` and `[SOURCE NEEDED]`; both mean the same.)
- Quote the call's wording when mapping criteria; do not paraphrase the rubric.
- Check the length after the last edit. The upstream text says "`measure_text`
  on the saved file": that tool belongs to the upstream app. Here, use
  `wc -m`, or `research/erasmus-evaluator/scripts/form_text_linter.py` with the
  field's limit.
- Where the upstream text says `/memories/org/AGENTS.md`, use your own
  organisation and partner profile (see `assets/partner-profile-template.md`).

## Mapping to Erasmus+ KA220 form fields

| Playbook | KA220 field(s) | Adjust for Erasmus+ |
|---|---|---|
| rfp-decomposition | Whole call; Programme Guide award criteria | Record the four criteria with points and minimums, the NA's national priorities, and every field's character limit. |
| statement-of-need | Needs analysis; Motivation | Add a partner-specific gap per need; European sources (Eurostat, Cedefop, Eurydice, DESI) count as "national statistics" in the evidence hierarchy, so pair them with partner data. |
| project-design | Objectives and results; WP descriptions; activities tables | One management WP plus at most four implementation WPs; every WP states its input and output with result code and month. |
| evaluation-plan | Impact: "How are you going to assess if the project objectives have been achieved?"; WP indicators | One quantitative and one qualitative indicator per objective and WP, with target and means of verification. Keep it distinct from sustainability. |
| organizational-capacity | Partnership and cooperation arrangements; partner profiles; Impact: sustainability | Every partner leads something; flag newcomers; sustainability names who maintains which result, where, for how long. |
| budget-justification | WP budget and cost-effectiveness answers | KA220 is a lump sum, not cost reimbursement: no salaries, fringe or indirect rates in the form. Justify each activity amount with staff days per partner, savings and cost per participant or result. The worked examples upstream are US cost-based; keep the principle (show the arithmetic), drop the format. |

After drafting, run `research/erasmus-evaluator` (score, consistency, lint)
and `marketing/humanizer` on the final text.

## Scope & Limitations

**In scope:** drafting and rewriting proposal sections, with evidence rules
and a mapping to KA220.

**Out of scope:** finding calls and submitting (the upstream app does
discovery via grants.gov, a US source); scoring (see
`research/erasmus-evaluator`); funder fit and budget audits for US funders
(see `research/grants`).

**Caveats:** the playbooks were written for US funders (NIH, NSF,
foundations). Their structure and evidence rules transfer; their budget
examples and terms (FTE, fringe, indirect cost rate, NOFO) do not apply to
Erasmus+ lump sums.

## References

- `references/rfp-decomposition.md`
- `references/statement-of-need.md`
- `references/project-design.md`
- `references/evaluation-plan.md`
- `references/organizational-capacity.md`
- `references/budget-justification.md`

## Related skills

- `research/erasmus-evaluator`: evaluator-style scoring and consistency checks for KA220
- `research/grants`: funder fit and budget realism (US funders)
- `marketing/humanizer`: final style pass
