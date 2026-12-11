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


def render_bundle(bundle_path=FIX, lang="both"):
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "独立审稿"
        with contextlib.redirect_stdout(io.StringIO()):
            rc = rr.main([str(bundle_path), "--out-dir", str(out), "--lang", lang])
        if rc != 0:
            raise AssertionError(f"renderer returned {rc}")
        md_dir = out / "md格式"
        word_dir = out / "word格式"
        decision_md = {
            path.name: path.read_text(encoding="utf-8")
            for path in md_dir.glob("decision_email*.md")
        }
        reviewer_md = {
            path.name: path.read_text(encoding="utf-8")
            for path in md_dir.glob("reviewer_*.md")
        }
        decision_docx = {
            path.name: docx_text(path)
            for path in word_dir.glob("decision_email*.docx")
        }
        reviewer_docx = {
            path.name: docx_text(path)
            for path in word_dir.glob("reviewer_*.docx")
        }
        return {
            "files": sorted(path.name for path in md_dir.iterdir() if path.is_file()),
            "word_files": sorted(path.name for path in word_dir.iterdir() if path.is_file()),
            "decision_md": decision_md,
            "reviewer_md": reviewer_md,
            "decision_docx": decision_docx,
            "reviewer_docx": reviewer_docx,
        }


class RenderReviewDocsTests(unittest.TestCase):
    def test_reviewer_report_includes_discovery_trace_and_format_folders(self):
        data = json.loads(FIX.read_text(encoding="utf-8"))
        data["language"] = "zh"
        data["reviewers"][0]["comments"][0] = {
            "text": {
                "en": "Equation 3 uses an inconsistent denominator.",
                "zh": "公式 3 的分母定义不一致。",
            },
            "discovery": {
                "en": "I first located the claim in Section 3.1, recomputed Equation 3 from the stated definitions, and found that the denominator changes between the first and second lines. I then checked Appendix A for an alternative definition; none was provided.",
                "zh": "我先在第 3.1 节定位相关主张，再按文中定义重算公式 3，发现第一行与第二行的分母发生变化；随后检查附录 A 是否给出替代定义，但没有找到。",
            },
            "severity": "major",
            "location": {"section": "3.1", "equation": "3"},
            "confidence": 5,
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bundle_path = root / "bundle.json"
            bundle_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            out = root / "独立审稿"
            with contextlib.redirect_stdout(io.StringIO()):
                rc = rr.main([str(bundle_path), "--out-dir", str(out), "--lang", "auto"])
            self.assertEqual(rc, 0)
            md_files = {p.name for p in (out / "md格式").iterdir()}
            word_files = {p.name for p in (out / "word格式").iterdir()}
            self.assertEqual(md_files, {"decision_email.md", "reviewer_1.md", "reviewer_3.md"})
            self.assertEqual(word_files, {"decision_email.docx", "reviewer_1.docx", "reviewer_3.docx"})
            report = (out / "md格式" / "reviewer_1.md").read_text(encoding="utf-8")
            self.assertIn("发现来源", report)
            self.assertIn("按文中定义重算公式 3", report)
            self.assertIn("公式 3 的分母定义不一致", report)
            word_report = docx_text(out / "word格式" / "reviewer_1.docx")
            self.assertIn("发现来源", word_report)
            self.assertIn("按文中定义重算公式 3", word_report)

    def test_renders_decision_email_markdown_and_docx(self):
        result = render_bundle()
        self.assertIn("decision_email_en.md", result["files"])
        self.assertIn("decision_email_zh.md", result["files"])
        self.assertIn("decision_email_en.docx", result["word_files"])
        self.assertIn("decision_email_zh.docx", result["word_files"])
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
            result = render_bundle(bundle_path, lang="zh")
        self.assertIn("中文投稿标题", result["decision_md"]["decision_email.md"])
        self.assertIn("中文投稿标题", result["decision_docx"]["decision_email.docx"])
        self.assertNotIn("decision_email_en.md", result["files"])

    def test_additional_notes_are_merged_into_reviewer_report(self):
        data = json.loads(FIX.read_text(encoding="utf-8"))
        data["reviewers"][0]["additional_notes"] = [
            {
                "text": {"en": "MINOR NOTE EN", "zh": "MINOR NOTE ZH"},
                "discovery": {"en": "Found by checking the caption.", "zh": "通过检查图注发现。"},
                "severity": "minor",
                "location": {"figure": "2"},
                "confidence": 3,
            }
        ]
        with tempfile.TemporaryDirectory() as tmp:
            bundle_path = Path(tmp) / "bundle.json"
            bundle_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            result = render_bundle(bundle_path)
        self.assertFalse(any("additional_notes" in name for name in result["files"]))
        self.assertFalse(any("additional_notes" in name for name in result["word_files"]))
        self.assertNotIn("MINOR NOTE EN", result["decision_md"]["decision_email_en.md"])
        self.assertNotIn("MINOR NOTE ZH", result["decision_md"]["decision_email_zh.md"])
        self.assertIn("MINOR NOTE EN", result["reviewer_md"]["reviewer_1_en.md"])
        self.assertIn("MINOR NOTE ZH", result["reviewer_md"]["reviewer_1_zh.md"])
        self.assertIn("Found by checking the caption.", result["reviewer_md"]["reviewer_1_en.md"])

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
        self.assertIn("reviewer_1_en.md", result["reviewer_md"])
        self.assertIn("reviewer_1_zh.md", result["reviewer_md"])
        self.assertIn("reviewer_3_en.md", result["reviewer_md"])
        self.assertIn("reviewer_3_zh.md", result["reviewer_md"])
        self.assertIn("reviewer_1_en.docx", result["reviewer_docx"])
        self.assertIn("reviewer_3_en.docx", result["reviewer_docx"])
        en1 = result["reviewer_md"]["reviewer_1_en.md"]
        zh3 = result["reviewer_md"]["reviewer_3_zh.md"]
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

    def test_rerun_removes_stale_language_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "独立审稿"
            with contextlib.redirect_stdout(io.StringIO()):
                first = rr.main([str(FIX), "--out-dir", str(out), "--lang", "both"])
                second = rr.main([str(FIX), "--out-dir", str(out), "--lang", "zh"])
            self.assertEqual(first, 0)
            self.assertEqual(second, 0)
            self.assertEqual(
                {p.name for p in (out / "md格式").iterdir()},
                {"decision_email.md", "reviewer_1.md", "reviewer_3.md"},
            )
            self.assertEqual(
                {p.name for p in (out / "word格式").iterdir()},
                {"decision_email.docx", "reviewer_1.docx", "reviewer_3.docx"},
            )

    def test_auto_language_defaults_to_english_without_language_field(self):
        data = json.loads(FIX.read_text(encoding="utf-8"))
        data["title_zh"] = "中文标题"
        data.pop("language", None)
        with tempfile.TemporaryDirectory() as tmp:
            bundle_path = Path(tmp) / "bundle.json"
            bundle_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            result = render_bundle(bundle_path, lang="auto")
        self.assertIn("decision_email.md", result["files"])
        self.assertIn("Manuscript Title", result["decision_md"]["decision_email.md"])

    def test_invalid_bundle_types_return_validation_error(self):
        cases = [
            [],
            {**json.loads(FIX.read_text(encoding="utf-8")), "language": "fr"},
            {**json.loads(FIX.read_text(encoding="utf-8")), "reviewers": [{"reviewer_id": [], "comments": []}]},
        ]
        for data in cases:
            with self.subTest(data_type=type(data).__name__), tempfile.TemporaryDirectory() as tmp:
                bad = Path(tmp) / "bad.json"
                bad.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
                with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
                    rc = rr.main([str(bad), "--out-dir", str(Path(tmp) / "out"), "--lang", "zh"])
                self.assertEqual(rc, 2)

    def test_duplicate_output_stems_are_rejected(self):
        data = json.loads(FIX.read_text(encoding="utf-8"))
        data["reviewers"][1]["record_number"] = 1
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.json"
            bad.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
                rc = rr.main([str(bad), "--out-dir", str(Path(tmp) / "out"), "--lang", "zh"])
            self.assertEqual(rc, 2)

    def test_reviewer_with_no_major_comments_is_valid(self):
        data = json.loads(FIX.read_text(encoding="utf-8"))
        data["reviewers"][0]["comments"] = []
        data["reviewers"][0]["additional_notes"] = [{
            "text": {"en": "Minor note", "zh": "小问题"},
            "discovery": {"en": "Found in the caption.", "zh": "在图注中发现。"},
            "severity": "minor",
            "location": {"figure": "1"},
            "confidence": 3,
        }]
        with tempfile.TemporaryDirectory() as tmp:
            bundle_path = Path(tmp) / "bundle.json"
            bundle_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            result = render_bundle(bundle_path, lang="zh")
        self.assertIn("小问题", result["reviewer_md"]["reviewer_1.md"])

    def test_defensive_style_blocks_rendering(self):
        data = json.loads(FIX.read_text(encoding="utf-8"))
        data["editor_summary"]["en"] = "I hope this helps. The paper is interesting."
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.json"
            bad.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
                rc = rr.main([str(bad), "--out-dir", str(Path(tmp) / "out"), "--lang", "en"])
            self.assertEqual(rc, 2)

    def test_missing_discovery_trace_is_rejected(self):
        data = json.loads(FIX.read_text(encoding="utf-8"))
        data["reviewers"][0]["comments"][0].pop("discovery")
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.json"
            bad.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
                rc = rr.main([str(bad), "--out-dir", str(Path(tmp) / "out"), "--lang", "zh"])
            self.assertEqual(rc, 2)

    def test_missing_chinese_translation_is_rejected(self):
        data = json.loads(FIX.read_text(encoding="utf-8"))
        data["editor_summary"]["zh"] = ""
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.json"
            bad.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
                rc = rr.main([str(bad), "--out-dir", str(Path(tmp) / "out"), "--lang", "zh"])
            self.assertEqual(rc, 2)

    def test_markdown_only_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "独立审稿"
            with contextlib.redirect_stdout(io.StringIO()):
                rc = rr.main([str(FIX), "--out-dir", str(out), "--lang", "en", "--no-docx"])
            self.assertEqual(rc, 0)
            self.assertTrue((out / "md格式" / "decision_email.md").exists())
            self.assertFalse((out / "word格式").exists())


if __name__ == "__main__":
    unittest.main()
