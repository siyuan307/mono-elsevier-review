#!/usr/bin/env python3
"""Render desk decision letters and a Chinese reject analysis from a structured JSON."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REASONS = {
    "scope": {
        "label_zh": "不在期刊范围",
        "letter_en": (
            "Although the research may be of interest, the manuscript does not fall within the "
            "aims and scope of {journal}, which focuses on {scope_focus}. We therefore cannot "
            "consider it for publication in this journal."
        ),
        "letter_zh": (
            "尽管该研究可能具有一定意义，但稿件不属于《{journal}》的收稿范围；该刊主要关注"
            "{scope_focus}。因此，我们无法将其纳入本刊的发表考虑。"
        ),
        "letter_secondary_en": (
            "In addition, the manuscript's fit with the journal's scope is borderline: {journal} "
            "focuses on {scope_focus}."
        ),
        "letter_secondary_zh": (
            "此外，稿件与本刊 scope 的契合度处于边缘：《{journal}》主要关注{scope_focus}。"
        ),
        "analysis_intro_zh": (
            "编辑初筛首先看稿件的核心主题、方法与应用是否落在期刊官方 Aims & Scope 之内。"
            "Scope 不符是独立的桌拒理由，不能用“修改格式”来解决。"
        ),
    },
    "novelty": {
        "label_zh": "创新性不足",
        "letter_en": (
            "Although your manuscript falls within the aim and scope of this journal, it is being "
            "declined due to lack of sufficient novelty. We receive a much larger number of papers "
            "than we are able to accept."
        ),
        "letter_zh": (
            "尽管您的稿件符合本刊的宗旨与范围，但由于创新性不足，我们决定不予考虑。"
            "我们收到的稿件数量远超过能够接受的数量。"
        ),
        "letter_secondary_en": (
            "In addition, the manuscript's contribution is incremental relative to recent work in "
            "this field."
        ),
        "letter_secondary_zh": "此外，稿件相对该领域近期工作的贡献较为增量。",
        "analysis_intro_zh": (
            "编辑初筛会判断稿件相对近 2–3 年直接相关工作是否有足够增量；如果只是小扩展，"
            "编辑会认为不值得占用审稿人的时间。"
        ),
    },
    "quality": {
        "label_zh": "质量未达标",
        "letter_en": (
            "Although your manuscript falls within the aim and scope of this journal, it does not "
            "reach the required quality standard because {short_reason}. We receive a much larger "
            "number of papers than we are able to accept."
        ),
        "letter_zh": (
            "尽管您的稿件符合本刊的宗旨与范围，但它未达到本刊要求的质量水平，原因是"
            "{short_reason}。我们收到的稿件数量远超过能够接受的数量。"
        ),
        "analysis_intro_zh": (
            "质量初筛关注研究是否闭环、验证是否充分、分析是否支撑主张；它不等同于完整外审，"
            "但足以判断稿件是否值得送审。"
        ),
    },
    "method": {
        "label_zh": "方法或统计存在致命缺陷",
        "letter_en": (
            "Although your manuscript falls within the aim and scope of this journal, the study has "
            "a fundamental methodological or statistical flaw that undermines its conclusions: "
            "{short_reason}."
        ),
        "letter_zh": (
            "尽管您的稿件符合本刊的宗旨与范围，但研究存在影响结论可靠性的方法或统计缺陷："
            "{short_reason}。"
        ),
        "analysis_intro_zh": (
            "如果方法或统计缺陷足以推翻核心结论，稿件不适合进入外审；这类问题通常需要新增实验"
            "或重新分析，而不是仅靠文字修改。"
        ),
    },
    "completeness": {
        "label_zh": "研究不完整",
        "letter_en": (
            "Although your manuscript falls within the aim and scope of this journal, the study "
            "remains preliminary and does not form a complete research article: {short_reason}."
        ),
        "letter_zh": (
            "尽管您的稿件符合本刊的宗旨与范围，但研究仍处于初步阶段，尚未形成完整的研究论文："
            "{short_reason}。"
        ),
        "analysis_intro_zh": (
            "初筛会看设计、开发、测试与评估是否闭环；只有观察性结果、缺少关键对照或验证的稿件，"
            "通常不足以进入外审。"
        ),
    },
    "significance": {
        "label_zh": "意义或读者兴趣不足",
        "letter_en": (
            "Although your manuscript falls within the aim and scope of this journal, the "
            "contribution is incremental and unlikely to be of sufficient interest to the "
            "journal's readership."
        ),
        "letter_zh": (
            "尽管您的稿件符合本刊的宗旨与范围，但贡献较为边际，难以引起本刊读者的足够兴趣。"
        ),
        "analysis_intro_zh": (
            "期刊不仅看“是否成立”，也看“对读者是否重要”。如果贡献只是边际增量，编辑可能不送审。"
        ),
    },
    "english": {
        "label_zh": "英语未达到外审可读标准",
        "letter_en": (
            "Although the research may be of interest, the level of English throughout the "
            "manuscript does not meet the journal's required standard for peer review."
        ),
        "letter_zh": (
            "尽管该研究可能具有一定意义，但全文英语水平未达到本刊进入同行评审所要求的标准。"
        ),
        "analysis_intro_zh": (
            "语言问题本身通常走 Return to Author；只有当编辑无法理解学术内容时，才会作为桌拒主因。"
        ),
    },
    "format": {
        "label_zh": "格式或投稿指南不合规",
        "letter_en": (
            "In addition, the manuscript does not conform to the journal's Guide for Authors in "
            "several respects."
        ),
        "letter_zh": "此外，稿件在多处不符合本刊 Guide for Authors 的要求。",
        "analysis_intro_zh": (
            "格式问题通常是可修复的，应优先走 Return to Author；只有在存在实质性主因时，"
            "才作为次因写入桌拒信。"
        ),
    },
    "hard_limit": {
        "label_zh": "硬性限额超标",
        "letter_en": "The manuscript exceeds a mandatory journal limit: {short_reason}.",
        "letter_zh": "稿件超过期刊的硬性限额：{short_reason}。",
        "letter_secondary_en": (
            "In addition, the manuscript exceeds a mandatory journal limit: {short_reason}."
        ),
        "letter_secondary_zh": "此外，稿件超过期刊的硬性限额：{short_reason}。",
        "analysis_intro_zh": (
            "期刊 Guide 明确规定的硬性限额（页数、参考文献、摘要词数、标题字符、关键词数量、"
            "highlights 条数/字符等）一旦超标，按 skill 规则直接 Desk Reject，不区分刊级，"
            "也不进入外审。"
        ),
    },
    "ethics": {
        "label_zh": "伦理或诚信问题",
        "letter_en": (
            "The manuscript also raises unresolved ethical or integrity concerns: {short_reason}."
        ),
        "letter_zh": "稿件还存在尚未解决的伦理或诚信问题：{short_reason}。",
        "analysis_intro_zh": (
            "伦理/诚信问题必须基于已核实证据；信件用中性、事实性措辞，不在分析中做未经证实的指控。"
        ),
    },
    "compliance": {
        "label_zh": "投稿不合规或强制披露缺失",
        "letter_en": (
            "The submission does not meet the journal's mandatory submission requirements: "
            "{short_reason}."
        ),
        "letter_zh": "稿件未满足本刊的强制投稿要求：{short_reason}。",
        "letter_secondary_en": (
            "In addition, the submission does not meet the journal's mandatory submission "
            "requirements: {short_reason}."
        ),
        "letter_secondary_zh": (
            "此外，稿件未满足本刊的强制投稿要求：{short_reason}。"
        ),
        "analysis_intro_zh": (
            "期刊 Guide for Authors 写明必须提供的材料、披露或作者信息，如果缺失、互相矛盾，"
            "或 Guide 明确写明可能导致桌拒，编辑可以在初筛阶段直接拒稿，而不进入外审。"
        ),
    },
    "article_type": {
        "label_zh": "文章类型不符",
        "letter_en": (
            "The manuscript does not fit an article type accepted by {journal}; the journal's "
            "Guide for Authors lists the accepted types and their requirements."
        ),
        "letter_zh": "稿件不属于《{journal}》接受的文章类型；该刊 Guide for Authors 列出了可接受类型及其要求。",
        "analysis_intro_zh": (
            "文章类型与 scope 不同：主题可能相关，但稿件形式（Review / Short Communication 等）"
            "不符合期刊收录类型。"
        ),
    },
}

DEFAULT_SCOPE_EN = "the journal's stated aims and scope"
DEFAULT_SCOPE_ZH = "期刊公开的收稿范围"


def load_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def require(data: dict, key: str) -> str:
    value = str(data.get(key) or "").strip()
    if not value:
        raise ValueError(f"缺少必填字段: {key}")
    return value


def reason_map(data: dict) -> dict[str, dict]:
    items = data.get("reasons") or []
    return {str(r.get("code")): r for r in items if r.get("code")}


def validate(data: dict) -> None:
    for key in ("manuscript_id", "title", "journal", "author_name", "decision"):
        require(data, key)
    decision = data["decision"]
    if decision not in {"desk_reject", "return_to_author", "send_for_review"}:
        raise ValueError("decision 必须是 desk_reject / return_to_author / send_for_review")

    if decision == "desk_reject":
        primary = require(data, "primary_reason")
        if primary not in REASONS:
            raise ValueError(f"未知主因: {primary}")
        if primary == "format":
            raise ValueError("format 不能作主因；只有格式问题时请用 return_to_author")
        reasons = reason_map(data)
        if not reasons:
            raise ValueError("desk_reject 至少需要一个 reasons 条目")
        if primary not in reasons:
            raise ValueError("primary_reason 未出现在 reasons 列表中")
        for code, entry in reasons.items():
            if code not in REASONS:
                raise ValueError(f"未知理由: {code}")
            for key in ("evidence", "where", "finding_zh"):
                if not str(entry.get(key) or "").strip():
                    raise ValueError(f"{code} 缺少 {key}")
            if not entry.get("fixes_zh"):
                raise ValueError(f"{code} 缺少 fixes_zh")
        if "scope" in reasons:
            scope_conclusion = str(data.get("scope_conclusion") or "").strip()
            if scope_conclusion not in {"in-scope", "adjacent", "out-of-scope"}:
                raise ValueError("scope 理由需要 scope_conclusion（in-scope / adjacent / out-of-scope）")
            if scope_conclusion == "in-scope":
                raise ValueError("scope_conclusion 为 in-scope 时不能把 scope 写成桌拒理由")
            if scope_conclusion == "out-of-scope" and primary != "scope":
                raise ValueError("scope_conclusion 为 out-of-scope 时，scope 必须是主因")
            scope_search = data.get("scope_recent_search") or {}
            if not scope_search:
                raise ValueError("scope 理由需要 scope_recent_search（近 12 个月官网检索）")
            if scope_search.get("verdict") != "no_similar_article":
                raise ValueError("scope 理由要求 scope_recent_search.verdict = no_similar_article；有相似文章时应判 in-scope")
            for key in ("window", "keywords"):
                if not scope_search.get(key):
                    raise ValueError(f"scope_recent_search 缺少 {key}")
        else:
            scope_search = data.get("scope_recent_search") or {}
            if scope_search.get("verdict") == "similar_article_found":
                if data.get("scope_conclusion") != "in-scope":
                    raise ValueError("scope_recent_search 有相似文章时，scope_conclusion 必须是 in-scope")
                if not scope_search.get("matches"):
                    raise ValueError("similar_article_found 需要至少一个 matches 条目")
        secondary = data.get("secondary_reasons") or []
        if len(secondary) > 2:
            raise ValueError("secondary_reasons 最多 2 个")
        for code in secondary:
            if code not in REASONS:
                raise ValueError(f"未知次因: {code}")
            if code == primary:
                raise ValueError("次因不能与主因重复")
            if code not in reasons:
                raise ValueError(f"次因 {code} 未出现在 reasons 列表中")
        for key in ("preflight_summary", "scope_summary", "academic_summary"):
            require(data, key)
    elif decision == "return_to_author":
        if not data.get("required_fixes_en") or not data.get("required_fixes_zh"):
            raise ValueError("return_to_author 需要 required_fixes_en 和 required_fixes_zh")
    # send_for_review: optional tracking_url; no extra required fields

    for idx, entry in enumerate(data.get("additional_triggers") or [], 1):
        if not isinstance(entry, dict):
            raise ValueError(f"additional_triggers 第 {idx} 项必须是对象")
        code = str(entry.get("code") or "").strip()
        if code not in REASONS:
            raise ValueError(f"additional_triggers 第 {idx} 项理由未知: {code or '空'}")
        for key in ("finding_en", "finding_zh", "evidence", "where", "source"):
            if not str(entry.get(key) or "").strip():
                raise ValueError(f"additional_triggers 第 {idx} 项缺少 {key}")
        if not entry.get("fixes_zh"):
            raise ValueError(f"additional_triggers 第 {idx} 项缺少 fixes_zh")


def fmt(template: str, data: dict, reason: dict | None = None) -> str:
    reason = reason or {}
    return template.format(
        journal=data["journal"],
        scope_focus=reason.get("scope_focus_en") or data.get("journal_scope_focus") or DEFAULT_SCOPE_EN,
        short_reason=(
            reason.get("short_reason_en")
            or data.get("short_reason_en")
            or "the manuscript does not meet the journal's current requirements"
        ),
    )


def fmt_zh(template: str, data: dict, reason: dict | None = None) -> str:
    reason = reason or {}
    return template.format(
        journal=data["journal"],
        scope_focus=reason.get("scope_focus_zh") or data.get("journal_scope_focus_zh") or DEFAULT_SCOPE_ZH,
        short_reason=(
            reason.get("short_reason_zh")
            or data.get("short_reason_zh")
            or "稿件未达到本刊当前的要求"
        ),
    )


def ordered_reasons(data: dict) -> list[dict]:
    by_code = reason_map(data)
    order = [data["primary_reason"]] + list(data.get("secondary_reasons") or [])
    out = []
    for code in order:
        entry = dict(by_code[code])
        entry["code"] = code
        entry["role"] = "primary" if code == data["primary_reason"] else "secondary"
        out.append(entry)
    return out


def all_trigger_entries(data: dict) -> list[dict]:
    entries = ordered_reasons(data)
    for entry in data.get("additional_triggers") or []:
        item = dict(entry)
        item["role"] = "additional"
        entries.append(item)
    return entries


def additional_triggers_text_en(data: dict) -> str:
    items = data.get("additional_triggers") or []
    if not items:
        return ""
    lines = ["Additional grounds for rejection (verified during desk screening):"]
    for i, item in enumerate(items, 1):
        label = str(item.get("label_en") or item.get("code") or "Additional issue").strip()
        lines.append(f"{i}. {label}: {str(item.get('finding_en') or '').strip()}")
    return "\n".join(lines)


def additional_triggers_text_zh(data: dict) -> str:
    items = data.get("additional_triggers") or []
    if not items:
        return ""
    lines = ["其他立即拒稿依据（编辑初筛已核实）："]
    for i, item in enumerate(items, 1):
        label = str(item.get("label_zh") or REASONS[item["code"]]["label_zh"]).strip()
        lines.append(f"{i}. {label}：{str(item.get('finding_zh') or '').strip()}")
    return "\n".join(lines)


def render_all_triggers_zh(data: dict) -> str:
    role_labels = {"primary": "主因", "secondary": "次因", "additional": "附加触发点"}
    blocks = []
    for i, entry in enumerate(all_trigger_entries(data), 1):
        label = REASONS[entry["code"]]["label_zh"]
        role = role_labels.get(entry.get("role"), "附加触发点")
        finding = str(entry.get("finding_zh") or "未提供具体分析，需人工补充。").strip()
        evidence = str(entry.get("evidence") or "未提供证据").strip()
        where = str(entry.get("where") or "未标注位置").strip()
        source = str(entry.get("source") or "未标注来源").strip()
        fixes = entry.get("fixes_zh") or ["根据上述问题补充证据并修改稿件。"]
        fix_text = "；".join(str(x) for x in fixes)
        blocks.append(
            f"{i}. **{label}**（{entry['code']}，{role}）：{finding}\n"
            f"   - 证据：{evidence}\n"
            f"   - 位置：{where}\n"
            f"   - 来源：{source}\n"
            f"   - 修改：{fix_text}"
        )
    return "\n\n".join(blocks) or "无"


def advisory_block_en(data: dict) -> str:
    adv = data.get("submission_file_advisory") or {}
    if not adv:
        return ""
    lines = ["Real-submission file requirements (advisory; not a rejection ground):"]
    accepted = adv.get("accepted_input_formats") or []
    if accepted:
        lines.append("- Accepted for screening: " + ", ".join(str(x) for x in accepted))
    bad = adv.get("unacceptable_formats") or []
    if bad:
        lines.append("- Not acceptable for real submission:")
        lines.extend(f"  - {x}" for x in bad)
    required = adv.get("required_files") or []
    if required:
        lines.append("- Required for real submission:")
        lines.extend(f"  - {x}" for x in required)
    note = str(adv.get("notes") or "").strip()
    if note:
        lines.append(f"- Note: {note}")
    lines.append("Include this checklist in the decision letter.")
    return "\n".join(lines)


def advisory_block_zh(data: dict) -> str:
    adv = data.get("submission_file_advisory") or {}
    if not adv:
        return ""
    lines = ["真实投稿文件提示（输出层清单；不作为拒稿理由）："]
    accepted = adv.get("accepted_input_formats") or []
    if accepted:
        lines.append("- 可用于本次审阅的输入格式：" + "、".join(str(x) for x in accepted))
    bad = adv.get("unacceptable_formats_zh") or adv.get("unacceptable_formats") or []
    if bad:
        lines.append("- 真实投稿不接受的格式：")
        lines.extend(f"  - {x}" for x in bad)
    required = adv.get("required_files_zh") or adv.get("required_files") or []
    if required:
        lines.append("- 真实投稿需要的文件：")
        lines.extend(f"  - {x}" for x in required)
    note = str(adv.get("notes_zh") or adv.get("notes") or "").strip()
    if note:
        lines.append(f"- 说明：{note}")
    lines.append("完整清单并入决定信。")
    return "\n".join(lines)


def render_advisory_en(data: dict) -> str:
    adv = data.get("submission_file_advisory") or {}
    accepted = adv.get("accepted_input_formats") or []
    bad = adv.get("unacceptable_formats") or []
    required = adv.get("required_files") or []
    note = str(adv.get("notes") or "").strip()
    bad_text = "\n".join(f"- {x}" for x in bad) or "- None recorded."
    req_text = "\n".join(f"{i}. {x}" for i, x in enumerate(required, 1)) or "1. None recorded."
    return f"""# Real Submission File Advisory

