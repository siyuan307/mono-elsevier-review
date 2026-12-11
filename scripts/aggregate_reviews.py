#!/usr/bin/env python3
import argparse
import json
import re
import sys
from collections import Counter
from difflib import SequenceMatcher
from itertools import combinations
from pathlib import Path

import forensic_audit

RECOMMENDATION_RANK = {
    "Accept": 5,
    "Minor Revision": 4,
    "Major Revision": 3,
    "Reject and Resubmit": 2,
    "Reject": 1,
}
VALID_RECOMMENDATIONS = set(RECOMMENDATION_RANK)
VALID_SEVERITIES = {"fatal", "major", "minor"}
VALID_DIMENSIONS = {
    "novelty", "method", "statistics", "reproducibility",
    "clarity", "significance", "ethics", "scope", "other",
}
VALID_ISSUE_TYPES = {
    "incorrect_result", "proof_gap", "missing_specification",
    "unclear_exposition", "inapplicable", "unconfirmed_suspicion", "style",
}

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "are", "was",
    "were", "has", "have", "had", "not", "but", "its", "their", "they",
    "you", "your", "our", "can", "could", "should", "would", "may",
    "might", "than", "then", "into", "about", "also", "more", "most",
    "some", "such", "only", "very", "which", "what", "when", "where",
    "why", "how", "all", "any", "both", "each", "other", "same", "does",
    "did", "doing", "been", "being", "over", "under", "between", "within",
}

DIMENSION_QUESTIONS = {
    "novelty": (
        "Does the manuscript establish a sufficiently distinct contribution "
        "relative to the nearest related work it cites? Cite exact evidence."
    ),
    "method": (
        "Is the method specification and validation sufficient to support the "
        "central claims? Cite exact evidence."
    ),
    "statistics": (
        "Are the baselines, ablations, metrics, and statistical analyses "
        "sufficient and correctly reported? Cite exact evidence."
    ),
    "reproducibility": (
        "Is the manuscript sufficiently reproducible from the details provided? "
        "Cite exact evidence."
    ),
    "clarity": (
        "Does the presentation materially impede understanding of the method or "
        "claims? Cite exact evidence."
    ),
    "significance": (
        "Is the claimed significance supported and appropriately scoped? Cite "
        "exact evidence."
    ),
    "ethics": (
        "Are there ethical concerns that affect the validity or acceptability of "
        "the work? Cite exact evidence."
    ),
    "scope": (
        "Does the manuscript fit the journal's scope? Cite the journal's scope "
        "and the manuscript's evidence."
    ),
    "other": (
        "Is the disputed issue material to the central claims? Cite exact evidence."
    ),
}

MISSING_RE = re.compile(
    r"\b(not reported|not provided|not available|missing|absent|"
    r"does not report|does not provide|no ablation|no baseline|"
    r"no code|no data|unavailable)\b",
    re.I,
)
PRESENT_RE = re.compile(
    r"\b(reported|provided|available|present|shown|exists|"
    r"in table|in figure|can be found)\b",
    re.I,
)


def tokenize(text):
    words = re.findall(r"[a-z0-9]+", str(text or "").lower())
    return {w for w in words if len(w) > 2 and w not in STOPWORDS}


def jaccard(a, b):
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def issue_text(issue):
    parts = [
        issue.get("claim", ""),
        issue.get("evidence", ""),
        issue.get("requested_action", ""),
    ]
    location = issue.get("location")
    if isinstance(location, dict):
        parts.extend(str(value) for value in location.values())
    return " ".join(str(part) for part in parts if part)


def issue_tokens(issue):
    return tokenize(issue_text(issue))


def load_reviews(review_dir):
    directory = Path(review_dir)
    if not directory.exists():
        raise ValueError(f"review directory not found: {directory}")
    reviews = []
    for path in sorted(directory.glob("reviewer*.json")):
        if path.name in {"reviewer_pool.json", "reviewer_ledger.json"}:
            continue
        if path.name.endswith("_bundle.json"):
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError(f"invalid JSON in {path.name}: {exc}") from exc
        if not isinstance(data, dict) or "reviewer_id" not in data:
            continue
        data["_source"] = path.name
        reviews.append(data)
    if not reviews:
        raise ValueError(f"no reviewer JSON found in {directory}")
    return reviews


