import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import resolve_journal as rj  # noqa: E402

RECORDS = [
    {"title": "JOURNAL_A", "ISSN": ["1111-1111"], "publisher": "Elsevier"},
    {"title": "JOURNAL_A_LETTERS", "ISSN": ["2222-2222"], "publisher": "Elsevier"},
    {"title": "JOURNAL_B", "ISSN": ["3333-3333"], "publisher": "Elsevier"},
    {"title": "JOURNAL_C", "ISSN": ["4444-4444"], "publisher": "Elsevier"},
    {"title": "NON_ELSEVIER", "ISSN": ["5555-5555"], "publisher": "Other"},
]


def candidates(query):
    return rj.rank_records(query, RECORDS)


class ResolveJournalTests(unittest.TestCase):
    def test_exact_with_sister_title_goes_to_select(self):
        result = candidates("JOURNAL_A")
        self.assertEqual(result[0]["title"], "JOURNAL_A")
        self.assertEqual(rj.decide(result), "select")

    def test_exact_standalone_title_is_auto(self):
        result = candidates("JOURNAL_B")
        self.assertEqual(rj.decide(result), "auto")

    def test_exact_sister_title_is_auto(self):
        result = candidates("JOURNAL_A_LETTERS")
        self.assertEqual(result[0]["title"], "JOURNAL_A_LETTERS")
        self.assertEqual(rj.decide(result), "auto")

    def test_partial_query_is_ambiguous(self):
        result = candidates("journal a")
        self.assertTrue(result)
        self.assertEqual(result[0]["title"], "JOURNAL_A")
        self.assertEqual(rj.decide(result), "select")

    def test_non_elsevier_is_filtered(self):
        self.assertEqual(candidates("NON_ELSEVIER"), [])

    def test_unknown_returns_none(self):
        self.assertEqual(rj.decide(candidates("ZZZZ")), "none")

    def test_query_variants_strip_stopwords_and_try_ampersand(self):
        variants = rj.query_variants("Alpha and Beta")
        self.assertIn("Alpha and Beta", variants)
        self.assertIn("Alpha Beta", variants)
        self.assertIn("Alpha & Beta", variants)


if __name__ == "__main__":
    unittest.main()