- Manuscript: {data['manuscript_id']} — {data['title']}
- Journal: {data['journal']}

This advisory is output-level guidance for the real submission. It is not a desk-reject reason.

## Accepted for screening

{", ".join(str(x) for x in accepted) or "Any format supported by the screening script."}

## Not acceptable for real submission

{bad_text}

## Required for real submission

{req_text}

## Notes

{note or "None recorded."}

The screening input format does not affect the editorial decision. Check the journal's Guide for Authors before uploading.
"""


def render_advisory_zh(data: dict) -> str:
    adv = data.get("submission_file_advisory") or {}
    accepted = adv.get("accepted_input_formats") or []
    bad = adv.get("unacceptable_formats_zh") or adv.get("unacceptable_formats") or []
    required = adv.get("required_files_zh") or adv.get("required_files") or []
    note = str(adv.get("notes_zh") or adv.get("notes") or "").strip()
    bad_text = "\n".join(f"- {x}" for x in bad) or "- 未记录。"
    req_text = "\n".join(f"{i}. {x}" for i, x in enumerate(required, 1)) or "1. 未记录。"
    return f"""# 真实投稿文件提示

- 稿件：{data['manuscript_id']} — {data.get('title_zh') or data['title']}
- 期刊：{data['journal']}

本提示是给真实投稿使用的输出层清单，不作为拒稿理由。