def is_one_of(value, options):
    return isinstance(value, str) and value in options


def validate_review(data, source):
    if not isinstance(data, dict):
        return [f"{source}: review must be an object"]
    errors = []
    required = [
        "schema_version", "reviewer_id", "journal", "manuscript_version",
        "reviewer_level", "summary", "central_claims", "significance_novelty",
        "coverage", "strengths", "issues", "questions", "acceptance_case",
        "rejection_case", "recommendation", "recommendation_rationale",
        "confidence", "confidential_to_editor", "self_check",
    ]
    for field in required:
        if field not in data:
            errors.append(f"{source}: missing field {field}")
    for field in (
        "schema_version", "reviewer_id", "journal", "manuscript_version",
        "summary", "significance_novelty", "recommendation_rationale",
        "confidential_to_editor",
    ):
        if not isinstance(data.get(field), str):
            errors.append(f"{source}: {field} must be a string")
    if not is_one_of(data.get("reviewer_level"), {"L1", "L2", "L3", "L4", "L5"}):
        errors.append(f"{source}: invalid reviewer_level {data.get('reviewer_level')!r}")
    for field in ("central_claims", "strengths", "questions", "acceptance_case", "rejection_case"):
        if not isinstance(data.get(field), list):
            errors.append(f"{source}: {field} must be a list")
    for index, claim in enumerate(data.get("central_claims", []) if isinstance(data.get("central_claims"), list) else [], 1):
        if not isinstance(claim, dict):
            errors.append(f"{source}: central_claims #{index} must be an object")
            continue
        for field in ("id", "claim", "support", "evidence"):
            if not isinstance(claim.get(field), str):
                errors.append(f"{source}: central_claims #{index} {field} must be a string")
        if not is_one_of(claim.get("support"), {"supported", "partial", "unsupported", "unverifiable"}):
            errors.append(f"{source}: central_claims #{index} invalid support")
    for index, strength in enumerate(data.get("strengths", []) if isinstance(data.get("strengths"), list) else [], 1):
        if not isinstance(strength, dict):
            errors.append(f"{source}: strengths #{index} must be an object")
            continue
        for field in ("claim", "evidence"):
            if not isinstance(strength.get(field), str):
                errors.append(f"{source}: strengths #{index} {field} must be a string")
    for field in ("questions", "acceptance_case", "rejection_case"):
        values = data.get(field)
        if isinstance(values, list) and any(not isinstance(value, str) for value in values):
            errors.append(f"{source}: {field} must contain strings")
    recommendation = data.get("recommendation")
    if not is_one_of(recommendation, VALID_RECOMMENDATIONS):
        errors.append(f"{source}: invalid recommendation {recommendation!r}")
    confidence = data.get("confidence")
    if type(confidence) is not int or not 1 <= confidence <= 5:
        errors.append(f"{source}: confidence must be an integer 1-5")
    issues = data.get("issues", [])
    if not isinstance(issues, list):
        errors.append(f"{source}: issues must be a list")
        issues = []
    seen_issue_keys = set()
    for index, issue in enumerate(issues, 1):
        if not isinstance(issue, dict):
            errors.append(f"{source}: issue #{index} must be an object")
            continue
        for field in (
            "id", "issue_key", "type", "dimension", "severity", "claim",
            "location", "evidence", "requested_action", "confidence",
            "decision_critical",
        ):
            if field not in issue:
                errors.append(f"{source}: issue #{index} missing {field}")
        issue_id = issue.get("id")
        if not isinstance(issue_id, str) or not issue_id.strip():
            errors.append(f"{source}: issue #{index} id must be non-empty")
        if not isinstance(issue.get("decision_critical"), bool):
            errors.append(f"{source}: issue #{index} decision_critical must be boolean")
        issue_key = issue.get("issue_key")
        if not isinstance(issue_key, str) or not issue_key.strip():
            errors.append(f"{source}: issue #{index} issue_key must be non-empty")
        else:
            normalized_key = issue_key.strip().lower()
            if normalized_key in seen_issue_keys:
                errors.append(f"{source}: duplicate issue_key {issue_key!r}")
            seen_issue_keys.add(normalized_key)
        for field in ("claim", "evidence", "requested_action"):
            value = issue.get(field)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{source}: issue #{index} {field} must be non-empty")
        if not is_one_of(issue.get("severity"), VALID_SEVERITIES):
            errors.append(f"{source}: issue #{index} invalid severity")
        if not is_one_of(issue.get("dimension"), VALID_DIMENSIONS):
            errors.append(f"{source}: issue #{index} invalid dimension")
        if not is_one_of(issue.get("type"), VALID_ISSUE_TYPES):
            errors.append(f"{source}: issue #{index} invalid type")
        issue_confidence = issue.get("confidence")
        if type(issue_confidence) is not int or not 1 <= issue_confidence <= 5:
            errors.append(f"{source}: issue #{index} confidence must be 1-5")
        location = issue.get("location")
        if not isinstance(location, dict) or not location:
            errors.append(f"{source}: issue #{index} location must be a non-empty object")
        else:
            for key, value in location.items():
                if key == "page":
                    valid = type(value) is int or isinstance(value, str)
                else:
                    valid = isinstance(value, str)
                if not valid:
                    errors.append(f"{source}: issue #{index} location.{key} has invalid type")
        if issue.get("severity") in ("major", "fatal"):
            countercheck = issue.get("countercheck")
            if not isinstance(countercheck, dict):
                errors.append(f"{source}: issue #{index} countercheck is required for major/fatal issues")
            else:
                strongest = countercheck.get("strongest_counterevidence")
                if not isinstance(strongest, str) or not strongest.strip():
                    errors.append(f"{source}: issue #{index} countercheck.strongest_counterevidence must be non-empty")
                counter_location = countercheck.get("location")
                if not isinstance(counter_location, dict) or not counter_location:
                    errors.append(f"{source}: issue #{index} countercheck.location must be a non-empty object")
                else:
                    for key, value in counter_location.items():
                        if type(value) is not int and not isinstance(value, str):
                            errors.append(
                                f"{source}: issue #{index} countercheck.location.{key} has invalid type"
                            )
                if not is_one_of(countercheck.get("result"), {"confirmed", "narrowed"}):
                    errors.append(f"{source}: issue #{index} countercheck.result must be confirmed or narrowed")
            discovery = issue.get("discovery_trace")
            if not isinstance(discovery, dict):
                errors.append(f"{source}: issue #{index} discovery_trace is required for major/fatal issues")
            else:
                for field in ("method", "observation", "conclusion"):
                    value = discovery.get(field)
                    if not isinstance(value, str) or not value.strip():
                        errors.append(f"{source}: issue #{index} discovery_trace.{field} must be non-empty")
                materials = discovery.get("checked_materials")
                if not isinstance(materials, list) or not materials:
                    errors.append(f"{source}: issue #{index} discovery_trace.checked_materials must be a non-empty list")
                elif any(not isinstance(item, str) or not item.strip() for item in materials):
                    errors.append(f"{source}: issue #{index} discovery_trace.checked_materials must contain non-empty strings")
    major_count = sum(
        1 for issue in issues
        if isinstance(issue, dict) and issue.get("severity") in ("major", "fatal")
    )
    if major_count > 16:
        errors.append(f"{source}: major/fatal issues must be at most 16, got {major_count}")
    coverage = data.get("coverage")
    if not isinstance(coverage, dict):
        errors.append(f"{source}: coverage must be an object")
    else:
        if coverage.get("whole_paper_read") is not True:
            errors.append(f"{source}: coverage.whole_paper_read must be true")
        sections = coverage.get("sections")
        if not isinstance(sections, list) or not sections:
            errors.append(f"{source}: coverage.sections must be a non-empty list")
        elif any(not isinstance(section, str) or not section.strip() for section in sections):
            errors.append(f"{source}: coverage.sections must contain non-empty strings")
        limitations = coverage.get("limitations")
        if not isinstance(limitations, list):
            errors.append(f"{source}: coverage.limitations must be a list")
        elif any(not isinstance(item, str) or not item.strip() for item in limitations):
            errors.append(f"{source}: coverage.limitations must contain non-empty strings")
    self_check = data.get("self_check")
    if not isinstance(self_check, dict):
        errors.append(f"{source}: self_check must be an object")
    else:
        for field in (
            "all_major_issues_located",
            "all_central_claims_assessed",
            "acceptance_and_rejection_cases_included",
            "no_unverified_citations_claimed",
            "no_other_reviews_seen",
        ):
            if self_check.get(field) is not True:
                errors.append(f"{source}: self_check.{field} must be true")
    return errors


