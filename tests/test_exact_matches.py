"""Birebir karşılaştırmayı küçük ve bilinen kesişimlerle sınar."""
import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from reporting import analysis
from reporting.exact_matches import analyze_matches, calculate
from core.normalizer import digest, match_id, pair


# Aynı metnin farklı URL ve kayıt kimlikleriyle gelebilmesini temsil eder.
def record(i: int, provider: str, experiment: str, title: str, description: str = "") -> dict:
    row = dict(record_id=str(i), provider=provider, experiment=experiment,
               title=title, description=description, url=f"https://example.com/{i}")
    return {**row, "text_id": digest(pair(row))}


class MatchTests(unittest.TestCase):
    # Başlık ve açıklama ayrı tutulur. Noktalama, harf büyüklüğü ve sözcük farkları korunur.
    def test_clean_pair(self):
        first = record(1, "gnews", "q1", "  Cafe\u0301  \tAPI  ", "\ufeffOpen\u00a0 source\n")
        second = record(2, "newsapi", "q2", "Café API", "Open sou\u200brce")
        self.assertNotEqual(first["text_id"], second["text_id"])
        self.assertEqual(match_id(first), match_id(second))
        for changes in ({"title": "CAFÉ API"}, {"description": "Open source."},
                        {"description": ""}, {"title": "Café", "description": "API Open source"}):
            self.assertNotEqual(match_id(first), match_id({**second, **changes}))
        self.assertEqual(first["text_id"], digest(pair(first)))

    # Üçlü ortaklıkta çiftlerin toplamı ile ortak metinlerin sayısı farklıdır.
    def test_three_providers_and_repeated_experiment(self):
        rows = [record(i, "gnews", "q1", "A") for i in range(3)]
        rows += [record(3, "gnews", "q2", "A"), record(4, "newsapi", "q1", "A"),
                 record(5, "mediastack", "all", "A"), record(6, "newsapi", "q2", "B"),
                 record(7, "mediastack", "technology", "B")]
        summary, _, _ = calculate(rows)
        self.assertEqual(summary["combined"]["unique"], 2)
        self.assertEqual(summary["shared_by_all"], 1)
        self.assertEqual(summary["shared_by_multiple"], 2)
        self.assertEqual(summary["extra_copies_by_stage"], {
            "within_experiment": 2, "between_experiments": 1, "between_providers": 3})
        self.assertEqual(summary["experiment"][0]["repeated_texts"], 1)
        self.assertEqual(summary["experiment"][0]["extra_copies"], 2)
        self.assertEqual([p["shared"] for p in summary["provider_intersections"]], [1, 1, 2])
        self.assertEqual([p["shared"] for p in summary["within_provider"]], [1, 0, 0])
        self.assertEqual(len(summary["across_providers"]), 12)

    # Kategori ile deney birbirine karışmaz. Boş ve kaldırılmış içerikler ortak haber sayılmaz.
    def test_exclusions_categories_and_sources(self):
        rows = [dict(record(1, "mediastack", "sources_news", "X"), category="general", source_group=1),
                dict(record(2, "mediastack", "sources_news", "X"), category="science", source_group=2),
                record(3, "gnews", "q2", " \ufeff\u200b "), record(4, "gnews", "q2", "[Removed]", "abc")]
        summary, _, _ = calculate(rows)
        self.assertEqual(summary["combined"]["excluded"], 2)
        self.assertEqual(summary["combined"]["unique"], 1)
        self.assertEqual(summary["experiment"][1]["extra_copies"], 1)
        self.assertEqual(summary["category_intersections"][0]["shared"], 1)
        self.assertEqual(summary["provider_intersections"][0]["shared"], 0)
        self.assertEqual(summary["experiment"][0]["unique"], 0)

    # Farklı etiket kimlikleri aynı temiz metne denk gelse de çelişen etiketler karara dönüştürülmez.
    def test_existing_labels(self):
        rows = [record(1, "gnews", "q1", "A   B"), record(2, "newsapi", "q1", "A B")]
        for i, item in enumerate(rows):
            item.update(usable=True, educational=i, match_id=match_id(item))
        keys, labelled, yes = analysis.text_sets(rows)
        self.assertEqual(len(keys), 1)
        self.assertFalse(labelled or yes)

    # Yeniden üretim her kayıt için tek iz bırakır ve girdi alanlarını değiştirmez.
    def test_repeatable_files(self):
        rows = [record(1, "gnews", "q1", "A  B"), record(2, "newsapi", "q1", "A B")]
        snapshot = digest(rows)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            analyze_matches(rows, root)
            before = {p.name: p.read_bytes() for p in root.iterdir()}
            analyze_matches(rows, root)
            self.assertEqual(before, {p.name: p.read_bytes() for p in root.iterdir()})
            with (root / "matched_records.csv").open(encoding="utf-8-sig", newline="") as stream:
                traced = list(csv.DictReader(stream))
            self.assertEqual([r["record_id"] for r in traced], ["1", "2"])
            self.assertEqual({r["clean_title"] for r in traced}, {"A B"})
            self.assertEqual({r["title"] for r in traced}, {"A  B", "A B"})
        self.assertEqual(snapshot, digest(rows))
