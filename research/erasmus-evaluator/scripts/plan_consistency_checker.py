#!/usr/bin/env python3
"""plan_consistency_checker.py - check a KA220 work plan for the errors evaluators and NAs catch.

Reads one JSON "master plan" (the single source of truth for the form and its
annexes) and checks eligibility rules, budget arithmetic, the project
management share, activity timing, dependencies between results, partner
roles, and every figure quoted in the text against the master targets.

Usage:
    python3 plan_consistency_checker.py plan.json
    python3 plan_consistency_checker.py --input plan.json --format json

Exit codes: 0 no fail/warn findings, 1 at least one fail or warn finding,
2 unusable input (missing, not JSON, wrong shape, required field missing).

Required: lump_sum_eur, duration_months, partners (list of {id, country}),
work_packages (list of {id, title, lead, budget_eur, management (bool),
activities: [{id, lead, start_month, end_month, amount_eur}]}).
Optional: project_title, partners[].name/type/newcomer, budget_by_partner
({partner_id: eur}), results ([{id, produced_in, month_ready,
used_in: [{activity, month_needed}]}]), targets ({key: number}),
mentions ([{location, key, value}] - figures as they appear in the form text
and annexes), rules (override lump_sums, min/max duration, pm_max_pct,
max_implementation_wps, min_partners, min_countries).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

# 2027 call defaults (Programme Guide 2027, Cooperation Partnerships). Verify each year.
DEFAULT_RULES = {"lump_sums": [120000, 250000, 400000], "min_duration": 12, "max_duration": 36,
                 "pm_max_pct": 20, "pm_band_pct": [12, 18], "max_implementation_wps": 4,
                 "min_partners": 3, "min_countries": 3}


class InputError(Exception):
    pass


def num(v: Any, label: str) -> float:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise InputError(f"{label}: {v!r} is not a number")
    return float(v)


def need(d: dict, keys: tuple[str, ...], where: str) -> None:
    for k in keys:
        if d.get(k) in (None, ""):
            raise InputError(f"{where}: missing {k}")


def validate(d: Any) -> dict[str, Any]:
    if not isinstance(d, dict) or not d:
        raise InputError("input must be a non-empty JSON object")
    need(d, ("lump_sum_eur", "duration_months", "partners", "work_packages"), "input")
    rules = dict(DEFAULT_RULES)
    if d.get("rules") is not None:
        if not isinstance(d["rules"], dict):
            raise InputError("rules must be an object")
        for k, v in d["rules"].items():
            if k not in rules:
                raise InputError(f"rules: unknown key {k!r}")
            rules[k] = v
    partners = d["partners"]
    if not isinstance(partners, list) or not partners or not all(isinstance(p, dict) for p in partners):
        raise InputError("partners must be a non-empty list of objects")
    for i, p in enumerate(partners):
        need(p, ("id", "country"), f"partners[{i}]")
    wps = d["work_packages"]
    if not isinstance(wps, list) or not wps or not all(isinstance(w, dict) for w in wps):
        raise InputError("work_packages must be a non-empty list of objects")
    for i, w in enumerate(wps):
        need(w, ("id", "lead", "budget_eur"), f"work_packages[{i}]")
        num(w["budget_eur"], f"work_packages[{i}].budget_eur")
        acts = w.get("activities", [])
        if not isinstance(acts, list) or not all(isinstance(a, dict) for a in acts):
            raise InputError(f"work_packages[{i}].activities must be a list of objects")
        for j, a in enumerate(acts):
            need(a, ("id", "lead", "start_month", "end_month", "amount_eur"), f"{w['id']}.activities[{j}]")
            for k in ("start_month", "end_month", "amount_eur"):
                num(a[k], f"{a['id']}.{k}")
    for key in ("results", "mentions"):
        if key in d and not (isinstance(d[key], list) and all(isinstance(x, dict) for x in d[key])):
            raise InputError(f"{key} must be a list of objects")
    if "targets" in d and not isinstance(d["targets"], dict):
        raise InputError("targets must be an object of key: number")
    if "budget_by_partner" in d and not isinstance(d["budget_by_partner"], dict):
        raise InputError("budget_by_partner must be an object of partner_id: eur")
    return {"title": str(d.get("project_title", "")), "lump": num(d["lump_sum_eur"], "lump_sum_eur"),
            "dur": num(d["duration_months"], "duration_months"), "partners": partners, "wps": wps,
            "results": d.get("results", []), "targets": d.get("targets", {}), "mentions": d.get("mentions", []),
            "by_partner": d.get("budget_by_partner"), "rules": rules}


def eur(x: float) -> str:
    return f"EUR {x:,.0f}"


def check(v: dict[str, Any]) -> dict[str, Any]:
    F: list[dict[str, str]] = []

    def add(sev, where, quote, rule, fix):
        F.append({"severity": sev, "where": where, "input": quote, "rule": rule, "fix": fix})

    R, lump, dur = v["rules"], v["lump"], v["dur"]
    pids = {str(p["id"]) for p in v["partners"]}
    # Eligibility
    if lump not in [float(x) for x in R["lump_sums"]]:
        add("fail", "lump_sum_eur", eur(lump), f"lump sum must be one of {', '.join(eur(x) for x in R['lump_sums'])}",
            "Pick the allowed lump sum that matches the estimated total cost.")
    if not R["min_duration"] <= dur <= R["max_duration"]:
        add("fail", "duration_months", f"{dur:g}", f"duration {R['min_duration']}-{R['max_duration']} months",
            "Change the duration to fit the allowed range.")
    countries = {str(p["country"]).strip().upper() for p in v["partners"]}
    if len(v["partners"]) < R["min_partners"] or len(countries) < R["min_countries"]:
        add("fail", "partners", f"{len(v['partners'])} organisations, {len(countries)} countries",
            f"at least {R['min_partners']} organisations from {R['min_countries']} programme countries",
            "Add partners from further EU Member States or associated third countries.")
    # Work packages
    mgmt = [w for w in v["wps"] if w.get("management")]
    impl = [w for w in v["wps"] if not w.get("management")]
    if len(mgmt) != 1:
        add("fail", "work_packages", f"{len(mgmt)} management WP(s)", "exactly one project management WP",
            "Mark one WP as management: true and fold any other management tasks into it.")
    if len(impl) > R["max_implementation_wps"]:
        add("warn", "work_packages", f"{len(impl)} implementation WPs",
            f"recommended maximum {R['max_implementation_wps']} implementation WPs", "Merge the smallest WPs.")
    wp_sum = sum(float(w["budget_eur"]) for w in v["wps"])
    if round(wp_sum) != round(lump):
        add("fail", "budget", f"WPs sum to {eur(wp_sum)}, lump sum {eur(lump)}", "WP budgets must add up to the lump sum",
            f"Adjust WP budgets by {eur(lump - wp_sum)} in total.")
    if mgmt:
        pm = float(mgmt[0]["budget_eur"])
        pct = pm / lump * 100 if lump else 0
        if pct > R["pm_max_pct"]:
            add("fail", str(mgmt[0]["id"]), f"{eur(pm)} = {pct:.1f}% of the lump sum",
                f"project management at most {R['pm_max_pct']}%", f"Move at least {eur(pm - lump * R['pm_max_pct'] / 100)} to implementation WPs.")
        elif not R["pm_band_pct"][0] <= pct <= R["pm_band_pct"][1]:
            add("info", str(mgmt[0]["id"]), f"{pct:.1f}% of the lump sum",
                f"heuristic: {R['pm_band_pct'][0]}-{R['pm_band_pct'][1]}% reads as proportionate", "Check the share is justified in the cost-effectiveness answer.")
    if impl:
        top = max(impl, key=lambda w: float(w["budget_eur"]))
        add("info", str(top["id"]), f"largest implementation WP: {eur(float(top['budget_eur']))}",
            "the WP producing the main result should get the largest share", f"Confirm {top['id']} produces the main result.")
    leads = set()
    acts: dict[str, dict] = {}
    for w in v["wps"]:
        wid = str(w["id"])
        leads.add(str(w["lead"]))
        if str(w["lead"]) not in pids:
            add("fail", wid, f"lead {w['lead']!r}", "WP lead must be a listed partner", "Use the partner id exactly as in 'partners'.")
        alist = w.get("activities", [])
        if alist:
            s = sum(float(a["amount_eur"]) for a in alist)
            if round(s) != round(float(w["budget_eur"])):
                add("fail", wid, f"activities sum to {eur(s)}, WP budget {eur(float(w['budget_eur']))}",
                    "activities must add up to the WP budget", "Correct the activity amounts or the WP budget in the form and every annex.")
        elif not w.get("management"):
            add("warn", wid, "no activities", "each WP needs an activity table", "Add the activities with dates, lead and amount.")
        for a in alist:
            aid = str(a["id"])
            if aid in acts:
                add("fail", aid, "duplicate activity id", "activity codes must be unique", "Renumber (A<wp>.<n>).")
            acts[aid] = a
            leads.add(str(a["lead"]))
            if str(a["lead"]) not in pids:
                add("fail", aid, f"lead {a['lead']!r}", "activity lead must be a listed partner", "Use the partner id exactly as in 'partners'.")
            s0, s1 = float(a["start_month"]), float(a["end_month"])
            if s0 < 1 or s1 > dur or s0 > s1:
                add("fail", aid, f"M{s0:g}-M{s1:g} (project M1-M{dur:g})", "activity must sit inside the project and start before it ends",
                    "Fix the months; M1 is the project start month.")
            if float(a["amount_eur"]) <= 0:
                add("warn", aid, eur(float(a["amount_eur"])), "every activity needs a justified amount", "Allocate and justify an amount.")
    for p in v["partners"]:
        if str(p["id"]) not in leads:
            add("warn", str(p["id"]), "leads no WP or activity", "every partner should lead at least one WP or activity (scored under Partnership)",
                f"Give {p.get('name') or p['id']} the lead of an activity that matches its expertise.")
    if not any(p.get("newcomer") for p in v["partners"]):
        add("info", "partners", "no newcomer or less-experienced organisation flagged", "involving newcomers is scored under Partnership",
            "If a partner is a newcomer, say so and describe its support.")
    # Partner split
    bp = v["by_partner"]
    if bp:
        vals = {k: num(x, f"budget_by_partner.{k}") for k, x in bp.items()}
        unknown = set(vals) - pids
        if unknown:
            add("fail", "budget_by_partner", ", ".join(sorted(unknown)), "budget for an organisation not in partners", "Use partner ids.")
        if round(sum(vals.values())) != round(lump):
            add("fail", "budget_by_partner", f"sums to {eur(sum(vals.values()))}", "partner shares must add up to the lump sum", "Correct the split.")
        pos = [x for x in vals.values() if x > 0]
        if pos and max(pos) / min(pos) > 3:
            add("warn", "budget_by_partner", f"largest/smallest share = {max(pos) / min(pos):.1f}x",
                "heuristic: a split above 3x needs a role-based justification", "Justify by role (coordination, core content) or rebalance.")
    # Dependencies
    for i, r in enumerate(v["results"]):
        rid = str(r.get("id", f"results[{i}]"))
        if "month_ready" not in r:
            add("warn", rid, "no month_ready", "each result needs a month it is ready", "Add month_ready.")
            continue
        ready = num(r["month_ready"], f"{rid}.month_ready")
        if ready > dur:
            add("fail", rid, f"ready M{ready:g}", "result must be ready within the project", "Bring the delivery forward.")
        for u in r.get("used_in", []) or []:
            if not isinstance(u, dict) or "activity" not in u:
                raise InputError(f"{rid}.used_in entries need an activity")
            aid = str(u["activity"])
            needed = num(u.get("month_needed", acts.get(aid, {}).get("start_month", 0)), f"{rid}.used_in.month_needed")
            if aid not in acts:
                add("warn", rid, f"used in {aid}", "the activity that uses this result is not in any WP", "Fix the activity code.")
            if needed < ready:
                add("fail", f"{rid} -> {aid}", f"needed M{needed:g}, ready M{ready:g}",
                    "a result cannot be used before it is ready", "Move the activity later, deliver the result earlier, or state that it starts on a preliminary version.")
            elif needed == ready:
                add("info", f"{rid} -> {aid}", f"ready and needed in M{ready:g}", "no buffer", "Consider one month of slack.")
    # Figures quoted in the text vs master targets
    T = v["targets"]
    for i, m in enumerate(v["mentions"]):
        key, loc = str(m.get("key", "")), str(m.get("location", f"mentions[{i}]"))
        if key not in T:
            add("warn", loc, f"{key} = {m.get('value')!r}", "figure has no row in the master targets table", f"Add {key} to targets or correct the key.")
            continue
        val = num(m.get("value"), f"mentions[{i}].value")
        tgt = num(T[key], f"targets.{key}")
        if val != tgt:
            add("fail", loc, f"{key} = {val:g}, master table {tgt:g}", "every figure must match the master targets table",
                f"Change it to {tgt:g} (or change the master table and every other mention).")
    sc = {s: sum(1 for f in F if f["severity"] == s) for s in ("fail", "warn", "info")}
    rank = {"fail": 0, "warn": 1, "info": 2}
    F.sort(key=lambda f: rank[f["severity"]])
    pm_pct = float(mgmt[0]["budget_eur"]) / lump * 100 if mgmt and lump else None
    return {"project_title": v["title"], "lump_sum_eur": lump, "duration_months": dur,
            "read": {"partners": len(v["partners"]), "countries": len(countries), "work_packages": len(v["wps"]),
                     "activities": len(acts), "results": len(v["results"]), "targets": len(T), "mentions": len(v["mentions"])},
            "wp_budget_sum_eur": wp_sum, "pm_share_pct": round(pm_pct, 1) if pm_pct is not None else None,
            "issues": F, "severity_counts": sc, "exit_code": 1 if sc["fail"] or sc["warn"] else 0}


def render_text(r: dict[str, Any]) -> str:
    rd = r["read"]
    L = [f"# KA220 plan consistency: {r['project_title'] or '(untitled)'}",
         f"Read: {rd['partners']} partners ({rd['countries']} countries), {rd['work_packages']} WPs, {rd['activities']} activities, "
         f"{rd['results']} results, {rd['targets']} targets, {rd['mentions']} quoted figures",
         f"Lump sum {eur(r['lump_sum_eur'])}, WPs sum to {eur(r['wp_budget_sum_eur'])}, "
         + (f"project management {r['pm_share_pct']}%" if r["pm_share_pct"] is not None else "no management WP"), ""]
    for f in r["issues"]:
        L.append(f"- [{f['severity']}] {f['where']}: {f['input']} ({f['rule']}) -> {f['fix']}")
    sc = r["severity_counts"]
    L.append(f"\n{'PASS' if r['exit_code'] == 0 else 'FIX'}: fail {sc['fail']}, warn {sc['warn']}, info {sc['info']}")
    return "\n".join(L)


def main() -> int:
    p = argparse.ArgumentParser(description="Check a KA220 master plan for budget, timing, role and figure consistency",
                                epilog=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("path", nargs="?", help="JSON master plan")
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
        r = check(v)
    except OSError as e:
        print(f"error: cannot read input: {e}", file=sys.stderr)
        return 2
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        print(f"error: input is not valid JSON: {e}", file=sys.stderr)
        return 2
    except InputError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    out = json.dumps(r, indent=2) if (a.json or a.format == "json") else render_text(r)
    if a.output:
        Path(a.output).write_text(out, encoding="utf-8")
        print(f"wrote {a.output}", file=sys.stderr)
    else:
        print(out)
    return r["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
