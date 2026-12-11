import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import forensic_audit as fa  # noqa: E402


def make_audit():
    return {
        "schema_version": "1.0",
        "journal": "JOURNAL_PLACEHOLDER",
        "round": "round1",
        "manuscript_version": "v1",
        "reviewer_reports_frozen": True,
        "coverage": [
            {"layer": "arithmetic", "status": "finding", "notes": "One total was recomputed."},
            {"layer": "metric_bounds", "status": "passed", "notes": "All reported metrics are in bounds."},
            {"layer": "prose_table_figure", "status": "finding", "notes": "One ranking claim was compared with Table 3."},
            {"layer": "aggregation_unit", "status": "not_assessable", "notes": "Raw unit-level data were not supplied."},
            {"layer": "provenance_leakage", "status": "passed", "notes": "No leakage was identified from the supplied split description."},
            {"layer": "dispersion_sensitivity", "status": "passed", "notes": "No dispersion anomaly was identified."},
            {"layer": "reproducibility", "status": "not_assessable", "notes": "Code and run artifacts were not supplied."},
        ],
        "findings": [
            {
                "audit_id": "AUD-01",
                "layer": "arithmetic",
                "status": "confirmed_internal_error",
                "blocking": True,
                "location": "Table 3; Results 4.1",
                "claim_pointer": "Method A is best at every threshold.",
                "evidence_pointer": "Table 3, thresholds 0.6 and 0.7",
                "check": "Recomputed the rank order at all reported thresholds.",
                "result": "Method B is lower than Method A at two thresholds.",
                "impact": "The narrative ranking claim contradicts the table.",
                "resolution_test": "Correct the ranking statement and recheck downstream interpretations.",
                "reviewer_overlap": [],
            },
            {
                "audit_id": "AUD-02",
                "layer": "prose_table_figure",
                "status": "confirmed_internal_error",
                "blocking": False,
                "location": "Abstract; Table 3",
                "claim_pointer": "The method is best on every dataset.",
                "evidence_pointer": "Abstract sentence 2; Table 3 final column",
                "check": "Compared the abstract ranking with the table values.",
                "result": "The table shows a different ordering on one dataset.",
                "impact": "The abstract overstates the result.",
                "resolution_test": "Correct the abstract ranking and recheck the conclusion.",
                "reviewer_overlap": [],
            }
        ],
        "limitations": ["Raw data were not supplied."],
    }


class ForensicAuditTests(unittest.TestCase):
    def test_audit_requires_frozen_reviews_and_complete_coverage(self):
        audit = make_audit()
        audit["reviewer_reports_frozen"] = False
        audit["coverage"] = audit["coverage"][:1]
        errors = fa.validate_audit(audit)
        self.assertTrue(any("reviewer_reports_frozen" in error for error in errors))
        self.assertTrue(any("coverage" in error for error in errors))

    def test_audit_renders_findings_separately_from_reviewer_consensus(self):
        audit = make_audit()
        errors = fa.validate_audit(audit)
        self.assertEqual(errors, [])
        rendered = fa.render_markdown(audit)
        self.assertIn("编辑审计发现", rendered)
        self.assertIn("审稿人共识", rendered)
        self.assertIn("AUD-01", rendered)
        self.assertIn("不是审稿人共识", rendered)

    def test_finding_coverage_requires_matching_finding(self):
        audit = make_audit()
        audit["findings"] = []
        errors = fa.validate_audit(audit)
        self.assertTrue(any("finding" in error and "arithmetic" in error for error in errors))

    def test_not_assessable_requires_limitation(self):
        audit = make_audit()
        audit["limitations"] = []
        errors = fa.validate_audit(audit)
        self.assertTrue(any("not_assessable" in error and "limitations" in error for error in errors))

    def test_finding_layer_must_match_coverage_status(self):
        audit = make_audit()
        audit["findings"][0]["layer"] = "metric_bounds"
        errors = fa.validate_audit(audit)
        self.assertTrue(any("metric_bounds" in error and "finding" in error for error in errors))

    def test_not_assessable_finding_requires_limitation(self):
        audit = make_audit()
        audit["findings"][0]["status"] = "not_assessable"
        audit["limitations"] = []
        for item in audit["coverage"]:
            if item["status"] == "not_assessable":
                item["status"] = "passed"
        errors = fa.validate_audit(audit)
        self.assertTrue(any("not_assessable" in error and "limitations" in error for error in errors))

    def test_validator_returns_errors_for_unhashable_values(self):
        audit = make_audit()
        audit["coverage"][0]["layer"] = []
        audit["coverage"][0]["status"] = []
        audit["findings"][0]["layer"] = []
        audit["findings"][0]["status"] = []
        errors = fa.validate_audit(audit)
        self.assertTrue(errors)

    def test_top_level_strings_and_limitations_are_validated(self):
        audit = make_audit()
        audit["journal"] = []
        audit["limitations"] = ["   "]
        errors = fa.validate_audit(audit)
        self.assertTrue(any("journal" in error for error in errors))
        self.assertTrue(any("limitations" in error for error in errors))

    def test_cli_writes_json_and_markdown(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "forensic_audit.json"
            source.write_text(json.dumps(make_audit(), ensure_ascii=False), encoding="utf-8")
            out_dir = root / "aggregation"
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                rc = fa.main([str(source), "--out-dir", str(out_dir)])
            self.assertEqual(rc, 0)
            self.assertTrue((out_dir / "forensic_audit.json").exists())
            self.assertTrue((out_dir / "forensic_audit_zh.md").exists())


if __name__ == "__main__":
    unittest.main()
