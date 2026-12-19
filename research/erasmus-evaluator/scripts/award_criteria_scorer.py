#!/usr/bin/env python3
"""award_criteria_scorer.py - score an Erasmus+ KA220 proposal the way an evaluator does.

Reads a JSON file of sub-criterion ratings (0-4) with the evidence behind each,
turns them into points per award criterion, and checks the result against the
call thresholds and the tie-break order. The ratings are judgments you (or an
assistant acting as evaluator) enter; the tool adds them up, checks that every
sub-criterion was rated with evidence, and names the weakest places to fix.

Rating scale (per sub-criterion):
    0 absent      the form does not answer it
    1 weak        answered in general terms, no mechanism or evidence
    2 fair        answered, but gaps or unsupported claims
    3 good        answered with a concrete mechanism and evidence, minor gaps
    4 excellent   specific, evidenced, measurable, consistent with the rest

Criterion points = maximum x (mean rating / 4), rounded to 0.5. This mapping is
a heuristic: real evaluators give one mark per criterion with comments.

Usage:
    python3 award_criteria_scorer.py ratings.json
    python3 award_criteria_scorer.py --input ratings.json --format json

Exit codes: 0 above every threshold and no fail/warn findings, 1 findings to
act on (below a threshold, unrated sub-criterion, rating without evidence),
2 unusable input (missing, not JSON, wrong shape, unknown sub-criterion id).

Required: ratings (non-empty list of {id, rating, evidence}). Optional:
proposal_title, call_year, applicable (list of conditional ids that apply:
D9 training activities, P5 non-associated third-country partners), rules
(override max/min per criterion and total_min - use when the Programme Guide
of your call year differs from the 2027 defaults below).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

# 2027 call defaults (Programme Guide 2027, Cooperation Partnerships). Verify each year.
CRITERIA = {
    "relevance": {"label": "Relevance of the project", "max": 25, "min": 18},
    "design": {"label": "Quality of the project design and implementation", "max": 30, "min": 15},
    "partnership": {"label": "Quality of the partnership and the cooperation arrangements", "max": 20, "min": 10},
    "impact": {"label": "Impact", "max": 25, "min": 13},
}
TOTAL_MIN = 70

# Sub-criteria, paraphrased from the Programme Guide award criteria. The guide's wording wins.
SUB = {
    "R1": ("relevance", "Relevant to the objectives and priorities of the Action (at least one priority, genuinely addressed)"),
    "R2": ("relevance", "Objectives clearly defined, realistic, and address issues relevant to the organisations and target groups"),
    "R3": ("relevance", "Based on a genuine and adequate needs analysis"),
    "R4": ("relevance", "Innovative and/or complementary to other initiatives already carried out"),
    "R5": ("relevance", "Brings European added value that activities in a single country would not"),
    "R6": ("relevance", "Suitable for realising EU common values and fighting discrimination"),
    "R7": ("relevance", "Synergies between fields of education, training, youth and sport (where claimed)"),
    "D1": ("design", "Objectives translated into a clear, complete work plan (preparation, implementation, monitoring, evaluation, sharing)"),
    "D2": ("design", "Methodology and activities appropriate to the objectives; work packages logically linked"),
    "D3": ("design", "Realistic timing; dependencies between results respected"),
    "D4": ("design", "Cost-effective: resources allocated to each activity are proportionate and justified"),
    "D5": ("design", "Quality control, monitoring, evaluation and risk management are concrete"),
    "D6": ("design", "Inclusive design and accessibility (participants with fewer opportunities)"),
    "D7": ("design", "Green practices built into the project (measurable)"),
    "D8": ("design", "Digital tools and learning methods; participation and civic engagement"),
    "D9": ("design", "Training/learning activities: appropriate, well organised, learning outcomes recognised (only if the project has them)"),
    "P1": ("partnership", "Appropriate mix of organisations with the profile, experience and expertise needed"),
    "P2": ("partnership", "Involves newcomers and less experienced organisations"),
    "P3": ("partnership", "Distribution of tasks shows commitment and active contribution of every partner"),
    "P4": ("partnership", "Effective coordination and communication mechanisms"),
    "P5": ("partnership", "Added value of non-associated third-country partners (only if any)"),
    "I1": ("impact", "Concrete steps to integrate results into the partners' regular work"),
    "I2": ("impact", "Potential to positively impact participants, organisations and wider communities (local to European level)"),
    "I3": ("impact", "Results usable outside the partnership during and after the project; open licences"),
    "I4": ("impact", "Concrete steps to share results and acknowledge EU funding (dissemination)"),
    "I5": ("impact", "Sustainability after the grant: who keeps what running, where, how long"),
    "I6": ("impact", "Plan to assess whether objectives are achieved (indicators, targets, methods)"),
}
CONDITIONAL = {"D9", "P5", "R7"}
LEVELS = {0: "absent", 1: "weak", 2: "fair", 3: "good", 4: "excellent"}


class InputError(Exception):
    pass


def validate(d: Any) -> dict[str, Any]:
    if not isinstance(d, dict) or not d:
        raise InputError("input must be a non-empty JSON object")
    ratings = d.get("ratings")
    if not isinstance(ratings, list) or not ratings:
        raise InputError("missing required field: ratings (non-empty list)")
    crit = {k: dict(v) for k, v in CRITERIA.items()}
    total_min = TOTAL_MIN
    rules = d.get("rules") or {}
    if not isinstance(rules, dict):
        raise InputError("rules must be an object")
    for k, v in rules.items():
        if k == "total_min":
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                raise InputError("rules.total_min must be a number")
            total_min = float(v)
        elif k in crit:
            if not isinstance(v, dict):
                raise InputError(f"rules.{k} must be an object with max and/or min")
            for f in ("max", "min"):
                if f in v:
                    if isinstance(v[f], bool) or not isinstance(v[f], (int, float)) or v[f] < 0:
                        raise InputError(f"rules.{k}.{f} must be a non-negative number")
                    crit[k][f] = float(v[f])
        else:
            raise InputError(f"rules: unknown key {k!r} (use relevance, design, partnership, impact, total_min)")
    applicable = d.get("applicable", [])
    if not isinstance(applicable, list) or any(a not in CONDITIONAL for a in applicable):
        raise InputError(f"applicable must be a list drawn from {sorted(CONDITIONAL)}")
    seen: dict[str, dict] = {}
    for i, r in enumerate(ratings):
        if not isinstance(r, dict):
            raise InputError(f"ratings[{i}] must be an object")
        sid = str(r.get("id", "")).strip().upper()
        if sid not in SUB:
            raise InputError(f"ratings[{i}].id {r.get('id')!r} is not a known sub-criterion ({', '.join(SUB)})")
        if sid in seen:
            raise InputError(f"ratings[{i}]: {sid} is rated twice")
        rt = r.get("rating")
        if isinstance(rt, bool) or not isinstance(rt, int) or rt not in LEVELS:
            raise InputError(f"ratings[{i}] ({sid}): rating must be a whole number 0-4")
        ev = r.get("evidence", "")
        if not isinstance(ev, str):
            raise InputError(f"ratings[{i}] ({sid}): evidence must be text")
        seen[sid] = {"id": sid, "rating": rt, "evidence": ev.strip(),
                     "location": str(r.get("location", "")).strip(), "fix": str(r.get("fix", "")).strip()}
    return {"title": str(d.get("proposal_title", "")), "year": d.get("call_year"),
            "crit": crit, "total_min": total_min, "applicable": set(applicable) | ({"R7"} if "R7" in seen else set()),
            "ratings": seen}


def round_half(x: float) -> float:
    return round(x * 2) / 2


def score(v: dict[str, Any]) -> dict[str, Any]:
    F: list[dict[str, str]] = []

    def add(sev, where, quote, rule, fix):
        F.append({"severity": sev, "where": where, "input": quote, "rule": rule, "fix": fix})

    R = v["ratings"]
    per: dict[str, dict[str, Any]] = {}
    for cid, c in v["crit"].items():
        ids = [s for s, (cc, _) in SUB.items() if cc == cid and (s not in CONDITIONAL or s in v["applicable"])]
        rated = [R[s] for s in ids if s in R]
        for s in ids:
            if s not in R:
                add("fail", s, "not rated", f"every sub-criterion of {c['label']} must be assessed",
                    f"Rate {s} ({SUB[s][1]}) from the form text, quoting the evidence.")
        mean = sum(r["rating"] for r in rated) / len(ids) if ids else 0.0
        pts = round_half(c["max"] * mean / 4)
        per[cid] = {"label": c["label"], "points": pts, "max": c["max"], "min": c["min"],
                    "pass": pts >= c["min"], "rated": len(rated), "expected": len(ids)}
        if pts < c["min"]:
            add("fail", cid, f"{pts:g}/{c['max']:g}", f"threshold {c['min']:g} (proposal is rejected below it)",
                f"Raise the weakest {c['label']} sub-criteria first (see the list below).")
    for s, r in R.items():
        if s in CONDITIONAL and s not in v["applicable"]:
            add("info", s, f"rating {r['rating']}", "conditional sub-criterion not marked applicable, so not counted",
                f"Add {s} to 'applicable' if the project has it.")
            continue
        if r["rating"] >= 3 and len(r["evidence"]) < 15:
            add("warn", s, f"rating {r['rating']} with evidence {r['evidence']!r}",
                "a good or excellent rating needs quoted evidence from the form",
                f"Quote the sentence(s) that earn {s} its rating, or lower the rating.")
        if r["rating"] <= 1:
            add("warn", s, f"rating {r['rating']} ({LEVELS[r['rating']]})", "evaluators comment on weak sub-criteria",
                r["fix"] or f"Rewrite the part of the form that answers {s}: {SUB[s][1]}.")
    total = sum(p["points"] for p in per.values())
    if total < v["total_min"]:
        add("fail", "total", f"{total:g}/100", f"total threshold {v['total_min']:g}",
            "Fix the criteria furthest below their maximum; Relevance and Impact first.")
    # Tie-break: higher Relevance, then Impact. These two should be the strongest in share terms.
    share = {k: (p["points"] / p["max"] if p["max"] else 0) for k, p in per.items()}
    weakest = min(share, key=share.get)
    if weakest in ("relevance", "impact"):
        add("warn", weakest, f"{per[weakest]['points']:g}/{per[weakest]['max']:g} ({share[weakest]:.0%})",
            "ties are broken by Relevance, then Impact, so these must not be the weakest criteria",
            f"Strengthen {per[weakest]['label']} before polishing other sections.")
    fixes = sorted(([s, r] for s, r in R.items() if s not in CONDITIONAL or s in v["applicable"]),
                   key=lambda x: (x[1]["rating"], -CRITERIA[SUB[x[0]][0]]["max"]))
    priority = [{"id": s, "criterion": SUB[s][0], "rating": r["rating"], "sub_criterion": SUB[s][1],
                 "location": r["location"], "fix": r["fix"]} for s, r in fixes if r["rating"] <= 2][:6]
    sc = {k: sum(1 for f in F if f["severity"] == k) for k in ("fail", "warn", "info")}
    rank = {"fail": 0, "warn": 1, "info": 2}
    F.sort(key=lambda f: rank[f["severity"]])
    return {"proposal_title": v["title"], "call_year": v["year"], "criteria": per,
            "total": total, "total_min": v["total_min"], "fundable_on_thresholds": total >= v["total_min"] and all(p["pass"] for p in per.values()),
            "scoring_note": "points = max x mean rating / 4, rounded to 0.5 (heuristic); thresholds from the 2027 Programme Guide unless overridden",
            "fix_first": priority, "issues": F, "severity_counts": sc,
            "exit_code": 1 if sc["fail"] or sc["warn"] else 0}


def render_text(r: dict[str, Any]) -> str:
    L = [f"# KA220 evaluator score: {r['proposal_title'] or '(untitled)'}" + (f" (call {r['call_year']})" if r["call_year"] else ""), ""]
    for p in r["criteria"].values():
        mark = "ok " if p["pass"] else "LOW"
        L.append(f"[{mark}] {p['label']}: {p['points']:g}/{p['max']:g} (min {p['min']:g}; {p['rated']}/{p['expected']} sub-criteria rated)")
    L.append(f"\nTotal {r['total']:g}/100 (min {r['total_min']:g}) -> "
             + ("passes every threshold" if r["fundable_on_thresholds"] else "BELOW a threshold"))
    L.append(f"({r['scoring_note']})")
    if r["fix_first"]:
        L.append("\nFix first (lowest ratings, larger criteria first):")
        for i, f in enumerate(r["fix_first"], 1):
            loc = f" [{f['location']}]" if f["location"] else ""
            L.append(f"{i}. {f['id']} ({f['criterion']}, rating {f['rating']}){loc}: {f['sub_criterion']}"
                     + (f" -> {f['fix']}" if f["fix"] else ""))
    if r["issues"]:
        L.append("\nFindings:")
        for f in r["issues"]:
            L.append(f"- [{f['severity']}] {f['where']}: {f['input']} ({f['rule']}) -> {f['fix']}")
    sc = r["severity_counts"]
    L.append(f"\n{'PASS' if r['exit_code'] == 0 else 'FIX'}: fail {sc['fail']}, warn {sc['warn']}, info {sc['info']}")
    return "\n".join(L)


def main() -> int:
    p = argparse.ArgumentParser(description="Score a KA220 proposal against the award criteria from sub-criterion ratings",
                                epilog=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("path", nargs="?", help="JSON ratings file")
    p.add_argument("--input", dest="input_opt", help="same as the positional path")
    p.add_argument("--format", choices=["text", "json", "markdown"], default="text")
    p.add_argument("--json", action="store_true", help="alias for --format json")
    p.add_argument("--output", help="write to file instead of stdout")
    a = p.parse_args()
    path = a.input_opt or a.path
    if not path:
        print("error: no input file given", file=sys.stderr)
        return 2
    try:
        v = validate(json.loads(Path(path).read_text(encoding="utf-8")))
    except OSError as e:
        print(f"error: cannot read input: {e}", file=sys.stderr)
        return 2
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        print(f"error: input is not valid JSON: {e}", file=sys.stderr)
        return 2
    except InputError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    r = score(v)
    out = json.dumps(r, indent=2) if (a.json or a.format == "json") else render_text(r)
    if a.output:
        Path(a.output).write_text(out, encoding="utf-8")
        print(f"wrote {a.output}", file=sys.stderr)
    else:
        print(out)
    return r["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
