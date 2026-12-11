#!/usr/bin/env python3
import argparse
import json
import re
import sys
from pathlib import Path

RULES = [
    ("assistant_artifact", "error", [
        r"\bas an ai\s*(?:,|;|:|$)", r"\bas an ai\s+(?:i|we|my|me)\b",
        r"\bas a language model\b", r"\bi hope this helps\b", r"\blet me know\b",
        r"\bbased on the provided (?:material|materials|manuscript)\b",
        r"\bas requested\b", r"\bi cannot assist\b", r"\bi can't assist\b",
        r"作为(?:一个)?人工智能(?:，|,|$)", r"作为(?:一个)?AI(?:，|,|$)",
        r"作为(?:一个)?语言模型", r"希望这对你有帮助", r"如需[^。]*请告诉我",
        r"根据(?:您)?提供的材料",
    ]),
    ("defensive", "error", [
        r"\bi am not an expert\b", r"\bi'?m not an expert\b",
        r"\bthis is just my opinion\b", r"\bi may be wrong\b",
        r"\bcorrect me if i'?m wrong\b", r"\bi could be mistaken\b",
        r"\bplease correct me if\b", r"\bwith all due respect\b",
        r"恕我直言", r"我可能错了", r"我不是[^。]*专家",
        r"如果我错了请纠正", r"我可能会犯错", r"这仅代表我个人看法",
    ]),
    ("hostile_tone", "warning", [
        r"\bobviously\b", r"\bclearly\b", r"\bthe authors fail to\b",
        r"\bthe authors are completely wrong\b", r"\bnonsense\b",
        r"\bridiculous\b", r"\bsloppy\b", r"显然", r"作者完全错误",
        r"胡扯", r"离谱",
    ]),
    ("ai_pattern", "warning", [
        r"\bit is important to note\b", r"\bit is worth noting\b",
        r"\bin conclusion\b", r"\badditionally\b", r"\bfurthermore\b",
        r"\bmoreover\b", r"\bplays? a crucial role\b", r"\bpivotal\b",
        r"\bunderscores?\b", r"\bhighlights? the importance\b",
        r"\bnot only\b[^.!?]{0,120}\bbut also\b", r"\bdelve\b",
        r"\btapestry\b", r"\btestament\b", r"\bserves? as\b",
        r"\bstands? as\b", r"\bthereby\b", r"\bensuring\b",
        r"值得注意的是", r"总而言之", r"此外", r"而且",
        r"不仅[^。]{0,80}还", r"起着至关重要的作用", r"凸显了",
        r"为[^。]{0,40}奠定基础",
    ]),
    ("vague_praise", "warning", [
        r"\binteresting paper\b", r"\bimportant topic\b", r"\bwell-written\b",
        r"有趣的论文", r"重要的主题", r"写得很好",
    ]),
]


def lint_text(text, location, lang):
    findings = []
    for rule, severity, patterns in RULES:
        for pattern in patterns:
            match = re.search(pattern, text or "", re.I)
            if match:
                findings.append({
                    "rule": rule,
                    "severity": severity,
                    "location": location,
                    "lang": lang,
                    "matched": match.group(0),
                    "message": f"{rule}: prefer direct, specific, evidence-led academic prose",
                })
    return findings


def lint_bundle(data, langs=("en", "zh")):
    findings = []
    for field in ("editor_summary", "associate_editor_metareview"):
        value = data.get(field) or {}
        for lang in langs:
            if isinstance(value, dict) and value.get(lang):
                findings.extend(lint_text(value[lang], field, lang))
    for reviewer in data.get("reviewers") or []:
        reviewer_id = reviewer.get("reviewer_id", "reviewer")
        summary = reviewer.get("summary") or {}
        for lang in langs:
            if isinstance(summary, dict) and summary.get(lang):
                findings.extend(lint_text(summary[lang], f"{reviewer_id}.summary", lang))
        for field in ("comments", "additional_notes"):
            for index, comment in enumerate(reviewer.get(field) or [], 1):
                if not isinstance(comment, dict):
                    continue
                for subfield in ("text", "discovery"):
                    value = comment.get(subfield) or {}
                    for lang in langs:
                        if isinstance(value, dict) and value.get(lang):
                            findings.extend(lint_text(value[lang], f"{reviewer_id}.{field}[{index}].{subfield}", lang))
    return findings


def render_markdown(report):
    lines = ["# Review Style Lint", "", f"- Findings: {len(report['findings'])}", ""]
    if not report["findings"]:
        lines.append("No style issues found.")
    for item in report["findings"]:
        lines.append(f"- [{item['severity']}] {item['location']} ({item['lang']}): {item['matched']} — {item['message']}")
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description="Lint review prose for defensive and AI-style patterns.")
    parser.add_argument("bundle", help="Path to review bundle JSON")
    parser.add_argument("--out", required=True, help="Output JSON path; Markdown is written beside it")
    args = parser.parse_args(argv)
    try:
        data = json.loads(Path(args.bundle).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"failed to read bundle: {exc}", file=sys.stderr)
        return 2
    findings = lint_bundle(data)
    report = {"findings": findings, "error_count": sum(1 for item in findings if item["severity"] == "error")}
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    out.with_suffix(".md").write_text(render_markdown(report), encoding="utf-8")
    print(f"wrote {out} and {out.with_suffix('.md')}; errors={report['error_count']}")
    return 1 if report["error_count"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
