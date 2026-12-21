#!/usr/bin/env python3
"""Locate defensive and mechanical prose candidates for contextual review.

Non-mutating. Reads one file or stdin; emits text or JSON.

This is a locator, not a verdict. A hit means "look here", never "this is
wrong". Justified technical language (`robust optimization`, `loss landscape`,
`belief`, a real contrast, a word that sets a scope) must survive.

Severity model:
  error     -- only for an explicitly requested numeric limit
  warning   -- high-confidence defensive pattern
  advisory  -- context-dependent word or structure; usually correct prose

Usage:
  python check_prose.py draft.tex
  python check_prose.py draft.md --format json
  python check_prose.py - --em-dash-limit 10
  python check_prose.py draft.md --strict      # exit 2 if any warning
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# Throat-clearing openers. Deletable when the following clause stands alone.
OPENING_FILLER = [
    r"\bin the realm of\b",
    r"\bit is important to note that\b",
    r"\bit should be (?:noted|emphasized) that\b",
    r"\bit is worth (?:noting|mentioning) that\b",
    r"\bwe would like to (?:note|emphasize|highlight) that\b",
    r"\bin today'?s rapidly evolving\b",
    r"\bthis serves as a testament to\b",
    r"\bit goes without saying that\b",
    r"\bas a matter of fact\b",
    r"\bwhen it comes to\b",
    r"\bat the end of the day\b",
    r"\bwith that being said\b",
    r"\bthis section will discuss\b",
    r"\bthe following paragraph examines\b",
    r"\bwe now turn our attention to\b",
]

# Advisory only: often correct, frequently padding. Inspect, usually keep.
SOFT_FILLER = [
    r"\bin order to\b",
    r"\bdue to the fact that\b",
    r"\bat this point in time\b",
    r"\bhas the ability to\b",
]

# Corpus-level vocabulary signals. Advisory: several are legitimate terms.
OVERUSED_WORDS = [
    "delve", "tapestry", "testament", "embark", "realm",
    "pivotal", "multifaceted", "cutting-edge", "groundbreaking",
    "paradigm shift", "holistic", "synergy",
]

# Words that are commonly legitimate technical terms; reported only as a
# document-level count, and only when they cluster.
TECHNICAL_LOOKING = [
    "robust", "landscape", "leverage", "comprehensive", "navigate",
    "foster", "showcase", "crucial", "underscore", "nuanced",
    "intricate", "streamline", "cornerstone",
]

DEFENSIVE_PATTERNS = {
    "imagined_reviewer": (
        r"\b(?:to\s+)?(?:address|avoid|preempt|pre-empt|anticipate)\s+"
        r"(?:any\s+|potential\s+|possible\s+)?reviewer(?:s['\u2019]?)?\s+"
        r"(?:concerns?|criticism|objections?|questions?)\b"
        r"|(?:为(?:了)?避免|为回应|为打消|考虑到)审稿人[^。！？\n]{0,24}(?:质疑|担忧|顾虑)"
    ),
    "apologetic_framing": (
        r"\bwe\s+(?:merely|only)\s+(?:offer|propose|provide)\b"
        r"|\b(?:merely|just)\s+(?:a\s+)?(?:simple|incremental|minor)\s+"
        r"(?:extension|improvement|modification)\b"
        r"|(?:尽管|虽然)[^。！？\n]{0,30}(?:只是|仅仅是)(?:一个)?(?:简单|微小|增量)"
    ),
    "denial_led_scope": (
        r"\bwe\s+(?:do not|don't)\s+(?:claim|intend|aim|seek)\s+to\b"
        r"|\bwe\s+make\s+no\s+claims?\s+(?:about|of|regarding)\b"
        r"|\b(?:our|the)\s+(?:goal|aim|intention)\s+is\s+not\s+to\b"
        r"|我们(?:并不|并非|不)(?:试图|旨在|声称)"
    ),
    "generic_disclaimer": (
        r"\bnot\s+without\s+(?:its\s+)?limitations\b"
        r"|\bas\s+with\s+any\s+(?:method|model|approach)\b"
        r"|\b(?:cannot|do\s+not)\s+guarantee\s+(?:universal|general|all)\b"
        r"|(?:并非没有局限|任何方法都有局限|不能保证[^。！？\n]{0,25}(?:所有|任何|普遍))"
    ),
    "empty_assurance": (
        r"\b(?:to\s+ensure|we\s+(?:carefully\s+)?ensure)\s+(?:the\s+|a\s+)?"
        r"(?:fair(?:ness)?\s+and\s+rigor(?:ous)?|rigor(?:ous)?\s+and\s+fair(?:ness)?)\b"
        r"|\bto\s+avoid\s+(?:any\s+|possible\s+)?misunderstanding\b"
        r"|(?:为确保|为了保证)(?:论文|研究|实验|评估)的?(?:严谨性|科学性)"
        r"|为避免(?:可能的)?误解"
    ),
    "stacked_hedging": (
        r"\b(?:may|might|could)\s+(?:potentially|possibly|perhaps)\b"
        r"|\b(?:seems?|appears?)\s+to\s+(?:potentially|possibly)\b"
        r"|(?:或许可能|可能潜在地|似乎可能表明)"
    ),
    "process_narration": (
        r"\b(?:confirmed\s+(?:full\s+)?(?:version|method|configuration|baseline)"
        r"|approved\s+configuration|publication-ready\s+(?:method|version))\b"
        r"|(?:经过确认的完整版本|已批准的配置|通过内部(?:门禁|检查)的(?:方法|版本))"
    ),
}

# Ability labels used in place of an explanation. Advisory: define them and
# keep when they name a real technical property.
CAPABILITY_LABELS = re.compile(
    r"可(?:验证|检验|实现|解释|复现|操作)"
    r"|\b(?:verifiable|testable|implementable|actionable|interpretable)\b",
    re.IGNORECASE,
)

# Order matters: environments are masked before inline math so that a display
# body containing \text{...} or \$ does not leak through.
MASK_PATTERNS = (
    r"```.*?```|~~~.*?~~~",
    r"`[^`\n]+`",
    r"\\begin\{(?P<env>verbatim|lstlisting|minted|equation\*?|align\*?|alignat\*?"
    r"|gather\*?|multline\*?|eqnarray\*?|displaymath|math)\}.*?\\end\{(?P=env)\}",
    r"(?<!\\)\$\$.*?(?<!\\)\$\$|(?<!\\)\$[^$\n]*(?<!\\)\$",
    r"\\\[.*?\\\]|\\\(.*?\\\)",
    r"\\(?:cite[pt]?|Cite[pt]?|autocite|parencite|textcite)\*?(?:\[[^\]\n]*\])*\{[^{}\n]*\}",
    r"\[(?:[^\]\n]*@[^\]\n]*)\]",
    r"(?m)^[ \t]*\|?[ \t]*:?-{3,}:?[ \t]*(?:\|[ \t]*:?-{3,}:?[ \t]*)+\|?[ \t]*$",
    # A pair of inequalities can span paragraphs. Match tag-shaped markup
    # only, leaving scientific comparisons and the prose between them intact.
    r"<!--.*?-->|</?[A-Za-z][\w:.-]*(?:[ \t]+[\w:.-]+[ \t]*=[ \t]*"
    r"""(?:"[^"\n]*"|'[^'\n]*'|[^\s<>]+))*[ \t]*/?>""",
    r"(?m)^[ \t]*(?:---+|___+|\*\*\*+)[ \t]*$",
    r"(?m)^[ \t]*>[^\n]*$",
    r"https?://[^\s)\]>\"']+",
    r"\u201c[^\u201d\n]*\u201d|\"[^\"\n]*\"|\u2018[^\u2019\n]*\u2019",
)

