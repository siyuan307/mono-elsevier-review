import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import aggregate_reviews as ar  # noqa: E402


def make_issue(issue_id, dimension="statistics", severity="major", claim="Evidence is missing.", evidence="The claim is not supported by the reported results."):
    return {
        "id": issue_id,
        "type": "missing_specification",
        "dimension": dimension,
        "severity": severity,
        "claim": claim,
        "location": {"section": "3.2", "page": 7},
        "context": "The central claim depends on this evidence.",
        "evidence": evidence,
        "affected_claims": ["C1"],
        "requested_action": "Provide the missing evidence or weaken the claim.",
        "confidence": 4,
        "decision_critical": True,
    }


def make_review(reviewer_id, recommendation="Major Revision", summary=None, issues=None, confidence=4):
    return {
        "schema_version": "1.0",
        "reviewer_id": reviewer_id,
        "journal": "JOURNAL_PLACEHOLDER",
        "manuscript_version": "v1",
        "reviewer_level": "L3",
        "summary": summary or f"Reviewer {reviewer_id} summarizes the manuscript in their own words.",
        "central_claims": [
            {
                "id": "C1",
                "claim": "The proposed method improves the target metric.",
                "support": "partial",
                "evidence": "Table 2",
            }
        ],
        "significance_novelty": "The contribution is incremental relative to the nearest cited work.",
        "strengths": [{"claim": "The problem is relevant.", "evidence": "Section 1"}],
        "issues": issues or [],
        "questions": ["Can the authors report the missing ablation?"],
        "acceptance_case": ["The method is simple and the experiments cover the main setting."],
        "rejection_case": ["The central claim is not fully supported."],
        "recommendation": recommendation,
        "recommendation_rationale": "The recommendation follows from the listed issues.",
        "confidence": confidence,
        "confidential_to_editor": "No additional confidential concerns.",
        "self_check": {
            "all_major_issues_located": True,
            "all_central_claims_assessed": True,
            "acceptance_and_rejection_cases_included": True,
            "no_unverified_citations_claimed": True,
            "no_other_reviews_seen": True,
        },
    }


def write_reviews(directory, reviews):
    for review in reviews:
        stem = review["reviewer_id"].lower().lstrip("r")
        path = Path(directory) / f"reviewer{stem}.json"
        path.write_text(json.dumps(review, ensure_ascii=False, indent=2), encoding="utf-8")


def run_aggregate(review_dir, out_dir):
    with contextlib.redirect_stdout(io.StringIO()):
        rc = ar.main([str(review_dir), "--out", str(out_dir), "--journal", "JOURNAL_PLACEHOLDER", "--level", "L3"])
    if rc != 0:
        raise AssertionError(f"aggregate returned {rc}")
    return json.loads((Path(out_dir) / "contradiction_report.json").read_text(encoding="utf-8"))


