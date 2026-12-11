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
        "issue_key": issue_id.lower().replace("_", "-"),
        "type": "missing_specification",
        "dimension": dimension,
        "severity": severity,
        "claim": claim,
        "location": {"section": "3.2", "page": 7},
        "context": "The central claim depends on this evidence.",
        "evidence": evidence,
        "countercheck": {
            "strongest_counterevidence": "The appendix and table captions were checked for a direct answer.",
            "location": {"section": "Appendix"},
            "result": "confirmed",
            "notes": "No supplied passage resolves the missing evidence.",
        },
        "discovery_trace": {
            "method": "cross-check",
            "checked_materials": ["Section 3.2", "Table 2", "Appendix"],
            "observation": "The required comparison is absent from the reported results.",
            "conclusion": "The central claim remains unsupported after checking the strongest available evidence.",
        },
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
        "coverage": {
            "whole_paper_read": True,
            "sections": [
                "Abstract", "Introduction", "Methods", "Results",
                "Discussion", "Conclusion", "References", "Appendix",
            ],
            "limitations": [],
        },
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


def run_aggregate(review_dir, out_dir, audit_path=None, expected_rc=0):
    args = [str(review_dir), "--out", str(out_dir), "--journal", "JOURNAL_PLACEHOLDER", "--level", "L3"]
    if audit_path is not None:
        args.extend(["--audit", str(audit_path)])
    with contextlib.redirect_stdout(io.StringIO()):
        rc = ar.main(args)
    if rc != expected_rc:
        raise AssertionError(f"aggregate returned {rc}, expected {expected_rc}")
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
            missing = make_issue("R1-M1", claim="The ablation study is missing.")
            present = make_issue("R2-M1", claim="The ablation study is present in Table 3.")
            missing["issue_key"] = present["issue_key"] = "missing-ablation"
            write_reviews(
                review_dir,
                [
                    make_review("R1", issues=[missing]),
                    make_review("R2", issues=[present]),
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
            missing = make_issue("R1-M1", severity="fatal", claim="The ablation study is missing.")
            present = make_issue("R2-M1", claim="The ablation study is present in Table 3.")
            missing["issue_key"] = present["issue_key"] = "missing-ablation"
            write_reviews(
                review_dir,
                [
                    make_review("R1", issues=[missing]),
                    make_review("R2", issues=[present]),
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

    def test_aggregation_requires_minimum_completed_reviews(self):
        cases = [("L3", 2), ("L5", 4)]
        for level, count in cases:
            with self.subTest(level=level, count=count), tempfile.TemporaryDirectory() as tmp:
                review_dir = Path(tmp) / "round1"
                review_dir.mkdir()
                reviews = [make_review(f"R{index}") for index in range(1, count + 1)]
                for review in reviews:
                    review["reviewer_level"] = level
                write_reviews(review_dir, reviews)
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    rc = ar.main([str(review_dir), "--out", str(Path(tmp) / "aggregation")])
                self.assertEqual(rc, 2)

    def test_aggregation_rejects_mixed_pool_metadata(self):
        cases = [
            ("reviewer_level", "L4"),
            ("manuscript_version", "v2"),
            ("journal", "OTHER_JOURNAL"),
        ]
        for field, value in cases:
            with self.subTest(field=field), tempfile.TemporaryDirectory() as tmp:
                review_dir = Path(tmp) / "round1"
                review_dir.mkdir()
                reviews = [make_review(f"R{index}") for index in range(1, 4)]
                reviews[1][field] = value
                write_reviews(review_dir, reviews)
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    rc = ar.main([str(review_dir), "--out", str(Path(tmp) / "aggregation")])
                self.assertEqual(rc, 2)

    def test_validator_covers_every_schema_required_field(self):
        schema = json.loads((ROOT / "assets" / "reviewer-output.schema.json").read_text(encoding="utf-8"))
        for field in schema["required"]:
            with self.subTest(field=field):
                review = make_review("R1")
                review.pop(field)
                errors = ar.validate_review(review, "reviewer1.json")
                self.assertTrue(any(f"missing field {field}" in error for error in errors))

    def test_validator_rejects_invalid_contract_types(self):
        review = make_review("R1")
        review["reviewer_level"] = "L9"
        review["strengths"] = {}
        review["questions"] = "none"
        errors = ar.validate_review(review, "reviewer1.json")
        self.assertTrue(any("reviewer_level" in error for error in errors))
        self.assertTrue(any("strengths" in error for error in errors))
        self.assertTrue(any("questions" in error for error in errors))

    def test_validator_checks_nested_contract_types(self):
        review = make_review("R1", issues=[make_issue("R1-M1")])
        review["central_claims"] = [123]
        review["strengths"] = [{"claim": "Relevant", "evidence": 7}]
        review["questions"] = [False]
        review["acceptance_case"] = [None]
        review["rejection_case"] = [{}]
        review["self_check"] = {}
        review["issues"][0]["id"] = 7
        review["issues"][0]["decision_critical"] = "yes"
        review["confidence"] = True
        errors = ar.validate_review(review, "reviewer1.json")
        for field in (
            "central_claims", "strengths", "questions", "acceptance_case",
            "rejection_case", "self_check", "id", "decision_critical", "confidence",
        ):
            with self.subTest(field=field):
                self.assertTrue(any(field in error for error in errors))

    def test_validator_returns_errors_for_unhashable_values(self):
        review = make_review("R1", issues=[make_issue("R1-M1")])
        review["reviewer_level"] = []
        review["recommendation"] = []
        review["issues"][0]["severity"] = []
        review["issues"][0]["dimension"] = {}
        review["issues"][0]["type"] = []
        errors = ar.validate_review(review, "reviewer1.json")
        self.assertTrue(errors)
        self.assertTrue(ar.validate_review([], "reviewer1.json"))

    def test_validator_checks_location_and_limitation_types(self):
        review = make_review("R1", issues=[make_issue("R1-M1")])
        review["issues"][0]["location"]["section"] = []
        review["issues"][0]["countercheck"]["location"]["section"] = {}
        review["coverage"]["limitations"] = [False]
        errors = ar.validate_review(review, "reviewer1.json")
        self.assertTrue(any("location.section" in error for error in errors))
        self.assertTrue(any("countercheck.location.section" in error for error in errors))
        self.assertTrue(any("limitations" in error for error in errors))

    def test_full_coverage_ledger_is_required(self):
        broken = make_review("R1")
        broken.pop("coverage")
        errors = ar.validate_review(broken, "reviewer1.json")
        self.assertTrue(any("coverage" in error for error in errors))

    def test_major_issue_requires_countercheck(self):
        issue = make_issue("R1-M1")
        issue.pop("countercheck")
        review = make_review("R1", issues=[issue])
        errors = ar.validate_review(review, "reviewer1.json")
        self.assertTrue(any("countercheck" in error for error in errors))

    def test_major_issue_requires_discovery_trace(self):
        issue = make_issue("R1-M1")
        issue.pop("discovery_trace")
        review = make_review("R1", issues=[issue])
        errors = ar.validate_review(review, "reviewer1.json")
        self.assertTrue(any("discovery_trace" in error for error in errors))

    def test_issue_key_is_required_and_unique(self):
        issue = make_issue("R1-M1")
        issue.pop("issue_key")
        review = make_review("R1", issues=[issue])
        errors = ar.validate_review(review, "reviewer1.json")
        self.assertTrue(any("issue_key" in error for error in errors))

        duplicate = make_issue("R1-M2")
        duplicate["issue_key"] = "r1-m1"
        review = make_review("R1", issues=[make_issue("R1-M1"), duplicate])
        errors = ar.validate_review(review, "reviewer1.json")
        self.assertTrue(any("duplicate issue_key" in error for error in errors))

    def test_same_issue_key_clusters_despite_different_wording(self):
        left = make_issue("R1-M1", claim="The ablation is absent.", evidence="Table 2 lacks the component removal.")
        right = make_issue("R2-M1", claim="No component-wise comparison is supplied.", evidence="The results omit the required decomposition.")
        left["issue_key"] = right["issue_key"] = "missing-ablation"
        clusters = ar.cluster_issues([make_review("R1", issues=[left]), make_review("R2", issues=[right])])
        self.assertEqual(len(clusters), 1)
        self.assertEqual(len(clusters[0]["issues"]), 2)

    def test_different_issue_keys_do_not_merge_by_identical_wording(self):
        left = make_issue("R1-M1", claim="The ablation is absent.", evidence="Table 2 lacks the component removal.")
        right = make_issue("R2-M1", claim="The ablation is absent.", evidence="Table 2 lacks the component removal.")
        left["issue_key"] = "missing-ablation"
        right["issue_key"] = "missing-baseline"
        clusters = ar.cluster_issues([make_review("R1", issues=[left]), make_review("R2", issues=[right])])
        self.assertEqual(len(clusters), 2)

    def test_issue_evidence_must_be_non_empty(self):
        issue = make_issue("R1-M1", evidence="   ")
        review = make_review("R1", issues=[issue])
        errors = ar.validate_review(review, "reviewer1.json")
        self.assertTrue(any("evidence must be non-empty" in error for error in errors))

    def test_major_issue_count_is_capped(self):
        issues = [make_issue(f"R1-M{index}") for index in range(1, 18)]
        review = make_review("R1", issues=issues)
        errors = ar.validate_review(review, "reviewer1.json")
        self.assertTrue(any("at most 16" in error for error in errors))

    def test_blocking_audit_is_included_in_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            review_dir = Path(tmp) / "round1"
            review_dir.mkdir()
            write_reviews(review_dir, [make_review(f"R{index}", issues=[make_issue(f"R{index}-M1")]) for index in range(1, 4)])
            audit_path = ROOT / "tests" / "fixtures" / "forensic_audit.json"
            report = run_aggregate(review_dir, Path(tmp) / "aggregation", audit_path=audit_path, expected_rc=3)
            self.assertTrue(report["forensic_audit"]["blocking"])
            self.assertTrue(report["decision_blocked"])
            self.assertEqual(report["forensic_audit"]["findings"][0]["audit_id"], "AUD-01")
            self.assertEqual(report["decision_hint"]["recommended"], "Editor audit review required")

    def test_journal_override_cannot_bypass_audit_binding(self):
        with tempfile.TemporaryDirectory() as tmp:
            review_dir = Path(tmp) / "round1"
            review_dir.mkdir()
            write_reviews(review_dir, [make_review(f"R{index}") for index in range(1, 4)])
            audit = json.loads((ROOT / "tests" / "fixtures" / "forensic_audit.json").read_text(encoding="utf-8"))
            audit["journal"] = "WRONG_JOURNAL"
            audit_path = Path(tmp) / "forensic_audit.json"
            audit_path.write_text(json.dumps(audit, ensure_ascii=False), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                rc = ar.main([
                    str(review_dir), "--out", str(Path(tmp) / "aggregation"),
                    "--journal", "WRONG_JOURNAL", "--level", "L3",
                    "--audit", str(audit_path),
                ])
            self.assertEqual(rc, 2)

    def test_audit_must_match_review_binding(self):
        base_audit = json.loads((ROOT / "tests" / "fixtures" / "forensic_audit.json").read_text(encoding="utf-8"))
        cases = [
            ("round", "round2"),
            ("manuscript_version", "v2"),
            ("journal", "OTHER_JOURNAL"),
        ]
        for field, value in cases:
            with self.subTest(field=field), tempfile.TemporaryDirectory() as tmp:
                review_dir = Path(tmp) / "round1"
                review_dir.mkdir()
                write_reviews(review_dir, [make_review(f"R{index}") for index in range(1, 4)])
                audit = dict(base_audit)
                audit[field] = value
                audit_path = Path(tmp) / "forensic_audit.json"
                audit_path.write_text(json.dumps(audit, ensure_ascii=False), encoding="utf-8")
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    rc = ar.main([
                        str(review_dir), "--out", str(Path(tmp) / "aggregation"),
                        "--journal", "JOURNAL_PLACEHOLDER", "--level", "L3",
                        "--audit", str(audit_path),
                    ])
                self.assertEqual(rc, 2)


if __name__ == "__main__":
    unittest.main()
