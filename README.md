# mono-elsevier-review

A journal-agnostic **Elsevier desk-screening + external-review simulation skill** for Qoder / Claude Code-style agents. It turns a manuscript into a simulated editorial pipeline: desk screening → reviewer assignment → isolated reviewer agents → issue-level aggregation → bilingual decision email.

> 中文简介：这是一个用于 **Elsevier 期刊审稿全流程模拟** 的 skill。它不是某一个期刊的专用工具，而是按目标期刊的官方 Guide 与影响因子动态配置；所有审稿人都是同领域、同水平的独立子代理。

## Features

- **Stage 0 — journal resolution**: resolve a journal online via Crossref (Elsevier only), with `auto / confirm / select / web / none` handling. No hardcoded journal whitelist.
- **Desk screening**: technical preflight, scope evidence from the journal's recent 12 months, academic screening, and `Desk Reject / Return to Author / Send for Review`.
- **Hard-limit rule**: pages, references, abstract/title/keyword/highlights limits are direct `Desk Reject` regardless of journal tier.
- **Submission compliance**: cover-letter mandatory questions, author/CRediT consistency, declarations, signed author agreement, data availability.
- **Real Submission File Advisory**: input format is not a rejection ground; the output explicitly tells the author which formats are not acceptable for real submission and which files are required.
- **Homogeneous reviewer pool**: same broad field, same level, same review form. Top-tier journals use at least 5 completed reports (JIF-based, not partition-based).
- **Hard-isolated reviewers**: each reviewer runs in a fresh-context subagent and reads only its own packet.
- **Report caps**: each reviewer's main report has at most 16 major comments (a cap, not a quota). Minor issues go to a separate `reviewerN_additional_notes_en/zh.md` file (“额外需要注意”) and stay out of the decision email.
- **Issue-level aggregation**: evidence matrix, contradictions, R_adj adjudication, contamination check; no vote counting.
- **Decision policy**: Elsevier major-revision window is **1 month**. If the AI/editor estimates the required work cannot be completed within 30 days, the decision is **Reject and Resubmit** (not Major Revision, not plain Reject if the study remains salvageable).
- **Bilingual outputs**: EN/ZH decision email, per-reviewer reports, additional notes, plus Word files when `python-docx` is installed.
- **Safety**: simulated decisions only; not affiliated with Elsevier; reviewer identities are simulated; no real journal names are hardcoded in the skill assets.

## Quick start

```bash
git clone https://github.com/siyuan307/mono-elsevier-review.git
cd mono-elsevier-review
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

Use the folder as a skill in Qoder / Claude Code (copy it into the skills directory or install it through the client). Trigger phrases include:

`Elsevier 审稿`、`爱斯维尔审稿`、`模拟审稿`、`预审`、`送审`、`大修`、`小修`、`拒稿`、`拒稿重投`、`审稿意见回复`、`response letter`.

## Pipeline

```text
Stage 0   journal resolution (Crossref, Elsevier only)
Stage 0.5 ask whether to enable desk screening
Stage 1   desk screening → Desk Decision → report to user
Stage 1.5 gate: report; if Send for Review, ask the user before Stage 2
Stage 2   reviewer assignment (same-field / same-level pool)
Stage 3   independent reviewer subagents (fresh context, isolated packets)
Stage 3.5 issue-level aggregation + conflict/R_adj check
Stage 4   bilingual decision email + per-reviewer reports
Stage 5   revision plan + point-by-point response (optional)
Stage 6   re-review (optional)
Stage 7   final report (optional)
```

The desk screening and the reviewer review are deliberately separated. A desk decision is reported first; reviewer review only starts after an explicit `Send for Review` confirmation.

## Repository layout

```text
SKILL.md                  # main skill instructions
assets/                   # journal pack template, reviewer schemas, bundle templates
references/               # desk, scope, reviewer, workflow, output templates
scripts/                  # journal resolver, preflight, aggregation, renderers
tests/                    # unittest suite and synthetic fixtures
```

## Tests

```bash
python -m unittest discover -s tests -v
```

The suite covers journal resolution, preflight checks, desk decision rendering, review aggregation, bilingual decision rendering, Word output, additional notes, and the Reject-and-Resubmit decision.

## Dependencies

- Python 3.10+
- `python-docx` (Word output, optional but recommended)
- `PyMuPDF` (preferred PDF layout parsing; optional)
- `pypdf` (fallback PDF text extraction; optional)
- `pdftotext` / `pdfinfo` (additional fallback; optional)

Core checks work with the Python standard library; optional dependencies enable richer PDF/Word handling.

## Authors

- **Siyuan Zhao** — 1744929915@QQ.com
- **Haiming Li** — lihaiminglanlan@outlook.com

Maintained by the authors above. See [AUTHORS.md](AUTHORS.md) and [CITATION.cff](CITATION.cff).

## Disclaimer

This is a simulation and preparation tool. It does not make real editorial decisions and is not affiliated with Elsevier. “Elsevier” is a trademark of its owner and is used only to describe the workflow being simulated. Reviewer identities, invitation records, and decisions are simulated.

## License

MIT. See [LICENSE](LICENSE).
