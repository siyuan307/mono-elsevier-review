import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import preflight_desk as pf  # noqa: E402

FIX = ROOT / "tests" / "fixtures"


def report_for(name, pack=None, blind=False, highlights=None):
    doc = pf.load_doc(FIX / name)
    findings = pf.run_checks(doc, pack or {}, blind, highlights)
    return pf.build_report(doc, findings, pack or {}, blind, highlights)


class PreflightTests(unittest.TestCase):
    def test_markdown_without_pack_is_conditional_not_fail(self):
        report = report_for("sample.md")
        self.assertEqual(report["preflight_status"], "CONDITIONAL")
        checks = {f["check"] for f in report["findings"] if f["severity"] == "FAIL"}
        self.assertNotIn("STMT", checks)
        self.assertIn("LEFTOVER", {f["check"] for f in report["findings"]})

    def test_pack_statement_requirements_are_advisory_not_fail(self):
        pack = json.loads((FIX / "pack.json").read_text(encoding="utf-8"))
        report = report_for("sample.md", pack)
        fail_checks = {f["check"] for f in report["findings"] if f["severity"] == "FAIL"}
        self.assertNotIn("STMT", fail_checks)
        self.assertIn("DOC-ABSTRACT", fail_checks)
        self.assertIn("DOC-REFERENCES", fail_checks)

    def test_tex_unresolved_citation(self):
        report = report_for("sample.tex")
        unresolved = [f for f in report["findings"] if f["check"] == "REF-UNRESOLVED"]
        self.assertEqual(len(unresolved), 1)
        self.assertEqual(unresolved[0]["severity"], "FAIL")
        self.assertIn("missing", unresolved[0]["message"])

    def test_journal_specific_format_checks(self):
        pack = json.loads((FIX / "format_pack.json").read_text(encoding="utf-8"))
        report = report_for("sample.md", pack, blind=True)
        fail_checks = {f["check"] for f in report["findings"] if f["severity"] == "FAIL"}
        for check in ("DOC-TITLE", "DOC-KEYWORDS", "DOC-REFERENCES", "HIGHLIGHTS", "SECTION"):
            self.assertIn(check, fail_checks)
        self.assertNotIn("STMT", fail_checks)
        skip_checks = {f["check"] for f in report["findings"] if f["severity"] == "SKIP"}
        self.assertIn("REF-STYLE", skip_checks)
        self.assertIn("FIG-REQ", skip_checks)
        self.assertIn("SUPP", skip_checks)
        flags = {f["check"] for f in report["findings"] if f["severity"] == "FLAG"}
        self.assertIn("COVER", flags)
        self.assertIn("DOC-ABSTRACT", flags)

    def test_verified_pack_applies_rules(self):
        pack = json.loads((FIX / "verified_pack.json").read_text(encoding="utf-8"))
        self.assertEqual(pack["guide_status"], "verified")
        self.assertEqual(pack["review_model"], "single-blind")
        self.assertEqual(pack["limits"]["abstract_words_max"], 250)
        self.assertEqual(pack["limits"]["keywords_max"], 7)
        self.assertEqual(pack["limits"]["highlights_min"], 3)
        self.assertEqual(pack["limits"]["highlights_chars_max"], 85)
        highlights = pf.load_highlights(FIX / "mock_highlights.md")
        report = report_for("mock_manuscript.md", pack, highlights=highlights)
        self.assertEqual(report["preflight_status"], "CONDITIONAL")
        fail_checks = {f["check"] for f in report["findings"] if f["severity"] == "FAIL"}
        self.assertNotIn("HIGHLIGHTS", fail_checks)
        self.assertNotIn("STMT", fail_checks)
        skip_checks = {f["check"] for f in report["findings"] if f["severity"] == "SKIP"}
        self.assertIn("REF-STYLE", skip_checks)
        self.assertIn("FIG-REQ", skip_checks)

    def test_unverified_guide_status_is_reported(self):
        report = report_for("sample.md", {"guide_status": "unverified"})
        status = [f for f in report["findings"] if f["check"] == "PACK-STATUS"]
        self.assertTrue(status)
        self.assertEqual(status[0]["severity"], "INFO")

    def test_highlights_file_checks(self):
        pack = json.loads((FIX / "format_pack.json").read_text(encoding="utf-8"))
        highlights = pf.load_highlights(FIX / "highlights_short.md")
        report = report_for("sample.md", pack, highlights=highlights)
        hl = [f for f in report["findings"] if f["check"] == "HIGHLIGHTS" and f["severity"] == "FAIL"]
        self.assertTrue(hl)
        self.assertIn("2", hl[0]["message"])
        self.assertEqual(report["stats"]["highlights"], 2)

    def test_blind_mode_flags_author_identity(self):
        report = report_for("sample.tex", blind=True)
        anon = [f for f in report["findings"] if f["check"] == "ANON" and f["severity"] == "FAIL"]
        self.assertGreaterEqual(len(anon), 1)

    def test_pack_journal_mismatch_fails(self):
        proc = subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts" / "preflight_desk.py"),
                str(FIX / "sample.md"),
                "--pack",
                str(FIX / "format_pack.json"),
                "--journal",
                "OTHER_JOURNAL_X",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(proc.returncode, 2)

    def test_pack_journal_match_passes(self):
        proc = subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts" / "preflight_desk.py"),
                str(FIX / "sample.md"),
                "--pack",
                str(FIX / "format_pack.json"),
                "--journal",
                "JOURNAL_PLACEHOLDER",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_cli_json(self):
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "preflight_desk.py"), str(FIX / "sample.md"), "--json"],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertIn("preflight_status", payload)
        self.assertIn("findings", payload)

    def test_numbered_references_merge_continuation_lines(self):
        entries, confidence = pf.parse_reference_entries(
            [
                "[1] First reference starts here",
                "and continues on this line.",
                "[2] Second reference.",
            ]
        )
        self.assertEqual(confidence, "high")
        self.assertEqual(len(entries), 2)
        self.assertIn("continues", entries[0])

    def test_cas_front_matter_handles_heading_and_side_by_side_blocks(self):
        blocks = [
            (39, 52, 484, 91, "A title over two lines\nsecond line", 0, 0),
            (39, 100, 500, 116, "Cong Zhanga, Siyuan Zhaoa and Haiming Lia", 0, 0),
            (39, 127, 330, 148, "aSchool of Engineering, Example University", 0, 0),
            (39, 165, 124, 175, "A R T I C L E I N F O", 0, 0),
            (202, 166, 266, 176, "A B S T R A C T", 0, 0),
            (39, 185, 155, 240, "Keywords:\nInfrared fusion\nDegraded fusion", 0, 0),
            (202, 185, 505, 345, "This is the abstract text.", 0, 0),
        ]
        title, authors, abstract, keywords = pf._pdf_front_matter(blocks)
        self.assertIn("A title", title)
        self.assertIn("Cong Zhanga", authors)
        self.assertEqual(abstract, "This is the abstract text.")
        self.assertEqual(keywords, ["Infrared fusion", "Degraded fusion"])

    def test_highlights_skip_heading_and_report_all_overlong(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "highlights.txt"
            path.write_text(
                "Highlights\n"
                "This highlight is definitely longer than ten characters.\n"
                "This one is also longer than ten characters.\n",
                encoding="utf-8",
            )
            highlights = pf.load_highlights(path)
        self.assertEqual(len(highlights), 2)
        doc = pf.Doc(path=Path("x.md"), fmt="md", text="Body", lines=[pf.Line(1, "Body")])
        pack = {"limits": {"highlights_min": 1, "highlights_max": 5, "highlights_chars_max": 10}}
        findings = pf.run_checks(doc, pack, False, highlights)
        hl = [f for f in findings if f.check == "HIGHLIGHTS" and f.severity == "FAIL"]
        self.assertTrue(hl)
        self.assertIn("2 条", hl[0].message)

    def test_author_consistency_flags_mismatch(self):
        doc = pf.Doc(
            path=Path("x.md"),
            fmt="md",
            text="Body",
            authors_block="Cong Zhanga, Siyuan Zhaoa and Sheng Nib",
            authors="Cong Zhanga, Siyuan Zhaoa and Sheng Nib",
        )
        pkg = pf.Package(credit_names=["Cong Zhang", "Siyuan Zhao", "Mingkai Yue"])
        findings = pf.author_consistency_findings(doc, pkg)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].severity, "FLAG")
        self.assertIn("Mingkai Yue", findings[0].message)
        self.assertIn("Sheng Nib", findings[0].message)

    def test_cover_letter_questions_flag_missing_answers(self):
        text = "We propose a method. This manuscript is original and unpublished."
        questions = [
            "Has your study been compared to the state-of-the-art? Please list 5 key references or justify why not.",
            "Which public datasets are commonly used for your research problem? Which did you use? If none, please explain.",
            "What is the main claim of your paper and its significance to the community?",
            "Have parts of this work been published previously (e.g., conference papers)?",
        ]
        findings = pf.cover_letter_findings(text, questions)
        severities = [f.severity for f in findings]
        self.assertEqual(severities[0], "FLAG")
        self.assertEqual(severities[1], "FLAG")
        self.assertEqual(severities[2], "INFO")
        self.assertEqual(severities[3], "INFO")

    def test_genai_declaration_is_conditional(self):
        doc = pf.Doc(path=Path("x.md"), fmt="md", text="Body without AI mention.", lines=[pf.Line(1, "Body")])
        pack = {"genai_declaration_policy": "Required when generative AI tools were used"}
        findings = pf.run_checks(doc, pack, False)
        ai = [f for f in findings if f.check == "STMT" and "AI" in f.message]
        self.assertTrue(ai)
        self.assertEqual(ai[0].severity, "INFO")

    def test_missing_coi_is_flagged_as_submission_required(self):
        doc = pf.Doc(path=Path("x.md"), fmt="md", text="Body without declarations.", lines=[pf.Line(1, "Body")])
        findings = pf.run_checks(doc, {}, False)
        coi = [f for f in findings if f.check == "STMT" and "利益冲突" in f.message]
        self.assertTrue(coi)
        self.assertEqual(coi[0].severity, "FLAG")
        self.assertIn("正式投稿必须提交", coi[0].message)
        self.assertFalse(any(f.check == "STMT" and f.severity == "FAIL" for f in findings))

    def test_ai_disclosure_without_policy_is_info(self):
        doc = pf.Doc(path=Path("x.md"), fmt="md", text="Body without AI mention.", lines=[pf.Line(1, "Body")])
        findings = pf.run_checks(doc, {}, False)
        ai = [f for f in findings if f.check == "STMT" and "AI" in f.message]
        self.assertTrue(ai)
        self.assertEqual(ai[0].severity, "INFO")

    def test_other_missing_statements_are_recommendations(self):
        doc = pf.Doc(path=Path("x.md"), fmt="md", text="Body without declarations.", lines=[pf.Line(1, "Body")])
        findings = pf.run_checks(doc, {"required_statements": ["funding", "data_availability"]}, False)
        reminders = [f for f in findings if f.check == "STMT" and f.severity == "INFO"]
        self.assertTrue(any("建议" in f.message for f in reminders))
        self.assertFalse(any(f.check == "STMT" and f.severity == "FAIL" for f in findings))

    def test_missing_credit_and_agreement_are_info(self):
        doc = pf.Doc(path=Path("x.md"), fmt="md", text="Body", lines=[pf.Line(1, "Body")])
        pkg = pf.Package(files={"cover_letter": "cover.md"})
        pack = {"submission_file_requirements": {"author_agreement_required": True, "declaration_files": ["COI"]}}
        findings = pf.submission_file_findings(pkg, pack, doc)
        self.assertTrue(any(f.severity == "FLAG" and "declarations" in f.message for f in findings))
        self.assertTrue(any(f.severity == "INFO" and "CRediT" in f.message for f in findings))
        self.assertTrue(any(f.severity == "INFO" and "Author Agreement" in f.message for f in findings))

    def test_pdf_source_format_is_advisory_not_fail(self):
        doc = pf.Doc(path=Path("x.pdf"), fmt="pdf", text="Body", lines=[pf.Line(1, "Body")])
        pack = {"submission_file_requirements": {"pdf_source_allowed": False}}
        findings = pf.submission_file_findings(pf.Package(), pack, doc)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].check, "SOURCE-FORMAT")
        self.assertEqual(findings[0].severity, "INFO")

    def test_section_found_in_separate_declaration_is_info(self):
        doc = pf.Doc(path=Path("x.md"), fmt="md", text="Body without declarations.", lines=[pf.Line(1, "Body")])
        pkg = pf.Package(declarations="Data availability: data are available on request.", files={"declarations": "x"})
        pack = {"required_sections": ["Data availability"]}
        findings = pf.run_checks(doc, pack, False, pkg=pkg)
        section = [f for f in findings if f.check == "SECTION" and "Data availability" in f.message]
        self.assertTrue(section)
        self.assertEqual(section[0].severity, "INFO")


if __name__ == "__main__":
    unittest.main()
