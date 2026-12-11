#!/usr/bin/env python3
import argparse
import json
import re
import sys
from pathlib import Path

import review_style_lint

try:
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Inches, Pt, RGBColor
    DOCX_AVAILABLE = True
except ImportError:
    Document = None
    WD_ALIGN_PARAGRAPH = None
    Inches = Pt = RGBColor = None
    DOCX_AVAILABLE = False

DECISION_EN = {
    "Accept": "We are pleased to inform you that your manuscript has been accepted for publication in {journal}.",
    "Minor Revision": (
        "We have completed the review of your manuscript. The decision is Minor Revision. "
        "Please revise your manuscript according to the reviewers' comments."
    ),
    "Major Revision": (
        "We have completed the review of your manuscript. The decision is Major Revision. "
        "Please revise your manuscript according to the reviewers' comments."
    ),
    "Reject and Resubmit": (
        "We have completed the review of your manuscript. The decision is Reject and Resubmit. "
        "You may resubmit a substantially revised version as a new submission."
    ),
    "Reject": "We regret to inform you that your manuscript has been rejected for publication in {journal}.",
}

DECISION_ZH = {
    "Accept": "我们很高兴地通知您，您的稿件已被接收，将在 {journal} 发表。",
    "Minor Revision": "我们已完成对您稿件的审稿。决定为：小修。请根据审稿人意见修改稿件。",
    "Major Revision": "我们已完成对您稿件的审稿。决定为：大修。请根据审稿人意见修改稿件。",
    "Reject and Resubmit": "我们已完成对您稿件的审稿。决定为：拒稿重投。您可以将经过实质性修改的版本作为新稿重新投稿。",
    "Reject": "我们遗憾地通知您，您的稿件未能在 {journal} 发表。",
}

LABELS = {
    "en": {
        "title": "Review Decision",
        "manuscript_number": "Manuscript Number",
        "manuscript_title": "Manuscript Title",
        "journal": "Journal",
        "dear": "Dear",
        "default_author": "Author",
        "enclose": "I enclose the reviewers' comments for your reference.",
        "sincerely": "Sincerely,",
        "reviewers_comments": "Reviewers' comments:",
        "reviewer": "Reviewer",
        "reviewer_report": "Reviewer Report",
        "summary": "Summary",
        "comments": "Comments",
        "additional_notes": "Additional Notes",
        "discovery": "Discovery trace",
        "severity": "Severity",
        "location": "Location",
        "confidence": "Confidence",
        "recommendation": "Recommendation",
        "ae_metareview": "Associate Editor Metareview",
        "login": (
            "To view your reviewer feedback, please log in to the journal's Editorial Manager "
            "site and open this manuscript under \"Submissions with a Decision\"."
        ),
        "anti_fraud": (
            "Publisher anti-fraud notice: never pay a fee in response to an acceptance message. "
            "Verify all correspondence through the journal's official site."
        ),
        "thanks": "Thank you for submitting your work to {journal}.",
    },
    "zh": {
        "title": "审稿决定",
        "manuscript_number": "稿件编号",
        "manuscript_title": "稿件标题",
        "journal": "期刊",
        "dear": "尊敬的",
        "default_author": "作者",
        "enclose": "随信附上审稿人意见，供您参考。",
        "sincerely": "此致",
        "reviewers_comments": "审稿人意见：",
        "reviewer": "审稿人",
        "reviewer_report": "审稿人报告",
        "summary": "摘要",
        "comments": "意见",
        "additional_notes": "额外需要注意",
        "discovery": "发现来源",
        "severity": "严重度",
        "location": "位置",
        "confidence": "置信度",
        "recommendation": "推荐决定",
        "ae_metareview": "副主编综合意见",
        "login": "如需查看审稿反馈，请登录期刊 Editorial Manager 站点，在“Submissions with a Decision”中打开本稿件。",
        "anti_fraud": "防诈骗提示：不要因接收函支付任何费用；请通过期刊官方网站核实所有通信。",
        "thanks": "感谢您向 {journal} 投稿。",
    },
}

VALID_DECISIONS = set(DECISION_EN)


