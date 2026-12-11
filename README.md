# mono-elsevier-review

[![tests](https://github.com/siyuan307/mono-elsevier-review/actions/workflows/tests.yml/badge.svg)](https://github.com/siyuan307/mono-elsevier-review/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)

[![English](https://img.shields.io/badge/Language-English-blue.svg)](README.md)
[![简体中文](https://img.shields.io/badge/Language-简体中文-red.svg)](README.zh-CN.md)

**English** | [简体中文](README.zh-CN.md)

A journal-agnostic **Elsevier desk-screening + external-review simulation skill** for Qoder / Claude Code-style agents. It turns a manuscript into a simulated editorial pipeline: journal resolution → desk screening → reviewer assignment → isolated reviewer agents → issue-level aggregation → adaptive-language decision email and reviewer reports.

> 中文简介：这是一个用于 **Elsevier 期刊审稿全流程模拟** 的 skill。它不是某一个期刊的专用工具，而是按目标期刊的官方 Guide 与影响因子动态配置；所有审稿人都是同领域、同水平的独立子代理。

## Table of contents

- [Why this project](#why-this-project)
- [Feature overview](#feature-overview)
- [Pipeline](#pipeline)
- [Quick start](#quick-start)
- [Repository layout](#repository-layout)
- [Scripts and commands](#scripts-and-commands)
- [Desk screening](#desk-screening)
- [Reviewer assignment and review](#reviewer-assignment-and-review)
- [Decision policy](#decision-policy)
- [Outputs](#outputs)
- [Configuration and journal packs](#configuration-and-journal-packs)
- [Safety and limitations](#safety-and-limitations)
- [Development and tests](#development-and-tests)
- [Authors and citation](#authors-and-citation)
- [License](#license)

## Why this project

Manuscript preparation usually stops at "read the reviews after submission". This skill moves the editorial process before submission, so authors can see:

- whether the manuscript would survive **desk screening** at a target Elsevier journal;
- what a **same-field, same-level reviewer pool** would actually find;
- which issues are **decision-critical**, which are minor, and which are only presentation;
- what a realistic **decision email** looks like, including the editor's reasoning;
- what files and formats are required for the **real submission**, separately from the screening input.

The skill is deliberately journal-agnostic: it resolves the target journal online, reads that journal's official Aims & Scope and Guide for Authors, and builds a run-local journal pack. There is no hardcoded journal whitelist and no default journal.

## Feature overview

| Area | What it does |
|---|---|
| Journal resolution | Resolves a journal via Crossref and filters to Elsevier; handles exact match, aliases, ambiguous candidates, and not-found cases |
| Desk screening | Technical preflight, submission-package checks, Scope evidence, academic screening, and `Desk Reject / Return to Author / Send for Review` |
| Hard limits | Page, reference, abstract, title, keyword and highlights limits are direct Desk Reject triggers regardless of journal tier |
| Submission compliance | Cover-letter questions, author/CRediT consistency, and advisory checks; missing conflict-of-interest declaration is flagged as required for formal submission, while other missing declarations/files remain recommendations |
| Real submission advisory | Input format is not a rejection ground; the output explicitly lists unacceptable formats and required real-submission files |
| Reviewer pool | Same broad field, same reviewer level, same review form; top-tier journals use at least 5 completed reports |
| Reviewer isolation | Each reviewer runs in a fresh-context subagent and reads only its own packet |
| Evidence contract | Full-paper coverage ledger, stable issue keys, strongest-counterevidence check, hard validation of evidence and the 16-major cap |
| Report structure | Main report: summary/significance/strengths/major (≤16)/questions/rationale; minor issues are merged into the same reviewer report |
| Editorial audit | Frozen reviews receive a separate seven-layer forensic consistency audit; audit findings are never mislabeled as reviewer consensus |
| Aggregation | Issue-level matrix, contradiction detection, R_adj adjudication, contamination check, forensic-audit integration; no vote counting |
| Decision policy | Elsevier major-revision window is 1 month; workload >30 days → Reject and Resubmit; unsalvageable → Reject |
| Adaptive delivery | One user-language decision per stage, delivered in Markdown + Word; bilingual output only on request |
| Discovery trace | Every reviewer comment includes how it was found: materials checked, method, observation, countercheck, and conclusion |
| Natural review style | Anti-defensive, humanized reviewer prose with a pre-freeze style pass and deterministic lint; evidence and decisions stay unchanged |
| Safety | Simulated decisions only; no real journal names hardcoded; no manuscript data included; reviewer identities are simulated |

## Pipeline

```text
Stage 0    journal resolution (Crossref, Elsevier only)
Stage 0.5  ask whether to enable desk screening
Stage 1    desk screening → Desk Decision → report to user
Stage 1.5  gate: report; ask before Stage 2, including an explicit Desk Reject override option
Stage 2    reviewer assignment (same-field / same-level pool)
Stage 3    independent reviewer subagents (fresh context, isolated packets, coverage + countercheck)
Stage 3.5  frozen-review forensic audit → issue-level aggregation + conflict / R_adj check
Stage 4    adaptive-language decision email + per-reviewer reports with discovery traces
Stage 5    revision plan + point-by-point response (optional)
Stage 6    re-review (optional)
Stage 7    final report (optional)
```

The desk screening and the reviewer review are deliberately separated. A desk decision is reported first; reviewer review only starts after an explicit `Send for Review` confirmation.

## Quick start

### 1. Install as a skill

Clone the repository and place the folder where your Qoder / Claude Code-style client discovers skills, or install it through the client's skill installer.

```bash
git clone https://github.com/siyuan307/mono-elsevier-review.git
cd mono-elsevier-review
python -m pip install -r requirements.txt
```

### 2. Run the regression suite

```bash
python -m unittest discover -s tests -v
```

### 3. Trigger the skill

Use one of the trigger phrases:

`Elsevier 审稿`、`爱斯维尔审稿`、`模拟审稿`、`预审`、`送审`、`大修`、`小修`、`拒稿`、`拒稿重投`、`审稿意见回复`、`response letter`.

The skill will first ask for the target journal. It then asks whether to enable desk screening. If desk screening is enabled, it produces a Desk Decision and reports it before asking whether to proceed to reviewer review.

## Repository layout

```text
SKILL.md                          Main skill instructions and stage definitions
README.md                         English README (this file)
README.zh-CN.md                   Chinese README with the same structure and content
AUTHORS.md                        Author names, emails and GitHub handles
CITATION.cff                      Citation metadata (GitHub “Cite this repository”)
LICENSE                           MIT license
requirements.txt                  Optional Python dependencies for full features
.gitattributes / .gitignore       Cross-platform line endings and ignored files
.github/workflows/tests.yml       CI: unittest on Python 3.10 and 3.12
assets/
  journal-packs/_template.json    Generic journal-pack template (no default journal)
  desk-decision.schema.json       Desk Decision JSON schema
  reviewer-output.schema.json     Reviewer structured-output schema
  forensic-audit.schema.json      Frozen-review forensic audit schema
  forensic-audit-template.json    Forensic audit template
  reviewer-pool-template.json     Reviewer-pool template
  review-bundle.schema.json       Bilingual decision-email bundle schema
  review-bundle-template.json     Bilingual bundle template
references/
  journal-matching.md             Journal first question, aliases, ambiguity resolution
  journal-editor-setup.md         Official Guide/Aims fetch, SSO/CAPTCHA fallbacks, pack status
  desk-screening.md               Desk screening design and decision matrix
  desk-decision-reasons.md        Desk-reject reason library
  scope-screening.md              Scope evidence and recent-publication checks
  elsevier-workflow.md            Elsevier workflow, decision matrix, timelines
  reviewer-pool.md                Homogeneous pool, reviewer count, JIF calibration
  reviewer-protocol.md            Isolation, reviewer prompt, output, conflict adjudication
  review-style.md                 Anti-defensive, humanized review-style guide
  evidence-audit.md               Coverage, countercheck, frozen-review forensic audit
  output-templates.md             Stage templates for desk/review/decision/revision
scripts/
  resolve_journal.py              Online journal resolution (Crossref → Elsevier)
  preflight_desk.py               Deterministic technical/preflight checks
  forensic_audit.py               Validate and render the editorial forensic audit
  aggregate_reviews.py            Issue-level aggregation and conflict report
  render_desk_decision.py         Single editorial decision in Markdown + Word
  render_review_docs.py           Decision email and reviewer reports in md格式/word格式
  review_style_lint.py            Blocks assistant/defensive prose before rendering
tests/
  test_*.py                       Regression tests
  fixtures/                       Synthetic fixtures and placeholder journals
evaluation/
  run_evaluation.py               Gold-label behavioral evaluation harness
  cases.json                      Synthetic review-quality cases
```

## Scripts and commands

### Journal resolution

```bash
python scripts/resolve_journal.py "journal name or abbreviation" --json
```

Outputs `auto / confirm / select / web / none` and Elsevier candidates. The skill does not keep a local journal whitelist.

### Technical preflight

```bash
python scripts/preflight_desk.py manuscript.pdf \
  --pack 01_desk/journal_pack.json \
  --journal "Journal Full Name" \
  --submission-dir "folder with cover letter / declarations / CRediT / agreement / highlights" \
  --highlights Highlights.docx \
  --out 01_desk/preflight_zh.md
```

The preflight handles PDF / DOCX / TeX / Markdown / TXT. It checks:

- text extraction and structure;
- title, abstract, keywords, references, figures/tables;
- page/reference/abstract/title/keyword/highlights limits;
- cover-letter questions (heuristic; absence does not block screening);
- author list vs CRediT consistency (heuristic);
- submission-package and author-agreement advisories;
- conflict-of-interest declaration as a formal-submission requirement, with other declarations/data availability handled as advisories;
- hard-limit summary (`HARD-LIMIT`);
- input-format advisory (`SOURCE-FORMAT`, never a rejection ground).

### Desk decision rendering

```bash
python scripts/render_desk_decision.py 01_desk/desk_decision.json \
  --out-dir deliverables/初筛 --lang auto
```

Produces one `editor_decision.md` and `editor_decision.docx` in the user's language. Reasons, screening notes, and the real-submission advisory are merged into the decision.

### Frozen-review forensic audit

```bash
python scripts/forensic_audit.py 03_round1/aggregation/forensic_audit.json \
  --out-dir 03_round1/aggregation
```

Validates and renders the separate editorial audit. Audit findings stay separate from reviewer consensus.

### Review aggregation

```bash
python scripts/aggregate_reviews.py 03_round1 \
  --out 03_round1/aggregation \
  --journal "Journal Full Name" \
  --level "L5" \
  --audit 03_round1/aggregation/forensic_audit.json
```

Produces `review_matrix.json`, `contradiction_report.json`, and `editor_brief_zh.md`, with forensic-audit findings included when `--audit` is supplied. A blocking audit returns exit code 3 after writing the reports. It ignores `reviewer*_bundle.json`; bundles live in `03_round1/bundles/`.

### Decision email rendering

```bash
python scripts/render_review_docs.py 04_decision_r1/decision_email.json \
  --out-dir deliverables/独立审稿 --lang auto
```

Produces `md格式/` and `word格式/` folders. Each contains one decision email and one report per reviewer. Reviewer reports merge major/minor comments and include a discovery trace for every comment.

## Desk screening

The desk stage is a simulated handling-editor assessment, not a full peer review.

1. **Technical preflight** — deterministic checks for extractability, required sections, limits, statements and package consistency.
2. **Scope** — official Aims & Scope plus a recent-publication check in the same journal. Scope ≠ desk reject unless the official scope is a mismatch and the recent check finds zero similar articles.
3. **Academic screening** — novelty, completeness, method/claims, significance, clarity, article type, ethics.
4. **Desk Decision** — `Desk Reject`, `Return to Author`, or `Send for Review`; reason categories are evidence-anchored.

After a Desk Reject, the skill explicitly asks whether to stop or override the desk decision and continue to reviewer assignment. Overrides are recorded in `00_intake.md` and never erase the original desk decision.

Hard limits (pages, references, abstract/title/keywords, highlights count/characters) are direct Desk Reject triggers and are not downgraded to “return for reformatting”. A missing conflict-of-interest declaration is flagged as a formal-submission requirement but does not block initial screening. Other missing declarations, CRediT, author agreements, cover letters, and highlights are advisories only. Only verified author-identity/contribution contradictions or integrity issues may support a compliance/ethics Desk Reject.

The Real Submission File Advisory is output-only. It tells the author what is not acceptable for the real submission (for example, a PDF as the sole manuscript source) and what files are required. It is not part of the rejection reasons.

## Reviewer assignment and review

- **Same-field / same-level**: all reviewers in a round share the broad field, reviewer level and review form. There is no “method reviewer / statistics reviewer / application reviewer” role split, no assigned attack point, and no tone or severity preference.
- **Count**: non-top journals target at least 3 completed reports; top-tier journals (L4/L5 or JIF ≥8) target at least 5. A Guide minimum higher than the target wins. Invitations are simulated at 4–6 for non-top and 8–10 for top-tier.
- **JIF calibration**: L1 <2.5; L2 2.5–4.9; L3 5.0–7.9; L4 8.0–11.9; L5 ≥12.0. Level changes depth, not scope. Partitions (中科院/JCR) are metadata only and do not determine reviewer count or level.
- **Isolation**: each reviewer must be a fresh-context subagent; reviewers do not see the desk decision, preflight, editor notes, other packets or other reviews. If subagents are unavailable, the skill stops rather than simulating multiple reviews in one context.
- **Coverage and countercheck**: every reviewer submits a full-paper coverage ledger; every major/fatal issue carries a stable `issue_key` and a strongest-counterevidence check.
- **Main report cap**: each reviewer's main report contains at most 16 major comments. This is a cap, not a quota; fewer is fine, including none. The aggregator rejects reports that exceed the cap or contain empty evidence.
- **Editorial forensic audit**: after reviews are frozen, a separate editor pass checks arithmetic, metric bounds, prose/table/figure consistency, aggregation units, provenance/leakage, dispersion/sensitivity, and reproducibility. The audit must match the reviews' journal, round, and manuscript version; blocking findings set `decision_blocked` and return exit code 3.
- **Pool gate**: aggregation requires at least 3 completed L1–L3 reports or 5 L4–L5 reports, with one level, journal, and manuscript version across the pool.
- **Discovery trace**: every major/fatal issue records how it was found, which materials were checked, what was observed, and how counterevidence was handled.
- **Single reviewer report**: major and minor comments are merged into one report per reviewer; minor comments stay out of the decision email.
- **Structured bundle**: each reviewer writes `reviewerN_bundle.json` with `text` and `discovery` for every comment; the editor uses it to build the decision email and reviewer report without inventing content.
- **Aggregation**: issue-level evidence matrix, contradictions, contamination check and R_adj when needed; no average score and no simple majority.

## Decision policy

The default decision set is:

- **Accept** — extremely rare; only when all reviewers recommend Accept and no major/fatal issue remains.
- **Minor Revision** — no major/fatal issue; text/format/clarification-level revision.
- **Major Revision** — major issues remain, but the editor/AI estimates the required work can be completed within the **Elsevier 1-month (30-day) major-revision window**.
- **Reject and Resubmit** — the study is salvageable, but the required work exceeds 30 days (new core experiments, new data, a changed central claim, or a rewritten central argument). The author submits a substantially revised version as a new submission.
- **Reject** — fatal flaw, no potential, ethics/scope problem, or a revision that is not worth a new review round.

The Stage 4 workload assessment (`04_decision_r1/workload_assessment_zh.md`) lists the required work items, estimated person-days/weeks and whether the total is within the 30-day window. Reviewer recommendations are inputs, not votes; editor overrides must be explained in the editor summary.

## Outputs

A typical run produces:

```text
00_intake.md
01_desk/                 # internal journal pack, preflight, decision JSON, screening memo
02_assignment/           # internal pool, ledger, packets, assignment memo
03_round1/               # internal reviewer JSON, bundles, aggregation, forensic audit
04_decision_r1/          # internal workload assessment and decision bundle
05_revision/ (optional)
06_round2/ (optional)
07_final/ (optional)
deliverables/
  初筛/
    editor_decision.md
    editor_decision.docx
  独立审稿/
    md格式/
      decision_email.md
      reviewer_1.md
      ...
    word格式/
      decision_email.docx
      reviewer_1.docx
      ...
```

Only `deliverables/` is user-facing. The default language follows the user; `_en` / `_zh` suffixes appear only when bilingual output is explicitly requested.

## Configuration and journal packs

Each run builds its own `journal_pack.json` from the target journal's official Aims & Scope and Guide for Authors. Start from `assets/journal-packs/_template.json`; do not reuse another journal's pack.

Important pack fields include:

- journal identity, ISSN, scope URLs, `guide_status`;
- impact factor, metric source/date, `review_model`, Guide minimum reviewers;
- page/reference/abstract/title/keyword/highlights limits;
- required statements, required sections, reference style, figure requirements;
- `cover_letter_required` and `cover_letter_questions`;
- `submission_file_requirements`;
- data-availability and GenAI declaration policies.

If the Guide is blocked (403/SSO/CAPTCHA), the skill uses the official shop page, the journal page, or the same official URL in the in-app browser; it records `guide_status` and never invents rules.

## Safety and limitations

- This is a **simulation and preparation tool**, not a real editorial decision and not affiliated with Elsevier.
- “Elsevier” is a trademark of its owner; it is used only to describe the workflow being simulated.
- Reviewer identities, invitation records, reviewer pools and decisions are simulated; no real person is represented.
- No real journal names, manuscript files, reviewer identities or submission data are included in the repository.
- The skill does not replace a real editor, a real peer-review system or a real journal's policies.
- External retrieval (Crossref, publisher pages) depends on network access and may be blocked; the skill records fallbacks and `unverified` status instead of fabricating rules.
- Stage 3 requires subagent support. If the client cannot launch fresh-context subagents, the skill stops rather than writing multiple reviews in one context.

## Development and tests

```bash
python -m unittest discover -s tests -v
python evaluation/run_evaluation.py evaluation/cases.json --out evaluation/latest.json
```

The suite covers:

- journal resolution and ambiguity handling;
- technical preflight (PDF/DOCX/TeX/Markdown, front matter, references, highlights, package checks, author consistency);
- desk decision rendering (Desk Reject / Return / Send, compliance, hard limits, additional triggers, advisory, Word);
- reviewer evidence contract (coverage, issue keys, countercheck, non-empty evidence, 16-major cap);
- frozen-review forensic audit validation, rendering, and aggregation integration;
- review aggregation (recommendation distribution, factual conflicts, R_adj triggers, contamination);
- adaptive-language decision and reviewer-report rendering (discovery traces, MD/Word folders, Reject and Resubmit);
- anti-defensive review style lint and renderer gate;
- behavioral evaluation metrics for issue recall, false positives, and evidence completeness; add `--enforce` to make the evaluation return nonzero when thresholds fail.

CI runs the same suite on Python 3.10 and 3.12 via `.github/workflows/tests.yml`.

## Authors and citation

- **Siyuan Zhao** — 1744929915@QQ.com — [GitHub @siyuan307](https://github.com/siyuan307)
- **Haiming Li** — lihaiminglanlan@outlook.com — [GitHub @lihaiming116](https://github.com/lihaiming116)

See [AUTHORS.md](AUTHORS.md) and [CITATION.cff](CITATION.cff). If you use this skill in academic work, please cite it using the metadata in `CITATION.cff`.

## License

MIT. See [LICENSE](LICENSE).