## 本次审阅接受的输入格式

{"、".join(str(x) for x in accepted) or "预检脚本支持的任意格式。"}

## 真实投稿不接受的格式

{bad_text}

## 真实投稿需要的文件

{req_text}

## 说明

{note or "未记录。"}

输入格式不影响编辑决定；真实上传前请对照期刊作者指南核对。
"""


def reason_paragraph_en(data: dict, reason: dict) -> str:
    code = reason["code"]
    secondary = reason.get("role") == "secondary"
    key = "letter_secondary_en" if secondary and code in {"scope", "novelty"} else "letter_en"
    text = fmt(REASONS[code][key], data, reason)
    note = str(reason.get("letter_note_en") or "").strip()
    if note:
        text += " " + note
    if secondary and code not in {"format", "scope", "novelty"}:
        text = "In addition, " + text[0].lower() + text[1:]
    return text


def reason_paragraph_zh(data: dict, reason: dict) -> str:
    code = reason["code"]
    secondary = reason.get("role") == "secondary"
    key = "letter_secondary_zh" if secondary and code in {"scope", "novelty"} else "letter_zh"
    text = fmt_zh(REASONS[code][key], data, reason)
    note = str(reason.get("letter_note_zh") or "").strip()
    if note:
        text += note
    if secondary and code not in {"format", "scope", "novelty"}:
        text = "此外，" + text
    return text


def render_desk_reject_en(data: dict, include_advisory: bool = True) -> str:
    reasons = ordered_reasons(data)
    reason_text = "\n\n".join(reason_paragraph_en(data, r) for r in reasons)
    additional = additional_triggers_text_en(data)
    additional_text = f"\n\n{additional}" if additional else ""
    advisory = advisory_block_en(data) if include_advisory else ""
    advisory_text = f"\n\n{advisory}" if advisory else ""
    if data.get("primary_reason") in {"compliance", "ethics", "hard_limit"}:
        opening = (
            f"Thank you for submitting your manuscript to {data['journal']}. Following an initial "
            f"editorial assessment, I regret to inform you that your manuscript cannot be considered "
            f"for publication in {data['journal']}. The grounds for this decision are set out at the "
            f"end of this letter."
        )
        comments_intro = "The grounds for this decision are as follows:"
    else:
        opening = (
            f"Thank you for submitting your manuscript to {data['journal']}. I regret to inform you "
            f"that your manuscript does not reach the required quality standard of this journal and we "
            f"must therefore reject it. Please refer to the comments listed at the end of this letter "
            f"for details of why I reached this decision."
        )
        comments_intro = (
            f"Thank you for sending your above paper for possible publication in {data['journal']}. "
            f"Although it was felt that your research was quite interesting, we are publishing only the "
            f"most highly rated papers for publication in {data['journal']} in order to maintain our high "
            f"rankings and impact factor. Those papers that aren't selected typically could improve in a "
            f"number of areas such as a more thorough discussion of the design, development, testing and "
            f"evaluation results; clarifying the key significance of the research contribution; making "
            f"sure the references are the most recent in your paper's research field of relevance; "
            f"ascertaining that the research fits the aims and scope of the journal; and a better command "
            f"and flow of English writing throughout the paper."
        )
    return f"""Ref.: Ms. No. {data['manuscript_id']}
{data['title']}
{data['journal']}

