import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "evaluation"))

import run_evaluation as ev  # noqa: E402


def make_review(issue_keys, reviewer_id="R1"):
    issues = []
    for index, key in enumerate(issue_keys, 1):
        issues.append({
            "id": f"R1-M{index}",
            "issue_key": key,
            "type": "missing_specification",
            "dimension": "method",
            "severity": "major",
            "claim": f"Claim {index} is not supported.",
            "location": {"section": "3.2", "page": 7},
            "evidence": "Table 2 does not report the required comparison.",
            "countercheck": {
                "strongest_counterevidence": "The appendix was checked for the comparison.",
                "location": {"section": "Appendix"},
                "result": "confirmed",
                "notes": "The comparison is absent.",
            },
            "discovery_trace": {
                "method": "cross-check",
                "checked_materials": ["Section 3.2", "Table 2", "Appendix"],
                "observation": "The required comparison is absent from the reported results.",
                "conclusion": "The central claim remains unsupported after checking the strongest available evidence.",
            },
            "affected_claims": ["C1"],
            "requested_action": "Provide the comparison or narrow the claim.",
            "confidence": 4,
            "decision_critical": True,
        })
    return {
        "schema_version": "1.0",
        "reviewer_id": reviewer_id,
        "journal": "JOURNAL_PLACEHOLDER",
        "manuscript_version": "v1",
        "reviewer_level": "L3",
        "summary": "This manuscript studies a stable method with temperature compensation.",
        "central_claims": [{"id": "C1", "claim": "The method improves the metric.", "support": "partial", "evidence": "Table 2"}],
        "significance_novelty": "The contribution is incremental.",
        "coverage": {
            "whole_paper_read": True,
            "sections": ["Abstract", "Introduction", "Methods", "Results", "Discussion", "Conclusion", "References", "Appendix"],
            "limitations": [],
        },
        "strengths": [{"claim": "The problem is relevant.", "evidence": "Section 1"}],
        "issues": issues,
        "questions": [],
        "acceptance_case": ["The method is simple."],
        "rejection_case": ["The central claim is not fully supported."],
        "recommendation": "Major Revision",
        "recommendation_rationale": "Major evidence gaps remain.",
        "confidence": 4,
        "confidential_to_editor": "",
        "self_check": {
            "all_major_issues_located": True,
            "all_central_claims_assessed": True,
            "acceptance_and_rejection_cases_included": True,
            "no_unverified_citations_claimed": True,
            "no_other_reviews_seen": True,
        },
    }


