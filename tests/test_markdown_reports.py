"""Rapor tablolarının etiket ve eksik iş sayılarını koruduğunu doğrular."""
import unittest
from unittest.mock import patch

from reporting.markdown_reports import daily_table, generate, overlaps, pct, safe, table, volume
from reporting.terms import glossary


class ReportTests(unittest.TestCase):
    # Aynı metnin üç kaydını iki ek kopya olarak gösterir ve sayı tablolarına yüzde eklemez.
    def test_counts_and_glossary(self):
        rows = [{"usable": True, "match_id": "a"} for _ in range(3)]
        stats = {"sampled": 3, "unique": 1, "duplicates": 2, "completed": 1, "jobs": 1,
                 "requests": 1, "known_matches": 3, "downloaded": 3}
        parts = {"all": ([], rows, stats)}
        summary = volume(parts) + "\n".join(overlaps(parts, {"all": {"a"}}, {}, stats, False))
        self.assertIn("API’nin bildirdiği / indirilen / analize giren", summary)
        self.assertIn("| All | 1/1 | 1 | 3/3/3 | 1 |", summary)
        self.assertIn("| All | 3 | 1 | 1 | 2 | 1 |", summary)
        self.assertNotIn("%", summary)
        for text in (glossary(), glossary(detailed=True), glossary(matches_only=True)):
            self.assertIn("**Ek kopya**", text)
            self.assertIn("2 ek kopya", text)

    # Kısıtlı günün bilinen eşleşmesini tutar, boş günle aynı biçimde sunmaz.
    def test_missing_page(self):
        jobs = [{"day":"2026-12-01", "matches":0, "downloaded":0, "sampled":0, "status":"done"},
                {"day":"2026-12-02", "matches":112, "downloaded":100, "sampled":0, "status":"restricted"}]
        other = [{"day":"2026-12-02", "matches":1000, "downloaded":200, "sampled":90, "status":"done"},
                 {"day":"2026-12-02", "matches":8, "downloaded":8, "sampled":5, "status":"done"}]
        result = daily_table({"gnews": (jobs, [], {}), "newsapi": (other, [], {})})
        self.assertIn("| 2026-12-01 | 0/0/0 | — | 0/0/0 |", result)
        self.assertIn("| 2026-12-02 | 112/100/0† | 1.008/208/95 | 1.120/308/95 |", result)
        self.assertIn("| **Toplam** | 112/100/0 | 1.008/208/95 | 1.120/308/95 |", result)

    # Etiketlenmemiş gruplar ve tablolarda özel anlamı olan karakterler korunur.
    def test_table_formatting(self):
        self.assertEqual(pct(0,0), "—")
        self.assertEqual(pct(1,3), "%33,33")
        self.assertIn(r"A \| B",table(["Yayıncı","Haber"],[[safe("A |\nB"),2]]))
        with self.assertRaises(ValueError):
            table(["A"],[[1,2]])

    # Dört raporda da aynı okumanın kullanılmasını ve yazma kapsamının raporlarla sınırlanmasını sınar.
    def test_snapshot(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        providers = ("gnews", "newsapi", "mediastack")
        jobs = [{"provider": p} for p in providers]
        with TemporaryDirectory() as tmp, patch("reporting.markdown_reports.runs",return_value=[]), \
                patch("reporting.markdown_reports.observations", return_value=(jobs,[],{})) as read, \
                patch("reporting.markdown_reports.metrics",return_value={}), patch("builtins.print"), \
                patch("reporting.markdown_reports.render",return_value="test") as render:
            root = Path(tmp)
            generate(root/"data")
            read.assert_called_once_with(root/"data",None,None)
            self.assertEqual(render.call_count,4)
            self.assertEqual(len({c.args[-1] for c in render.call_args_list}),1)
            self.assertEqual(len(list((root/"reports").glob("*.md"))),4)
            self.assertFalse((root/"data").exists())