def cluster_issues(reviews):
    clusters = []
    for review in reviews:
        reviewer_id = review["reviewer_id"]
        for issue in review.get("issues", []):
            dimension = issue.get("dimension", "other")
            issue_key = str(issue.get("issue_key", "")).strip().lower()
            tokens = issue_tokens(issue)
            best = None
            for cluster in clusters:
                if issue_key and issue_key in cluster["issue_keys"]:
                    best = cluster
                    break
            entry = {"reviewer_id": reviewer_id, "issue": issue}
            if best is not None:
                best["issues"].append(entry)
                best["tokens"] |= tokens
            else:
                clusters.append(
                    {
                        "cluster_id": f"C{len(clusters) + 1}",
                        "dimension": dimension,
                        "issue_keys": {issue_key} if issue_key else set(),
                        "tokens": set(tokens),
                        "issues": [entry],
                    }
                )
    return clusters


def detect_factual_conflict(cluster):
    missing = []
    present = []
    for entry in cluster["issues"]:
        text = str(entry["issue"].get("claim", ""))
        if MISSING_RE.search(text):
            missing.append(entry["reviewer_id"])
        if PRESENT_RE.search(text):
            present.append(entry["reviewer_id"])
    return sorted(set(missing)), sorted(set(present))


def recommendation_rank(recommendation):
    return RECOMMENDATION_RANK.get(recommendation, 3)


