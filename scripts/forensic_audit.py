#!/usr/bin/env python3
import argparse
import json
import sys
from pathlib import Path

AUDIT_LAYERS = {
    "arithmetic",
    "metric_bounds",
    "prose_table_figure",
    "aggregation_unit",
    "provenance_leakage",
    "dispersion_sensitivity",
    "reproducibility",
}
COVERAGE_STATUSES = {"passed", "finding", "not_assessable"}
FINDING_STATUSES = {
    "confirmed_internal_error",
    "aggregation_ambiguity",
    "provenance_gap",
    "suspected_duplication",
    "unresolved_input_needed",
    "not_assessable",
}


def is_one_of(value, options):
    return isinstance(value, str) and value in options


def validate_audit(data):
    errors = []
    if not isinstance(data, dict):
        return ["forensic audit must be an object"]
    for field in ("schema_version", "journal", "round", "manuscript_version", "coverage", "findings", "limitations"):
        if field not in data:
            errors.append(f"missing field {field}")
    for field in ("schema_version", "journal", "round", "manuscript_version"):
        if not isinstance(data.get(field), str):
            errors.append(f"{field} must be a string")
    if data.get("reviewer_reports_frozen") is not True:
        errors.append("reviewer_reports_frozen must be true")

    coverage = data.get("coverage")
    if not isinstance(coverage, list):
        errors.append("coverage must be a list")
        coverage = []
    seen_layers = set()
    coverage_by_layer = {}
    for index, item in enumerate(coverage, 1):
        if not isinstance(item, dict):
            errors.append(f"coverage #{index} must be an object")
            continue
        layer = item.get("layer")
        if not is_one_of(layer, AUDIT_LAYERS):
            errors.append(f"coverage #{index} invalid layer {layer!r}")
        elif layer in seen_layers:
            errors.append(f"coverage contains duplicate layer {layer!r}")
        else:
            seen_layers.add(layer)
            coverage_by_layer[layer] = item
        if not is_one_of(item.get("status"), COVERAGE_STATUSES):
            errors.append(f"coverage #{index} invalid status")
        notes = item.get("notes")
        if not isinstance(notes, str) or not notes.strip():
            errors.append(f"coverage #{index} notes must be non-empty")
    missing_layers = AUDIT_LAYERS - seen_layers
    if missing_layers:
        errors.append(f"coverage missing layers: {', '.join(sorted(missing_layers))}")

    findings = data.get("findings")
    if not isinstance(findings, list):
        errors.append("findings must be a list")
        findings = []
    seen_ids = set()
    for index, finding in enumerate(findings, 1):
        if not isinstance(finding, dict):
            errors.append(f"finding #{index} must be an object")
            continue
        audit_id = finding.get("audit_id")
        if not isinstance(audit_id, str) or not audit_id.strip():
            errors.append(f"finding #{index} audit_id must be non-empty")
        elif audit_id in seen_ids:
            errors.append(f"duplicate audit_id {audit_id!r}")
        else:
            seen_ids.add(audit_id)
        layer = finding.get("layer")
        if not is_one_of(layer, AUDIT_LAYERS):
            errors.append(f"finding #{index} invalid layer {layer!r}")
        elif coverage_by_layer.get(layer, {}).get("status") != "finding":
            errors.append(f"finding #{index} layer {layer!r} must have coverage status finding")
        if not is_one_of(finding.get("status"), FINDING_STATUSES):
            errors.append(f"finding #{index} invalid status")
        if not isinstance(finding.get("blocking"), bool):
            errors.append(f"finding #{index} blocking must be boolean")
        for field in (
            "location", "claim_pointer", "evidence_pointer", "check",
            "result", "impact", "resolution_test",
        ):
            value = finding.get(field)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"finding #{index} {field} must be non-empty")
        overlap = finding.get("reviewer_overlap")
        if not isinstance(overlap, list) or any(not isinstance(item, str) for item in overlap):
            errors.append(f"finding #{index} reviewer_overlap must be a list of strings")

    limitations = data.get("limitations")
    if not isinstance(limitations, list) or any(
        not isinstance(item, str) or not item.strip() for item in limitations
    ):
        errors.append("limitations must be a list of non-empty strings")
        limitations = []
    finding_layers = {
        finding.get("layer") for finding in findings
        if isinstance(finding, dict) and is_one_of(finding.get("layer"), AUDIT_LAYERS)
    }
    for layer, item in coverage_by_layer.items():
        if item.get("status") == "finding" and layer not in finding_layers:
            errors.append(f"coverage layer {layer!r} has status finding but no matching finding")
        if item.get("status") == "not_assessable" and not limitations:
            errors.append(f"coverage layer {layer!r} is not_assessable but limitations are empty")
    if any(
        isinstance(finding, dict) and finding.get("status") == "not_assessable"
        for finding in findings
    ) and not limitations:
        errors.append("not_assessable findings require non-empty limitations")
    return errors


