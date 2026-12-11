#!/usr/bin/env python3
"""Deterministic technical preflight for simulated Elsevier desk screening."""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import unicodedata
import zipfile
from dataclasses import dataclass, field, asdict
from pathlib import Path
from xml.etree import ElementTree as ET

try:
    from pypdf import PdfReader
except Exception:  # pragma: no cover - optional
    PdfReader = None
try:
    import docx
except Exception:  # pragma: no cover - optional
    docx = None
try:
    import pymupdf as fitz  # PyMuPDF 1.24+; avoids the legacy fitz deprecation warning on import
except Exception:  # pragma: no cover - optional
    try:
        import fitz  # older PyMuPDF
    except Exception:  # pragma: no cover - optional
        fitz = None

LATIN = re.compile(r"[A-Za-z0-9]+(?:[-'’][A-Za-z0-9]+)*")
CJK = re.compile(r"[\u3400-\u9fff]")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
URL = re.compile(r"https?://\S+")
CAPTION = re.compile(r"^\s*(Figure|Fig\.?|Table)\s*([A-Z]?)(\d+)\b", re.I)
NUM_CITE = re.compile(r"\[(\d+(?:\s*[-–,]\s*\d+)*)\]")
REF_ENTRY = re.compile(r"^\s*\[(\d+)\]\s*(.*)$")
YEAR = re.compile(r"\b(?:19|20)\d{2}\b")
CITE_RANGE_CONTEXT = re.compile(
    r"(range|interval|parameter|degradation|noise|compression|jpeg|kernel|patch|epoch|batch|"
    r"learning rate|resolution|scale|denoted|setting|value|\bas\b|such as)",
    re.I,
)

DEFAULT_REQUIRED = ["data_availability", "conflict_of_interest", "funding"]
ADVISORY_SECTION_KEYWORDS = (
    "data availability", "code availability", "conflict", "competing",
    "funding", "acknowledg", "author contributions", "credit", "ethics",
    "ai use", "declaration",
)
_LEFTOVER_WORDS = ("TO" + "DO", "TB" + "D", "FIX" + "ME", "XX" + "X")
STATEMENT_PATTERNS = {
    "data_availability": r"data availability|availability of data|data and code availability|数据(可得性|可用性|获取)",
    "code_availability": r"code availability|code (and data )?(is|are) available|代码(可得性|可用性|获取)",
    "conflict_of_interest": r"conflicts? of interest|competing interests?|利益冲突",
    "funding": r"funding|financial support|grant support|基金(项目|资助)",
    "ethics_approval": r"ethic(s|al) (approval|statement|review)|institutional review board|\bIRB\b|伦理(审查|批准)",
    "informed_consent": r"informed consent|知情同意",
    "ai_use_disclosure": r"(generative )?(ai|artificial intelligence|large language model) (use|usage|disclosure)|ai[- ]assisted|人工智能(工具)?使用",
    "author_contributions": r"author contributions?|credit authorship|作者贡献",
}
HEADINGS = {
    "abstract": r"^(abstract|summary|摘\s*要)$",
    "references": r"^(references?|bibliography|works cited|参考文献)$",
    "ack": r"^(acknowledg(e)?ments?|致\s*谢)",
    "funding": r"^(funding|financial support|基金(项目|资助))",
    "data": r"^(data availability|availability of data|数据(可得性|可用性))",
    "coi": r"^(conflicts? of interest|competing interests?|利益冲突)",
    "ethics": r"^(ethic(s|al)|institutional review board|\bIRB\b|伦理)",
    "ai": r"^((generative )?ai|artificial intelligence|large language model)",
}


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", text or "")).strip()