def issue_ids(cluster):
    return [entry["issue"].get("id", "") for entry in cluster["issues"]]


def build_conflicts(reviews, clusters):
    conflicts = []
    seen = set()

    def add(key, payload):
        if key in seen:
            return
        seen.add(key)
        conflicts.append(payload)

    ranked = [
        (review["reviewer_id"], review.get("recommendation"))
        for review in reviews
    ]
    counts = Counter(item[1] for item in ranked)
    total = len(ranked)
    max_count = max(counts.values()) if counts else 0
    if total and max_count * 2 <= total:
        add(
            ("recommendation_conflict",),
            {
                "type": "recommendation_conflict",
                "action": "add_adjudicator",
                "reviewers": [item[0] for item in ranked],
                "recommendations": {item[0]: item[1] for item in ranked},
                "reason": "no recommendation has a clear majority",
                "dimension": "other",
                "question": (
                    "What is the appropriate decision given the manuscript's evidence? "
                    "Identify the decision-critical issues and cite exact evidence."
                ),
            },
        )

    for cluster in clusters:
        cluster_id = cluster["cluster_id"]
        dimension = cluster["dimension"]
        entries = cluster["issues"]
        severities = {entry["issue"].get("severity") for entry in entries}
        missing, present = detect_factual_conflict(cluster)
        missing_only = set(missing) - set(present)
        present_only = set(present) - set(missing)
        factual = bool(missing_only and present_only)
        fatal_entries = [
            entry for entry in entries
            if entry["issue"].get("severity") == "fatal"
        ]
        fatal_reviewers = {entry["reviewer_id"] for entry in fatal_entries}
        tolerant = [
            review for review in reviews
            if review["reviewer_id"] not in fatal_reviewers
            and recommendation_rank(review.get("recommendation")) >= 3
        ]
        if fatal_entries and tolerant and not factual:
            claim = fatal_entries[0]["issue"].get("claim", "")
            location = fatal_entries[0]["issue"].get("location", {})
            add(
                ("single_reviewer_fatal", cluster_id),
                {
                    "type": "single_reviewer_fatal",
                    "action": "add_adjudicator",
                    "cluster_id": cluster_id,
                    "dimension": dimension,
                    "reviewers": sorted(fatal_reviewers | {r["reviewer_id"] for r in tolerant}),
                    "issue_ids": issue_ids(cluster),
                    "claim": claim,
                    "location": location,
                    "reason": "one reviewer reports a fatal issue while another is willing to accept or revise",
                    "question": (
                        f"{DIMENSION_QUESTIONS.get(dimension, DIMENSION_QUESTIONS['other'])} "
                        f"Focus on the claimed fatal issue: {claim}"
                    ),
                },
            )
        if "fatal" in severities and "minor" in severities and not factual:
            add(
                ("severity_conflict", cluster_id),
                {
                    "type": "severity_conflict",
                    "action": "add_adjudicator",
                    "cluster_id": cluster_id,
                    "dimension": dimension,
                    "reviewers": sorted({entry["reviewer_id"] for entry in entries}),
                    "issue_ids": issue_ids(cluster),
                    "reason": "the same issue is rated fatal by one reviewer and minor by another",
                    "question": DIMENSION_QUESTIONS.get(dimension, DIMENSION_QUESTIONS["other"]),
                },
            )
        if factual:
            add(
                ("possible_factual_conflict", cluster_id),
                {
                    "type": "possible_factual_conflict",
                    "action": "editor_resolve",
                    "cluster_id": cluster_id,
                    "dimension": dimension,
                    "reviewers": sorted(missing_only | present_only),
                    "issue_ids": issue_ids(cluster),
                    "reason": "one reviewer describes evidence as missing while another describes it as present",
                    "question": "Verify the disputed factual claim directly in the manuscript before adding a reviewer.",
                },
            )
    return conflicts


