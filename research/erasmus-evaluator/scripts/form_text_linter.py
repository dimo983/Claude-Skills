#!/usr/bin/env python3
"""form_text_linter.py - lint the text of an Erasmus+ application form before submission.

Reads a Markdown file with one form field per "## " heading (use the form's
exact question as the heading). Put the field's character limit anywhere in
the section as <!-- limit: 3000 --> (the comment itself is not counted).

Checks per field: over the character limit, empty answer, text that ends
mid-sentence, leftover placeholders ([DATA NEEDED], [SOURCE NEEDED], TODO, TBD,
xx, ???, lorem ipsum), names from other proposals (--forbid), statistics with
no visible source, buzzwords with no number nearby, and near-duplicate answers
across fields (evaluators penalise copied answers, e.g. assessment of
objectives vs sustainability).

Usage:
    python3 form_text_linter.py form.md
    python3 form_text_linter.py form.md --forbid "OLDPROJECT" --forbid "Partner X" --format json

Exit codes: 0 no fail/warn findings, 1 at least one fail or warn finding,
2 unusable input (missing, unreadable, no "## " field headings).
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
from pathlib import Path
from typing import Any

LIMIT_RE = re.compile(r"<!--\s*limit\s*:\s*(\d+)\s*-->", re.I)
COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
PLACEHOLDERS = [
    (re.compile(r"\[(DATA|SOURCE|NEEDS?)[ _]?(NEEDED|INPUT)[^\]]*\]", re.I), "unresolved [DATA/SOURCE NEEDED] marker"),
    (re.compile(r"\b(TODO|TBD|TBC|FIXME)\b"), "TODO/TBD left in text"),
    (re.compile(r"(?<![A-Za-z])(xx+|XX+)(?![A-Za-z])"), "xx placeholder"),
    (re.compile(r"\?\?+"), "??? placeholder"),
    (re.compile(r"lorem ipsum", re.I), "lorem ipsum"),
    (re.compile(r"\[(insert|add|partner name|name)[^\]]*\]", re.I), "[insert ...] placeholder"),
]
BUZZ = ["innovative", "cutting-edge", "state-of-the-art", "holistic", "synergy", "synergies", "game-changer",
        "groundbreaking", "unique", "world-class", "best practices", "seamless", "leverage", "robust", "paradigm"]
STAT_RE = re.compile(r"\b\d+(?:[.,]\d+)?\s?(%|per ?cent|percent)", re.I)
SOURCE_HINT = re.compile(r"(\((?:[^()]*\b(19|20)\d{2})[^()]*\)|according to|source:|\bsurvey\b|\breport\b|eurostat|oecd|cedefop|eurydice|desi|\bour\b|\bwe\b)", re.I)
NUM_RE = re.compile(r"\b\d+")
SENT_END = re.compile(r"[.!?:)\]\"'”’]\s*$")


class InputError(Exception):
    pass


def parse(text: str) -> list[dict[str, Any]]:
    fields: list[dict[str, Any]] = []
    cur = None
    for line in text.splitlines():
        if line.startswith("## "):
            cur = {"heading": line[3:].strip(), "raw": []}
            fields.append(cur)
        elif cur is not None:
            cur["raw"].append(line)
    if not fields:
        raise InputError('no "## " field headings found; put each form question on its own "## " line')
    for f in fields:
        raw = "\n".join(f["raw"])
        m = LIMIT_RE.search(raw)
        f["limit"] = int(m.group(1)) if m else None
        f["text"] = COMMENT_RE.sub("", raw).strip()
        f["chars"] = len(f["text"])
        del f["raw"]
    return fields


def sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if s.strip()]


def lint(fields: list[dict[str, Any]], forbid: list[str], dup: float) -> dict[str, Any]:
    F: list[dict[str, str]] = []

    def add(sev, where, quote, rule, fix):
        F.append({"severity": sev, "where": where, "input": quote, "rule": rule, "fix": fix})

    for f in fields:
        h, t = f["heading"], f["text"]
        if not t:
            add("fail", h, "empty", "every form field must be answered", "Write the answer or mark the field not applicable.")
            continue
        if f["limit"] is not None and f["chars"] > f["limit"]:
            add("fail", h, f"{f['chars']} characters, limit {f['limit']}", "the portal cuts text at the limit",
                f"Cut at least {f['chars'] - f['limit']} characters; end on a full sentence.")
        elif f["limit"] is None:
            add("info", h, "no limit given", "character limits come from the form", "Add <!-- limit: N --> from the form.")
        last = t.rstrip().splitlines()[-1].strip()
        if not SENT_END.search(last) and not last.startswith(("-", "*", "|")) and not re.match(r"^\d+[.)]", last):
            add("warn", h, f"ends with {last[-40:]!r}", "text must not stop mid-sentence", "Finish the last sentence.")
        for rx, label in PLACEHOLDERS:
            for m in rx.finditer(t):
                add("fail", h, m.group(0), label, "Replace with the real content before submission.")
        for name in forbid:
            if name and re.search(re.escape(name), t, re.I):
                add("fail", h, name, "name from another proposal or a wrong partner", "Remove or replace it.")
        for s in sentences(t):
            if STAT_RE.search(s) and not SOURCE_HINT.search(s):
                add("warn", h, s[:90] + ("..." if len(s) > 90 else ""), "a statistic needs a source and year",
                    "Add (Source, year), or mark it [SOURCE NEEDED] until you have one.")
            low = s.lower()
            for b in BUZZ:
                if re.search(rf"\b{re.escape(b)}\b", low) and not NUM_RE.search(s):
                    add("info", h, f"{b!r} in: {s[:70]}...", "claim word with nothing concrete in the sentence",
                        f"Say what is {b} in practice, with a number or an example.")
                    break
    # Near-duplicate answers across fields
    texts = [(f["heading"], re.sub(r"\s+", " ", f["text"].lower())) for f in fields if len(f["text"]) >= 200]
    for i in range(len(texts)):
        for j in range(i + 1, len(texts)):
            r = difflib.SequenceMatcher(None, texts[i][1], texts[j][1], autojunk=False).ratio()
            if r >= dup:
                add("warn", f"{texts[i][0]} / {texts[j][0]}", f"{r:.0%} similar", "no answer may copy or lightly reword another",
                    "Make each answer do its own job (e.g. assessment = how you measure; sustainability = who keeps what running after the grant).")
    sc = {s: sum(1 for x in F if x["severity"] == s) for s in ("fail", "warn", "info")}
    rank = {"fail": 0, "warn": 1, "info": 2}
    F.sort(key=lambda x: rank[x["severity"]])
    return {"fields": [{"heading": f["heading"], "chars": f["chars"], "limit": f["limit"]} for f in fields],
            "issues": F, "severity_counts": sc, "exit_code": 1 if sc["fail"] or sc["warn"] else 0}


def render_text(r: dict[str, Any], name: str) -> str:
    L = [f"# Form text lint: {name}", ""]
    for f in r["fields"]:
        lim = f"/{f['limit']}" if f["limit"] else " (no limit given)"
        L.append(f"- {f['heading']}: {f['chars']}{lim} characters")
    L.append("")
    for x in r["issues"]:
        L.append(f"- [{x['severity']}] {x['where']}: {x['input']} ({x['rule']}) -> {x['fix']}")
    sc = r["severity_counts"]
    L.append(f"\n{'PASS' if r['exit_code'] == 0 else 'FIX'}: fail {sc['fail']}, warn {sc['warn']}, info {sc['info']}")
    return "\n".join(L)


def main() -> int:
    p = argparse.ArgumentParser(description="Lint Erasmus+ form text: limits, placeholders, sources, duplicates",
                                epilog=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("path", nargs="?", help="Markdown file, one '## ' heading per form field")
    p.add_argument("--input", dest="input_opt", help="same as the positional path")
    p.add_argument("--forbid", action="append", default=[], help="a name that must not appear (repeatable)")
    p.add_argument("--dup-threshold", type=float, default=0.6, help="similarity ratio that counts as a duplicate (default 0.6)")
    p.add_argument("--format", choices=["text", "json", "markdown"], default="text")
    p.add_argument("--json", action="store_true", help="alias for --format json")
    p.add_argument("--output", help="write to file instead of stdout")
    a = p.parse_args()
    path = a.input_opt or a.path
    if not path:
        print("error: no input file given", file=sys.stderr)
        return 2
    if not 0 < a.dup_threshold <= 1:
        print("error: --dup-threshold must be between 0 and 1", file=sys.stderr)
        return 2
    try:
        fields = parse(Path(path).read_text(encoding="utf-8"))
    except OSError as e:
        print(f"error: cannot read input: {e}", file=sys.stderr)
        return 2
    except UnicodeDecodeError as e:
        print(f"error: input is not UTF-8 text: {e}", file=sys.stderr)
        return 2
    except InputError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    r = lint(fields, a.forbid, a.dup_threshold)
    out = json.dumps(r, indent=2) if (a.json or a.format == "json") else render_text(r, Path(path).name)
    if a.output:
        Path(a.output).write_text(out, encoding="utf-8")
        print(f"wrote {a.output}", file=sys.stderr)
    else:
        print(out)
    return r["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