def norm_journal(text: str) -> str:
    text = unicodedata.normalize("NFKC", text or "").lower().replace("&", " and ")
    text = re.sub(r"[^0-9a-z\u4e00-\u9fff]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def latin_words(text: str) -> int:
    return len(LATIN.findall(text or ""))


def cjk_chars(text: str) -> int:
    return len(CJK.findall(text or ""))


@dataclass
class Line:
    no: int
    text: str
    heading: int = 0


@dataclass
class Doc:
    path: Path
    fmt: str
    title: str = ""
    authors: str = ""
    abstract: str = ""
    keywords: list[str] = field(default_factory=list)
    text: str = ""
    lines: list[Line] = field(default_factory=list)
    pages: int | None = None
    metadata: dict = field(default_factory=dict)
    cite_keys: list[str] = field(default_factory=list)
    bib_keys: set[str] = field(default_factory=set)
    comments: int = 0
    tracked: int = 0
    figures: list[tuple[int, int]] = field(default_factory=list)
    tables: list[tuple[int, int]] = field(default_factory=list)
    references: list[str] = field(default_factory=list)
    references_confidence: str = "high"
    authors_block: str = ""
    structure_confidence: str = "high"


@dataclass
class Package:
    cover_letter: str = ""
    declarations: str = ""
    credit: str = ""
    author_agreement: str = ""
    highlights: str = ""
    highlights_path: str = ""
    all_text: str = ""
    files: dict[str, str] = field(default_factory=dict)
    credit_names: list[str] = field(default_factory=list)


@dataclass
class Finding:
    check: str
    severity: str  # FAIL | FLAG | INFO | SKIP
    message: str
    where: str = ""
    fix: str = ""


def tex_arg(src: str, cmd: str) -> str:
    m = re.search(r"\\%s\*?(?:\[[^\]]*\])?\{" % re.escape(cmd), src)
    if not m:
        return ""
    depth, i = 1, m.end()
    while i < len(src) and depth:
        depth += {"{": 1, "}": -1}.get(src[i], 0)
        i += 1
    return src[m.end(): i - 1]


def tex_plain(s: str) -> str:
    s = re.sub(r"\\(?:no)?cite[a-zA-Z]*\*?(?:\[[^\]]*\])*\{([^}]*)\}", r" [cite:\1] ", s)
    s = re.sub(r"\\(?:auto|c|C|eq|page|name)?ref\*?\{([^}]*)\}", r" [ref:\1] ", s)
    s = re.sub(r"\\href\{([^}]*)\}\{([^}]*)\}", r"\2 (\1)", s)
    for _ in range(3):
        s = re.sub(r"\\(?:textbf|textit|emph|underline|textsc|textrm|texttt|mbox|text|mathrm|mathbf)\*?\{([^{}]*)\}", r"\1", s)
    s = re.sub(r"\\(?:begin|end)\{[^}]*\}(?:\{[^}]*\}|\[[^\]]*\])*", " ", s)
    s = re.sub(r"\\[a-zA-Z@]+\*?(?:\[[^\]]*\])?", " ", s)
    s = s.replace("~", " ").replace("&", " ").replace("\\\\", " ")
    s = re.sub(r"[{}$]", " ", s).replace("``", '"').replace("''", '"')
    return norm(s)


def section_heading(text: str) -> str | None:
    t = norm(text).strip("*# ").rstrip(":：")
    for key, pat in HEADINGS.items():
        if re.fullmatch(pat, t, re.I):
            return key
    # Elsevier CAS front matter often prints headings with letter-spacing: "A B S T R A C T".
    compact = re.sub(r"\s+", "", t).upper()
    compact_map = {
        "ABSTRACT": "abstract",
        "REFERENCES": "references",
        "BIBLIOGRAPHY": "references",
        "ACKNOWLEDGEMENTS": "ack",
        "ACKNOWLEDGMENTS": "ack",
    }
    return compact_map.get(compact)


def collect_sections(doc: Doc) -> list[tuple[str | None, list[Line]]]:
    out: list[tuple[str | None, list[Line]]] = [(None, [])]
    for ln in doc.lines:
        if ln.heading:
            out.append((ln.text, []))
        else:
            out[-1][1].append(ln)
    return out


def find_section(doc: Doc, keys: set[str], prefer_last: bool = False) -> str:
    matches: list[str] = []
    for title, lines in collect_sections(doc):
        if title and section_heading(title) in keys:
            matches.append("\n".join(ln.text for ln in lines))
    if not matches:
        return ""
    return matches[-1] if prefer_last else matches[0]


def find_keywords(text: str) -> list[str]:
    lines = text.splitlines()
    for i, line in enumerate(lines):
        m = re.match(r"(?:key\s?words?|index terms|关\s*键\s*词)\s*[:：]\s*(.*)", line, re.I)
        if not m:
            continue
        raw = m.group(1).strip()
        parts: list[str] = []
        if raw:
            parts = re.split(r"[;；]|,\s|，", raw)
        else:
            # CAS front matter puts each keyword on its own line until the Abstract block.
            for nxt in lines[i + 1: i + 12]:
                s = nxt.strip()
                if not s:
                    break
                if re.match(r"^(?:A\s*B\s*S\s*T\s*R\s*A\s*C\s*T|ABSTRACT|1\.?\s+Introduction)\b", s, re.I):
                    break
                parts.extend(re.split(r"[;；]|,\s|，", s))
        out = [x.strip(" .") for x in parts if x.strip(" .")]
        if out:
            return out[:20]
    return []


def parse_reference_entries(lines: list[str], fallback_text: str = "") -> tuple[list[str], str]:
    cleaned: list[str] = []
    for raw in lines:
        t = norm(raw)
        if not t:
            continue
        if re.search(r"^(First Author et al\.|Preprint submitted to Elsevier|Page \d+ of \d+)", t, re.I):
            continue
        cleaned.append(t)
    if any(REF_ENTRY.match(x) for x in cleaned):
        entries: list[str] = []
        current: str | None = None
        for t in cleaned:
            m = REF_ENTRY.match(t)
            if m:
                if current:
                    entries.append(current)
                current = m.group(2).strip()
            elif current:
                current = (current + " " + t).strip()
            else:
                entries.append(t)
        if current:
            entries.append(current)
        return [e for e in entries if e], "high"
    if fallback_text:
        paras = [norm(p) for p in re.split(r"\n\s*\n", fallback_text) if norm(p)]
        if len(paras) >= 3:
            return paras, "medium"
    return cleaned, "low"


def find_captions(text: str) -> tuple[list[tuple[int, int]], list[tuple[int, int]]]:
    figs, tabs = [], []
    for no, line in enumerate(text.splitlines(), 1):
        m = CAPTION.match(line.strip())
        if not m:
            continue
        num = int(m.group(3))
        (figs if m.group(1).lower().startswith("fig") else tabs).append((num, no))
    return figs, tabs


def find_statement(doc: Doc, key: str) -> bool:
    pat = re.compile(STATEMENT_PATTERNS[key], re.I)
    if pat.search(doc.text):
        return True
    for title, _ in collect_sections(doc):
        if title and pat.search(title):
            return True
    return False


def load_md(path: Path) -> Doc:
    raw = path.read_text(encoding="utf-8", errors="replace")
    doc = Doc(path=path, fmt="md", text=raw)
    doc.tracked = len(re.findall(r"\{\+\+.*?\+\+\}|\{--.*?--\}|\{~~.*?~~\}", raw, re.S))
    doc.comments = len(re.findall(r"\{>>.*?<<\}", raw, re.S))
    seen_title = False
    for i, line in enumerate(raw.splitlines(), 1):
        m = re.match(r"^(#{1,6})\s+(.*)$", line)
        if m:
            level, text = len(m.group(1)), norm(m.group(2))
            if level == 1 and not seen_title:
                doc.title, seen_title = text, True
                doc.lines.append(Line(i, text, heading=1))
            else:
                doc.lines.append(Line(i, text, heading=level))
        elif norm(line):
            doc.lines.append(Line(i, norm(line)))
    doc.abstract = find_section(doc, {"abstract"})
    doc.keywords = find_keywords(raw)
    doc.figures, doc.tables = find_captions(raw)
    doc.cite_keys = re.findall(r"@([A-Za-z0-9_:.-]+)", raw)
    refs = find_section(doc, {"references"}, prefer_last=True)
    doc.references, doc.references_confidence = parse_reference_entries(refs.splitlines(), refs)
    return doc


def load_tex(path: Path) -> Doc:
    raw = path.read_text(encoding="utf-8", errors="replace")
    doc = Doc(path=path, fmt="tex", text=raw)
    doc.title = tex_plain(tex_arg(raw, "title"))
    doc.authors = tex_plain(tex_arg(raw, "author"))
    doc.tracked = len(re.findall(r"\\DIF(?:add|del)(?:begin|end)?\b", raw))
    doc.comments = len(re.findall(r"(?<!\\)%[^\n]*", raw))
    m = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", raw, re.S)
    doc.abstract = tex_plain(m.group(1)) if m else ""
    doc.cite_keys = [k.strip() for m in re.finditer(r"\\(?:no)?cite[a-zA-Z]*\*?(?:\[[^\]]*\])*\{([^}]*)\}", raw) for k in m.group(1).split(",") if k.strip()]
    for m in re.finditer(r"\\bibitem(?:\[[^\]]*\])?\{([^}]+)\}", raw):
        doc.bib_keys.add(m.group(1).strip())
    for m in re.finditer(r"\\(?:bibliography|addbibresource)\{([^}]+)\}", raw):
        for name in m.group(1).split(","):
            p = path.parent / name.strip()
            if p.suffix != ".bib":
                p = p.with_suffix(".bib")
            if p.exists():
                for k in re.findall(r"@\w+\s*\{\s*([^,\s]+)\s*,", p.read_text(encoding="utf-8", errors="replace")):
                    doc.bib_keys.add(k)
    body = raw.split("\\begin{document}", 1)[-1]
    for i, line in enumerate(body.splitlines(), 1):
        hm = re.search(r"\\(section|subsection|subsubsection)\*?(?:\[[^\]]*\])?\{", line)
        if hm:
            arg = tex_arg(line[hm.start():] + "\n" + "\n".join(body.splitlines()[i:i + 3]), hm.group(1))
            doc.lines.append(Line(i, tex_plain(arg), heading=1 if hm.group(1) == "section" else 2))
        elif norm(tex_plain(line)):
            doc.lines.append(Line(i, tex_plain(line)))
    doc.text = "\n".join(ln.text for ln in doc.lines)
    doc.keywords = find_keywords(doc.text)
    doc.figures, doc.tables = find_captions(doc.text)
    refs = find_section(doc, {"references"}, prefer_last=True)
    if refs:
        doc.references, doc.references_confidence = parse_reference_entries(refs.splitlines(), refs)
    if not doc.references:
        doc.references = sorted(doc.bib_keys)
    return doc


def load_docx(path: Path) -> Doc:
    doc = Doc(path=path, fmt="docx")
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        if "word/document.xml" in names:
            root = ET.fromstring(z.read("word/document.xml"))
            ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
            doc.tracked = sum(1 for _ in root.iter(ns + "ins")) + sum(1 for _ in root.iter(ns + "del"))
            if "word/comments.xml" in names:
                doc.comments = len(list(ET.fromstring(z.read("word/comments.xml")).iter(ns + "comment")))
        if "docProps/core.xml" in names:
            core = z.read("docProps/core.xml").decode("utf-8", "replace")
            for tag in ("creator", "lastModifiedBy"):
                m = re.search(r"<(?:dc|cp):%s>([^<]*)</" % tag, core)
                if m and m.group(1).strip():
                    doc.metadata[tag] = m.group(1).strip()
    if docx is not None:
        d = docx.Document(str(path))
        for p in d.paragraphs:
            text = norm(p.text)
            if not text:
                continue
            style = (p.style.name if p.style else "") or ""
            m = re.search(r"(?:Heading|标题)\s*(\d)", style, re.I)
            level = int(m.group(1)) if m else (1 if style.lower() == "title" else 0)
            if style.lower() == "title" and not doc.title:
                doc.title = text
            doc.lines.append(Line(len(doc.lines) + 1, text, heading=level))
        for table in d.tables:
            for row in table.rows:
                text = norm(" ".join(c.text for c in row.cells))
                if text:
                    doc.lines.append(Line(len(doc.lines) + 1, text, heading=0))
        try:
            doc.metadata.setdefault("author", d.core_properties.author or "")
            doc.title = doc.title or (d.core_properties.title or "")
        except Exception:
            pass
    else:
        # Minimal fallback: paragraphs only, no heading styles.
        ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        with zipfile.ZipFile(path) as z:
            root = ET.fromstring(z.read("word/document.xml"))
        for p in root.iter(ns + "p"):
            text = norm("".join(t.text or "" for t in p.iter(ns + "t")))
            if text:
                doc.lines.append(Line(len(doc.lines) + 1, text))
        doc.structure_confidence = "low"
    doc.text = "\n".join(ln.text for ln in doc.lines)
    doc.abstract = find_section(doc, {"abstract"})
    doc.keywords = find_keywords(doc.text)
    doc.figures, doc.tables = find_captions(doc.text)
    refs = find_section(doc, {"references"}, prefer_last=True)
    doc.references, doc.references_confidence = parse_reference_entries(refs.splitlines(), refs)
    return doc


def _pdf_front_matter(blocks: list[tuple]) -> tuple[str, str, str, list[str]]:
    """Extract title, authors, abstract and keywords from Elsevier CAS first-page blocks."""
    title = authors = abstract = ""
    keywords: list[str] = []
    if not blocks:
        return title, authors, abstract, keywords
    ordered = sorted(blocks, key=lambda b: (round(b[1]), b[0]))
    title = norm(ordered[0][4].splitlines()[0])
    title_bottom = ordered[0][3]
    for idx, b in enumerate(ordered[1:10], 1):
        raw = b[4]
        text = norm(raw)
        if not text or b[1] < title_bottom - 2:
            continue
        compact = re.sub(r"\s+", "", text).upper()
        if compact.startswith("ABSTRACT"):
            abstract = re.sub(r"^\s*A\s*B\s*S\s*T\s*R\s*A\s*C\s*T\s*", "", text, flags=re.I).strip()
            if not abstract:
                for nxt in ordered[idx + 1: idx + 4]:
                    if nxt[0] >= b[0] - 20 and nxt[1] >= b[1] - 2:
                        abstract = norm(nxt[4])
                        break
            continue
        if re.search(r"keywords?\s*:", raw, re.I):
            keywords = find_keywords(raw)
            continue
        if (
            not authors
            and re.search(r"\band\b|,", text)
            and not re.search(r"\b(University|School|Institute|Department|College)\b", text)
            and len(text) < 350
        ):
            authors = text
    return title, authors, abstract, keywords


def load_pdf(path: Path) -> Doc:
    doc = Doc(path=path, fmt="pdf", structure_confidence="low")
    text = ""
    if fitz is not None:
        try:
            pdf = fitz.open(str(path))
            doc.pages = pdf.page_count
            doc.metadata = {k: v for k, v in (pdf.metadata or {}).items() if v}
            page = pdf[0]
            blocks = [b for b in page.get_text("blocks") if len(b) >= 7 and b[6] == 0 and norm(b[4])]
            text = "\n".join(p.get_text() for p in pdf)
            pdf.close()
            title, authors, abstract, keywords = _pdf_front_matter(blocks)
            doc.title = title
            doc.authors_block = authors
            doc.authors = authors
            doc.abstract = abstract
            doc.keywords = keywords
            if title and abstract and keywords:
                doc.structure_confidence = "high"
        except Exception:
            text = ""
    if not text and PdfReader is not None:
        try:
            reader = PdfReader(str(path))
            doc.pages = len(reader.pages)
            text = "\n".join((p.extract_text() or "") for p in reader.pages)
            meta = reader.metadata or {}
            for key in ("author", "title", "creator"):
                val = getattr(meta, key, None) if not isinstance(meta, dict) else meta.get("/" + key.capitalize())
                if val:
                    doc.metadata[key] = str(val)
        except Exception:
            text = ""
    if not text:
        exe = shutil_which("pdftotext")
        if exe:
            try:
                text = subprocess.run([exe, "-enc", "UTF-8", str(path), "-"], capture_output=True, text=True, check=False).stdout
                info = shutil_which("pdfinfo")
                if info:
                    out = subprocess.run([info, str(path)], capture_output=True, text=True, check=False).stdout
                    m = re.search(r"^Pages:\s+(\d+)", out, re.M)
                    doc.pages = int(m.group(1)) if m else doc.pages
            except Exception:
                text = ""
    if not text:
        doc.structure_confidence = "none"
        return doc
    for i, line in enumerate(text.splitlines(), 1):
        t = norm(line)
        if not t:
            continue
        numbered = re.match(r"^(?:\d+(?:\.\d+)*\.?|[IVX]+\.)\s+[A-Z][A-Za-z &-]{2,40}$", t)
        h = 1 if section_heading(t) or numbered else 0
        doc.lines.append(Line(i, t, heading=h))
    doc.text = "\n".join(ln.text for ln in doc.lines)
    doc.title = doc.title or (doc.lines[0].text if doc.lines else "")
    doc.abstract = doc.abstract or find_section(doc, {"abstract"})
    doc.keywords = doc.keywords or find_keywords(doc.text)
    if not doc.authors_block:
        for ln in doc.lines[1:12]:
            if re.search(r"\band\b|,", ln.text) and not re.search(r"\b(University|School|Institute|Department|College)\b", ln.text):
                doc.authors_block = ln.text
                doc.authors = ln.text
                break
    doc.figures, doc.tables = find_captions(doc.text)
    refs = find_section(doc, {"references"}, prefer_last=True)
    doc.references, doc.references_confidence = parse_reference_entries(refs.splitlines(), refs)
    return doc


def shutil_which(name: str) -> str | None:
    import shutil
    return shutil.which(name)


def load_txt(path: Path) -> Doc:
    raw = path.read_text(encoding="utf-8", errors="replace")
    doc = Doc(path=path, fmt="txt", text=raw)
    for i, line in enumerate(raw.splitlines(), 1):
        t = norm(line)
        if t:
            doc.lines.append(Line(i, t, heading=1 if section_heading(t) else 0))
    doc.title = doc.lines[0].text if doc.lines else ""
    doc.abstract = find_section(doc, {"abstract"})
    doc.keywords = find_keywords(raw)
    doc.figures, doc.tables = find_captions(raw)
    refs_text = find_section(doc, {"references"}, prefer_last=True)
    doc.references, doc.references_confidence = parse_reference_entries(refs_text.splitlines(), refs_text)
    return doc


def load_doc(path: Path) -> Doc:
    suffix = path.suffix.lower()
    if suffix == ".tex":
        return load_tex(path)
    if suffix in {".md", ".markdown"}:
        return load_md(path)
    if suffix == ".docx":
        return load_docx(path)
    if suffix == ".pdf":
        return load_pdf(path)
    if suffix in {".txt", ".text"}:
        return load_txt(path)
    raise ValueError(f"unsupported format: {suffix}")


def load_highlights(path: Path) -> list[str]:
    if path.suffix.lower() == ".docx":
        doc = load_docx(path)
        raw = [ln.text for ln in doc.lines if ln.text]
    else:
        raw = []
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            text = re.sub(r"^[-*•]\s*", "", line.strip())
            if text:
                raw.append(text)
    items: list[str] = []
    for text in raw:
        t = re.sub(r"^[-*•]\s*", "", text.strip())
        if not t:
            continue
        if re.fullmatch(r"highlights?[:：]?", t, re.I):
            continue
        items.append(t)
    return items


def text_from_path(path: Path) -> str:
    suffix = path.suffix.lower()
    try:
        if suffix == ".docx":
            return load_docx(path).text
        if suffix == ".pdf":
            return load_pdf(path).text
        if suffix == ".tex":
            return load_tex(path).text
        if suffix in {".md", ".markdown", ".txt", ".text"}:
            return path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return ""
    return ""


def _find_by_keywords(folder: Path, keywords: list[str], exts: set[str]) -> Path | None:
    for f in sorted(folder.iterdir()):
        if not f.is_file() or f.suffix.lower() not in exts:
            continue
        name = f.name.lower()
        if all(k in name for k in keywords):
            return f
    return None


def load_package(
    submission_dir: str | None = None,
    cover_letter: str | None = None,
    declarations: str | None = None,
    credit: str | None = None,
    author_agreement: str | None = None,
) -> Package:
    pkg = Package()
    mapping = {
        "cover_letter": cover_letter,
        "declarations": declarations,
        "credit": credit,
        "author_agreement": author_agreement,
    }
    if submission_dir:
        folder = Path(submission_dir)
        if folder.exists() and folder.is_dir():
            auto = {
                "cover_letter": _find_by_keywords(folder, ["cover"], {".docx", ".pdf", ".txt", ".md"}),
                "declarations": _find_by_keywords(folder, ["declaration"], {".docx", ".pdf", ".txt", ".md"}),
                "credit": _find_by_keywords(folder, ["credit"], {".docx", ".pdf", ".txt", ".md"}),
                "author_agreement": _find_by_keywords(folder, ["agreement"], {".docx", ".pdf", ".txt", ".md"}),
            }
            hl = _find_by_keywords(folder, ["highlight"], {".docx", ".txt", ".md"})
            if hl:
                pkg.highlights_path = str(hl)
                pkg.highlights = text_from_path(hl)
                pkg.files["highlights"] = str(hl)
            for key, found in auto.items():
                if found and not mapping.get(key):
                    mapping[key] = str(found)
    for key, value in mapping.items():
        if not value:
            continue
        path = Path(value)
        if not path.exists():
            continue
        setattr(pkg, key, text_from_path(path))
        pkg.files[key] = str(path)
    pkg.all_text = "\n\n".join(
        x for x in (pkg.cover_letter, pkg.declarations, pkg.credit, pkg.author_agreement, pkg.highlights) if x
    )
    pkg.credit_names = extract_credit_names(pkg.credit)
    return pkg


def extract_credit_names(text: str) -> list[str]:
    names: list[str] = []
    for line in text.splitlines():
        m = re.match(r"^\s*([A-Z][A-Za-z'’.-]+(?:\s+[A-Z][A-Za-z'’.-]+)+)\s*:", line)
        if m:
            names.append(norm(m.group(1)))
    return names


def split_author_block(block: str) -> list[str]:
    block = re.sub(r"[∗*†‡§¶#]", "", block or "")
    parts = re.split(r",|;|\band\b|&", block)
    names: list[str] = []
    for part in parts:
        p = norm(part).strip(" .")
        p = re.sub(r"^\s*[a-z]\s*", "", p)
        if len(p.split()) >= 2 and re.match(r"^[A-Z]", p):
            names.append(p)
    return names


def author_name_candidates(name: str) -> list[str]:
    out = [name]
    if name and len(name.split()[-1]) > 2 and name[-1].islower():
        out.append(name[:-1])
    return out


def author_consistency_findings(doc: Doc, pkg: Package) -> list[Finding]:
    block = doc.authors_block or doc.authors
    if not block or not pkg.credit_names:
        return []
    raw_names = split_author_block(block)
    credit_lower = {n.lower(): n for n in pkg.credit_names}
    matched_manuscript: list[str] = []
    missing_from_credit: list[str] = []
    for raw in raw_names:
        hit = next((c for c in author_name_candidates(raw) if c.lower() in credit_lower), None)
        if hit:
            matched_manuscript.append(hit)
        else:
            missing_from_credit.append(raw)
    matched_lower = {n.lower() for n in matched_manuscript}
    extra_in_credit = [n for n in pkg.credit_names if n.lower() not in matched_lower and n.lower() not in block.lower()]
    if not missing_from_credit and not extra_in_credit:
        return [Finding("AUTHOR-CONSISTENCY", "INFO", "稿件作者块与 CRediT 名单一致（启发式）。", "manuscript title page; CRediT", "")]
    parts = []
    if extra_in_credit:
        parts.append("CRediT 中不在稿件作者块：" + "、".join(extra_in_credit))
    if missing_from_credit:
        parts.append("稿件作者块未在 CRediT 中找到：" + "、".join(missing_from_credit))
    return [Finding("AUTHOR-CONSISTENCY", "FLAG", "；".join(parts), "manuscript title page; CRediT", "统一作者名单与贡献声明后再投稿。")]


def cover_letter_findings(text: str, questions: list[str]) -> list[Finding]:
    if not questions:
        return []
    findings: list[Finding] = []
    for i, question in enumerate(questions, 1):
        ql = question.lower()
        label: str | None = None
        ok = False
        if "references" in ql or "state-of-the-art" in ql:
            label = "5 篇关键对比文献/SOTA"
            years = len(set(YEAR.findall(text)))
            ok = years >= 5 or bool(re.search(r"\b5\b[^.\n]{0,40}(references|refs)", text, re.I))
        elif "datasets" in ql:
            label = "公共数据集"
            ok = bool(re.search(r"\b(dataset|datasets|benchmark|corpus)\b", text, re.I))
        elif "validation" in ql or "measures" in ql:
            label = "验证指标"
            ok = bool(re.search(r"\b(metric|metrics|validation|evaluation measure|psnr|ssim|mi\b|qabf|fid|iou)\b", text, re.I))
        elif "main claim" in ql or "significance" in ql:
            label = "主要主张与意义"
            ok = bool(re.search(r"\b(claim|contribution|we propose|we present|significance)\b", text, re.I))
        elif "evidence" in ql:
            label = "支持证据"
            ok = bool(re.search(r"\b(evidence|results?|experiments?|outperform|improve)\b", text, re.I))
        elif "related works" in ql or "closely related" in ql:
            label = "最接近的相关工作"
            citations = len(re.findall(r"\bet al\.|\[\d+\]|\bdoi\b", text, re.I))
            ok = bool(re.search(r"\b(related work|compared (with|to))\b", text, re.I)) or citations >= 3 or len(set(YEAR.findall(text))) >= 3
        elif "published previously" in ql or "conference" in ql:
            label = "先前发表/会议版本"
            ok = bool(re.search(r"\b(previously published|unpublished|not published|conference|preprint|original)\b", text, re.I))
        if label is None:
            findings.append(Finding("COVER-Q", "SKIP", f"Q{i} 无法自动判断：{question[:80]}", "cover letter", "人工核对。"))
        elif ok:
            findings.append(Finding("COVER-Q", "INFO", f"Q{i} 已识别到对应回答（启发式）：{label}", "cover letter", ""))
        else:
            findings.append(Finding("COVER-Q", "FLAG", f"Q{i} 未识别到明确回答：{label}", "cover letter", f"按 Guide 回答：{question}"))
    return findings


def submission_file_findings(pkg: Package, pack: dict, doc: Doc) -> list[Finding]:
    findings: list[Finding] = []
    req = pack.get("submission_file_requirements") or {}
    if doc.fmt == "pdf" and req.get("pdf_source_allowed") is False:
        findings.append(
            Finding(
                "SOURCE-FORMAT",
                "INFO",
                "本次使用 PDF 作为审阅输入；真实投稿需提供可编辑源文件（.doc/.docx 或 .tex）。该提示不是拒稿理由。",
                "manuscript",
                "见 Real Submission File Advisory。",
            )
        )
    if not pkg.files:
        return findings
    if req.get("author_agreement_required") and "author_agreement" not in pkg.files:
        findings.append(Finding("SUBMISSION-FILES", "INFO", "未提供 Author Agreement；建议正式投稿前按期刊流程签署。", "submission package", "建议准备全体作者签署的 Author Agreement。"))
    if "declarations" not in pkg.files and req.get("declaration_files"):
        findings.append(Finding("SUBMISSION-FILES", "FLAG", "未提供 declarations/利益冲突声明；正式投稿必须提交，初筛继续。", "submission package", "正式投稿前必须补利益冲突声明；若已在稿件中提供，请确认投稿系统一致。"))
    if "credit" not in pkg.files:
        findings.append(Finding("SUBMISSION-FILES", "INFO", "未提供 CRediT author statement；建议正式投稿前准备。", "submission package", "建议补 CRediT 作者贡献声明。"))
    if pkg.author_agreement and re.search(r"signed by all authors", pkg.author_agreement, re.I) and not re.search(
        r"(signature|signed\s*:|/s/)", pkg.author_agreement, re.I
    ):
        findings.append(Finding("SUBMISSION-FILES", "INFO", "Author Agreement 未检测到签名；建议正式投稿前完成签署。", "author agreement", "建议完成全体作者签署。"))
    return findings


def text_has_statement(text: str, key: str) -> bool:
    return bool(re.search(STATEMENT_PATTERNS[key], text or "", re.I))


def package_text(pkg: Package) -> str:
    return pkg.all_text or "\n\n".join(
        x for x in (pkg.cover_letter, pkg.declarations, pkg.credit, pkg.author_agreement, pkg.highlights) if x
    )


def run_checks(
    doc: Doc,
    pack: dict,
    blind: bool,
    highlights: list[str] | None = None,
    pkg: Package | None = None,
    cover_questions: list[str] | None = None,
) -> list[Finding]:
    pkg = pkg or Package()
    cover_questions = cover_questions or []
    findings: list[Finding] = []
    limits = pack.get("limits") or {}
    hard_limit_hits: list[str] = []

    def add(check: str, severity: str, message: str, where: str = "", fix: str = "") -> None:
        findings.append(Finding(check, severity, message, where, fix))

    if not doc.text.strip():
        add("TXT-EXTRACT", "FAIL", "正文未能提取；技术预检无法进行。", "", "提供可复制文本的 PDF/TeX/DOCX，或人工检查。")
        return findings

    if doc.structure_confidence == "low":
        add("STRUCTURE", "SKIP", "PDF 结构解析置信度低；标题/摘要/文献/图表计数需人工核对。", "", "对照 PDF 页面人工确认。")

    guide_status = str(pack.get("guide_status") or "").strip()
    if guide_status and guide_status != "verified":
        add(
            "PACK-STATUS",
            "INFO",
            f"该刊 Guide for Authors 状态为 {guide_status}；期刊特定格式规则未完全核验，本次只做通用检查。",
            "",
            "拿到官方 Guide 后补 pack，或请用户提供规则确认。",
        )
    if pack.get("impact_factor") and not pack.get("metrics_year"):
        add(
            "METRICS",
            "INFO",
            "已记录 JIF，但未记录指标年份；审稿人水平校准时应标注 impact_factor_status 为 partial/年份未知。",
            "",
            "补充指标年份或注明来源日期。",
        )
    findings.extend(submission_file_findings(pkg, pack, doc))

    title = doc.title or (doc.lines[0].text if doc.lines else "")
    if len(title) < 5:
        add("DOC-TITLE", "FLAG", "未识别到标题；请人工确认标题页。", "", "核对标题。")
    title_max = limits.get("title_chars_max")
    if title_max and len(title) > title_max:
        add("DOC-TITLE", "FAIL", f"标题 {len(title)} 字符，超过期刊上限 {title_max}。", "", "按期刊要求压缩标题。")
        hard_limit_hits.append(f"标题 {len(title)} 字符 > {title_max}")

    abstract = doc.abstract
    aw, ac = latin_words(abstract), cjk_chars(abstract)
    if not abstract:
        add("DOC-ABSTRACT", "FAIL", "未识别到摘要。", "", "补齐 Abstract/摘要。")
    else:
        if aw == 0 and ac > 0:
            add("DOC-ABSTRACT", "FLAG", f"摘要为中文（{ac} 字）；请人工核对期刊是否要求英文摘要。", "", "按期刊要求补英文摘要。")
        elif aw < 80 and ac < 150:
            add("DOC-ABSTRACT", "FLAG", f"摘要仅 {aw} 个英文词 / {ac} 个中文字符，可能过短。", "", "确认摘要是否完整。")
        max_abs = limits.get("abstract_words_max")
        if max_abs and aw > max_abs:
            add("DOC-ABSTRACT", "FAIL", f"摘要 {aw} 词，超过期刊上限 {max_abs}。", "", "压缩摘要。")
            hard_limit_hits.append(f"摘要 {aw} 词 > {max_abs}")
        if pack.get("structured_abstract"):
            heads = sum(
                bool(re.search(pat, abstract, re.I))
                for pat in ("background|目的|背景", "objective|目的", "methods?|方法", "results?|结果", "conclusions?|结论")
            )
            if heads < 3:
                add("DOC-ABSTRACT", "FLAG", "期刊要求结构化摘要，但未识别到 Background/Objective/Methods/Results/Conclusions 结构。", "", "按期刊模板改写摘要。")

    kw = doc.keywords
    kmin, kmax = limits.get("keywords_min"), limits.get("keywords_max")
    if not kw:
        add("DOC-KEYWORDS", "FLAG", "未识别到关键词。", "", "补 Keywords/关键词。")
    else:
        if kmin and len(kw) < kmin:
            add("DOC-KEYWORDS", "FAIL", f"关键词 {len(kw)} 个，少于期刊下限 {kmin}。", "", "补足关键词。")
            hard_limit_hits.append(f"关键词 {len(kw)} 个 < {kmin}")
        if kmax and len(kw) > kmax:
            add("DOC-KEYWORDS", "FAIL", f"关键词 {len(kw)} 个，超过期刊上限 {kmax}。", "", "删减关键词。")
            hard_limit_hits.append(f"关键词 {len(kw)} 个 > {kmax}")
        if not kmin and not kmax and not (3 <= len(kw) <= 10):
            add("DOC-KEYWORDS", "FLAG", f"关键词 {len(kw)} 个，常见要求为 3–10 个。", "", "核对关键词数量。")

    if not doc.references:
        add("DOC-REFERENCES", "FAIL", "未识别到参考文献表。", "", "补 References/参考文献。")
    else:
        n_refs = len(doc.references)
        if n_refs < 10:
            add("DOC-REFERENCES", "FLAG", f"参考文献仅 {n_refs} 条，需确认是否覆盖领域关键工作。", "", "检查文献覆盖面。")
        max_refs = (pack.get("limits") or {}).get("references_max")
        if max_refs and n_refs > max_refs:
            severity = "FAIL" if doc.references_confidence == "high" else "FLAG"
            suffix = "" if severity == "FAIL" else "（条目解析置信度较低，请人工核对）"
            add("DOC-REFERENCES", severity, f"参考文献 {n_refs} 条，超过期刊上限 {max_refs}{suffix}。", "", "按期刊要求压缩。")
            if severity == "FAIL":
                hard_limit_hits.append(f"参考文献 {n_refs} 条 > {max_refs}")
        if doc.references_confidence != "high":
            method = "段落" if doc.references_confidence == "medium" else "行"
            add("REF-COUNT", "FLAG", f"参考文献按{method}解析，条数可能不准确；请人工核对。", "", "人工确认文献表条数与条目边界。")

    if doc.fmt == "tex":
        missing = sorted(set(doc.cite_keys) - doc.bib_keys)
        if missing:
            add("REF-UNRESOLVED", "FAIL", f"{len(missing)} 个 cite key 在文献表中找不到：{', '.join(missing[:8])}", "", "补齐或修正引用键。")
        uncited = sorted(doc.bib_keys - set(doc.cite_keys))
        if uncited:
            add("REF-CITED", "FLAG", f"{len(uncited)} 条文献未在正文引用：{', '.join(uncited[:8])}", "", "检查是否有未引用条目。")
    else:
        nums: list[int] = []
        for m in NUM_CITE.finditer(doc.text):
            prefix = doc.text[max(0, m.start() - 100): m.start()]
            if "," in m.group(1) and CITE_RANGE_CONTEXT.search(prefix):
                continue
            for part in m.group(1).split(","):
                part = part.strip()
                if "-" in part or "–" in part:
                    a, b = re.split(r"\s*[-–]\s*", part)[:2]
                    if a.isdigit() and b.isdigit() and int(b) - int(a) < 50:
                        nums.extend(range(int(a), int(b) + 1))
                elif part.isdigit():
                    nums.append(int(part))
        if nums and doc.references:
            maxnum = max(nums)
            if maxnum > len(doc.references):
                add(
                    "REF-CITED",
                    "FLAG",
                    f"正文引用编号最大为 [{maxnum}]，但文献表只有 {len(doc.references)} 条；可能是引用编号或参数区间，请人工核对。",
                    "",
                    "核对引用编号与文献表；若为参数区间则忽略。",
                )
        elif not nums:
            add("REF-CITED", "SKIP", "未能可靠解析正文引用（可能为作者-年份制或 PDF 版式复杂）；请人工核对。", "", "人工检查正文引用与文献表。")

    for kind, items in (("figure", doc.figures), ("table", doc.tables)):
        if not items:
            continue
        nums = [n for n, _ in items]
        if len(set(nums)) != len(nums):
            add("FIG-TABLE", "FLAG", f"{kind} 题注编号有重复：{nums}", "", "检查编号。")
        missing = sorted(set(range(1, max(nums) + 1)) - set(nums))
        if missing:
            add("FIG-TABLE", "FLAG", f"{kind} 编号不连续，缺：{missing}", "", "检查是否有未题注的图/表。")
        refs = sum(
            1
            for line in doc.text.splitlines()
            if not CAPTION.match(line.strip())
            for _ in re.finditer(r"\b(?:Figure|Fig\.?|Table)\s*\d+", line, re.I)
        )
        if refs < len(items):
            add("FIG-TABLE", "FLAG", f"{kind} 有 {len(items)} 个题注，正文显式引用仅 {refs} 处；请确认每个图/表都被正文引用。", "", "核对图表引用。")

    for section in pack.get("required_sections") or []:
        if re.search(re.escape(section), doc.text, re.I):
            continue
        lower = section.lower()
        if "credit" in lower:
            found = text_has_statement(package_text(pkg), "author_contributions") or "credit" in pkg.credit.lower()
        elif "competing" in lower or "conflict" in lower:
            found = text_has_statement(package_text(pkg), "conflict_of_interest")
        elif "data availability" in lower:
            found = text_has_statement(package_text(pkg), "data_availability")
        else:
            found = bool(re.search(re.escape(section), package_text(pkg), re.I))
        if found:
            add("SECTION", "INFO", f"稿件正文未含「{section}」，但在单独投稿文件中找到；确保投稿系统与稿件一致。", "submission package", "")
        elif any(keyword in lower for keyword in ADVISORY_SECTION_KEYWORDS):
            if "conflict" in lower or "competing" in lower:
                add("SECTION", "FLAG", f"未识别到「{section}」；正式投稿必须提交利益冲突声明，初筛继续。", "", "正式投稿前必须补利益冲突声明。")
            else:
                add("SECTION", "INFO", f"未识别到「{section}」；建议正式投稿前按期刊 Guide 补充。", "", "建议补充该章节/声明；初筛不因此阻断或桌拒。")
        else:
            add("SECTION", "FLAG" if pkg.files else "FAIL", f"缺少期刊要求章节：{section}", "", "按 Guide for Authors 补章节或在投稿系统中声明。")

    hl_required = pack.get("highlights_required")
    hl_min = limits.get("highlights_min")
    hl_max = limits.get("highlights_max")
    hl_chars = limits.get("highlights_chars_max")
    if highlights is None:
        if hl_required:
            add("HIGHLIGHTS", "FAIL", "期刊要求 highlights，但未提供 highlights 文件。", "", "提供 3–5 条 highlights。")
        elif hl_min or hl_max or hl_chars:
            add("HIGHLIGHTS", "FLAG", "未提供 highlights；期刊 pack 设置了 highlights 规则。", "", "按期刊要求提供 highlights。")
    else:
        hlist = [x.strip() for x in highlights if x.strip()]
        if not hlist:
            add("HIGHLIGHTS", "FAIL", "highlights 文件为空。", "", "提供 3–5 条 highlights。")
        else:
            if hl_min and len(hlist) < hl_min:
                add("HIGHLIGHTS", "FAIL", f"highlights 仅 {len(hlist)} 条，少于期刊下限 {hl_min}。", "", "补足 highlights。")
                hard_limit_hits.append(f"highlights {len(hlist)} 条 < {hl_min}")
            if hl_max and len(hlist) > hl_max:
                add("HIGHLIGHTS", "FAIL", f"highlights {len(hlist)} 条，超过期刊上限 {hl_max}。", "", "删减 highlights。")
                hard_limit_hits.append(f"highlights {len(hlist)} 条 > {hl_max}")
            if hl_chars:
                bad = [(i, len(x)) for i, x in enumerate(hlist, 1) if len(x) > hl_chars]
                if bad:
                    detail = "；".join(f"第 {i} 条 {n} 字符" for i, n in bad)
                    add("HIGHLIGHTS", "FAIL", f"{len(bad)} 条 highlights 超过 {hl_chars} 字符：{detail}", "", "压缩 highlights。")
                    hard_limit_hits.append(f"{len(bad)} 条 highlights > {hl_chars} 字符")
            if not any((hl_required, hl_min, hl_max, hl_chars)):
                add("HIGHLIGHTS", "INFO", f"已提供 {len(hlist)} 条 highlights；未加载期刊 highlights 限额。", "", "人工对照 Guide for Authors。")

    pack_required = set(pack.get("required_statements") or [])
    for key in STATEMENT_PATTERNS:
        if find_statement(doc, key):
            continue
        if text_has_statement(package_text(pkg), key):
            add("STMT", "INFO", f"声明 {key} 在单独投稿文件中找到；确保投稿系统与稿件一致。", "submission package", "")
            continue
        if key == "conflict_of_interest":
            add("STMT", "FLAG", "未识别到利益冲突声明；正式投稿必须提交，初筛继续。", "", "正式投稿前必须补利益冲突声明；若已在 declarations 中提供，请确保投稿系统一致。")
        elif key in pack_required:
            add("STMT", "INFO", f"未识别到声明：{key}；建议正式投稿前按期刊 Guide 补充。", "", f"建议补 {key} 声明；初筛不因此阻断或桌拒。")
        elif key in DEFAULT_REQUIRED:
            add("STMT", "INFO", f"未识别到常见声明：{key}；建议正式投稿前按期刊要求补充。", "", f"建议补 {key} 声明；初筛不因此阻断或桌拒。")
        elif key == "ai_use_disclosure":
            policy = str(pack.get("genai_declaration_policy") or "").lower()
            conditional = any(x in policy for x in ("if applicable", "if used", "when used", "when generative", "required_if_used"))
            ai_hint = re.search(r"chatgpt|gpt-\d|generative ai|large language model|ai[- ]assisted|大模型|生成式", doc.text, re.I)
            if conditional and not ai_hint:
                add("STMT", "INFO", "未检测到 AI 使用迹象；GenAI 声明按适用性处理（未使用则无需声明）。", "", "如实际使用，按期刊政策补声明。")
            else:
                add("STMT", "INFO", "未识别到生成式 AI 使用声明；建议正式投稿前确认是否使用，并按期刊政策补充。", "", "建议核对 AI 使用情况；初筛不因此阻断或桌拒。")
        elif key == "ethics_approval":
            add("STMT", "INFO", "未识别到伦理批准声明；若涉及人/动物研究，必须补充。", "", "按适用性补伦理声明。")

    for pat, label in (
        (r"\b(?:" + "|".join(_LEFTOVER_WORDS) + r")\b", "未清理标记"),
        (r"lorem ipsum|\[insert[^\]]*\]|placeholder", "占位符/模板残留"),
    ):
        hits = re.findall(pat, doc.text, re.I)
        if hits:
            add("LEFTOVER", "FLAG", f"发现 {len(hits)} 处 {label}。", "", "清理后再投稿。")
    if doc.tracked:
        add("LEFTOVER", "FLAG", f"发现 {doc.tracked} 处修订痕迹（tracked changes）。", "", "按期刊要求清理或提供 marked-up 版本。")
    if doc.comments:
        add("LEFTOVER", "FLAG", f"发现 {doc.comments} 条批注/评论。", "", "清理内部批注。")

    limits = pack.get("limits") or {}
    if limits.get("pages_max") and doc.pages and doc.pages > limits["pages_max"]:
        add("LEN", "FAIL", f"PDF 共 {doc.pages} 页，超过期刊上限 {limits['pages_max']}。", "", "压缩或按期刊要求调整。")
        hard_limit_hits.append(f"页数 {doc.pages} > {limits['pages_max']}")
    limit_keys = (
        "abstract_words_max", "title_chars_max", "keywords_min", "keywords_max",
        "pages_max", "references_max", "highlights_min", "highlights_max", "highlights_chars_max",
    )
    if not any(limits.get(k) is not None for k in limit_keys):
        add("LEN", "INFO", "未加载期刊格式限额；只报告统计值，请人工对照 Guide for Authors。", "", "加载 journal pack 或人工核对。")

    if blind:
        if doc.authors:
            add("ANON", "FAIL", "TeX 作者字段仍包含作者信息。", "", "双盲稿删除作者/单位。")
        if doc.metadata.get("author"):
            add("ANON", "FAIL", f"文件元数据含作者：{doc.metadata['author']}", "", "清除文件元数据中的作者信息。")
        if EMAIL.search(doc.text):
            add("ANON", "FAIL", "正文含邮箱地址，可能泄露身份。", "", "双盲稿移除邮箱。")
        if URL.search(doc.text):
            add("ANON", "FLAG", "正文含外部 URL，可能泄露作者/项目身份。", "", "检查并匿名化。")
        for key in ("ack", "funding"):
            if find_section(doc, {key}):
                add("ANON", "FLAG", f"双盲稿仍含 {key} 段落，可能泄露身份。", "", "按期刊要求匿名化。")

    if pack.get("reference_style"):
        add("REF-STYLE", "SKIP", f"期刊要求参考文献风格：{pack['reference_style']}；脚本不自动校验。", "", "人工对照 Guide for Authors。")
    if pack.get("figure_requirements"):
        add("FIG-REQ", "SKIP", f"期刊图表要求：{pack['figure_requirements']}；脚本不自动校验 DPI/格式。", "", "人工核对图表文件。")
    if pack.get("supplementary_policy"):
        add("SUPP", "SKIP", f"期刊补充材料政策：{pack['supplementary_policy']}；请人工确认。", "", "按期刊要求整理补充材料。")
    if pack.get("cover_letter_required"):
        if pkg.cover_letter:
            add("COVER", "INFO", "已提供 cover letter；逐项回答检查见 COVER-Q。", "cover letter", "")
        else:
            add("COVER", "FLAG", "期刊要求 cover letter，但未提供。", "submission package", "补 cover letter。")
    if pkg.cover_letter and cover_questions:
        findings.extend(cover_letter_findings(pkg.cover_letter, cover_questions))
    findings.extend(author_consistency_findings(doc, pkg))

    for check, msg in (
        ("SCOPE-MANUAL", "Scope 契合度"),
        ("NOVELTY-MANUAL", "Novelty 与近 2–3 年工作对比"),
        ("QUALITY-MANUAL", "研究完整性、方法/统计、结论支撑"),
        ("SIGNIFICANCE-MANUAL", "读者重要性/期刊选择性"),
        ("ARTICLE-TYPE-MANUAL", "文章类型是否符合期刊收录"),
        ("ETHICS-APPLICABILITY-MANUAL", "伦理/利益冲突/数据可用性是否适用"),
    ):
        add(check, "SKIP", f"{msg}：脚本不判断，需编辑人工检查并写入 screening 备忘录。", "", "人工编辑评估。")
    if hard_limit_hits:
        add(
            "HARD-LIMIT",
            "FAIL",
            "触发硬性限额：" + "；".join(hard_limit_hits) + "。按 skill 规则直接 Desk Reject（不区分刊级）。",
            "",
            "按 Guide 硬性限额调整；本次初筛结论为拒稿。",
        )
    return findings


def build_report(
    doc: Doc,
    findings: list[Finding],
    pack: dict,
    blind: bool,
    highlights: list[str] | None = None,
    pkg: Package | None = None,
) -> dict:
    pkg = pkg or Package()
    counts = {s: sum(1 for f in findings if f.severity == s) for s in ("FAIL", "FLAG", "INFO", "SKIP")}
    status = "NO-GO" if counts["FAIL"] else ("CONDITIONAL" if counts["FLAG"] else "GO")
    return {
        "file": str(doc.path),
        "format": doc.fmt,
        "journal": pack.get("journal") or "",
        "blind": blind,
        "structure_confidence": doc.structure_confidence,
        "pages": doc.pages,
        "stats": {
            "latin_words": latin_words(doc.text),
            "cjk_chars": cjk_chars(doc.text),
            "abstract_words": latin_words(doc.abstract),
            "abstract_cjk_chars": cjk_chars(doc.abstract),
            "keywords": len(doc.keywords),
            "references": len(doc.references),
            "figures": len(doc.figures),
            "tables": len(doc.tables),
            "highlights": len(highlights) if highlights is not None else None,
            "package_files": sorted(pkg.files.keys()),
            "cover_letter": bool(pkg.cover_letter),
        },
        "counts": counts,
        "preflight_status": status,
        "note": "Preflight status is technical only; it is not a Desk Decision and does not judge scope, novelty, or scientific quality.",
        "findings": [asdict(f) for f in findings],
    }


def md_cell(text: str) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def render_markdown(report: dict) -> str:
    stats = report["stats"]
    highlights = stats.get("highlights")
    hl_text = "n/a" if highlights is None else str(highlights)
    lines = [
        "# Desk Preflight Report (Technical Only)",
        "",
        f"- File: `{report['file']}`",
        f"- Format: {report['format']} | Pages: {report['pages'] or 'n/a'} | Structure confidence: {report['structure_confidence']}",
        f"- Journal: {report['journal'] or '(not loaded)'}",
        f"- Words: {stats['latin_words']} Latin + {stats['cjk_chars']} CJK | Abstract: {stats['abstract_words']} words | Keywords: {stats['keywords']} | References: {stats['references']} | Figures/Tables: {stats['figures']}/{stats['tables']} | Highlights: {hl_text}",
        f"- Preflight status: **{report['preflight_status']}** (FAIL {report['counts']['FAIL']} / FLAG {report['counts']['FLAG']} / SKIP {report['counts']['SKIP']})",
        "",
        "> " + report["note"],
        "",
    ]
    for sev, title in (("FAIL", "FAIL"), ("FLAG", "FLAG"), ("INFO", "INFO"), ("SKIP", "SKIP / Manual")):
        rows = [f for f in report["findings"] if f["severity"] == sev]
        if not rows:
            continue
        lines += [f"## {title}", "", "| Check | Where | Finding | Fix |", "|---|---|---|---|"]
        for f in rows:
            lines.append(f"| {md_cell(f['check'])} | {md_cell(f['where'])} | {md_cell(f['message'])} | {md_cell(f['fix'])} |")
        lines.append("")
    lines += [
        "## Boundary",
        "",
        "本报告只覆盖技术/合规项；scope、novelty、研究质量、读者重要性和文章类型必须由编辑在 `screening_en.md` / `screening_zh.md` 中人工评估。",
    ]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Deterministic technical preflight for desk screening.")
    parser.add_argument("manuscript", help="path to .tex/.md/.txt/.docx/.pdf")
    parser.add_argument("--pack", help="journal pack JSON")
    parser.add_argument("--journal", help="expected journal full name from Stage 0")
    parser.add_argument("--highlights", help="optional highlights file (.md/.txt/.docx)")
    parser.add_argument("--submission-dir", help="folder containing cover letter, declarations, CRediT, author agreement, highlights")
    parser.add_argument("--cover-letter", help="optional cover letter file (.docx/.pdf/.txt/.md)")
    parser.add_argument("--declarations", help="optional declarations/competing-interests file")
    parser.add_argument("--credit", help="optional CRediT author statement file")
    parser.add_argument("--author-agreement", help="optional author agreement file")
    parser.add_argument("--blind", action="store_true", help="run double-blind anonymity checks")
    parser.add_argument("--json", action="store_true", help="print JSON instead of Markdown")
    parser.add_argument("--out", help="write Markdown report to this path")
    args = parser.parse_args(argv)

    path = Path(args.manuscript)
    if not path.exists():
        print(f"文件不存在: {path}", file=sys.stderr)
        return 2
    pack = {}
    if args.pack:
        try:
            pack = json.loads(Path(args.pack).read_text(encoding="utf-8"))
        except Exception as exc:
            print(f"无法读取 pack: {exc}", file=sys.stderr)
            return 2
    if args.journal and pack.get("journal"):
        if norm_journal(args.journal) != norm_journal(pack["journal"]):
            print(
                f"期刊不一致：Stage 0 为《{args.journal}》，pack 为《{pack['journal']}》。请使用本次期刊自己的 pack。",
                file=sys.stderr,
            )
            return 2
    blind = args.blind or pack.get("review_model") == "double-blind"
    pkg = load_package(
        submission_dir=args.submission_dir,
        cover_letter=args.cover_letter,
        declarations=args.declarations,
        credit=args.credit,
        author_agreement=args.author_agreement,
    )
    highlights = None
    if args.highlights:
        highlights_path = Path(args.highlights)
        if not highlights_path.exists():
            print(f"highlights 文件不存在: {highlights_path}", file=sys.stderr)
            return 2
        try:
            highlights = load_highlights(highlights_path)
        except Exception as exc:
            print(f"无法读取 highlights: {exc}", file=sys.stderr)
            return 2
    elif pkg.highlights_path:
        try:
            highlights = load_highlights(Path(pkg.highlights_path))
        except Exception:
            highlights = None
    try:
        doc = load_doc(path)
    except Exception as exc:
        print(f"无法解析稿件: {exc}", file=sys.stderr)
        return 2
    cover_questions = pack.get("cover_letter_questions") or []
    findings = run_checks(doc, pack, blind, highlights, pkg, cover_questions)
    report = build_report(doc, findings, pack, blind, highlights, pkg)
    if args.json:
        print(json.dumps(report, ensure_ascii=True, indent=2))
        return 0
    markdown = render_markdown(report)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(markdown, encoding="utf-8")
        print(f"Wrote {out}")
    else:
        print(markdown, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