Dear {data['author_name']},

{opening}

We appreciate your submitting your manuscript to this journal and for giving us the opportunity to consider your work.

Kind regards,

Handling Editor (simulated)
Editor
{data['journal']}

Comments:

{comments_intro}

{reason_text}{additional_text}{advisory_text}

We appreciate you submitting your manuscript to {data['journal']} and thank you for giving us the opportunity to consider your work.
"""


def render_desk_reject_zh(data: dict, include_advisory: bool = True) -> str:
    reasons = ordered_reasons(data)
    reason_text = "\n\n".join(reason_paragraph_zh(data, r) for r in reasons)
    additional = additional_triggers_text_zh(data)
    additional_text = f"\n\n{additional}" if additional else ""
    advisory = advisory_block_zh(data) if include_advisory else ""
    advisory_text = f"\n\n{advisory}" if advisory else ""
    if data.get("primary_reason") in {"compliance", "ethics", "hard_limit"}:
        opening = (
            f"感谢您向《{data['journal']}》投稿。经编辑部初步评估，很遗憾，您的稿件无法在本刊继续考虑发表。"
            f"具体依据见本信末尾。"
        )
        comments_intro = "决定依据如下："
    else:
        opening = (
            f"感谢您向《{data['journal']}》投稿。很遗憾，您的稿件未达到本刊要求的质量水平，我们不得不拒稿。"
            f"具体理由见本信末尾的意见。"
        )
        comments_intro = (
            f"感谢您将上述论文投至《{data['journal']}》考虑发表。尽管我们认为该研究具有一定意义，"
            f"但为了保持本刊的排名和影响因子，我们只发表评价最高的论文。未被选中的稿件通常可以在"
            f"以下方面改进：更充分地讨论设计、开发、测试与评估结果；更清楚地说明研究贡献的关键意义；"
            f"确保参考文献是该领域最新的；确认研究符合期刊的宗旨与范围；以及提高全文英文写作的流畅度。"
        )
    return f"""稿件编号：{data['manuscript_id']}