class AggregateReviewTests(unittest.TestCase):
    def test_agreeing_reviews_do_not_escalate(self):
        with tempfile.TemporaryDirectory() as tmp:
            review_dir = Path(tmp) / "round1"
            review_dir.mkdir()
            write_reviews(
                review_dir,
                [
                    make_review("R1", issues=[make_issue("R1-M1", claim="The ablation study is missing.")]),
                    make_review("R2", issues=[make_issue("R2-M1", dimension="novelty", claim="The nearest related work is not compared.")]),
                    make_review("R3", issues=[make_issue("R3-M1", dimension="clarity", claim="The method figure is not explained.")]),
                ],
            )
            report = run_aggregate(review_dir, Path(tmp) / "aggregation")
            self.assertFalse(report["escalation_required"])
            self.assertEqual(report["conflicts"], [])
            self.assertTrue((Path(tmp) / "aggregation" / "review_matrix.json").exists())

    def test_recommendation_split_requires_r4(self):
        with tempfile.TemporaryDirectory() as tmp:
            review_dir = Path(tmp) / "round1"
            review_dir.mkdir()
            write_reviews(
                review_dir,
                [
                    make_review("R1", recommendation="Reject", issues=[make_issue("R1-M1", severity="fatal", claim="The ablation study is missing.")]),
                    make_review("R2", recommendation="Accept", issues=[]),
                    make_review("R3", recommendation="Minor Revision", issues=[]),
                ],
            )
            report = run_aggregate(review_dir, Path(tmp) / "aggregation")
            self.assertTrue(report["escalation_required"])
            self.assertTrue(any(item["type"] == "recommendation_conflict" for item in report["conflicts"]))
            self.assertTrue(report["r4_focus_questions"])
            brief = (Path(tmp) / "aggregation" / "editor_brief_zh.md").read_text(encoding="utf-8")
            self.assertIn("R_adj 建议问题", brief)
            self.assertIn("决定建议", brief)
            self.assertIn("R_adj required", brief)

    def test_factual_conflict_is_editor_resolved(self):
        with tempfile.TemporaryDirectory() as tmp:
            review_dir = Path(tmp) / "round1"
            review_dir.mkdir()
            write_reviews(
                review_dir,
                [
                    make_review("R1", issues=[make_issue("R1-M1", claim="The ablation study is missing.")]),
                    make_review("R2", issues=[make_issue("R2-M1", claim="The ablation study is present in Table 3.")]),
                    make_review("R3", issues=[]),
                ],
            )
            report = run_aggregate(review_dir, Path(tmp) / "aggregation")
            factual = [item for item in report["conflicts"] if item["type"] == "possible_factual_conflict"]
            self.assertEqual(len(factual), 1)
            self.assertEqual(factual[0]["action"], "editor_resolve")
            self.assertFalse(report["escalation_required"])

    def test_factual_conflict_blocks_fatal_escalation(self):
        with tempfile.TemporaryDirectory() as tmp:
            review_dir = Path(tmp) / "round1"
            review_dir.mkdir()
            write_reviews(
                review_dir,
                [
                    make_review("R1", issues=[make_issue("R1-M1", severity="fatal", claim="The ablation study is missing.")]),
                    make_review("R2", issues=[make_issue("R2-M1", claim="The ablation study is present in Table 3.")]),
                    make_review("R3", issues=[]),
                ],
            )
            report = run_aggregate(review_dir, Path(tmp) / "aggregation")
            self.assertFalse(report["escalation_required"])
            self.assertTrue(any(item["type"] == "possible_factual_conflict" for item in report["conflicts"]))
            self.assertFalse(any(item["type"] == "single_reviewer_fatal" for item in report["conflicts"]))

    def test_identical_reviews_are_flagged(self):
        with tempfile.TemporaryDirectory() as tmp:
            review_dir = Path(tmp) / "round1"
            review_dir.mkdir()
            shared_summary = "This manuscript studies a stable single-frequency fiber laser with temperature compensation."
            shared_issue = make_issue("R-M1", claim="The ablation study is missing.")
            write_reviews(
                review_dir,
                [
                    make_review("R1", summary=shared_summary, issues=[shared_issue]),
                    make_review("R2", summary=shared_summary, issues=[shared_issue]),
                    make_review("R3", summary=shared_summary, issues=[shared_issue]),
                ],
            )
            report = run_aggregate(review_dir, Path(tmp) / "aggregation")
            self.assertTrue(report["contamination_flags"])
            self.assertTrue(any("R1" in flag["reviewers"] for flag in report["contamination_flags"]))

    def test_decision_hint_prefers_majority_and_rare_accept(self):
        cases = [
            (["Accept", "Accept", "Accept"], "Accept"),
            (["Accept", "Accept", "Minor Revision"], "Minor Revision"),
            (["Major Revision", "Minor Revision", "Minor Revision"], "Major Revision"),
            (["Reject", "Reject", "Major Revision"], "Reject"),
            (["Accept", "Major Revision", "Minor Revision"], "R_adj required"),
            (["Accept"] * 5, "Accept"),
            (["Accept", "Accept", "Accept", "Minor Revision", "Minor Revision"], "Minor Revision"),
            (["Reject", "Reject", "Reject", "Minor Revision", "Minor Revision"], "Reject"),
            (["Reject", "Reject", "Minor Revision", "Minor Revision", "Minor Revision"], "Minor Revision"),
            (["Major Revision", "Minor Revision", "Minor Revision", "Minor Revision", "Minor Revision"], "Major Revision"),
            (["Accept", "Accept", "Reject", "Reject", "Minor Revision"], "R_adj required"),
        ]
        for recommendations, expected in cases:
            with self.subTest(recommendations=recommendations):
                with tempfile.TemporaryDirectory() as tmp:
                    review_dir = Path(tmp) / "round1"
                    review_dir.mkdir()
                    write_reviews(
                        review_dir,
                        [
                            make_review(f"R{index}", recommendation=recommendation, issues=[])
                            for index, recommendation in enumerate(recommendations, 1)
                        ],
                    )
                    report = run_aggregate(review_dir, Path(tmp) / "aggregation")
                    self.assertEqual(report["decision_hint"]["recommended"], expected)

    def test_bundle_files_are_ignored_by_aggregation(self):
        with tempfile.TemporaryDirectory() as tmp:
            review_dir = Path(tmp) / "round1"
            review_dir.mkdir()
            write_reviews(review_dir, [make_review("R1")])
            (review_dir / "reviewer1_bundle.json").write_text(
                json.dumps({"reviewer_id": "R1", "comments": [{"en": "x", "zh": "y"}]}, ensure_ascii=False),
                encoding="utf-8",
            )
            reviews = ar.load_reviews(review_dir)
            self.assertEqual([r["reviewer_id"] for r in reviews], ["R1"])

    def test_missing_required_field_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            review_dir = Path(tmp) / "round1"
            review_dir.mkdir()
            broken = make_review("R1")
            broken.pop("summary")
            write_reviews(review_dir, [broken])
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                rc = ar.main([str(review_dir), "--out", str(Path(tmp) / "aggregation")])
            self.assertEqual(rc, 2)


if __name__ == "__main__":
    unittest.main()