WORD_RE = re.compile(r"[A-Za-z]+(?:[-'][A-Za-z]+)*|[\u4e00-\u9fff]")


def read_text(path: str | None) -> str:
    if path and path != "-":
        return Path(path).read_text(encoding="utf-8-sig")
    if hasattr(sys.stdin, "buffer"):
        return sys.stdin.buffer.read().decode("utf-8-sig")
    return sys.stdin.read().removeprefix("\ufeff")


def prose_only(text: str, *, tex: bool | None = None) -> str:
    """Mask code, math, citations, comments, raw URLs. Preserve offsets."""
    for pattern in MASK_PATTERNS:
        text = re.sub(pattern, lambda m: re.sub(r"[^\n]", " ", m.group(0)), text, flags=re.S)

    # Only TeX treats an unescaped percent as a comment. For unknown input
    # (including stdin), keep percentages such as 95% and 95 % visible.
    if tex is not False:
        def mask_comment(m):
            if tex is None:
                start = text.rfind("\n", 0, m.start()) + 1
                if re.search(r"\d[ \t\u00a0\u202f]*$", text[start:m.start()]):
                    return m.group(0)
            return " " * len(m.group(0))
        text = re.sub(r"(?<!\\)(?:\\\\)*%[^\n]*", mask_comment, text)
    return text.replace("|", " ")


