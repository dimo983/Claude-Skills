---
name: erasmus-evaluator
description: >
  Pre-evaluate an Erasmus+ KA220 Cooperation Partnership proposal the way an
  expert evaluator scores it: rate every award sub-criterion with quoted
  evidence, score against the 25/30/20/25 criteria and thresholds, check the
  work plan and budget for consistency, and lint the form text before
  submission. Use when reviewing a KA220 draft, writing evaluator-style
  comments, or checking figures, budget and character limits.
license: MIT + Commons Clause
metadata:
  version: 1.0.0
  author: dimo983
  category: research
  domain: research
  updated: 2026-12-19
  tags: [erasmus, ka220, eu-funding, proposal-review, evaluation, grants, consistency]
---

# Erasmus+ KA220 Evaluator

Reads a KA220 proposal (HED, VET, SCH, ADU, YOU) as an expert evaluator would,
then tells you where the points are lost and what to change. Three stdlib
tools do the arithmetic and the mechanical checks; the judgment comes from
reading the form against the award criteria.

Rules are for the **2027 call**. Verify them against the Programme Guide of
your call year; every tool takes a `rules` override in its input.

## When to use this skill

- A full **mock evaluation** of a draft, with comments per criterion
- Checking that **figures, budget and dates** agree across form and annexes
- A **pre-submission lint** of the form text (limits, leftovers, duplicates)
- Deciding **which section to fix first** with the time left

## Clarify First

- **Call year, field and lump sum:** set the thresholds and budget rules. Default: 2027, the field stated in the form.
- **The form text itself:** the evaluator scores the form, not the concept note. Ask for the exported form or pasted fields.
- **Character limits:** needed for the lint; take them from the form.
- **Annexes (Gantt, budget table):** needed only for the consistency check.

Ask only for what is missing and would change the result.

## Workflows

### Workflow 1: Mock evaluation (score the proposal)

1. Read `references/ka220-award-criteria.md`. Read the proposal **section by
   section**, not in one pass (section-wise review catches more flaws; see
   `references/ai-use-and-limits.md`).
2. For each sub-criterion (R1-R7, D1-D9, P1-P5, I1-I6) give a rating 0-4,
   quote the evidence from the form, note the location and a one-line fix.
   No quote, no rating above 2. Conditional ones (R7, D9, P5) only if they apply.
3. Save as JSON (shape: `assets/sample_ratings.json`) and run:

```bash
python3 scripts/award_criteria_scorer.py assets/flawed_ratings.json
```

4. Write the evaluator comments: per criterion, strengths then weaknesses, in
   the style of an Evaluation Summary Report. Use
   `references/common-weaknesses.md` for the wording of fixes.
5. End with the "fix first" list from the tool output.

### Workflow 2: Check the work plan and figures

1. Build the master plan JSON (shape: `assets/sample_plan.json`): partners,
   WPs with activities (lead, months, amount), results with the month they are
   ready and where they are used, master targets, and every figure as quoted
   in the form and annexes (`mentions`).
2. Run:

```bash
python3 scripts/plan_consistency_checker.py assets/flawed_plan.json
```

It checks lump sum, duration, partner count and countries, one management WP
at no more than 20%, activities summing to WPs and WPs to the lump sum,
activity months inside the project, dependency timing, WP and activity leads,
partners who lead nothing, the partner split, and quoted figures against the
master targets.

### Workflow 3: Lint the form text

1. Paste the form into Markdown, one `## ` heading per field (the form's exact
   question) and `<!-- limit: N -->` with the field's character limit.
2. Run, naming any project or partner that must not appear:

```bash
python3 scripts/form_text_linter.py assets/flawed_form.md --forbid "OLDPROJECT"
```

It flags fields over their limit, empty fields, text cut mid-sentence,
placeholders ([DATA NEEDED], TODO, xx), forbidden names, statistics without a
source, claim words with nothing concrete, and answers that copy each other.

## Real output

```
$ python3 scripts/award_criteria_scorer.py assets/flawed_ratings.json
[LOW] Relevance of the project: 10.5/25 (min 18; 6/6 sub-criteria rated)
[ok ] Quality of the project design and implementation: 22.5/30 (min 15; 8/8 sub-criteria rated)
[ok ] Quality of the partnership and the cooperation arrangements: 15/20 (min 10; 4/4 sub-criteria rated)
[LOW] Impact: 9.5/25 (min 13; 4/6 sub-criteria rated)

Total 57.5/100 (min 70) -> BELOW a threshold
...
FIX: fail 5, warn 4, info 0
```

## Exit codes and options

All tools take the input as a positional argument or `--input`, plus
`--format text|json` (`--json` alias, `markdown` accepted as text) and `--output`.

| Code | Meaning |
|------|---------|
| 0 | Clean: above every threshold / no fail or warn findings |
| 1 | Findings to act on |
| 2 | Unusable input: missing file, invalid JSON, wrong shape, unknown id |

Samples live in `assets/` (`sample_*` exit 0, `flawed_*` exit 1, `malformed_*` exit 2).

## Scope & Limitations

**In scope:** scoring from your sub-criterion ratings; KA220 budget, timing and
figure consistency; form-text hygiene.

**Out of scope:** writing the proposal (use `research/grant-section-writer`
and the project's own writing instructions), style rewriting (use
`marketing/humanizer`), and submission through the EU portal.

**Caveats:**
- Ratings are judgments. The tool sums them and checks they carry evidence; it
  cannot tell whether the judgment is right.
- Points per criterion are a heuristic mapping. Evaluators give one mark per
  criterion and then agree a consensus mark.
- The thresholds and lump sums are the 2027 defaults. The Programme Guide of
  your call year wins.
- AI review misses clarity problems more than alignment problems. Have a
  human reviewer read the final draft.

## References

- `references/ka220-award-criteria.md`: criteria, thresholds, sub-criteria ids, rating scale
- `references/common-weaknesses.md`: what loses points, with fixes
- `references/ai-use-and-limits.md`: what Erasmus+ allows when using AI, and what AI review misses

## Related skills

- `research/grants`: funder fit and budget realism for non-EU funders
- `research/grant-section-writer`: drafting need, design, evaluation and budget sections
- `marketing/humanizer`: remove AI-sounding patterns from the final text