稿件标题：{data.get('title_zh') or data['title']}
期刊：{data['journal']}

尊敬的 {data['author_name']}：

{opening}

感谢您向本刊投稿，并感谢您给予我们考虑您工作的机会。

此致

处理编辑（模拟）
《{data['journal']}》

意见如下：

{comments_intro}

{reason_text}{additional_text}{advisory_text}

感谢您向《{data['journal']}》投稿，并感谢您给予我们考虑您工作的机会。
"""


def render_return_en(data: dict, include_advisory: bool = True) -> str:
    reason = str(data.get("return_reason_en") or "complete the required technical or formatting corrections").strip()
    fixes = data["required_fixes_en"]
    numbered = "\n".join(f"{i}. {x}" for i, x in enumerate(fixes, 1))
    advisory = advisory_block_en(data) if include_advisory else ""
    advisory_text = f"\n\n{advisory}" if advisory else ""
    return f"""Dear {data['author_name']},

Thank you for submitting your manuscript "{data['title']}" (Ref: {data['manuscript_id']}) to {data['journal']}.

We have completed the initial assessment and are returning your manuscript before external review so that you can {reason}. No external review has been undertaken at this stage.

Please address the following items and resubmit when ready:
{numbered}{advisory_text}

Sincerely,
Handling Editor (simulated)
{data['journal']}
"""


def render_return_zh(data: dict, include_advisory: bool = True) -> str:
    reason = str(data.get("return_reason_zh") or "完成必要的技术或格式修改").strip()
    fixes = data["required_fixes_zh"]
    numbered = "\n".join(f"{i}. {x}" for i, x in enumerate(fixes, 1))
    advisory = advisory_block_zh(data) if include_advisory else ""
    advisory_text = f"\n\n{advisory}" if advisory else ""
    return f"""尊敬的 {data['author_name']}：

感谢您向《{data['journal']}》投稿《{data['title']}》（稿件编号：{data['manuscript_id']}）。

我们已完成初步评估，现退回您的稿件，请您先{reason}。本阶段尚未进入外审。

请逐项处理以下问题后重新提交：
{numbered}{advisory_text}

此致

处理编辑（模拟）
《{data['journal']}》
"""


def render_send_en(data: dict, include_advisory: bool = True) -> str:
    tracking = str(data.get("tracking_url") or "").strip()
    if tracking:
        body = f"""Your submitted manuscript is currently under review. You can track the status of your
submission in Editorial Manager, or track the review status in more detail using
Track your submission here:
{tracking}

This page will remain active until the peer review process for your submission is
completed. You can visit the page whenever you like to check the progress of your
submission. The page does not require a login, so you can also share the link with your
co-authors."""
    else:
        body = """Your submitted manuscript has been sent for external review. You can track its status in
Editorial Manager. No action is required from you at this stage. We will contact you when
the review process is complete."""
    advisory = advisory_block_en(data) if include_advisory else ""
    advisory_text = f"\n\n{advisory}" if advisory else ""
    return f"""Manuscript Number: {data['manuscript_id']}
Manuscript Title: {data['title']}
Journal: {data['journal']}

Dear {data['author_name']},

{body}{advisory_text}

We hope you find this service useful.

Kind regards,
Journal Office of {data['journal']} (simulated)
"""


def render_send_zh(data: dict, include_advisory: bool = True) -> str:
    tracking = str(data.get("tracking_url") or "").strip()
    if tracking:
        body = f"""您提交的稿件目前正在审稿中。您可以在 Editorial Manager 中查看稿件状态，或通过以下链接更详细地跟踪审稿进度：
{tracking}

该页面将在您的稿件同行评审流程结束前保持有效。您可以随时访问该页面查看进度。该页面无需登录，也可以分享给共同作者。"""
    else:
        body = """您提交的稿件已送外审。您可以在 Editorial Manager 中查看状态。此阶段无需您操作；评审完成后我们会与您联系。"""
    advisory = advisory_block_zh(data) if include_advisory else ""
    advisory_text = f"\n\n{advisory}" if advisory else ""
    return f"""稿件编号：{data['manuscript_id']}