def build_focus_questions(conflicts):
    questions = []
    seen = set()
    for conflict in conflicts:
        if conflict.get("action") != "add_adjudicator":
            continue
        question = conflict.get("question")
        if not question or question in seen:
            continue
        seen.add(question)
        questions.append(
            {
                "dimension": conflict.get("dimension", "other"),
                "question": question,
                "related_issue_ids": conflict.get("issue_ids", []),
                "reason": conflict.get("reason", ""),
            }
        )
    return questions


def validate_pool(reviews, level=None, journal=None):
    errors = []
    levels = {review.get("reviewer_level") for review in reviews}
    if len(levels) != 1:
        errors.append(f"reviewer pool has mixed levels: {', '.join(sorted(str(item) for item in levels))}")
    effective_level = level or next(iter(levels), "")
    if level and levels and levels != {level}:
        errors.append(f"reviewer pool levels do not match requested level {level!r}")
    if journal and any(review.get("journal") != journal for review in reviews):
        errors.append(f"reviewer pool journals do not match requested journal {journal!r}")
    minimum = 5 if effective_level in {"L4", "L5"} else 3
    if len(reviews) < minimum:
        errors.append(f"reviewer pool requires at least {minimum} completed reports for {effective_level}, got {len(reviews)}")
    for field in ("journal", "manuscript_version"):
        values = {review.get(field) for review in reviews}
        if len(values) != 1:
            errors.append(f"reviewer pool has mixed {field} values")
    reviewer_ids = [review.get("reviewer_id") for review in reviews]
    if len(set(reviewer_ids)) != len(reviewer_ids):
        errors.append("reviewer pool contains duplicate reviewer_id values")
    return errors


def validate_audit_binding(audit, reviews, journal, round_name):
    errors = []
    expected_journal = journal or reviews[0].get("journal", "")
    expected_version = reviews[0].get("manuscript_version", "")
    if audit.get("journal") != expected_journal:
        errors.append(f"forensic audit journal {audit.get('journal')!r} does not match {expected_journal!r}")
    if audit.get("round") != round_name:
        errors.append(f"forensic audit round {audit.get('round')!r} does not match {round_name!r}")
    if audit.get("manuscript_version") != expected_version:
        errors.append(
            f"forensic audit manuscript_version {audit.get('manuscript_version')!r} "
            f"does not match {expected_version!r}"
        )
    return errors


