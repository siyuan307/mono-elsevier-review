import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

from docx import Document

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import render_review_docs as rr  # noqa: E402

FIX = ROOT / "tests" / "fixtures" / "review_bundle.json"


def docx_text(path):
    document = Document(str(path))
    return "\n".join(paragraph.text for paragraph in document.paragraphs)


def render_bundle(bundle_path=FIX):
    with tempfile.TemporaryDirectory() as tmp:
        decision_out = Path(tmp) / "decision"
        reviewer_out = Path(tmp) / "reviewers"
        with contextlib.redirect_stdout(io.StringIO()):
            rc = rr.main(
                [
                    str(bundle_path),
                    "--decision-out", str(decision_out),
                    "--reviewer-out", str(reviewer_out),
                ]
            )
        if rc != 0:
            raise AssertionError(f"renderer returned {rc}")
        decision_md = {
            path.name: path.read_text(encoding="utf-8")
            for path in decision_out.glob("*.md")
        }
        reviewer_md = {
            path.name: path.read_text(encoding="utf-8")
            for path in reviewer_out.glob("*.md")
        }
        decision_docx = {
            path.name: docx_text(path)
            for path in decision_out.glob("*.docx")
        }
        reviewer_docx = {
            path.name: docx_text(path)
            for path in reviewer_out.glob("*.docx")
        }
        return {
            "files": sorted(path.name for path in decision_out.iterdir() if path.is_file()),
            "reviewer_files": sorted(path.name for path in reviewer_out.iterdir() if path.is_file()),
            "decision_md": decision_md,
            "reviewer_md": reviewer_md,
            "decision_docx": decision_docx,
            "reviewer_docx": reviewer_docx,
        }


class RenderReviewDocsTests(unittest.TestCase):
    def test_renders_decision_email_markdown_and_docx(self):
        result = render_bundle()
        self.assertIn("decision_email_en.md", result["files"])
        self.assertIn("decision_email_zh.md", result["files"])
        self.assertIn("decision_email_en.docx", result["files"])
        self.assertIn("decision_email_zh.docx", result["files"])
        en = result["decision_md"]["decision_email_en.md"]
        zh = result["decision_md"]["decision_email_zh.md"]
        self.assertIn("Manuscript Number: SIM-2026-9002", en)
        self.assertIn("Reviewer #1", en)
        self.assertIn("Reviewer #3", en)
        self.assertIn("Associate Editor Metareview", en)
        self.assertIn("稿件编号：SIM-2026-9002", zh)
        self.assertIn("审稿人 #1", zh)
        self.assertIn("审稿人 #3", zh)
        self.assertIn("副主编综合意见", zh)
        self.assertIn("1. The motivation", en)
        self.assertNotIn("1. 1.", en)
        self.assertIn("Major Revision", en)

    def test_chinese_output_prefers_title_zh(self):
        data = json.loads(FIX.read_text(encoding="utf-8"))
        data["title_zh"] = "中文投稿标题"
        with tempfile.TemporaryDirectory() as tmp:
            bundle_path = Path(tmp) / "bundle.json"
            bundle_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            result = render_bundle(bundle_path)
        self.assertIn("中文投稿标题", result["decision_md"]["decision_email_zh.md"])
        self.assertIn("中文投稿标题", result["decision_docx"]["decision_email_zh.docx"])
        self.assertNotIn("中文投稿标题", result["decision_md"]["decision_email_en.md"])

    def test_additional_notes_are_rendered_separately(self):
        data = json.loads(FIX.read_text(encoding="utf-8"))
        data["reviewers"][0]["additional_notes"] = [
            {"en": "MINOR NOTE EN", "zh": "MINOR NOTE ZH"}
        ]
        with tempfile.TemporaryDirectory() as tmp:
            bundle_path = Path(tmp) / "bundle.json"
            bundle_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            result = render_bundle(bundle_path)
        self.assertIn("reviewer1_additional_notes_en.md", result["reviewer_files"])
        self.assertIn("reviewer1_additional_notes_zh.md", result["reviewer_files"])
        self.assertIn("reviewer1_additional_notes_en.docx", result["reviewer_files"])
        self.assertIn("reviewer1_additional_notes_zh.docx", result["reviewer_files"])
        self.assertNotIn("MINOR NOTE EN", result["decision_md"]["decision_email_en.md"])
        self.assertNotIn("MINOR NOTE ZH", result["decision_md"]["decision_email_zh.md"])
        self.assertIn("MINOR NOTE EN", result["reviewer_md"]["reviewer1_additional_notes_en.md"])
        self.assertIn("MINOR NOTE ZH", result["reviewer_md"]["reviewer1_additional_notes_zh.md"])

    def test_reject_and_resubmit_decision_renders(self):
        data = json.loads(FIX.read_text(encoding="utf-8"))
        data["decision"] = "Reject and Resubmit"
        with tempfile.TemporaryDirectory() as tmp:
            bundle_path = Path(tmp) / "bundle.json"
            bundle_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            result = render_bundle(bundle_path)
        self.assertIn("Reject and Resubmit", result["decision_md"]["decision_email_en.md"])
        self.assertIn("拒稿重投", result["decision_md"]["decision_email_zh.md"])

    def test_renders_individual_reviewer_documents(self):
        result = render_bundle()
        self.assertIn("reviewer1_en.md", result["reviewer_files"])
        self.assertIn("reviewer1_zh.md", result["reviewer_files"])
        self.assertIn("reviewer3_en.md", result["reviewer_files"])
        self.assertIn("reviewer3_zh.md", result["reviewer_files"])
        self.assertIn("reviewer1_en.docx", result["reviewer_files"])
        self.assertIn("reviewer3_en.docx", result["reviewer_files"])
        en1 = result["reviewer_md"]["reviewer1_en.md"]
        zh3 = result["reviewer_md"]["reviewer3_zh.md"]
        self.assertIn("Reviewer Report #1", en1)
        self.assertIn("This paper proposes a mock method", en1)
        self.assertIn("审稿人报告 #3", zh3)
        self.assertIn("写作和图件质量需要改进", zh3)

    def test_docx_contains_sections(self):
        result = render_bundle()
        en_text = result["decision_docx"]["decision_email_en.docx"]
        zh_text = result["decision_docx"]["decision_email_zh.docx"]
        self.assertIn("Reviewer #1", en_text)
        self.assertIn("Reviewer #3", en_text)
        self.assertIn("审稿人 #1", zh_text)
        self.assertIn("审稿人 #3", zh_text)

    def test_missing_chinese_translation_is_rejected(self):
        data = json.loads(FIX.read_text(encoding="utf-8"))
        data["editor_summary"]["zh"] = ""
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.json"
            bad.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
                rc = rr.main([str(bad), "--decision-out", str(Path(tmp) / "out")])
            self.assertEqual(rc, 2)

    def test_markdown_only_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            decision_out = Path(tmp) / "decision"
            with contextlib.redirect_stdout(io.StringIO()):
                rc = rr.main(
                    [
                        str(FIX),
                        "--decision-out", str(decision_out),
                        "--no-docx",
                    ]
                )
            self.assertEqual(rc, 0)
            self.assertTrue((decision_out / "decision_email_en.md").exists())
            self.assertFalse((decision_out / "decision_email_en.docx").exists())


if __name__ == "__main__":
    unittest.main()
