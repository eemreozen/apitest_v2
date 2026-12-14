"""Rapor tablolarının etiket ve eksik iş sayılarını koruduğunu doğrular."""
import unittest
from unittest.mock import patch

from reporting.markdown_reports import daily_table, generate, pct, safe, table


class ReportTests(unittest.TestCase):
    # Kısıtlı günün bilinen eşleşmesini tutar, boş günle aynı biçimde sunmaz.
    def test_missing_page(self):
        jobs = [{"day":"2026-12-01", "matches":0, "sampled":0, "status":"done"},
                {"day":"2026-12-02", "matches":112, "sampled":0, "status":"restricted"}]
        parts = {"q1_development":(jobs,[],{})}
        self.assertIn("| 2026-12-01 | 0 | 0 |",daily_table(parts,"matches"))
        self.assertIn("| 2026-12-02 | 112† | 112 |",daily_table(parts,"matches"))
        self.assertIn("| 2026-12-02 | 0† | 0 |",daily_table(parts,"sampled"))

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
