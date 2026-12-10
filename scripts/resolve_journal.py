#!/usr/bin/env python3
"""Resolve a free-text journal query to Elsevier candidates via Crossref."""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
import urllib.parse
import urllib.request
from difflib import SequenceMatcher

API = "https://api.crossref.org/journals"
STOPWORDS = {"of", "the", "and", "in", "on", "for", "with", "to", "an", "a"}


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).lower().replace("&", " and ")
    text = re.sub(r"[^0-9a-z\u4e00-\u9fff]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def content_tokens(text: str) -> list[str]:
    return [t for t in normalize(text).split() if t not in STOPWORDS]


def compact(text: str) -> str:
    return re.sub(r"\s+", "", normalize(text))


def token_match(a: str, b: str) -> bool:
    if a == b:
        return True
    if len(a) >= 4 and len(b) >= 4 and (a.startswith(b) or b.startswith(a)):
        return True
    return False


def derived_acronym(title: str) -> str:
    toks = content_tokens(title)
    if not toks or any(len(t) <= 1 for t in toks):
        return ""
    return "".join(t[0] for t in toks if t[0].isalnum()).lower()


def score_record(query: str, title: str) -> float:
    qn, tn = normalize(query), normalize(title)
    if not qn or not tn:
        return 0.0
    if qn == tn:
        return 1.0
    qcompact, q_tokens, t_tokens = compact(query), content_tokens(query), content_tokens(title)
    score = 0.0
    if qcompact and qcompact == derived_acronym(title):
        score = max(score, 0.92)
    if q_tokens and t_tokens:
        matched = sum(1 for q in q_tokens if any(token_match(q, t) for t in t_tokens))
        if matched == len(q_tokens):
            coverage = min(len(q_tokens) / len(t_tokens), 1.0)
            score = max(score, 0.78 + 0.17 * coverage)
    score = max(score, SequenceMatcher(None, qn, tn).ratio() * 0.85)
    return score


def rank_records(query: str, records: list[dict], top_n: int = 10) -> list[dict]:
    ranked = []
    for record in records:
        title = str(record.get("title") or "").strip()
        publisher = str(record.get("publisher") or "").strip()
        if not title or "elsevier" not in publisher.lower():
            continue
        score = round(score_record(query, title), 4)
        if score < 0.6:
            continue
        ranked.append(
            {
                "title": title,
                "issn": record.get("ISSN") or [],
                "publisher": publisher,
                "score": score,
            }
        )
    ranked.sort(key=lambda x: (-x["score"], x["title"]))
    return ranked[:top_n]


def decide(candidates: list[dict]) -> str:
    if not candidates:
        return "none"
    top = candidates[0]["score"]
    top_norm = normalize(candidates[0]["title"])
    extended = any(
        normalize(c["title"]).startswith(top_norm + " ") and c["score"] >= 0.85
        for c in candidates[1:]
    )
    if top >= 0.99:
        return "select" if extended else "auto"
    if len(candidates) > 1:
        second = candidates[1]["score"]
        if second >= 0.78 and top - second < 0.08:
            return "select"
    if top >= 0.78:
        return "confirm"
    return "web"


def query_variants(query: str) -> list[str]:
    variants = [query]
    stripped = " ".join(t for t in query.split() if t.lower() not in STOPWORDS)
    if stripped and stripped != query:
        variants.append(stripped)
    ampersand = re.sub(r"\band\b", "&", query, flags=re.I)
    if ampersand != query:
        variants.append(ampersand)
    return variants


def fetch_records(query: str, rows: int = 20) -> list[dict]:
    url = API + "?" + urllib.parse.urlencode({"query": query, "rows": rows})
    request = urllib.request.Request(url, headers={"User-Agent": "journal-resolver/1.0"})
    with urllib.request.urlopen(request, timeout=15) as response:
        payload = json.load(response)
    return payload.get("message", {}).get("items", [])


def fetch_candidates(query: str, rows: int = 20, top_n: int = 10) -> tuple[list[dict], list[str]]:
    tried: list[str] = []
    for variant in query_variants(query):
        tried.append(variant)
        try:
            records = fetch_records(variant, rows)
        except Exception:
            records = []
        candidates = rank_records(query, records, top_n)
        if candidates:
            return candidates, tried
    return [], tried


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Resolve a journal query to Elsevier candidates.")
    parser.add_argument("query", nargs="*", help="journal full name, abbreviation, or keyword")
    parser.add_argument("--json", action="store_true", help="print JSON")
    parser.add_argument("--top", type=int, default=10, help="max candidates")
    args = parser.parse_args(argv)
    query = " ".join(args.query).strip()
    if not query:
        print('用法: python resolve_journal.py "<期刊名/缩写/关键词>" [--json]', file=sys.stderr)
        return 2
    candidates, tried = fetch_candidates(query, top_n=max(args.top, 1))
    result = {
        "query": query,
        "queries_tried": tried,
        "decision": decide(candidates),
        "candidates": candidates,
    }
    if args.json:
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return 0
    print(f"Query: {query}")
    print(f"Decision: {result['decision']}")
    if not candidates:
        print("No Elsevier candidate from Crossref; fall back to official/ISSN search.")
    for i, c in enumerate(candidates, 1):
        issn = ", ".join(c["issn"]) if c["issn"] else "n/a"
        print(f"{i}. {c['title']}  score={c['score']:.2f}  ISSN={issn}  publisher={c['publisher']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