def build_decision_hint(reviews, conflicts, audit=None):
    if audit and any(finding.get("blocking") for finding in audit.get("findings", [])):
        return {
            "recommended": "Editor audit review required",
            "reason": "a blocking forensic audit finding requires editor resolution before decision",
        }
    if any(conflict.get("action") == "add_adjudicator" for conflict in conflicts):
        return {
            "recommended": "R_adj required",
            "reason": "recommendation split or decision-critical conflict; resolve before deciding",
        }
    counts = Counter(review.get("recommendation", "") for review in reviews)
    issues = [
        issue
        for review in reviews
        for issue in review.get("issues", [])
    ]
    any_fatal = any(issue.get("severity") == "fatal" for issue in issues)
    any_major = any(issue.get("severity") in {"fatal", "major"} for issue in issues)
    if counts.get("Accept", 0) == len(reviews) and not any_major:
        return {
            "recommended": "Accept",
            "reason": "all reviewers recommend Accept and no major/fatal issue remains",
        }
    if any_fatal:
        return {
            "recommended": "Reject",
            "reason": "at least one fatal issue remains after aggregation",
        }
    majority = len(reviews) // 2 + 1
    if counts.get("Reject", 0) >= majority:
        return {
            "recommended": "Reject",
            "reason": f"a majority ({counts.get('Reject', 0)}/{len(reviews)}) recommends Reject",
        }
    if any_major or counts.get("Major Revision", 0) >= 1:
        return {
            "recommended": "Major Revision",
            "reason": "major issues or at least one Major Revision recommendation remain",
        }
    minor_count = counts.get("Minor Revision", 0)
    if minor_count >= 1 and counts.get("Major Revision", 0) == 0 and not any_major:
        if counts.get("Reject", 0) == 0 or minor_count >= majority:
            return {
                "recommended": "Minor Revision",
                "reason": "only minor issues remain and no major/fatal issue is registered",
            }
    return {
        "recommended": "Editor judgment",
        "reason": "no clear recommendation pattern; editor should decide from the issue matrix",
    }


def contamination_check(reviews):
    flags = []
    for left, right in combinations(reviews, 2):
        left_summary = str(left.get("summary", ""))
        right_summary = str(right.get("summary", ""))
        summary_ratio = None
        if len(left_summary) >= 80 and len(right_summary) >= 80:
            summary_ratio = SequenceMatcher(None, left_summary, right_summary).ratio()
        left_issues = " ".join(
            issue.get("claim", "")
            for issue in sorted(left.get("issues", []), key=lambda item: item.get("id", ""))
        )
        right_issues = " ".join(
            issue.get("claim", "")
            for issue in sorted(right.get("issues", []), key=lambda item: item.get("id", ""))
        )
        issue_ratio = None
        if len(left_issues) >= 80 and len(right_issues) >= 80:
            issue_ratio = SequenceMatcher(None, left_issues, right_issues).ratio()
        if (summary_ratio is not None and summary_ratio >= 0.90) or (
            issue_ratio is not None and issue_ratio >= 0.80
        ):
            flags.append(
                {
                    "reviewers": [left["reviewer_id"], right["reviewer_id"]],
                    "summary_similarity": round(summary_ratio, 3) if summary_ratio is not None else None,
                    "issue_similarity": round(issue_ratio, 3) if issue_ratio is not None else None,
                    "message": (
                        "Possible contamination or duplicated wording. Do not treat identical "
                        "wording as consensus; consider rerunning one reviewer with a new sampling seed."
                    ),
                }
            )
    return flags


def cluster_summary(clusters):
    summary = []
    for cluster in clusters:
        entries = cluster["issues"]
        summary.append(
            {
                "cluster_id": cluster["cluster_id"],
                "dimension": cluster["dimension"],
                "issue_keys": sorted(cluster.get("issue_keys", set())),
                "severities": sorted({entry["issue"].get("severity") for entry in entries}),
                "reviewers": sorted({entry["reviewer_id"] for entry in entries}),
                "claims": [
                    {
                        "reviewer_id": entry["reviewer_id"],
                        "issue_id": entry["issue"].get("id", ""),
                        "severity": entry["issue"].get("severity"),
                        "claim": entry["issue"].get("claim", ""),
                        "location": entry["issue"].get("location", {}),
                    }
                    for entry in entries
                ],
            }
        )
    return summary