稿件标题：{data.get('title_zh') or data['title']}
期刊：{data['journal']}

尊敬的 {data['author_name']}：

{body}{advisory_text}

希望这项服务对您有帮助。

此致

《{data['journal']}》编辑部（模拟）
"""


def default_resubmission_advice_en(code: str) -> str:
    return {
        "scope": "Consider a journal with a closer scope match and reposition the introduction, contribution, and application around that journal's aims and scope.",
        "novelty": "Add a point-by-point comparison with the closest prior work and clarify the remaining delta; if the delta is still insufficient, consider consolidating the work or transferring to a better-fit journal.",
        "quality": "Strengthen the key validation, analysis, and baseline experiments so that the study forms a complete evidence chain before resubmission.",
        "method": "Correct the methodological or statistical issue, add the necessary controls and reproducibility details, and reassess whether the conclusions still hold.",
        "completeness": "Add the missing experiments, controls, and data so that the preliminary observation becomes a complete study.",
        "significance": "Reframe the contribution and readership; if the contribution remains marginal, transfer to a journal with a better positional fit.",
        "english": "Obtain professional language editing so that editors and reviewers can accurately assess the scientific content.",
        "format": "Correct the formatting, declarations, and submission materials according to the Guide for Authors before resubmitting.",
        "hard_limit": "Reduce the page count, references, abstract, title, keywords, or highlights to the journal's mandatory limits; a new submission and screening cycle are required.",
        "ethics": "Resolve the ethical or integrity issue, preserve the evidence, and contact the journal before considering resubmission.",
        "compliance": "Complete the required disclosures, author information, and submission materials, and reconcile the author list and contribution statement.",
        "article_type": "Transfer to a journal that accepts the article type or rewrite the manuscript into an accepted article type.",
    }.get(code, "Address the primary issue and reassess the manuscript before resubmission or transfer.")


def default_resubmission_advice(code: str) -> str:
    return {
        "scope": "优先考虑 scope 更匹配的期刊；按目标刊的 Aims & Scope 重新定位引言、贡献与应用场景。",
        "novelty": "先补充与最近前作的逐点对比，明确本文的增量；若增量仍不足，考虑合并工作或改投更匹配的期刊。",
        "quality": "先补足关键验证、分析与对比实验，使研究形成闭环，再考虑重投。",
        "method": "先修正方法或统计问题，补充对照与可复现细节，再重新评估结论是否仍成立。",
        "completeness": "先补关键实验、对照和数据，使稿件从初步观察变成完整研究，再考虑重投。",
        "significance": "重新界定贡献与读者群；若贡献确实边际，优先改投定位更合适的期刊。",
        "english": "先完成专业语言润色，确保编辑和审稿人能准确理解学术内容，再投同刊或其他刊。",
        "format": "先按 Guide for Authors 完成格式、声明和材料修改，再重新投稿。",
        "hard_limit": "先按 Guide 的硬性限额压缩页数、参考文献、摘要、标题、关键词或 highlights；本次硬限额拒稿不因修改而自动撤销，需重新投稿并重新初筛。",
        "ethics": "先解决伦理/诚信问题，保留完整证据并与编辑部沟通，再考虑重投。",
        "compliance": "先补全 Guide for Authors 要求的强制披露、作者信息与投稿材料，统一作者名单和贡献声明，再重新投稿。",
        "article_type": "改投接受该文章类型的期刊，或按目标刊要求把稿件重写为对应的文章类型。",
    }.get(code, "根据主因逐项修复后，再评估重投或改投。")


def render_analysis_zh(data: dict) -> str:
    reasons = ordered_reasons(data)
    primary = reasons[0]
    secondary = reasons[1:]
    primary_label = REASONS[primary["code"]]["label_zh"]
    secondary_labels = "、".join(REASONS[r["code"]]["label_zh"] for r in secondary) or "无"
    confidence = str(primary.get("confidence") or "未标注")
    sections = []
    for i, r in enumerate(reasons, 1):
        label = REASONS[r["code"]]["label_zh"]
        role = "主因" if r["role"] == "primary" else "次因"
        intro = REASONS[r["code"]]["analysis_intro_zh"]
        finding = str(r.get("finding_zh") or "未提供具体分析，需人工补充。").strip()
        evidence = str(r.get("evidence") or "未提供证据").strip()
        where = str(r.get("where") or "未标注位置").strip()
        source = str(r.get("source") or "未标注来源").strip()
        conf = str(r.get("confidence") or "未标注").strip()
        fixes = r.get("fixes_zh") or ["根据上述问题补充证据并修改稿件。"]
        fix_text = "\n".join(f"{j}. {x}" for j, x in enumerate(fixes, 1))
        sections.append(
            f"""### R{i}. {label}（{r['code']}，{role}）

**编辑看到的证据：** {evidence}

- 位置：{where}
- 来源：{source}
- 置信度：{conf}

**为什么构成桌拒：** {intro}{finding}

**对应决定信：** Comments 第 {i + 1} 段（{role}）。

