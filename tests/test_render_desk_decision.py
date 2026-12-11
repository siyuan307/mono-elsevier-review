import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import render_desk_decision as rd  # noqa: E402

FIX = ROOT / "tests" / "fixtures"


def render(name, lang="both"):
    with tempfile.TemporaryDirectory() as tmp:
        with contextlib.redirect_stdout(io.StringIO()):
            rc = rd.main([str(FIX / name), "--out-dir", tmp, "--lang", lang, "--no-docx"])
        if rc != 0:
            raise AssertionError(f"renderer returned {rc}")
        return {
            path.name: path.read_text(encoding="utf-8")
            for path in Path(tmp).iterdir()
            if path.is_file() and path.suffix == ".md"
        }


class RenderDeskDecisionTests(unittest.TestCase):
    def test_single_language_decision_outputs_md_and_docx(self):
        data = json.loads((FIX / "desk_decision_send.json").read_text(encoding="utf-8"))
        data["language"] = "zh"
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "decision.json"
            source.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            out = Path(tmp) / "初筛"
            with contextlib.redirect_stdout(io.StringIO()):
                rc = rd.main([str(source), "--out-dir", str(out), "--lang", "auto"])
            self.assertEqual(rc, 0)
            self.assertEqual({p.name for p in out.iterdir()}, {"editor_decision.md", "editor_decision.docx"})
            self.assertIn("正在审稿中", (out / "editor_decision.md").read_text(encoding="utf-8"))

    def test_auto_language_defaults_to_english_without_language_field(self):
        data = json.loads((FIX / "desk_decision_send.json").read_text(encoding="utf-8"))
        data["title_zh"] = "中文标题"
        data.pop("language", None)
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "decision.json"
            source.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            out = Path(tmp) / "初筛"
            with contextlib.redirect_stdout(io.StringIO()):
                rc = rd.main([str(source), "--out-dir", str(out), "--lang", "auto", "--no-docx"])
            self.assertEqual(rc, 0)
            self.assertEqual({p.name for p in out.iterdir()}, {"editor_decision.md"})
            self.assertIn("Manuscript Title", (out / "editor_decision.md").read_text(encoding="utf-8"))

    def test_additional_triggers_are_validated_for_every_decision(self):
        data = json.loads((FIX / "desk_decision_send.json").read_text(encoding="utf-8"))
        data["additional_triggers"] = [{
            "code": "format",
            "finding_zh": "缺少英文说明。",
            "evidence": "Preflight",
            "where": "File",
            "source": "Guide",
            "fixes_zh": ["补充。"],
        }]
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "decision.json"
            source.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                rc = rd.main([str(source), "--out-dir", str(Path(tmp) / "out"), "--lang", "zh"])
            self.assertEqual(rc, 2)

    def test_english_notes_do_not_fall_back_to_chinese(self):
        data = json.loads((FIX / "desk_decision_reject.json").read_text(encoding="utf-8"))
        data["uncertainties_zh"] = ["中文待确认事项"]
        text = rd.render_decision_en(data)
        self.assertIn("Resubmission or transfer advice", text)
        self.assertNotIn("中文待确认事项", text)

    def test_rerun_removes_stale_language_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "初筛"
            with contextlib.redirect_stdout(io.StringIO()):
                first = rd.main([str(FIX / "desk_decision_send.json"), "--out-dir", str(out), "--lang", "both"])
                second = rd.main([str(FIX / "desk_decision_send.json"), "--out-dir", str(out), "--lang", "zh"])
            self.assertEqual(first, 0)
            self.assertEqual(second, 0)
            self.assertEqual({p.name for p in out.iterdir()}, {"editor_decision.md", "editor_decision.docx"})

    def test_desk_reject_outputs_one_decision_per_language_with_reasons(self):
        files = render("desk_decision_reject.json")
        self.assertEqual(set(files), {"editor_decision_en.md", "editor_decision_zh.md"})
        en = files["editor_decision_en.md"]
        zh = files["editor_decision_zh.md"]
        self.assertIn("JOURNAL_PLACEHOLDER", en)
        self.assertIn("lack of sufficient novelty", en)
        self.assertIn("fit with the journal's scope is borderline", en)
        self.assertIn("创新性不足", zh)
        self.assertIn("此外，", zh)
        self.assertIn("契合度处于边缘", zh)
        self.assertIn("红外物理、器件与仪器", zh)
        self.assertIn("初筛说明与注意事项", zh)

    def test_send_for_review_outputs_one_decision_per_language(self):
        files = render("desk_decision_send.json")
        self.assertEqual(set(files), {"editor_decision_en.md", "editor_decision_zh.md"})
        self.assertIn("currently under review", files["editor_decision_en.md"])
        self.assertIn("track.example", files["editor_decision_en.md"])
        self.assertIn("正在审稿中", files["editor_decision_zh.md"])

    def test_send_without_tracking_uses_fallback(self):
        data = json.loads((FIX / "desk_decision_send.json").read_text(encoding="utf-8"))
        data["tracking_url"] = ""
        self.assertIn("sent for external review", rd.render_send_en(data))
        self.assertIn("已送外审", rd.render_send_zh(data))

    def test_return_to_author_outputs_one_decision_per_language(self):
        files = render("desk_decision_return.json")
        self.assertEqual(set(files), {"editor_decision_en.md", "editor_decision_zh.md"})
        self.assertIn("returning your manuscript", files["editor_decision_en.md"])
        self.assertIn("退回您的稿件", files["editor_decision_zh.md"])

    def test_primary_scope_uses_strong_wording_and_secondary_novelty_is_compatible(self):
        data = json.loads((FIX / "desk_decision_reject.json").read_text(encoding="utf-8"))
        data["primary_reason"] = "scope"
        data["secondary_reasons"] = ["novelty"]
        data["scope_conclusion"] = "out-of-scope"
        for reason in data["reasons"]:
            if reason["code"] == "scope":
                reason["role"] = "primary"
            elif reason["code"] == "novelty":
                reason["role"] = "secondary"
        rd.validate(data)
        en = rd.render_desk_reject_en(data)
        zh = rd.render_desk_reject_zh(data)
        self.assertIn("does not fall within", en)
        self.assertNotIn("falls within the aim and scope", en)
        self.assertIn("不属于", zh)
        self.assertIn("此外，稿件相对", zh)

    def test_renderer_uses_selected_journal_not_placeholder(self):
        data = json.loads((FIX / "desk_decision_reject.json").read_text(encoding="utf-8"))
        data["journal"] = "SECOND_JOURNAL_X"
        en = rd.render_desk_reject_en(data)
        zh = rd.render_desk_reject_zh(data)
        analysis = rd.render_analysis_zh(data)
        self.assertIn("SECOND_JOURNAL_X", en)
        self.assertIn("SECOND_JOURNAL_X", zh)
        self.assertIn("SECOND_JOURNAL_X", analysis)
        self.assertNotIn("JOURNAL_PLACEHOLDER", en)

    def test_scope_reason_requires_recent_search(self):
        data = json.loads((FIX / "desk_decision_reject.json").read_text(encoding="utf-8"))
        data.pop("scope_recent_search", None)
        with self.assertRaises(ValueError):
            rd.validate(data)

    def test_scope_reason_rejected_when_similar_article_found(self):
        data = json.loads((FIX / "desk_decision_reject.json").read_text(encoding="utf-8"))
        data["scope_recent_search"]["verdict"] = "similar_article_found"
        data["scope_recent_search"]["matches"] = [
            {"title": "A similar fusion article", "date": "2026-11", "doi": "10.0000/example"}
        ]
        with self.assertRaises(ValueError):
            rd.validate(data)

    def test_similar_article_makes_scope_in_scope(self):
        data = json.loads((FIX / "desk_decision_reject.json").read_text(encoding="utf-8"))
        data["secondary_reasons"] = ["format"]
        data["scope_conclusion"] = "in-scope"
        data["reasons"] = [r for r in data["reasons"] if r["code"] != "scope"]
        data["scope_recent_search"] = {
            "window": "2025-12-10..2026-12-10",
            "keywords": ["image fusion"],
            "matches": [
                {
                    "title": "A recent infrared-visible image fusion article",
                    "date": "2026-11",
                    "doi": "10.0000/example",
                }
            ],
            "verdict": "similar_article_found",
        }
        rd.validate(data)
        analysis = rd.render_analysis_zh(data)
        self.assertIn("in-scope", analysis)
        self.assertIn("similar_article_found", analysis)
        self.assertIn("A recent infrared-visible image fusion article", analysis)

    def test_format_cannot_be_primary_reason(self):
        data = json.loads((FIX / "desk_decision_reject.json").read_text(encoding="utf-8"))
        data["primary_reason"] = "format"
        data["secondary_reasons"] = []
        data["reasons"] = [
            {
                "code": "format",
                "role": "primary",
                "evidence": "Preflight flags",
                "where": "Preflight",
                "finding_zh": "格式问题。",
                "fixes_zh": ["修正格式。"],
            }
        ]
        with self.assertRaises(ValueError):
            rd.validate(data)

    def test_compliance_primary_and_additional_triggers_are_all_rendered(self):
        data = json.loads((FIX / "desk_decision_reject.json").read_text(encoding="utf-8"))
        data["primary_reason"] = "compliance"
        data["secondary_reasons"] = ["ethics", "format"]
        data["reasons"] = [
            {
                "code": "compliance",
                "role": "primary",
                "evidence": "Mandatory cover-letter questions are not answered.",
                "where": "Cover letter",
                "source": "Guide for Authors",
                "finding_zh": "投稿未满足强制披露要求。",
                "fixes_zh": ["补全强制披露。"],
                "short_reason_en": "mandatory disclosures are missing",
                "short_reason_zh": "强制披露缺失",
            },
            {
                "code": "ethics",
                "role": "secondary",
                "evidence": "CRediT names differ from the author list.",
                "where": "CRediT file",
                "source": "Guide for Authors",
                "finding_zh": "作者名单与贡献声明不一致。",
                "fixes_zh": ["统一作者名单。"],
                "short_reason_en": "authorship information is inconsistent",
                "short_reason_zh": "作者信息不一致",
            },
            {
                "code": "format",
                "role": "secondary",
                "evidence": "68 references against a limit of 50.",
                "where": "References",
                "source": "Guide for Authors",
                "finding_zh": "参考文献超过期刊上限。",
                "fixes_zh": ["压缩到 50 条以内。"],
            },
        ]
        data["additional_triggers"] = [
            {
                "code": "format",
                "label_en": "Highlights length",
                "finding_en": "Three highlights exceed 85 characters.",
                "finding_zh": "三条 highlights 超过 85 字符。",
                "evidence": "93, 92 and 91 characters.",
                "where": "Highlights file",
                "source": "Guide for Authors",
                "fixes_zh": ["压缩到 85 字符以内。"],
            },
            {
                "code": "compliance",
                "label_en": "Data availability",
                "finding_en": "No data availability statement is provided.",
                "finding_zh": "未提供数据可用性声明。",
                "evidence": "No statement in the manuscript or submission files.",
                "where": "Submission package",
                "source": "Guide for Authors, Option C",
                "fixes_zh": ["补充数据可用性声明。"],
            },
        ]
        rd.validate(data)
        en = rd.render_desk_reject_en(data)
        zh = rd.render_desk_reject_zh(data)
        analysis = rd.render_analysis_zh(data)
        self.assertIn("Additional grounds for rejection", en)
        self.assertIn("Three highlights exceed 85 characters", en)
        self.assertIn("其他立即拒稿依据", zh)
        self.assertIn("三条 highlights 超过 85 字符", zh)
        self.assertIn("全部立即拒稿触发点", analysis)
        self.assertIn("未提供数据可用性声明", analysis)
        self.assertIn("附加触发点", analysis)

    def test_additional_trigger_requires_bilingual_finding(self):
        data = json.loads((FIX / "desk_decision_reject.json").read_text(encoding="utf-8"))
        data["additional_triggers"] = [
            {
                "code": "format",
                "finding_zh": "缺少英文说明。",
                "evidence": "Preflight",
                "where": "File",
                "source": "Guide",
                "fixes_zh": ["补充。"],
            }
        ]
        with self.assertRaises(ValueError):
            rd.validate(data)

    def test_compliance_primary_uses_compliance_opening(self):
        data = json.loads((FIX / "desk_decision_reject.json").read_text(encoding="utf-8"))
        data["primary_reason"] = "compliance"
        data["secondary_reasons"] = []
        data["scope_conclusion"] = "in-scope"
        data["reasons"] = [
            {
                "code": "compliance",
                "role": "primary",
                "evidence": "Mandatory disclosures are missing.",
                "where": "Cover letter",
                "source": "Guide for Authors",
                "finding_zh": "强制披露缺失。",
                "fixes_zh": ["补全披露。"],
                "short_reason_en": "mandatory disclosures are missing",
                "short_reason_zh": "强制披露缺失",
            }
        ]
        rd.validate(data)
        en = rd.render_desk_reject_en(data)
        zh = rd.render_desk_reject_zh(data)
        self.assertIn("cannot be considered for publication", en)
        self.assertNotIn("quality standard", en)
        self.assertNotIn("high rankings and impact factor", en)
        self.assertIn("无法在本刊继续考虑发表", zh)
        self.assertNotIn("排名和影响因子", zh)

    def test_submission_file_advisory_renders_files_and_sections(self):
        data = json.loads((FIX / "desk_decision_reject.json").read_text(encoding="utf-8"))
        data["submission_file_advisory"] = {
            "accepted_input_formats": ["pdf", "docx", "tex", "md", "txt"],
            "unacceptable_formats": ["PDF as the sole manuscript source file"],
            "required_files": [
                "Editable manuscript source (.doc/.docx or .tex)",
                "Separate highlights file",
                "Signed author agreement",
            ],
            "notes": "Input format does not affect the screening decision.",
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "decision.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                rc = rd.main([str(path), "--out-dir", tmp, "--lang", "both", "--no-docx"])
            self.assertEqual(rc, 0)
            files = {p.name: p.read_text(encoding="utf-8") for p in Path(tmp).iterdir() if p.is_file() and p.suffix == ".md"}
        self.assertEqual(set(files), {"editor_decision_en.md", "editor_decision_zh.md"})
        self.assertIn("PDF as the sole manuscript source file", files["editor_decision_en.md"])
        self.assertIn("真实投稿不接受的格式", files["editor_decision_zh.md"])
        self.assertIn("Real-submission notes", files["editor_decision_en.md"])
        self.assertIn("真实投稿注意事项", files["editor_decision_zh.md"])

    def test_hard_limit_can_be_primary_and_uses_limit_wording(self):
        data = json.loads((FIX / "desk_decision_reject.json").read_text(encoding="utf-8"))
        data["primary_reason"] = "hard_limit"
        data["secondary_reasons"] = []
        data["scope_conclusion"] = "in-scope"
        data["reasons"] = [
            {
                "code": "hard_limit",
                "role": "primary",
                "evidence": "68 references against a limit of 50; three highlights over 85 characters.",
                "where": "References; Highlights",
                "source": "Guide for Authors",
                "finding_zh": "参考文献与 highlights 触发硬性限额。",
                "fixes_zh": ["压缩到限额内。"],
                "short_reason_en": "68 references exceed the limit of 50 and three highlights exceed 85 characters",
                "short_reason_zh": "参考文献 68 条超过 50 条上限，三条 highlights 超过 85 字符",
            }
        ]
        rd.validate(data)
        en = rd.render_desk_reject_en(data)
        zh = rd.render_desk_reject_zh(data)
        analysis = rd.render_analysis_zh(data)
        self.assertIn("exceeds a mandatory journal limit", en)
        self.assertNotIn("quality standard", en)
        self.assertIn("硬性限额", zh)
        self.assertIn("硬性限额", analysis)

    def test_schema_reason_codes_match_renderer(self):
        schema = json.loads((ROOT / "assets" / "desk-decision.schema.json").read_text(encoding="utf-8"))
        codes = set(schema["$defs"]["reason_codes"]["enum"])
        self.assertEqual(codes, set(rd.REASONS))

    def test_chinese_output_prefers_chinese_title_and_advisory(self):
        data = json.loads((FIX / "desk_decision_reject.json").read_text(encoding="utf-8"))
        data["title_zh"] = "中文测试标题"
        data["submission_file_advisory"] = {
            "accepted_input_formats": ["pdf"],
            "unacceptable_formats": ["ENGLISH ONLY ITEM"],
            "unacceptable_formats_zh": ["仅中文条目"],
            "required_files": ["ENGLISH ONLY FILE"],
            "required_files_zh": ["仅中文文件"],
            "notes": "ENGLISH ONLY NOTE",
            "notes_zh": "仅中文说明",
        }
        zh = rd.render_desk_reject_zh(data)
        advisory = rd.render_advisory_zh(data)
        self.assertIn("中文测试标题", zh)
        self.assertIn("仅中文条目", zh)
        self.assertIn("仅中文文件", zh)
        self.assertIn("仅中文说明", zh)
        self.assertNotIn("ENGLISH ONLY", zh)
        self.assertIn("中文测试标题", advisory)
        self.assertNotIn("ENGLISH ONLY", advisory)

    def test_docx_output_when_requested(self):
        try:
            import docx  # noqa: F401
        except Exception:
            self.skipTest("python-docx not installed")
        with tempfile.TemporaryDirectory() as tmp:
            with contextlib.redirect_stdout(io.StringIO()):
                rc = rd.main([str(FIX / "desk_decision_reject.json"), "--out-dir", tmp, "--lang", "both"])
            self.assertEqual(rc, 0)
            names = {p.name for p in Path(tmp).iterdir() if p.is_file()}
        self.assertEqual(names, {"editor_decision_en.md", "editor_decision_en.docx", "editor_decision_zh.md", "editor_decision_zh.docx"})

    def test_docx_numbered_list_renders_text_without_backslash_artifacts(self):
        try:
            import docx
        except Exception:
            self.skipTest("python-docx not installed")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.docx"
            rd.write_docx_from_markdown(path, "# 标题\n\n1. 第一项\n2. 第二项\n")
            document = docx.Document(str(path))
            text = "\n".join(p.text for p in document.paragraphs)
        self.assertIn("第一项", text)
        self.assertIn("第二项", text)
        self.assertNotIn("\\1", text)


if __name__ == "__main__":
    unittest.main()