def render_markdown(data):
    lines = [
        "# 编辑取证一致性审计（内部）",
        "",
        f"- 期刊：{data.get('journal') or '未填写'}",
        f"- 轮次：{data.get('round') or '未填写'}",
        f"- 稿件版本：{data.get('manuscript_version') or '未填写'}",
        "",
        "## 审计边界",
        "",
        "- 本审计在全部审稿报告冻结后执行，不反馈给审稿人，也不改写冻结报告。",
        "- 审计发现与审稿人共识分开记录；没有独立审稿人命中时，不得称为共识。",
        "",
        "## 覆盖检查",
        "",
        "| 审计层 | 状态 | 说明 |",
        "|---|---|---|",
    ]
    for item in data.get("coverage", []):
        lines.append(
            f"| {item.get('layer', '')} | {item.get('status', '')} | {str(item.get('notes', '')).replace('|', '/')} |"
        )
    lines += [
        "",
        "## 编辑审计发现",
        "",
        "以下内容是编辑审计发现，不是审稿人共识。",
        "",
    ]
    findings = data.get("findings", [])
    if not findings:
        lines.append("未记录审计发现。")
    for finding in findings:
        overlap = ", ".join(finding.get("reviewer_overlap", [])) or "无"
        lines += [
            f"### {finding.get('audit_id', '')} · {finding.get('status', '')}",
            "",
            f"- 是否阻断：{'是' if finding.get('blocking') else '否'}",
            f"- 审计层：{finding.get('layer', '')}",
            f"- 位置：{finding.get('location', '')}",
            f"- 主张指针：{finding.get('claim_pointer', '')}",
            f"- 证据指针：{finding.get('evidence_pointer', '')}",
            f"- 检查：{finding.get('check', '')}",
            f"- 结果：{finding.get('result', '')}",
            f"- 影响：{finding.get('impact', '')}",
            f"- 解决标准：{finding.get('resolution_test', '')}",
            f"- 审稿人重叠：{overlap}",
            "",
        ]
    lines += ["## 审稿人共识", "", "本文件不生成审稿人共识；共识只来自冻结的独立审稿报告。", ""]
    limitations = data.get("limitations", [])
    if limitations:
        lines += ["## 未核验范围", ""]
        lines.extend(f"- {item}" for item in limitations)
        lines.append("")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Validate and render a frozen-review forensic audit.")
    parser.add_argument("audit_json", help="Path to forensic_audit.json")
    parser.add_argument("--out-dir", required=True, help="Output directory")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except OSError:
            pass
    try:
        data = json.loads(Path(args.audit_json).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"failed to read audit: {exc}", file=sys.stderr)
        return 2
    errors = validate_audit(data)
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 2
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "forensic_audit.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "forensic_audit_zh.md").write_text(render_markdown(data), encoding="utf-8")
    print(f"wrote {out_dir / 'forensic_audit.json'} and {out_dir / 'forensic_audit_zh.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