def build_report(reviews, clusters, conflicts, focus_questions, contamination, journal, level, round_name, audit=None):
    distribution = Counter(review.get("recommendation", "") for review in reviews)
    warnings = []
    if not reviews:
        warnings.append("No reviewer JSON loaded.")
    if not any(review.get("issues") for review in reviews):
        warnings.append("No issues were registered by any reviewer; verify coverage and limits.")
    if contamination:
        warnings.append("Possible contamination detected; review the flagged pairs before aggregation.")
    return {
        "journal": journal,
        "round": round_name,
        "reviewer_level": level,
        "reviewer_count": len(reviews),
        "reviewers": [
            {
                "reviewer_id": review["reviewer_id"],
                "recommendation": review.get("recommendation"),
                "confidence": review.get("confidence"),
                "source": review.get("_source", ""),
            }
            for review in reviews
        ],
        "recommendation_distribution": dict(sorted(distribution.items())),
        "decision_hint": build_decision_hint(reviews, conflicts, audit),
        "decision_blocked": bool(audit and any(finding.get("blocking") for finding in audit.get("findings", []))),
        "forensic_audit": {
            "included": audit is not None,
            "blocking": bool(audit and any(finding.get("blocking") for finding in audit.get("findings", []))),
            "findings": audit.get("findings", []) if audit else [],
            "limitations": audit.get("limitations", []) if audit else [],
        },
        "escalation_required": any(conflict.get("action") == "add_adjudicator" for conflict in conflicts),
        "conflicts": conflicts,
        "r4_focus_questions": focus_questions,
        "contamination_flags": contamination,
        "warnings": warnings,
    }


