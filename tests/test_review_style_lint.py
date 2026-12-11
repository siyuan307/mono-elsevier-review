import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import review_style_lint as rsl  # noqa: E402


class ReviewStyleLintTests(unittest.TestCase):
    def test_defensive_and_ai_artifacts_are_errors(self):
        findings = rsl.lint_text("As an AI, I hope this helps. It is important to note that the ablation is missing.", "R1-M1", "en")
        errors = [item for item in findings if item["severity"] == "error"]
        self.assertGreaterEqual(len(errors), 2)
        self.assertTrue(any("as an ai" in item["matched"].lower() for item in errors))
        self.assertTrue(any("i hope this helps" in item["matched"].lower() for item in errors))

    def test_natural_review_text_passes(self):
        text = "The ablation in Table 2 does not isolate the fusion module. I checked Appendix A and found no additional comparison. Please add this experiment or narrow the central claim."
        self.assertEqual(rsl.lint_text(text, "R1-M1", "en"), [])

    def test_ai_method_prose_is_not_blocked(self):
        text = "The framework serves as an AI-based method for image fusion. The AI system is evaluated on three datasets."
        self.assertFalse(any(item["severity"] == "error" for item in rsl.lint_text(text, "R1-M1", "en")))

    def test_common_defensive_variants_are_detected(self):
        for text in [
            "As a language model, I cannot judge this.",
            "I'm not an expert in this area.",
            "Correct me if I'm wrong, but the baseline is missing.",
            "I could be mistaken about the derivation.",
            "作为一个语言模型，我无法判断。",
            "我不是这个领域的专家。",
            "如果我错了请纠正我。",
        ]:
            with self.subTest(text=text):
                findings = rsl.lint_text(text, "R1-M1", "zh" if any('\u4e00' <= c <= '\u9fff' for c in text) else "en")
                self.assertTrue(any(item["severity"] == "error" for item in findings))

    def test_hostile_tone_is_warning(self):
        findings = rsl.lint_text("Obviously, the authors fail to understand their own method.", "R1-M1", "en")
        self.assertTrue(any(item["severity"] == "warning" and item["rule"] == "hostile_tone" for item in findings))

    def test_all_rendered_prose_fields_are_linted(self):
        data = {
            "editor_summary": {"en": "The evidence is incomplete.", "zh": "证据不足。"},
            "associate_editor_metareview": {"en": "As an AI, I recommend revision.", "zh": "作为人工智能，我建议修改。"},
            "reviewers": [{
                "reviewer_id": "R1",
                "summary": {"en": "I hope this helps.", "zh": "希望这对你有帮助。"},
                "comments": [],
                "additional_notes": [],
            }],
        }
        findings = rsl.lint_bundle(data)
        locations = {item["location"] for item in findings}
        self.assertIn("associate_editor_metareview", locations)
        self.assertIn("R1.summary", locations)

    def test_cli_writes_json_and_markdown(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "style_input.json"
            source.write_text(json.dumps({
                "editor_summary": {"en": "I hope this helps.", "zh": "希望这对你有帮助。"},
                "reviewers": [{
                    "reviewer_id": "R1",
                    "comments": [{"text": {"en": "As an AI, I cannot assess this.", "zh": "作为人工智能，我无法评估。"}, "discovery": {"en": "Checked Table 2.", "zh": "检查了表 2。"}}],
                    "additional_notes": [],
                }],
            }, ensure_ascii=False), encoding="utf-8")
            out = root / "style_report.json"
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                rc = rsl.main([str(source), "--out", str(out)])
            self.assertEqual(rc, 1)
            self.assertTrue(out.exists())
            self.assertTrue(out.with_suffix(".md").exists())


if __name__ == "__main__":
    unittest.main()