def line_of(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def add(issues, code, severity, prose, match, message, **extra):
    entry = {
        "code": code,
        "severity": severity,
        "line": line_of(prose, match.start()),
        "text": match.group(0)[:160],
        "message": message,
    }
    entry.update(extra)
    issues.append(entry)


def inspect(text: str, em_dash_limit, *, tex: bool | None = None) -> dict:
    prose = prose_only(text, tex=tex)
    issues: list[dict] = []

    for pattern in OPENING_FILLER + [r"需要(?:强调|指出|说明)的是|值得(?:注意|强调|一提)的是"]:
        for m in re.finditer(pattern, prose, re.I):
            add(issues, "opening_filler", "warning", prose, m,
                "Throat-clearing opener. Delete it if the following clause stands alone.")

    for pattern in SOFT_FILLER:
        for m in re.finditer(pattern, prose, re.I):
            add(issues, "soft_filler", "advisory", prose, m,
                "Wordy but often correct. Prefer a shorter form when it costs nothing.")

    for category, pattern in DEFENSIVE_PATTERNS.items():
        for m in re.finditer(pattern, prose, re.I):
            add(issues, f"defensive/{category}", "warning", prose, m,
                "Defensive framing. State the scientific content, or delete; keep material limits and real uncertainty.")

    for sentence in re.finditer(r"[^\u3002\uff01\uff1f.!?\n]+", prose):
        hits = list(CAPABILITY_LABELS.finditer(sentence.group(0)))
        if len(hits) >= 2:
            add(issues, "capability_label_cluster", "advisory", prose, sentence,
                "Clustered ability labels. Keep those naming a real property; replace the rest with the operation.")

    # Enumeration that may be a template rather than a real sequence.
    for m in re.finditer(r"\bfirst(?:ly)?\b.{0,300}\bsecond(?:ly)?\b.{0,300}\bthird(?:ly)?\b",
                         prose, re.I | re.S):
        add(issues, "ordinal_template", "advisory", prose, m,
            "Chained ordinals. Keep if the order is real; otherwise connect by relation.")

    words = WORD_RE.findall(prose)
    english = sum(1 for w in words if w[0].isascii())

    # Semicolons: paragraph-level clustering, not a document quota.
    clusters = []
    for para in re.finditer(r"[^\r\n]+(?:\r?\n(?![ \t]*\r?\n)[^\r\n]+)*", prose):
        marks = list(re.finditer(r"[;\uff1b]", para.group(0)))
        if len(marks) >= 3:
            clusters.append(line_of(prose, para.start()))
    if clusters and len(words) >= 200:
        issues.append({
            "code": "semicolon_cluster",
            "severity": "advisory",
            "line": clusters[0],
            "count": len(clusters),
            "message": "Paragraphs with 3+ semicolons. Check each clause develops the argument; keep justified parallel structure.",
        })

    # Repeated contrast framing within a paragraph.
    contrast = (r"\brather\s+than\b|\u800c\u4e0d\u662f|\u800c\u975e"
                r"|\u76f8\u6bd4(?:\u4e8e)?|\u8f83\u4e4b")
    for para in re.finditer(r"[^\r\n]+(?:\r?\n(?![ \t]*\r?\n)[^\r\n]+)*", prose):
        hits = list(re.finditer(contrast, para.group(0), re.I))
        if len(hits) >= 3:
            issues.append({
                "code": "repeated_contrast",
                "severity": "advisory",
                "line": line_of(prose, para.start()),
                "count": len(hits),
                "message": "Repeated contrast framing. Keep contrasts naming real alternatives; repair relations before varying wording.",
            })

    # Overused vocabulary: one advisory entry, not one per hit.
    over = []
    for term in OVERUSED_WORDS:
        n = len(re.findall(rf"\b{re.escape(term)}\b", prose, re.I))
        if n:
            over.append((term, n))
    if over:
        issues.append({
            "code": "overused_vocabulary",
            "severity": "advisory",
            "line": 0,
            "terms": sorted(over, key=lambda kv: -kv[1]),
            "message": "Words that often advertise importance rather than carry it. Check each against the evidence; keep defined terms.",
        })

    # Technical-looking words: only flag a cluster, never an individual use.
    tech = [(w, len(re.findall(rf"\b{w}\b", prose, re.I))) for w in TECHNICAL_LOOKING]
    tech_hits = sum(n for _, n in tech)
    if english >= 300 and tech_hits / english > 0.02:
        issues.append({
            "code": "dense_generic_adjectives",
            "severity": "advisory",
            "line": 0,
            "terms": sorted([t for t in tech if t[1]], key=lambda kv: -kv[1]),
            "message": "High density of generic adjectives. Most are legitimate technical terms here; check only the generic uses.",
        })

    em = prose.count("\u2014") + len(re.findall(r"(?<!-)---(?!-)", prose))
    if em_dash_limit is not None and em_dash_limit != "off" and em > em_dash_limit:
        issues.append({
            "code": "em_dash_limit",
            "severity": "error",
            "line": 0,
            "count": em,
            "limit": em_dash_limit,
            "message": f"{em} em dashes exceeds the requested limit of {em_dash_limit}.",
        })

    words_total = len(words)
    return {
        "words": words_total,
        "english_words": english,
        "em_dashes": em,
        "em_dash_limit": em_dash_limit if em_dash_limit not in (None, "off") else "none",
        "issues": issues,
        "counts": {
            "error": sum(1 for i in issues if i["severity"] == "error"),
            "warning": sum(1 for i in issues if i["severity"] == "warning"),
            "advisory": sum(1 for i in issues if i["severity"] == "advisory"),
        },
    }


def render(result: dict) -> str:
    c = result["counts"]
    head = (f"{result['words']} words; em dashes {result['em_dashes']}/"
            f"{result['em_dash_limit']}; "
            f"{c['error']} error, {c['warning']} warning, {c['advisory']} advisory")
    if not result["issues"]:
        return (f"NO_CANDIDATES: {head}\n"
                "No configured pattern matched. Meaning, coherence, and evidence are still yours to judge.")
    lines = [f"REVIEW: {head}"]
    order = {"error": 0, "warning": 1, "advisory": 2}
    for issue in sorted(result["issues"], key=lambda i: (order[i["severity"]], i["line"])):
        tag = issue["code"]
        loc = f"line {issue['line']}" if issue["line"] else "document"
        detail = ""
        if "text" in issue and issue["text"].strip():
            detail = f" [{issue['text'].strip()}]"
        elif "terms" in issue:
            detail = " [" + ", ".join(f"{t}x{n}" for t, n in issue["terms"][:6]) + "]"
        lines.append(f"- {issue['severity'].upper()} {tag} {loc}{detail}: {issue['message']}")
    lines.append("Candidates only. Keep justified technical language and real uncertainty.")
    return "\n".join(lines)


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(
        prog="check_prose.py",
        description="Locate defensive and mechanical prose for contextual review. Non-mutating.",
    )
    p.add_argument("path", nargs="?", default=None,
                   help="UTF-8 file to inspect; omit or use - for stdin")
    p.add_argument("--format", choices=("text", "json"), default="text")
    p.add_argument("--em-dash-limit", default=None,
                   help="Only when the user set one. Integer limit, or 'off' to disable.")
    p.add_argument("--strict", action="store_true",
                   help="Exit 2 if any warning is found (advisories do not fail).")
    p.add_argument("--quiet", action="store_true", help="No output; set exit status only.")
    a = p.parse_args(argv)

    limit = None
    if a.em_dash_limit is not None:
        if a.em_dash_limit == "off":
            limit = "off"
        else:
            try:
                limit = int(a.em_dash_limit)
                if limit < 0:
                    raise ValueError
            except ValueError:
                p.error("--em-dash-limit must be a non-negative integer or 'off'")

    try:
        text = read_text(a.path)
    except (OSError, UnicodeDecodeError) as exc:
        print(f"error: cannot read {a.path}: {exc}", file=sys.stderr)
        return 1

    suffix = Path(a.path or "").suffix.lower()
    tex = True if suffix in (".tex", ".ltx", ".latex") else (
        False if suffix in (".md", ".markdown", ".txt") else None)
    result = inspect(text, limit, tex=tex)
    if not a.quiet:
        print(json.dumps(result, indent=2, ensure_ascii=False) if a.format == "json" else render(result))

    if result["counts"]["error"]:
        return 1
    if a.strict and result["counts"]["warning"]:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