class EvaluationTests(unittest.TestCase):
    def test_metrics_detect_missed_and_false_positive_issues(self):
        cases = [
            {
                "case_id": "good",
                "expected_issue_keys": ["missing-ablation"],
                "allowed_issue_keys": ["missing-ablation"],
                "review": make_review(["missing-ablation"]),
            },
            {
                "case_id": "missed-fatal",
                "expected_issue_keys": ["invalid-metric"],
                "allowed_issue_keys": ["invalid-metric"],
                "review": make_review([]),
            },
            {
                "case_id": "false-positive",
                "expected_issue_keys": [],
                "allowed_issue_keys": [],
                "review": make_review(["style-preference"]),
            },
        ]
        report = ev.evaluate_cases(cases)
        self.assertEqual(report["summary"]["issue_recall"], 0.5)
        self.assertEqual(report["summary"]["false_positive_rate"], 0.5)
        self.assertEqual(report["summary"]["evidence_completeness_rate"], 1.0)
        self.assertEqual(report["summary"]["valid_review_rate"], 1.0)
        self.assertEqual(report["cases"][1]["metrics"]["matched_expected"], 0)
        self.assertEqual(report["cases"][2]["metrics"]["unexpected"], 1)

    def test_invalid_review_is_reported_not_silently_scored(self):
        review = make_review(["missing-ablation"])
        review.pop("coverage")
        report = ev.evaluate_cases([{
            "case_id": "invalid",
            "expected_issue_keys": ["missing-ablation"],
            "allowed_issue_keys": ["missing-ablation"],
            "review": review,
        }])
        self.assertEqual(report["summary"]["valid_review_rate"], 0.0)
        self.assertTrue(report["cases"][0]["validation_errors"])

    def test_invalid_issue_types_do_not_crash_evaluation(self):
        review = make_review(["missing-ablation"])
        review["issues"][0]["severity"] = []
        report = ev.evaluate_cases([{
            "case_id": "invalid-severity",
            "expected_issue_keys": ["missing-ablation"],
            "allowed_issue_keys": ["missing-ablation"],
            "review": review,
        }])
        self.assertEqual(report["summary"]["valid_review_rate"], 0.0)
        self.assertTrue(report["cases"][0]["validation_errors"])

    def test_evidence_completeness_requires_discovery_trace(self):
        review = make_review(["missing-ablation"])
        review["issues"][0].pop("discovery_trace")
        report = ev.evaluate_cases([{
            "case_id": "missing-discovery",
            "expected_issue_keys": ["missing-ablation"],
            "allowed_issue_keys": ["missing-ablation"],
            "review": review,
        }])
        self.assertEqual(report["cases"][0]["metrics"]["evidence_complete"], 0)
        self.assertTrue(report["cases"][0]["validation_errors"])

    def test_malformed_cases_and_countercheck_do_not_crash_evaluation(self):
        review = make_review(["missing-ablation"])
        review["issues"][0]["countercheck"]["result"] = []
        report = ev.evaluate_cases([
            None,
            {
                "case_id": "bad-labels",
                "expected_issue_keys": 1,
                "allowed_issue_keys": None,
                "review": review,
            },
        ])
        self.assertEqual(report["summary"]["case_count"], 2)
        self.assertEqual(report["summary"]["valid_review_rate"], 0.0)
        self.assertTrue(all(case["validation_errors"] for case in report["cases"]))

    def test_cli_writes_json_and_markdown(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "cases.json"
            source.write_text(json.dumps([{
                "case_id": "good",
                "expected_issue_keys": ["missing-ablation"],
                "allowed_issue_keys": ["missing-ablation"],
                "review": make_review(["missing-ablation"]),
            }], ensure_ascii=False), encoding="utf-8")
            out = root / "evaluation.json"
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                rc = ev.main([str(source), "--out", str(out)])
            self.assertEqual(rc, 0)
            self.assertTrue(out.exists())
            self.assertTrue(out.with_suffix(".md").exists())

    def test_enforce_fails_when_thresholds_are_not_met(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "cases.json"
            source.write_text(json.dumps([{
                "case_id": "missed",
                "expected_issue_keys": ["invalid-metric"],
                "allowed_issue_keys": ["invalid-metric"],
                "review": make_review([]),
            }], ensure_ascii=False), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                rc = ev.main([str(source), "--out", str(root / "evaluation.json"), "--enforce"])
            self.assertEqual(rc, 1)

    def test_enforce_passes_when_thresholds_are_met(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "cases.json"
            source.write_text(json.dumps([{
                "case_id": "good",
                "expected_issue_keys": ["missing-ablation"],
                "allowed_issue_keys": ["missing-ablation"],
                "review": make_review(["missing-ablation"]),
            }], ensure_ascii=False), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                rc = ev.main([str(source), "--out", str(root / "evaluation.json"), "--enforce"])
            self.assertEqual(rc, 0)

    def test_end_to_end_aggregation_and_evaluation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            review_dir = root / "round1"
            review_dir.mkdir()
            reviews = [make_review(["missing-ablation"], f"R{index}") for index in range(1, 4)]
            for index, review in enumerate(reviews, 1):
                (review_dir / f"reviewer{index}.json").write_text(
                    json.dumps(review, ensure_ascii=False), encoding="utf-8"
                )
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                aggregate_rc = ev.ar.main([str(review_dir), "--out", str(root / "aggregation")])
            self.assertEqual(aggregate_rc, 0)
            cases = [{
                "case_id": f"R{index}",
                "expected_issue_keys": ["missing-ablation"],
                "allowed_issue_keys": ["missing-ablation"],
                "review": review,
            } for index, review in enumerate(reviews, 1)]
            source = root / "cases.json"
            source.write_text(json.dumps(cases, ensure_ascii=False), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                evaluation_rc = ev.main([str(source), "--out", str(root / "evaluation.json"), "--enforce"])
            self.assertEqual(evaluation_rc, 0)


if __name__ == "__main__":
    unittest.main()