**修改建议：**
{fix_text}"""
        )
    advice = str(data.get("resubmission_advice_zh") or default_resubmission_advice(primary["code"])).strip()
    uncertainties = data.get("uncertainties_zh") or ["无"]
    unc_text = "\n".join(f"- {x}" for x in uncertainties)
    scope_search = data.get("scope_recent_search") or {}
    if scope_search:
        matches = scope_search.get("matches") or []
        match_text = "\n".join(
            f"  - {m.get('title')}（{m.get('date')}，{m.get('doi') or m.get('url') or '无 DOI'}）"
            for m in matches
        ) or "  - 无"
        scope_recent_text = (
            f"- 近 12 个月官网检索：{scope_search.get('verdict') or '未记录'}\n"
            f"- 检索窗口：{scope_search.get('window') or '未记录'}\n"
            f"- 检索词：{', '.join(scope_search.get('keywords') or []) or '未记录'}\n"
            f"- 匹配文章：\n{match_text}"
        )
    else:
        scope_recent_text = "未记录最近 12 个月官网发文核验。"
    priorities = [
        f"1. 先处理主因：{primary_label}（R1）。",
        f"2. 再处理次因：{secondary_labels}。",
        "3. 最后逐项处理第四节的附加触发点；全部修复并统一材料后再评估重投或改投。",
    ]
    priorities_text = "\n".join(priorities)
    sections_text = (chr(10) + chr(10)).join(sections)
    all_triggers_text = render_all_triggers_zh(data)
    advisory_text = advisory_block_zh(data) or "未记录。"
    return f"""# 桌拒分析报告

- 稿件编号：{data['manuscript_id']}
- 稿件标题：{data.get('title_zh') or data['title']}
- 目标期刊：{data['journal']}
- 决定：Desk Reject
- 主因：{primary_label}（{primary['code']}）
- 次因：{secondary_labels}
- 主因置信度：{confidence}

## 一、结论摘要

本稿在编辑初筛阶段被桌拒。主因是**{primary_label}**；次因是**{secondary_labels}**。除决定信中的主因/次因外，编辑部在初筛中核实的全部立即拒稿触发点均在第四节列出。下面按决定信中的理由顺序逐条说明编辑看到了什么、为什么这足以构成桌拒，以及作者可以如何修改。

## 二、初筛依据

### 技术预检

{str(data.get('preflight_summary') or '未记录').strip()}

### Scope 核验

- 结论：{str(data.get('scope_conclusion') or '未记录').strip()}
- 摘要：{str(data.get('scope_summary') or '未记录').strip()}

{scope_recent_text}

### 学术初筛

{str(data.get('academic_summary') or '未记录').strip()}

## 三、桌拒原因逐条分析

{sections_text}

## 四、全部立即拒稿触发点

以下清单合并主因、次因与附加触发点，供作者一次性看到全部已核实的桌拒依据。

{all_triggers_text}

## 五、修改优先级

{priorities_text}

## 六、重投/改投建议

{advice}

## 七、真实投稿文件提示

{advisory_text}

## 八、仍需人工确认