def render_brief(report):
    lines = [
        "# 审稿聚合与冲突报告（内部）",
        "",
        f"- 期刊：{report['journal'] or '未填写'}",
        f"- 轮次：{report['round']}",
        f"- 审稿人水平：{report['reviewer_level'] or '未填写'}",
        f"- 审稿人数：{report['reviewer_count']}",
        "",
        "## 审稿人",
        "",
        "| Reviewer | Recommendation | Confidence |",
        "|---|---|---|",
    ]
    for reviewer in report["reviewers"]:
        lines.append(
            f"| {reviewer['reviewer_id']} | {reviewer['recommendation']} | {reviewer['confidence']} |"
        )
    lines += [
        "",
        "## 推荐分布",
        "",
        "；".join(f"{key} × {value}" for key, value in report["recommendation_distribution"].items())
        or "无",
        "",
        "## 决定建议",
        "",
        f"- 建议：{report['decision_hint']['recommended']}",
        f"- 依据：{report['decision_hint']['reason']}",
        "",
        "## 编辑审计",
        "",
    ]
    audit = report.get("forensic_audit", {})
    if audit.get("included"):
        lines.append(f"- 是否纳入：是；阻断发现：{'是' if audit.get('blocking') else '否'}")
        for finding in audit.get("findings", []):
            lines.append(
                f"- {finding.get('audit_id', '')}：{finding.get('status', '')}；"
                f"{finding.get('location', '')}；{finding.get('impact', '')}"
            )
    else:
        lines.append("- 是否纳入：否")
    lines += [
        "",
        "## 冲突与处理",
        "",
        "| 类型 | 维度 | 涉及审稿人 | 处理 | 说明 |",
        "|---|---|---|---|---|",
    ]
    if report["conflicts"]:
        for conflict in report["conflicts"]:
            lines.append(
                "| {type} | {dimension} | {reviewers} | {action} | {reason} |".format(
                    type=conflict.get("type", ""),
                    dimension=conflict.get("dimension", ""),
                    reviewers=", ".join(conflict.get("reviewers", [])),
                    action=conflict.get("action", ""),
                    reason=str(conflict.get("reason", "")).replace("|", "/"),
                )
            )
    else:
        lines.append("| 无 | - | - | - | 未发现需要追加审稿人的冲突 |")
    lines += [
        "",
        "## R_adj 建议问题",
        "",
    ]
    if report["r4_focus_questions"]:
        for index, item in enumerate(report["r4_focus_questions"], 1):
            lines.append(f"{index}. [{item['dimension']}] {item['question']}")
    else:
        lines.append("无。")
    lines += [
        "",
        "## 污染检查",
        "",
    ]
    if report["contamination_flags"]:
        for flag in report["contamination_flags"]:
            lines.append(
                "- {pair}：summary {summary}, issues {issues}；{message}".format(
                    pair=" vs ".join(flag["reviewers"]),
                    summary=flag["summary_similarity"] if flag["summary_similarity"] is not None else "n/a",
                    issues=flag["issue_similarity"] if flag["issue_similarity"] is not None else "n/a",
                    message=flag["message"],
                )
            )
    else:
        lines.append("未发现明显重复措辞。")
    lines += [
        "",
        "## 编辑提示",
        "",
        "- 不以平均分或简单多数代替证据；先处理事实冲突，再考虑追加 R_adj。",
        "- 一个 fatal 缺陷有强证据时，可压过多数 Accept。",
        "- 决定邮件保留各 Reviewer 分节原文，不按主题合并改写；内部保留 dissent。",
    ]
    if report["warnings"]:
        lines += ["", "## 警告", ""]
        lines.extend(f"- {warning}" for warning in report["warnings"])
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description="Aggregate independent reviewer JSON files.")
    parser.add_argument("review_dir", help="Directory containing reviewer*.json")
    parser.add_argument("--out", required=True, help="Output directory")
    parser.add_argument("--journal", default="", help="Journal full name")
    parser.add_argument("--level", default="", help="Reviewer level, e.g. L3")
    parser.add_argument("--audit", help="Optional forensic_audit.json from the frozen-review editorial audit")
    parser.add_argument("--json", action="store_true", help="Print the report JSON to stdout")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except OSError:
            pass

    try:
        reviews = load_reviews(args.review_dir)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    errors = []
    for review in reviews:
        errors.extend(validate_review(review, review.get("_source", review["reviewer_id"])))
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 2

    pool_errors = validate_pool(reviews, args.level or None, args.journal or None)
    if pool_errors:
        for error in pool_errors:
            print(error, file=sys.stderr)
        return 2

    audit = None
    if args.audit:
        try:
            audit = json.loads(Path(args.audit).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"failed to read forensic audit: {exc}", file=sys.stderr)
            return 2
        audit_errors = forensic_audit.validate_audit(audit)
        if audit_errors:
            for error in audit_errors:
                print(f"forensic audit: {error}", file=sys.stderr)
            return 2

    round_name = Path(args.review_dir).name
    journal = args.journal or reviews[0].get("journal", "")
    level = args.level or reviews[0].get("reviewer_level", "")
    if audit is not None:
        binding_errors = validate_audit_binding(audit, reviews, journal, round_name)
        if binding_errors:
            for error in binding_errors:
                print(f"forensic audit: {error}", file=sys.stderr)
            return 2

    clusters = cluster_issues(reviews)
    conflicts = build_conflicts(reviews, clusters)
    focus_questions = build_focus_questions(conflicts)
    contamination = contamination_check(reviews)
    report = build_report(
        reviews, clusters, conflicts, focus_questions, contamination,
        journal, level, round_name, audit,
    )

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    matrix = {
        "journal": journal,
        "round": round_name,
        "reviewer_level": level,
        "clusters": cluster_summary(clusters),
    }
    (out_dir / "review_matrix.json").write_text(
        json.dumps(matrix, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (out_dir / "contradiction_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (out_dir / "editor_brief_zh.md").write_text(render_brief(report), encoding="utf-8")

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(
            f"wrote {out_dir / 'review_matrix.json'}, "
            f"{out_dir / 'contradiction_report.json'}, "
            f"{out_dir / 'editor_brief_zh.md'}; "
            f"escalation_required={report['escalation_required']}; "
            f"decision_blocked={report['decision_blocked']}"
        )
    return 3 if report["decision_blocked"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
