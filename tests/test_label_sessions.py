"""Birleşik etiketlemeyi yalnız geçici dosyalarla doğrular."""
import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from reporting import analysis
from labeling import label
from core.normalizer import digest, match_id, pair
from core.storage import read_json, save, write_csv


# Haber kimliği gerçek dışa aktarımla aynı kuralla hesaplanır.
def article(title, provider="gnews"):
    row = {"provider": provider, "title": title, "description": " Açıklama "}
    return {**row, "text_id": digest(pair(row))}


class LabelSessions(unittest.TestCase):
    # Test sırasında gerçek etiket dosyalarına hiçbir çağrı yönlendirilmez.
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.data = Path(temp.name)
        self.path = self.data / "all_articles.csv"
        self.target = self.data / "labels" / "combined.json"

    # Terminale basılan son gruptaki gerçek kimlikleri okuyarak stdin yanıtı üretir.
    def session(self, answers=(), **options):
        output = io.StringIO()
        batches = []
        replies = iter(answers)

        # Hatalı yanıt sonrası program aynı haberler için yeniden girdi bekler.
        def ask(prompt):
            self.assertEqual(prompt, "LABELS> ")
            group = json.loads(next(line for line in reversed(output.getvalue().splitlines())
                                    if line.startswith("[")))
            batches.append(group)
            reply = next(replies, 1)
            if isinstance(reply, str):
                return reply
            return json.dumps({item["id"]: reply for item in group})

        with redirect_stdout(output):
            label.label(self.path, ask=ask, **options)
        return batches, output.getvalue()

    # Varsayılan beş turdan sonra süreç durur, satır sırası değişse bile yalnız kalanlar gelir.
    def test_session_limit_and_resume(self):
        rows = [article(f"Haber {i}") for i in range(103)]
        write_csv(self.path, rows)
        before = self.path.read_bytes()
        groups, output = self.session(status_only=True)
        self.assertEqual(groups, [])
        self.assertIn("Remaining 103", output)
        self.assertFalse(self.target.exists())
        groups, output = self.session()
        self.assertEqual([len(g) for g in groups], [20] * 5)
        self.assertIn("SESSION_LIMIT_REACHED | Session 100 | Remaining 3", output)
        self.assertEqual(len(read_json(self.target)), 100)
        self.assertEqual(self.path.read_bytes(), before)
        write_csv(self.path, rows[::-1])
        groups, output = self.session([0])
        self.assertEqual([len(g) for g in groups], [3])
        self.assertIn("COMPLETE | Session 3 | Remaining 0", output)
        saved = read_json(self.target)
        self.assertEqual(set(saved), {match_id(row) for row in rows})
        self.assertEqual(sum(saved.values()), 100)
        self.assertEqual(self.session()[0], [])

    # Ret, erken çıkış ve partiye tam bölünmeyen sınır ilerlemeyi kaydırmamalı.
    def test_invalid_quit_and_partial_batch(self):
        write_csv(self.path, [article(str(i)) for i in range(7)])
        groups, output = self.session(["{}", 0, "q"], batch_size=2, session_limit=3)
        self.assertEqual(groups[0], groups[1])
        self.assertIn("INVALID INPUT", output)
        self.assertIn("STOPPED | Session 2 | Remaining 5", output)
        self.assertEqual(len(read_json(self.target)), 2)
        resumed, output = self.session(batch_size=2, session_limit=3)
        self.assertEqual(resumed[0][0], groups[-1][0])
        self.assertEqual([len(g) for g in resumed], [2, 1])
        self.assertIn("SESSION_LIMIT_REACHED | Session 3 | Remaining 2", output)

    # Çelişen eski etiketler yeniden sorulur ve yeni sıfır kararı her iki API'ye de yansır.
    def test_shared_decision_and_analysis(self):
        a = article("Haber  A")
        b = article("Haber\u200b A", "newsapi")
        c = article("Haber B")
        write_csv(self.path, [a, b, c, article("[Removed]")])
        save(self.target.parent / "gnews.json", {a["text_id"]: 1, c["text_id"]: 1})
        save(self.target.parent / "newsapi.json", {b["text_id"]: 0})
        groups, output = self.session([0])
        self.assertEqual(groups, [[{"id": match_id(a)[:12], "title": "Haber A",
                                    "description": "Açıklama"}]])
        self.assertEqual(read_json(self.target), {match_id(a): 0, match_id(c): 1})
        self.assertIn("COMPLETE", output)
        jobs = []
        for row in (a, b):
            row.update(source="Source", published_at="2026-12-01T12:00:00Z")
            jobs.append(dict(provider=row["provider"], job_id=row["provider"], run_id="run",
                             experiment="q1", filter="", source_group="", day="2026-12-01",
                             size=10, account_limit=10, endpoint_limit=10, limit=10))
        with patch.object(analysis, "runs", return_value=[({"run_id": "run", "jobs": jobs}, {})]), \
                patch.object(analysis, "selected", side_effect=[[a], [b]]):
            _, rows, _ = analysis.observations(self.data, None, None)
        self.assertEqual([row["educational"] for row in rows], [0, 0])
        self.assertEqual(analysis.text_sets(rows), ({match_id(a)}, {match_id(a)}, set()))