{unc_text}
"""


def advisory_details_en(data: dict) -> str:
    adv = data.get("submission_file_advisory") or {}
    if not adv:
        return ""
    lines = ["## Real-submission notes", ""]
    accepted = adv.get("accepted_input_formats") or []
    if accepted:
        lines.append("- Accepted for screening: " + ", ".join(str(x) for x in accepted))
    bad = adv.get("unacceptable_formats") or []
    if bad:
        lines.append("- Not acceptable for real submission:")
        lines.extend(f"  - {x}" for x in bad)
    required = adv.get("required_files") or []
    if required:
        lines.append("- Required for real submission:")
        lines.extend(f"  - {x}" for x in required)
    note = str(adv.get("notes") or "").strip()
    if note:
        lines.append(f"- Note: {note}")
    return "\n".join(lines)


def advisory_details_zh(data: dict) -> str:
    adv = data.get("submission_file_advisory") or {}
    if not adv:
        return ""
    lines = ["## 真实投稿注意事项", ""]
    accepted = adv.get("accepted_input_formats") or []
    if accepted:
        lines.append("- 可用于本次审阅的输入格式：" + "、".join(str(x) for x in accepted))
    bad = adv.get("unacceptable_formats_zh") or adv.get("unacceptable_formats") or []
    if bad:
        lines.append("- 真实投稿不接受的格式：")
        lines.extend(f"  - {x}" for x in bad)
    required = adv.get("required_files_zh") or adv.get("required_files") or []
    if required:
        lines.append("- 真实投稿需要的文件：")
        lines.extend(f"  - {x}" for x in required)
    note = str(adv.get("notes_zh") or adv.get("notes") or "").strip()
    if note:
        lines.append(f"- 说明：{note}")
    return "\n".join(lines)


def screening_notes_en(data: dict) -> str:
    sections = ["## Screening notes and action items", ""]
    for label, key in (
        ("Technical preflight", "preflight_summary"),
        ("Scope assessment", "scope_summary"),
        ("Academic assessment", "academic_summary"),
    ):
        value = str(data.get(f"{key}_en") or data.get(key) or "").strip()
        if value and not re.search(r"[\u3400-\u9fff]", value):
            sections += [f"### {label}", "", value, ""]
    triggers = data.get("additional_triggers") or []
    if triggers:
        sections += ["### Additional verified grounds", ""]
        for index, item in enumerate(triggers, 1):
            label = str(item.get("label_en") or item.get("code") or "Additional issue").strip()
            finding = str(item.get("finding_en") or "").strip()
            evidence = str(item.get("evidence") or "").strip()
            where = str(item.get("where") or "").strip()
            source = str(item.get("source") or "").strip()
            sections.append(f"{index}. **{label}**: {finding}")
            if evidence:
                sections.append(f"   - Evidence: {evidence}")
            if where:
                sections.append(f"   - Location: {where}")
            if source:
                sections.append(f"   - Source: {source}")
        sections.append("")
    advice = str(data.get("resubmission_advice_en") or "").strip()
    if not advice and data.get("decision") == "desk_reject":
        advice = default_resubmission_advice_en(data.get("primary_reason", ""))
    if advice:
        sections += ["### Resubmission or transfer advice", "", advice, ""]
    uncertainties = data.get("uncertainties_en") or []
    if uncertainties:
        sections += ["### Items requiring confirmation", ""]
        sections.extend(f"- {item}" for item in uncertainties)
        sections.append("")
    advisory = advisory_details_en(data)
    if advisory:
        sections += [advisory, ""]
    return "\n".join(sections).rstrip()


def screening_notes_zh(data: dict) -> str:
    sections = ["## 初筛说明与注意事项", ""]
    for label, key in (
        ("技术预检", "preflight_summary"),
        ("Scope 核验", "scope_summary"),
        ("学术初筛", "academic_summary"),
    ):
        value = str(data.get(key) or "").strip()
        if value:
            sections += [f"### {label}", "", value, ""]
    triggers = data.get("additional_triggers") or []
    if triggers:
        sections += ["### 其他已核实触发点", ""]
        for index, item in enumerate(triggers, 1):
            label = str(item.get("label_zh") or REASONS[item["code"]]["label_zh"]).strip()
            finding = str(item.get("finding_zh") or "").strip()
            evidence = str(item.get("evidence") or "").strip()
            where = str(item.get("where") or "").strip()
            source = str(item.get("source") or "").strip()
            sections.append(f"{index}. **{label}**：{finding}")
            if evidence:
                sections.append(f"   - 证据：{evidence}")
            if where:
                sections.append(f"   - 位置：{where}")
            if source:
                sections.append(f"   - 来源：{source}")
        sections.append("")
    advice = str(data.get("resubmission_advice_zh") or default_resubmission_advice(data.get("primary_reason", ""))).strip()
    if advice and data.get("decision") == "desk_reject":
        sections += ["### 重投或改投建议", "", advice, ""]
    uncertainties = data.get("uncertainties_zh") or []
    if uncertainties:
        sections += ["### 仍需人工确认", ""]
        sections.extend(f"- {item}" for item in uncertainties)
        sections.append("")
    advisory = advisory_details_zh(data)
    if advisory:
        sections += [advisory, ""]
    return "\n".join(sections).rstrip()


def render_decision_en(data: dict) -> str:
    if data["decision"] == "desk_reject":
        base = render_desk_reject_en(data, include_advisory=False)
    elif data["decision"] == "return_to_author":
        base = render_return_en(data, include_advisory=False)
    else:
        base = render_send_en(data, include_advisory=False)
    return base.rstrip() + "\n\n" + screening_notes_en(data) + "\n"


def render_decision_zh(data: dict) -> str:
    if data["decision"] == "desk_reject":
        base = render_desk_reject_zh(data, include_advisory=False)
    elif data["decision"] == "return_to_author":
        base = render_return_zh(data, include_advisory=False)
    else:
        base = render_send_zh(data, include_advisory=False)
    return base.rstrip() + "\n\n" + screening_notes_zh(data) + "\n"


def resolve_languages(data: dict, requested: str) -> list[tuple[str, str]]:
    if requested == "both":
        return [("en", "_en"), ("zh", "_zh")]
    if requested in {"en", "zh"}:
        return [(requested, "")]
    language = str(data.get("language") or data.get("lang") or data.get("output_language") or "").lower()
    if language in {"en", "zh"}:
        return [(language, "")]
    return [("en", "")]


def clean_generated_outputs(out_dir: Path) -> None:
    patterns = (
        "editor_decision*.md", "editor_decision*.docx",
        "decision_letter_*.md", "decision_letter_*.docx",
        "send_for_review_letter_*.md", "send_for_review_letter_*.docx",
        "desk_reject_analysis_zh.*",
        "submission_file_advisory_*.*",
    )
    for pattern in patterns:
        for path in out_dir.glob(pattern):
            if path.is_file():
                path.unlink()


def write_file(out_dir: Path, name: str, text: str) -> Path:
    path = out_dir / name
    path.write_text(text, encoding="utf-8")
    return path


def write_docx_from_markdown(path: Path, text: str) -> None:
    import docx

    document = docx.Document()
    for line in text.splitlines():
        stripped = line.rstrip()
        if not stripped.strip():
            document.add_paragraph("")
            continue
        heading = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if heading:
            level = min(len(heading.group(1)), 4)
            document.add_heading(re.sub(r"\*\*(.*?)\*\*", r"\1", heading.group(2)), level=level)
            continue
        bullet = re.match(r"^\s*[-*]\s+(.*)$", stripped)
        if bullet:
            document.add_paragraph(re.sub(r"\*\*(.*?)\*\*", r"\1", bullet.group(1)), style="List Bullet")
            continue
        numbered = re.match(r"^\s*(\d+)\.\s+(.*)$", stripped)
        if numbered:
            numbered_text = re.sub(r"\*\*(.*?)\*\*", r"\1", numbered.group(2))
            document.add_paragraph(f"{numbered.group(1)}. {numbered_text}", style="List Number")
            continue
        document.add_paragraph(re.sub(r"\*\*(.*?)\*\*", r"\1", stripped))
    document.save(str(path))


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Render one editorial decision in Markdown and Word.")
    parser.add_argument("decision_json", help="path to desk_decision.json")
    parser.add_argument("--out-dir", required=True, help="deliverable directory, e.g. deliverables/初筛")
    parser.add_argument("--lang", choices=["auto", "en", "zh", "both"], default="auto")
    parser.add_argument("--no-docx", action="store_true", help="Write Markdown only")
    args = parser.parse_args(argv)
    if not args.no_docx:
        try:
            import docx  # noqa: F401
        except Exception:
            print("python-docx 未安装；Word 是默认交付格式，请先安装 python-docx。", file=sys.stderr)
            return 2
    try:
        data = load_json(Path(args.decision_json))
        validate(data)
    except Exception as exc:
        print(f"desk decision 无效: {exc}", file=sys.stderr)
        return 2
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    clean_generated_outputs(out_dir)
    written: list[Path] = []
    for lang, suffix in resolve_languages(data, args.lang):
        text = render_decision_en(data) if lang == "en" else render_decision_zh(data)
        md_path = write_file(out_dir, f"editor_decision{suffix}.md", text)
        written.append(md_path)
        if not args.no_docx:
            docx_path = md_path.with_suffix(".docx")
            write_docx_from_markdown(docx_path, text)
            written.append(docx_path)
    for path in written:
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
