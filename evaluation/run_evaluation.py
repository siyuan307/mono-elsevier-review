#!/usr/bin/env python3
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import aggregate_reviews as ar  # noqa: E402


def normalize_keys(values):
    if not isinstance(values, (list, tuple, set)):
        return set()
    return {str(value).strip().lower() for value in values if str(value).strip()}


def issue_is_complete(issue):
    for field in ("claim", "evidence", "requested_action"):
        value = issue.get(field)
        if not isinstance(value, str) or not value.strip():
            return False
    location = issue.get("location")
    if not isinstance(location, dict) or not location:
        return False
    if issue.get("severity") in ("major", "fatal"):
        countercheck = issue.get("countercheck")
        if not isinstance(countercheck, dict):
            return False
        strongest = countercheck.get("strongest_counterevidence")
        if not isinstance(strongest, str) or not strongest.strip():
            return False
        counter_location = countercheck.get("location")
        if not isinstance(counter_location, dict) or not counter_location:
            return False
        if countercheck.get("result") not in ("confirmed", "narrowed"):
            return False
        discovery = issue.get("discovery_trace")
        if not isinstance(discovery, dict):
            return False
        for field in ("method", "observation", "conclusion"):
            value = discovery.get(field)
            if not isinstance(value, str) or not value.strip():
                return False
        materials = discovery.get("checked_materials")
        if not isinstance(materials, list) or not materials:
            return False
        if any(not isinstance(item, str) or not item.strip() for item in materials):
            return False
    return True


def evaluate_case(case):
    if not isinstance(case, dict):
        return {
            "case_id": "invalid-case",
            "validation_errors": ["evaluation case must be an object"],
            "metrics": {
                "expected": 0, "actual": 0, "matched_expected": 0,
                "missed_expected": 0, "unexpected": 0, "evidence_complete": 0,
            },
            "matched_issue_keys": [],
            "missed_issue_keys": [],
            "unexpected_issue_keys": [],
        }
    review = case.get("review", {})
    case_id = str(case.get("case_id", "unnamed"))
    validation_errors = ar.validate_review(review, case_id)
    issues = review.get("issues", []) if isinstance(review, dict) else []
    if not isinstance(issues, list):
        issues = []
    actual = normalize_keys([issue.get("issue_key", "") for issue in issues if isinstance(issue, dict)])
    expected = normalize_keys(case.get("expected_issue_keys", []))
    allowed = normalize_keys(case.get("allowed_issue_keys", []))
    matched = actual & expected
    missed = expected - actual
    unexpected = actual - allowed if allowed else actual
    complete = sum(1 for issue in issues if isinstance(issue, dict) and issue_is_complete(issue))
    return {
        "case_id": case_id,
        "validation_errors": validation_errors,
        "metrics": {
            "expected": len(expected),
            "actual": len(actual),
            "matched_expected": len(matched),
            "missed_expected": len(missed),
            "unexpected": len(unexpected),
            "evidence_complete": complete,
        },
        "matched_issue_keys": sorted(matched),
        "missed_issue_keys": sorted(missed),
        "unexpected_issue_keys": sorted(unexpected),
    }


def evaluate_cases(cases):
    results = [evaluate_case(case) for case in cases]
    case_count = len(results)
    valid_count = sum(1 for result in results if not result["validation_errors"])
    total_expected = sum(result["metrics"]["expected"] for result in results)
    total_actual = sum(result["metrics"]["actual"] for result in results)
    total_matched = sum(result["metrics"]["matched_expected"] for result in results)
    total_unexpected = sum(result["metrics"]["unexpected"] for result in results)
    total_complete = sum(result["metrics"]["evidence_complete"] for result in results)
    return {
        "summary": {
            "case_count": case_count,
            "valid_review_rate": valid_count / case_count if case_count else 0.0,
            "issue_recall": total_matched / total_expected if total_expected else 1.0,
            "false_positive_rate": total_unexpected / total_actual if total_actual else 0.0,
            "evidence_completeness_rate": total_complete / total_actual if total_actual else 1.0,
        },
        "cases": results,
    }


def render_markdown(report):
    summary = report["summary"]
    lines = [
        "# 审稿行为评测",
        "",
        f"- 用例数：{summary['case_count']}",
        f"- 有效审稿率：{summary['valid_review_rate']:.1%}",
        f"- 问题召回率：{summary['issue_recall']:.1%}",
        f"- 误报率：{summary['false_positive_rate']:.1%}",
        f"- 证据完整率：{summary['evidence_completeness_rate']:.1%}",
        "",
        "| Case | Valid | Expected | Actual | Matched | Missed | Unexpected | Evidence complete |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for result in report["cases"]:
        metrics = result["metrics"]
        lines.append(
            f"| {result['case_id']} | {'yes' if not result['validation_errors'] else 'no'} | "
            f"{metrics['expected']} | {metrics['actual']} | {metrics['matched_expected']} | "
            f"{metrics['missed_expected']} | {metrics['unexpected']} | {metrics['evidence_complete']} |"
        )
    lines.append("")
    for result in report["cases"]:
        if result["validation_errors"]:
            lines.append(f"## {result['case_id']} 校验错误")
            lines.extend(f"- {error}" for error in result["validation_errors"])
            lines.append("")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Evaluate reviewer outputs against gold issue labels.")
    parser.add_argument("cases_json", help="JSON list of evaluation cases")
    parser.add_argument("--out", required=True, help="Output JSON path; Markdown is written beside it")
    parser.add_argument("--enforce", action="store_true", help="Return nonzero when quality thresholds are not met")
    parser.add_argument("--min-valid-rate", type=float, default=1.0)
    parser.add_argument("--min-issue-recall", type=float, default=0.8)
    parser.add_argument("--max-false-positive-rate", type=float, default=0.2)
    parser.add_argument("--min-evidence-rate", type=float, default=1.0)
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except OSError:
            pass
    try:
        cases = json.loads(Path(args.cases_json).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"failed to read evaluation cases: {exc}", file=sys.stderr)
        return 2
    if not isinstance(cases, list):
        print("evaluation cases must be a JSON list", file=sys.stderr)
        return 2
    report = evaluate_cases(cases)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    out_path.with_suffix(".md").write_text(render_markdown(report), encoding="utf-8")
    print(f"wrote {out_path} and {out_path.with_suffix('.md')}")
    if args.enforce:
        summary = report["summary"]
        failures = []
        if summary["valid_review_rate"] < args.min_valid_rate:
            failures.append(f"valid_review_rate {summary['valid_review_rate']:.3f} < {args.min_valid_rate:.3f}")
        if summary["issue_recall"] < args.min_issue_recall:
            failures.append(f"issue_recall {summary['issue_recall']:.3f} < {args.min_issue_recall:.3f}")
        if summary["false_positive_rate"] > args.max_false_positive_rate:
            failures.append(
                f"false_positive_rate {summary['false_positive_rate']:.3f} > {args.max_false_positive_rate:.3f}"
            )
        if summary["evidence_completeness_rate"] < args.min_evidence_rate:
            failures.append(
                f"evidence_completeness_rate {summary['evidence_completeness_rate']:.3f} < {args.min_evidence_rate:.3f}"
            )
        if failures:
            for failure in failures:
                print(f"evaluation gate failed: {failure}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