def load_bundle(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON in {path}: {exc}") from exc
    validate_bundle(data)
    return data


def validate_bundle(data):
    if not isinstance(data, dict):
        raise ValueError("review bundle must be an object")
    errors = []
    if data.get("language") is not None and (
        not isinstance(data["language"], str) or data["language"] not in {"en", "zh"}
    ):
        errors.append(f"invalid language: {data['language']!r}")
    for field in ("manuscript_id", "title", "journal", "decision", "editor_summary", "reviewers"):
        if field not in data:
            errors.append(f"missing field: {field}")
    if data.get("decision") not in VALID_DECISIONS:
        errors.append(f"invalid decision: {data.get('decision')!r}")
    _require_bilingual(data.get("editor_summary"), "editor_summary", errors)
    if data.get("editor_signature") is not None:
        _require_bilingual(data.get("editor_signature"), "editor_signature", errors)
    if data.get("associate_editor_metareview") is not None:
        _require_bilingual(data.get("associate_editor_metareview"), "associate_editor_metareview", errors)
    reviewers = data.get("reviewers")
    if not isinstance(reviewers, list) or not reviewers:
        errors.append("reviewers must be a non-empty list")
        reviewers = []
    seen_ids = set()
    seen_stems = set()
    for index, reviewer in enumerate(reviewers, 1):
        prefix = f"reviewers[{index}]"
        if not isinstance(reviewer, dict):
            errors.append(f"{prefix} must be an object")
            continue
        reviewer_id = reviewer.get("reviewer_id")
        if not isinstance(reviewer_id, str) or not reviewer_id.strip():
            errors.append(f"{prefix} reviewer_id must be a non-empty string")
        elif reviewer_id in seen_ids:
            errors.append(f"duplicate reviewer_id: {reviewer_id}")
        else:
            seen_ids.add(reviewer_id)
        record_number = reviewer.get("record_number", index)
        if record_number is not None and not isinstance(record_number, (int, str)):
            errors.append(f"{prefix}.record_number must be an integer or string")
            record_number = index
        stem = re.sub(r"[^a-zA-Z0-9_-]", "", str(record_number)) or str(index)
        if stem in seen_stems:
            errors.append(f"duplicate reviewer output stem: {stem}")
        seen_stems.add(stem)
        if reviewer.get("summary") is not None:
            _require_bilingual(reviewer.get("summary"), f"{prefix}.summary", errors)
        comments = reviewer.get("comments")
        if not isinstance(comments, list):
            errors.append(f"{prefix}.comments must be a list")
            continue
        for comment_index, comment in enumerate(comments, 1):
            _validate_comment(comment, f"{prefix}.comments[{comment_index}]", errors)
        additional_notes = reviewer.get("additional_notes")
        if additional_notes is not None:
            if not isinstance(additional_notes, list):
                errors.append(f"{prefix}.additional_notes must be a list")
            else:
                for note_index, note in enumerate(additional_notes, 1):
                    _validate_comment(note, f"{prefix}.additional_notes[{note_index}]", errors)
    if errors:
        raise ValueError("; ".join(errors))


def _require_bilingual(value, prefix, errors):
    if not isinstance(value, dict):
        errors.append(f"{prefix} must be an object with en/zh")
        return
    for lang in ("en", "zh"):
        text = value.get(lang)
        if not isinstance(text, str) or not text.strip():
            errors.append(f"{prefix}.{lang} must be a non-empty string")


def _validate_comment(value, prefix, errors):
    if not isinstance(value, dict):
        errors.append(f"{prefix} must be an object")
        return
    if "text" not in value:
        errors.append(f"{prefix} must contain text and discovery")
        return
    _require_bilingual(value.get("text"), f"{prefix}.text", errors)
    _require_bilingual(value.get("discovery"), f"{prefix}.discovery", errors)
    if value.get("severity") is not None and value["severity"] not in {"major", "minor", "fatal"}:
        errors.append(f"{prefix}.severity must be major/minor/fatal")
    if value.get("confidence") is not None and (
        type(value["confidence"]) is not int or not 1 <= value["confidence"] <= 5
    ):
        errors.append(f"{prefix}.confidence must be an integer 1-5")


def comment_text(comment, lang):
    if isinstance(comment, dict) and "text" in comment:
        return comment["text"][lang]
    return comment[lang]


def comment_discovery(comment, lang):
    if isinstance(comment, dict) and isinstance(comment.get("discovery"), dict):
        return comment["discovery"].get(lang, "")
    return ""


def format_location(location, lang):
    if not isinstance(location, dict) or not location:
        return ""
    parts = [f"{key}={value}" for key, value in location.items()]
    return ", ".join(parts)


def clean_comment(text):
    return re.sub(r"^\s*\d+[\.\)、]\s*", "", str(text or "").strip())


def reviewer_number(reviewer, index):
    value = reviewer.get("record_number")
    return value if value is not None else index


def manuscript_title(bundle, lang):
    if lang == "zh" and bundle.get("title_zh"):
        return bundle["title_zh"]
    return bundle["title"]


def label_separator(lang):
    return "：" if lang == "zh" else ": "


def author_greeting(bundle, lang):
    labels = LABELS[lang]
    author = str(bundle.get("author_name") or labels["default_author"]).strip()
    if lang == "zh":
        return f"{labels['dear']}{author}："
    return f"{labels['dear']} {author},"


def editor_signature(bundle, lang):
    signature = bundle.get("editor_signature")
    if isinstance(signature, dict) and signature.get(lang):
        return signature[lang]
    if lang == "zh":
        return f"处理编辑（模拟）\n{bundle['journal']}"
    return f"Handling Editor (simulated)\n{bundle['journal']}"


def decision_paragraph(bundle, lang):
    template = DECISION_EN[bundle["decision"]] if lang == "en" else DECISION_ZH[bundle["decision"]]
    return template.format(journal=bundle["journal"])


def build_email_markdown(bundle, lang):
    labels = LABELS[lang]
    lines = [
        f"# {labels['title']}",
        "",
        f"{labels['manuscript_number']}{label_separator(lang)}{bundle['manuscript_id']}",
        f"{labels['manuscript_title']}{label_separator(lang)}{manuscript_title(bundle, lang)}",
        f"{labels['journal']}{label_separator(lang)}{bundle['journal']}",
        "",
        author_greeting(bundle, lang),
        "",
        decision_paragraph(bundle, lang),
        "",
        labels["enclose"],
        "",
    ]
    if bundle.get("include_login_note", True):
        lines += [labels["login"], ""]
    lines += [labels["sincerely"], "", editor_signature(bundle, lang), "", labels["reviewers_comments"], ""]
    lines += [bundle["editor_summary"][lang], ""]
    for index, reviewer in enumerate(bundle["reviewers"], 1):
        number = reviewer_number(reviewer, index)
        lines += [f"## {labels['reviewer']} #{number}", ""]
        summary = reviewer.get("summary")
        if summary:
            lines += [summary[lang], ""]
        for comment_index, comment in enumerate(reviewer["comments"], 1):
            lines += [f"{comment_index}. {clean_comment(comment_text(comment, lang))}", ""]
    metareview = bundle.get("associate_editor_metareview")
    if metareview:
        lines += [f"## {labels['ae_metareview']}", "", metareview[lang], ""]
    if bundle.get("include_anti_fraud_note", True):
        lines += [labels["anti_fraud"], ""]
    lines.append(labels["thanks"].format(journal=bundle["journal"]))
    return "\n".join(lines).rstrip() + "\n"


def append_comment_block(lines, comment, number, lang):
    labels = LABELS[lang]
    lines += [f"### {number}. {clean_comment(comment_text(comment, lang))}", ""]
    if isinstance(comment, dict):
        severity = comment.get("severity")
        location = format_location(comment.get("location"), lang)
        confidence = comment.get("confidence")
        if severity:
            lines.append(f"- {labels['severity']}: {severity}")
        if location:
            lines.append(f"- {labels['location']}: {location}")
        if confidence is not None:
            lines.append(f"- {labels['confidence']}: {confidence}")
        if severity or location or confidence is not None:
            lines.append("")
    discovery = comment_discovery(comment, lang)
    lines += [f"**{labels['discovery']}**", "", discovery or ("未提供发现来源。" if lang == "zh" else "No discovery trace was provided."), ""]


def build_reviewer_markdown(bundle, reviewer, index, lang):
    labels = LABELS[lang]
    number = reviewer_number(reviewer, index)
    lines = [
        f"# {labels['reviewer_report']} #{number}",
        "",
        f"{labels['manuscript_number']}{label_separator(lang)}{bundle['manuscript_id']}",
        f"{labels['manuscript_title']}{label_separator(lang)}{manuscript_title(bundle, lang)}",
        f"{labels['journal']}{label_separator(lang)}{bundle['journal']}",
        "",
    ]
    if reviewer.get("recommendation"):
        lines.append(f"- {labels['recommendation']}: {reviewer['recommendation']}")
    if reviewer.get("confidence") is not None:
        lines.append(f"- {labels['confidence']}: {reviewer['confidence']}")
    lines.append("")
    summary = reviewer.get("summary")
    if summary:
        lines += [f"## {labels['summary']}", "", summary[lang], ""]
    lines += [f"## {labels['comments']}", ""]
    for comment_index, comment in enumerate(reviewer["comments"], 1):
        append_comment_block(lines, comment, comment_index, lang)
    notes = reviewer.get("additional_notes") or []
    if notes:
        lines += [f"## {labels['additional_notes']}", ""]
        for note_index, note in enumerate(notes, 1):
            append_comment_block(lines, note, note_index, lang)
    return "\n".join(lines).rstrip() + "\n"


def configure_document(doc):
    section = doc.sections[0]
    section.top_margin = Inches(0.8)
    section.bottom_margin = Inches(0.8)
    section.left_margin = Inches(0.9)
    section.right_margin = Inches(0.9)
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.12


def add_title(doc, text):
    paragraph = doc.add_paragraph()
    run = paragraph.add_run(text)
    run.bold = True
    run.font.size = Pt(16)
    paragraph.paragraph_format.space_after = Pt(10)


def add_heading(doc, text, size=13):
    paragraph = doc.add_paragraph()
    run = paragraph.add_run(text)
    run.bold = True
    run.font.size = Pt(size)
    paragraph.paragraph_format.space_before = Pt(8)
    paragraph.paragraph_format.space_after = Pt(4)


def add_label_value(doc, label, value, lang):
    paragraph = doc.add_paragraph()
    label_run = paragraph.add_run(f"{label}{label_separator(lang)}")
    label_run.bold = True
    paragraph.add_run(str(value))
    paragraph.paragraph_format.space_after = Pt(2)


def add_body(doc, text):
    paragraph = doc.add_paragraph(str(text))
    paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return paragraph


def add_numbered_comment(doc, number, text):
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.left_indent = Inches(0.25)
    paragraph.paragraph_format.first_line_indent = Inches(-0.25)
    run = paragraph.add_run(f"{number}. ")
    run.bold = True
    paragraph.add_run(clean_comment(text))
    paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY


def add_comment_block_docx(doc, comment, number, lang):
    labels = LABELS[lang]
    add_heading(doc, f"{number}. {clean_comment(comment_text(comment, lang))}", 11)
    if isinstance(comment, dict):
        severity = comment.get("severity")
        location = format_location(comment.get("location"), lang)
        confidence = comment.get("confidence")
        if severity:
            add_label_value(doc, labels["severity"], severity, lang)
        if location:
            add_label_value(doc, labels["location"], location, lang)
        if confidence is not None:
            add_label_value(doc, labels["confidence"], confidence, lang)
    add_heading(doc, labels["discovery"], 10)
    add_body(doc, comment_discovery(comment, lang) or ("未提供发现来源。" if lang == "zh" else "No discovery trace was provided."))


def add_small_note(doc, text):
    paragraph = doc.add_paragraph()
    run = paragraph.add_run(text)
    run.italic = True
    run.font.size = Pt(8.5)
    run.font.color.rgb = RGBColor(0x66, 0x66, 0x66)


def write_email_docx(bundle, lang, path):
    labels = LABELS[lang]
    doc = Document()
    configure_document(doc)
    add_title(doc, labels["title"])
    add_label_value(doc, labels["manuscript_number"], bundle["manuscript_id"], lang)
    add_label_value(doc, labels["manuscript_title"], manuscript_title(bundle, lang), lang)
    add_label_value(doc, labels["journal"], bundle["journal"], lang)
    doc.add_paragraph(author_greeting(bundle, lang))
    add_body(doc, decision_paragraph(bundle, lang))
    add_body(doc, labels["enclose"])
    if bundle.get("include_login_note", True):
        add_body(doc, labels["login"])
    doc.add_paragraph(labels["sincerely"])
    for line in editor_signature(bundle, lang).splitlines():
        doc.add_paragraph(line)
    add_heading(doc, labels["reviewers_comments"], 12)
    add_body(doc, bundle["editor_summary"][lang])
    for index, reviewer in enumerate(bundle["reviewers"], 1):
        number = reviewer_number(reviewer, index)
        add_heading(doc, f"{labels['reviewer']} #{number}", 12)
        summary = reviewer.get("summary")
        if summary:
            add_body(doc, summary[lang])
        for comment_index, comment in enumerate(reviewer["comments"], 1):
            add_numbered_comment(doc, comment_index, comment_text(comment, lang))
    metareview = bundle.get("associate_editor_metareview")
    if metareview:
        add_heading(doc, labels["ae_metareview"], 12)
        add_body(doc, metareview[lang])
    if bundle.get("include_anti_fraud_note", True):
        add_small_note(doc, labels["anti_fraud"])
    add_body(doc, labels["thanks"].format(journal=bundle["journal"]))
    doc.save(str(path))


def write_reviewer_docx(bundle, reviewer, index, lang, path):
    labels = LABELS[lang]
    number = reviewer_number(reviewer, index)
    doc = Document()
    configure_document(doc)
    add_title(doc, f"{labels['reviewer_report']} #{number}")
    add_label_value(doc, labels["manuscript_number"], bundle["manuscript_id"], lang)
    add_label_value(doc, labels["manuscript_title"], manuscript_title(bundle, lang), lang)
    add_label_value(doc, labels["journal"], bundle["journal"], lang)
    if reviewer.get("recommendation"):
        add_label_value(doc, labels["recommendation"], reviewer["recommendation"], lang)
    if reviewer.get("confidence") is not None:
        add_label_value(doc, labels["confidence"], reviewer["confidence"], lang)
    summary = reviewer.get("summary")
    if summary:
        add_heading(doc, labels["summary"], 12)
        add_body(doc, summary[lang])
    add_heading(doc, labels["comments"], 12)
    for comment_index, comment in enumerate(reviewer["comments"], 1):
        add_comment_block_docx(doc, comment, comment_index, lang)
    notes = reviewer.get("additional_notes") or []
    if notes:
        add_heading(doc, labels["additional_notes"], 12)
        for note_index, note in enumerate(notes, 1):
            add_comment_block_docx(doc, note, note_index, lang)
    doc.save(str(path))


def clean_generated_outputs(directory):
    if not directory.exists():
        return
    patterns = (
        "decision_email*.md", "decision_email*.docx",
        "reviewer_*.md", "reviewer_*.docx",
        "reviewer*_additional_notes_*.*",
    )
    for pattern in patterns:
        for path in directory.glob(pattern):
            if path.is_file():
                path.unlink()


def resolve_languages(bundle, requested):
    if requested == "both":
        return [("en", "_en"), ("zh", "_zh")]
    if requested in {"en", "zh"}:
        return [(requested, "")]
    language = str(bundle.get("language") or bundle.get("lang") or bundle.get("output_language") or "").lower()
    if language in {"en", "zh"}:
        return [(language, "")]
    return [("en", "")]


def main(argv=None):
    parser = argparse.ArgumentParser(description="Render decision email and reviewer reports in MD/Word folders.")
    parser.add_argument("bundle", help="Path to review_bundle.json")
    parser.add_argument("--out-dir", required=True, help="Deliverable root, e.g. deliverables/独立审稿")
    parser.add_argument("--lang", choices=["auto", "en", "zh", "both"], default="auto")
    parser.add_argument("--no-docx", action="store_true", help="Write Markdown only")
    args = parser.parse_args(argv)
    if not args.no_docx and not DOCX_AVAILABLE:
        print("python-docx is required for default Word delivery. Install python-docx first.", file=sys.stderr)
        return 2

    try:
        bundle = load_bundle(args.bundle)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    languages = resolve_languages(bundle, args.lang)
    style_findings = review_style_lint.lint_bundle(bundle, langs=[lang for lang, _ in languages])
    style_errors = [item for item in style_findings if item["severity"] == "error"]
    if style_errors:
        for item in style_errors:
            print(f"review style error: {item['location']} ({item['lang']}): {item['matched']}", file=sys.stderr)
        return 2
    for item in style_findings:
        if item["severity"] == "warning":
            print(f"review style warning: {item['location']} ({item['lang']}): {item['matched']}", file=sys.stderr)

    out_dir = Path(args.out_dir)
    md_dir = out_dir / "md格式"
    word_dir = out_dir / "word格式"
    md_dir.mkdir(parents=True, exist_ok=True)
    if not args.no_docx:
        word_dir.mkdir(parents=True, exist_ok=True)
    clean_generated_outputs(md_dir)
    clean_generated_outputs(word_dir)

    written = []
    for lang, suffix in languages:
        email_md = build_email_markdown(bundle, lang)
        email_path = md_dir / f"decision_email{suffix}.md"
        email_path.write_text(email_md, encoding="utf-8")
        written.append(email_path)
        if not args.no_docx:
            email_docx = word_dir / f"decision_email{suffix}.docx"
            write_email_docx(bundle, lang, email_docx)
            written.append(email_docx)

        for index, reviewer in enumerate(bundle["reviewers"], 1):
            number = reviewer_number(reviewer, index)
            stem = re.sub(r"[^a-zA-Z0-9_-]", "", str(number)) or str(index)
            report_md = build_reviewer_markdown(bundle, reviewer, index, lang)
            report_path = md_dir / f"reviewer_{stem}{suffix}.md"
            report_path.write_text(report_md, encoding="utf-8")
            written.append(report_path)
            if not args.no_docx:
                report_docx = word_dir / f"reviewer_{stem}{suffix}.docx"
                write_reviewer_docx(bundle, reviewer, index, lang, report_docx)
                written.append(report_docx)

    for path in written:
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
