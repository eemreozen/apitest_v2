import csv
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import Mock, patch

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from reporting import analysis
from api import collection
from labeling import label
import main
from api import request_calculator as calc
from core import storage
from core import terminal_ui as ui
from core.normalizer import digest, github_project

DAY = date(2026, 12, 12)
NOW = datetime(2026, 12, 14, 12, tzinfo=timezone.utc)


# Erişim penceresi testlerini bilgisayarın güncel tarihinden bağımsız tutar.
def clock():
    return NOW


# Sağlayıcının sayfa boyutuna ve yanıt biçimine uygun sahte bir HTTP yanıtı üretir.
def reply(provider, total, page=1, day=DAY, prefix="sample", status=200):
    size = calc.PAGE_SIZE[provider]
    length = max(0, min(size, total - (page - 1) * size))
    rows = []
    for i in range(length):
        stamp = f"{day}T{20 if page == 1 else 10:02}:00:00Z"
        row = {"title": f" {prefix}-{i} ", "description": None, "url": "https://example.org/news"}
        if provider == "mediastack":
            row.update(published_at=stamp, category="technology", source="Example", language="en")
        else:
            row.update(publishedAt=stamp, source={"name": "Example", "id": "id"})
        rows.append(row)
    if provider == "mediastack":
        body = {"data": rows, "pagination": {"count": length, "total": total,
                                             "limit": size, "offset": (page - 1) * size}}
    else:
        body = {"articles": rows}
        if provider == "gnews":
            body.update(totalArticles=total)
        else:
            body.update(totalResults=total, status="ok")
    return Mock(status_code=status, json=Mock(return_value=body))


class OfflineTests(unittest.TestCase):
    # Her test için geçici bir veri dizini hazırlar ve gerçek HTTP çağrılarını engeller.
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.data = Path(self.tmp.name) / "data"
        self.key("offline-password")
        self.session = Mock()
        prohibit = patch("requests.sessions.Session.request", side_effect=AssertionError("network"))
        prohibit.start()
        self.addCleanup(prohibit.stop)
        output = redirect_stdout(io.StringIO())
        output.__enter__()
        self.addCleanup(output.__exit__, None, None, None)

    # Anahtar değişimini sınamak için geçici .env dosyasına sahte anahtar yazar.
    def key(self, key):
        (self.data.parent / ".env").write_text(
            "".join(f"{p.upper()}_API_KEY={key}\n" for p in calc.APIS), encoding="utf-8")

    # İstenen filtrelerle bir çalışma hazırlar ve gerekirse belirli bir sayfayı seçen tohumu bulur.
    def plan(self, provider, n=1, choice=1, caps=None):
        filters = calc.queries(provider, DAY, DAY)[:n]
        plan = collection.make_plan(filters, DAY, DAY, caps=caps, clock=clock)
        job = plan["jobs"][0]
        if isinstance(choice, tuple):
            page, pages = choice
            plan["seed"] = next(str(i) for i in range(20000)
                                if calc.draw_page(str(i), job["job_id"], pages) == page)
        self.plan_data = plan
        self.folder = collection.create_run(plan, self.data)
        return job

    # Sahte yanıtları sırayla verir ve bekleme süresi olmadan toplama akışını çalıştırır.
    def execute(self, *replies, budget=10):
        self.session.get.side_effect = replies
        return collection.execute(self.folder, self.session, {p: budget for p in calc.APIS},
                                  clock, lambda _: None)

    # Belirtilen işin diske yazılmış son durumunu okur.
    def state(self, index=0):
        job = self.plan_data["jobs"][index]
        return storage.read_json(self.folder / "state.json")[job["job_id"]]

    # GitHub dışındaki yayınlarda geçen adları ve GitHub üzerindeki yazı ve tartışmaları korur.
    def test_github_links(self):
        for url in ("https://github.com/a/b", "https://github.com/a/b/commit/123?x=1",
                    "https://GITHUB.COM./a/b/releases", "https://gist.github.com/a/123",
                    "https://a.github.io/demo/", "https://raw.githubusercontent.com/a/b/file"):
            self.assertTrue(github_project(url), url)
        for url in ("https://github.com/a/b/discussions/5#answer", "https://blog.github.com/news/test",
                    "https://a.github.io/2026/12/02/post/", "https://a.github.io/posts/demo",
                    "https://github.blog/news/test", "https://notgithub.com/a/b",
                    "https://example.org/story?ref=https://github.com/a/b", None):
            self.assertFalse(github_project(url), url)

    # Dışa aktarımı tekrarlamak proje satırını geri getirmez. Arşiv, sıra ve haber kimliği sabit kalır.
    def test_github_export_and_analysis(self):
        p = "newsapi"
        self.plan(p)
        response = reply(p, 3)
        items = response.json()["articles"]
        items[0]["url"] = "https://github.com/user/repo"
        items[1]["url"] = "https://github.com/user/repo/discussions/42"
        items[2]["title"] = "GitHub hakkında haber"
        self.execute(response)
        archive = next((self.data / "raw").rglob("page_1.json"))
        before = archive.read_bytes()
        self.assertEqual(len(storage.read_json(archive)["articles"]), 3)
        rows = storage.export(self.data)
        self.assertEqual([r["raw_index"] for r in rows], [1, 2])
        self.assertEqual(storage.export(self.data), rows)
        stats = analysis.analyze(p, data=self.data)["combined"]
        self.assertEqual((stats["downloaded"], stats["github_excluded"], stats["sampled"]), (3, 1, 2))
        self.assertEqual(before, archive.read_bytes())

    # Kayıtlı 18 filtrenin beklenen bütçeyi verdiğini ve çevrimdışı işlemin dosyaları değiştirmediğini doğrular.
    def test_saved_counts_no_writes(self):
        folder = calc.DATA / "counts" / "2026-11-29_2026-12-12"
        before = {p: p.read_bytes() for p in folder.iterdir() if p.is_file()}
        with patch.object(sys, "argv", ["calc", "--days", "14", "--end", str(DAY), "--offline"]):
            self.assertEqual(calc.main(), 0)
        for s in ("18/18", "56-71", "98-183", "98-150", "252-404", "Denenen istek 0"):
            self.assertIn(s, sys.stdout.getvalue())
        self.assertEqual(before, {p: p.read_bytes() for p in before})

    # Eksik sayımların üst sınırını, önbellekten okumayı ve bütçeli yenilemeyi sınar.
    def test_period_cache_refresh_and_unknown(self):
        jobs = calc.queries("gnews", DAY, DAY)[:2]
        folder = self.data / "counts" / f"{DAY}_{DAY}"
        self.assertEqual(calc.preview(folder, jobs, 1), (0, 2, 4))
        self.session.get.return_value = reply("gnews", 1)
        for refresh, expected in [(False, 1), (False, 1), (False, 0), (True, 1)]:
            counts = calc.run_provider(self.session, jobs, DAY, DAY, folder, refresh, 1, clock)
            self.assertEqual(counts, (expected, expected))
        self.assertEqual(calc.preview(folder, jobs, 1), (2, 2, 2))
        self.assertEqual(len(list(storage.attempts(self.data))), 3)

    # 14 günlük plandaki 252 işi, yayıncı gruplarını ve kuranın iş sırasından bağımsızlığını denetler.
    def test_default_14_days_and_source_groups(self):
        start = DAY - timedelta(days=13)
        filters = [q for p in calc.APIS for q in calc.queries(p, start, DAY)]
        plan = collection.make_plan(filters, start, DAY, "demo", clock=clock)
        jobs = plan["jobs"]
        self.assertEqual(len(jobs), 252)
        self.assertEqual(len({j["job_id"] for j in jobs}), 252)
        self.assertEqual([len(j["params"]["sources"].split(",")) for j in jobs[2:4]], [20, 8])
        self.assertEqual(jobs[2]["experiment"], jobs[3]["experiment"])
        self.assertEqual(jobs[4]["params"]["from"], f"{start}T00:00:00Z")
        self.assertEqual(jobs[-1]["params"]["to"], f"{DAY}T23:59:59Z")
        self.assertEqual(jobs[4]["params"]["q"], jobs[11]["params"]["q"])
        self.assertEqual(jobs[4]["params"]["in"], "title,description")
        self.assertEqual(jobs[11]["params"]["excludeDomains"], "pypi.org")
        choices = {j["job_id"]: calc.draw_page("demo", j["job_id"], 20) for j in jobs}
        self.assertGreater(len(set(choices.values())), 1)
        self.assertEqual(choices, {j["job_id"]: calc.draw_page("demo", j["job_id"], 20)
                                   for j in reversed(jobs)})

    # Geçmiş erişimi ve yayın gecikmesini UTC gün sınırlarında sınar.
    def test_time_windows(self):
        for provider, age in (("gnews", 31), ("newsapi", 32)):
            with self.assertRaises(ValueError):
                calc.check_window(provider, NOW.date() - timedelta(days=age), DAY, NOW)
            with self.assertRaises(ValueError):
                calc.check_window(provider, DAY, DAY + timedelta(days=1), NOW.replace(hour=11))
            calc.check_window(provider, DAY, DAY, NOW)
        calc.check_window("gnews", DAY, DAY + timedelta(days=1), NOW)

    # 537 eşleşmede son sayfanın 37 kaydını örneğe alır ve ilk sayfanın yalnızca ham sayıya girdiğini sınar.
    def test_mediastack_last_page_and_raw_exclusion(self):
        p = "mediastack"
        self.plan(p, choice=(6, 6))
        self.execute(reply(p, 537, prefix="discard"), reply(p, 537, 6))
        params = [call.kwargs["params"] for call in self.session.get.call_args_list]
        self.assertEqual([v["offset"] for v in params], [0, 500])
        self.assertTrue(all(v["limit"] == 100 and v["sort"] == "published_desc" for v in params))
        self.assertEqual(self.state()["sampled"], 37)
        articles = storage.export(self.data)
        self.assertEqual(len(articles), 37)
        self.assertEqual(articles[0]["text_id"], digest({"title": "sample-0", "description": ""}))
        self.assertEqual(articles[0]["source"], "Example")
        self.assertEqual(articles[0]["language"], "en")
        self.assertIsNone(articles[0]["description"])
        self.assertNotIn("discard", (self.data / "all_articles.csv").read_text(encoding="utf-8-sig"))
        summary = analysis.analyze(p, True, self.data)["combined"]
        self.assertEqual((summary["matches"], summary["downloaded"], summary["unique"]), (537, 137, 37))
        self.assertTrue((self.data.parent / "reports/mediastack/figures/category_distribution.png").is_file())

    # GNews için 1.000 sonuç sınırında en son erişilebilir sayfanın 100 olduğunu doğrular.
    def test_gnews_cap(self):
        self.plan("gnews", choice=(100, 100))
        self.execute(reply("gnews", 1200), reply("gnews", 1200, 100))
        self.assertEqual(self.state()["page_count"], 100)
        params = self.session.get.call_args.kwargs["params"]
        self.assertEqual((params["max"], params["page"], params["sortby"]), (10, 100, "publishedAt"))

    # Hesap sınırı tek sayfaysa bildirilen toplam daha yüksek olsa da ikinci çağrı yapılmadığını sınar.
    def test_newsapi_known_cap_and_first_page(self):
        self.plan("newsapi", caps={"newsapi": 100})
        self.execute(reply("newsapi", 900))
        self.assertEqual(self.state()["sampled"], 100)
        self.assertEqual(self.session.get.call_count, 1)
        params = self.session.get.call_args.kwargs["params"]
        self.assertEqual((params["pageSize"], params["page"], params["sortBy"]), (100, 1, "publishedAt"))

    # Sıfır eşleşme ile tam dolu ilk sayfanın ek istek gerektirmeden tamamlandığını doğrular.
    def test_zero_and_full(self):
        self.plan("gnews", 2)
        self.execute(reply("gnews", 0), reply("gnews", 10))
        self.assertEqual(self.state()["status"], "done")
        self.assertIsNone(self.state()["selected_page"])
        self.assertEqual(self.state(1)["sampled"], 10)
        self.assertEqual(self.execute(), {})

    # Yanlış gün, bozuk sıralama, geçersiz toplam ve beklenmedik boş sayfanın incelemeye ayrıldığını sınar.
    def test_wrong_date_order_schema_and_empty(self):
        p = "gnews"
        self.plan(p, 4)
        order = reply(p, 2)
        order.json()["articles"][0]["publishedAt"] = f"{DAY}T01:00:00Z"
        schema = reply(p, 2)
        schema.json()["totalArticles"] = True
        empty = reply(p, 1)
        empty.json()["articles"] = []
        self.execute(reply(p, 1, day=DAY + timedelta(days=1)), order, schema, empty)
        self.assertEqual([self.state(i)["status"] for i in range(4)], ["review"] * 4)
        self.assertEqual(self.execute(), {})
        self.assertEqual(storage.export(self.data), [])

    # İki istek arasında toplam değişirse işin örnekleme alınmadığını denetler.
    def test_changed_total(self):
        self.plan("newsapi", choice=(2, 2))
        self.execute(reply("newsapi", 101), reply("newsapi", 102, 2))
        self.assertEqual(self.state()["status"], "review")
        self.assertEqual(storage.export(self.data), [])

    # Reddedilen sayfanın başka bir sayfayla değiştirilmediğini ve otomatik tekrarlanmadığını doğrular.
    def test_access_denied(self):
        self.plan("newsapi", choice=(2, 2))
        self.execute(reply("newsapi", 150), reply("newsapi", 150, 2, status=426))
        self.assertEqual(self.state()["status"], "restricted")
        self.assertEqual(self.state()["selected_page"], 2)
        self.assertEqual(self.execute(), {})
        self.assertEqual(self.session.get.call_count, 2)

    # Başarısız işleri açıkça yeniden denerken başarılı işler ve önceki kura korunur.
    def test_retry_failed_only(self):
        self.plan("newsapi", 3, choice=(2, 2))
        denied = Mock(status_code=426)
        denied.json.return_value = {"status": "error", "code": "maximumResultsReached",
                                    "message": "Only the first 100 results can be requested."}
        self.execute(reply("newsapi", 151), denied, reply("newsapi", 1, day=DAY - timedelta(days=1)),
                     reply("newsapi", 2))
        self.assertIn("maximumResultsReached", self.state()["reason"])
        self.assertIn("UTC", self.state(1)["reason"])
        self.assertEqual(len(list((self.folder / "review").glob("*.json"))), 1)
        done = self.state(2)
        self.session.get.side_effect = [reply("newsapi", 151, 2), reply("newsapi", 1)]
        calls = collection.execute(self.folder, self.session, {"newsapi": 4}, clock,
                                   lambda _: None, retry_statuses=collection.FAILED)
        self.assertEqual(calls, {"newsapi": 2})
        self.assertEqual(self.state(2), done)
        self.assertEqual(self.state()["selected_page"], 2)
        self.assertEqual([self.state(i)["status"] for i in range(3)], ["done"] * 3)
        self.assertEqual([e["page"] for e in storage.attempts(self.data)], [1, 2, 1, 1, 2, 1])

    # Kısa NewsAPI sayfası diğer kontrolleri geçmeden geçerli sayılmaz.
    def test_newsapi_short_page_validation(self):
        p = "newsapi"
        job = self.plan(p)
        body = reply(p, 100).json()
        for length in (99, 98, 97, 0):
            partial = dict(body, articles=body["articles"][:length])
            if length in (99, 98):
                total, rows = calc.validate(p, partial, job["params"], DAY, DAY, 100, 1)
                self.assertEqual((total, len(rows)), (100, length))
            else:
                with self.assertRaisesRegex(ValueError, "beklenen"):
                    calc.validate(p, partial, job["params"], DAY, DAY, 100, 1)
        wrong = reply(p, 99, day=DAY - timedelta(days=1)).json()
        wrong["totalResults"] = 100
        with self.assertRaisesRegex(ValueError, "UTC"):
            calc.validate(p, wrong, job["params"], DAY, DAY, 100, 1)

    # Arşivden kurtarma yeni istek atmaz. Reddedilen ikinci sayfayı ilk sayfayla değiştirmez.
    def test_recover_archived_review_without_network(self):
        p = "newsapi"
        self.plan(p, 2, choice=(2, 2))
        denied = Mock(status_code=426)
        denied.json.return_value = {"code": "maximumResultsReached"}
        self.execute(reply(p, 151), denied, reply(p, 0))
        first = self.state()
        plan = storage.read_json(self.folder / "plan.json")
        job = plan["jobs"][1]
        info, _ = collection.request_info(job, 1)
        body = reply(p, 193).json()
        body["articles"].pop()
        storage.save(self.folder / "review" / f"{info['request_id']}.json", body)
        states = storage.read_json(self.folder / "state.json")
        states[job["job_id"]] = {"status": "review", "pages": {}}
        storage.save(self.folder / "state.json", states)
        storage.raw_path(self.data, job, 1).unlink()
        calls = collection.execute(self.folder, None, {p: 0}, clock, retry_statuses={"review"},
                                   account_limits={p: 100})
        self.assertEqual(calls, {})
        self.assertEqual(self.state(), first)
        self.assertEqual(self.state()["selected_page"], 2)
        state = self.state(1)
        self.assertEqual((state["total"], state["available"], state["sampled"]), (193, 100, 99))
        self.assertEqual(state["pages"]["1"]["shortfall"], 1)
        self.assertEqual(len(storage.export(self.data)), 99)

    # İlk ham dosyadan sonra kesinti olursa ilk sayfayı tekrar istemeden devam edildiğini sınar.
    def test_crash_between_raw_and_state(self):
        p = "mediastack"
        self.plan(p, choice=(4, 6))
        original = storage.save

        # İlk sayfa diske yazıldığı anda, durum kaydından önce kesinti oluşturur.
        def crash(path, body):
            original(path, body)
            if path.name == "page_1.json":
                raise KeyboardInterrupt

        with patch.object(collection, "save", crash), self.assertRaises(KeyboardInterrupt):
            self.execute(reply(p, 537))
        self.execute(reply(p, 537, 4))
        self.assertEqual(self.state()["selected_page"], 4)
        self.assertEqual([c.kwargs["params"]["offset"] for c in self.session.get.call_args_list], [0, 300])

    # Bütçe, kota, yetki ve ağ hatalarından sonra aynı sayfanın yeni anahtarla alınabildiğini sınar.
    def test_budget_429_auth_network_new_key(self):
        p = "gnews"
        self.plan(p, choice=(2, 2))
        self.assertEqual(self.execute(reply(p, 14), budget=1), {p: 1})
        for failure in (reply(p, 14, 2, status=429), reply(p, 14, 2, status=401),
                        requests.ConnectionError("offline-password")):
            self.execute(failure)
            self.assertEqual(self.state()["status"], "paused")
            self.assertEqual(self.state()["selected_page"], 2)
        self.key("new-password")
        self.execute(reply(p, 14, 2))
        self.assertEqual(self.session.get.call_args.kwargs["headers"]["X-Api-Key"], "new-password")
        self.assertEqual(self.execute(), {})
        events = list(storage.attempts(self.data))
        self.assertEqual([e["page"] for e in events], [1, 2, 2, 2, 2])
        self.assertEqual(len({e["request_id"] for e in events}), 2)
        for path in self.data.rglob("*"):
            if path.is_file():
                self.assertNotIn(b"password", path.read_bytes())

    # Bir sağlayıcı durduğunda diğerlerinin çalışmaya devam ettiğini doğrular.
    def test_provider_isolation(self):
        jobs = [calc.queries(p, DAY, DAY)[0] for p in calc.APIS]
        self.plan_data = collection.make_plan(jobs, DAY, DAY)
        self.folder = collection.create_run(self.plan_data, self.data)
        self.execute(reply("mediastack", 1, status=429), reply("gnews", 1), reply("newsapi", 1))
        self.assertEqual([self.state(i)["status"] for i in range(3)], ["paused", "done", "done"])
        result = analysis.analyze(None, data=self.data)
        self.assertEqual(result["combined"]["unique"], 1)
        self.assertEqual(result["combined"]["sampled"], 2)
        self.assertIsNone(result["combined"]["matches"])

    # Eksik, fazla veya yinelenen kimliklerin ve geçersiz etiket türlerinin reddedildiğini doğrular.
    def test_label_validation(self):
        for raw in ['{}', '{"x":true}', '{"x":1,"x":0}', '{"x":"1"}', '{"x":2}', '{"x":1,"y":0}']:
            with self.assertRaises(ValueError):
                label.validate_input(raw, {"x": "full"})

    # Ortak metinleri, yarım kalan etiketlemeyi ve CSV ile grafiklerin yeniden üretimini birlikte sınar.
    def test_overlap_label_resume_export_and_reports(self):
        p = "gnews"
        self.plan(p, 2)
        response = reply(p, 4)
        response.json()["articles"][2]["title"] = "[Removed]"
        response.json()["articles"][3]["title"] = ""
        self.execute(response, reply(p, 1))
        path = self.data / p / "q1_development.json"
        q2 = self.data / p / "q2_web_mobile.json"
        rows = storage.read_json(path)
        self.assertEqual(rows[0]["source_id"], "id")
        self.assertEqual(rows[0]["query_category"], "development")
        self.assertIsNone(rows[0]["category"])
        self.assertNotEqual(rows[0]["record_id"], storage.read_json(q2)[0]["record_id"])
        keys = sorted(r["text_id"] for r in rows[:2])
        answers = iter([json.dumps({keys[0][:12]: 1}), "quit"])
        label.label(path, 1, lambda _: next(answers))
        stats = analysis.analyze(p, True, self.data)
        self.assertEqual(stats["combined"]["unlabelled"], 1)
        self.assertEqual(stats["combined"]["negative"], 0)
        self.assertEqual(stats["combined"]["unique"], 2)
        self.assertEqual(stats["combined"]["duplicates"], 1)
        self.assertEqual(stats["combined"]["skipped"], 2)
        self.assertEqual(stats["intersections"][0]["shared"], 1)
        self.assertEqual([s["unique"] for s in stats["comparison"]], [2, 1])
        label.label(path, 1, lambda _: json.dumps({keys[1][:12]: 0}))
        label.label(q2, ask=lambda _: self.fail("duplicate"))
        csv_path = self.data / "all_articles.csv"
        before = csv_path.read_bytes()
        storage.export(self.data)
        self.assertEqual(csv_path.read_bytes(), before)
        with csv_path.open(encoding="utf-8-sig") as stream:
            self.assertEqual(len(list(csv.DictReader(stream))), 5)
        result = analysis.analyze(p, True, self.data)
        self.assertEqual(result["combined"]["negative"], 1)
        folder = self.data.parent / "reports/gnews"
        self.assertEqual(storage.read_json(folder / "statistics.json"), result)
        self.assertTrue((folder / "figures/hours.png").read_bytes().startswith(b"\x89PNG"))
        self.assertTrue((folder / "tables/intersections.csv").exists())

    # Tek seçimde istenen API'leri alır. Hatalı bir girdide veya çıkışta ağ çağrısı yapmaz.
    def test_api_selection(self):
        with patch("builtins.input", side_effect=["4", "1,3,1", "t", "q"]):
            self.assertEqual(main.choose(), ["mediastack", "newsapi"])
            self.assertEqual(main.choose(), list(calc.APIS))
            main.main()
        self.assertNotIn("Analiz", sys.stdout.getvalue())
        self.session.get.assert_not_called()

    # CMD'nin kendi temizleme komutunu kullanır ve yönlendirilmiş çıktıya kaçış dizisi eklemez.
    def test_windows_clear_and_redirect(self):
        with patch.object(ui.os, "name", "nt"), patch.object(ui.os, "system", return_value=0) as cmd:
            ui.clear_screen()
            cmd.assert_not_called()
            with patch.object(sys.stdout, "isatty", return_value=True):
                ui.clear_screen()
            cmd.assert_called_once_with("cls")
        self.assertEqual(sys.stdout.getvalue(), "")

    # Tek girdi iki sağlayıcıyı başlatır. Tamamlanan dönem ikinci kez indirilmez.
    def test_one_selection_starts_and_reuses_collection(self):
        self.session.get.side_effect = [reply("gnews", 1), reply("newsapi", 1)]
        with patch.multiple(main, DATA=self.data, DAYS=1, END_DATE=str(DAY),
                            FILTERS={"gnews": [1], "newsapi": [2]}), \
             patch("requests.Session") as session, patch("builtins.input", return_value="2,3") as ask, \
             patch.object(main, "utc_now", clock):
            session.return_value.__enter__.return_value = self.session
            with patch.object(collection, "check_window"):
                main.main()
                ask.assert_called_once()
                main.main()
        self.assertEqual(self.session.get.call_count, 2)
        self.assertEqual(len(list(storage.runs(self.data))), 2)
        self.assertIn("100%  1/1 iş", sys.stdout.getvalue())
        self.assertIn("Sayfa 1", sys.stdout.getvalue())
        self.assertIn("Bu oturumda 0 istek", sys.stdout.getvalue())

    # İlerleme yüzdesi yarım işte artmaz. Seçili sayfa aynı çalışma üzerinden tamamlanır.
    def test_auto_resume_selected_page(self):
        self.plan("gnews", choice=(2, 2))
        self.execute(reply("gnews", 13), budget=1)
        self.session.get.side_effect = [reply("gnews", 13, 2)]
        with patch.multiple(main, DAYS=1, END_DATE=None, FILTERS={"gnews": [1]}), \
             patch.object(main, "period", return_value=(DAY + timedelta(days=1),) * 2), \
             patch.object(collection, "check_window"):
            main.collect("gnews", self.session, self.data)
        self.assertEqual(self.session.get.call_count, 2)
        self.assertEqual(self.session.get.call_args.kwargs["params"]["page"], 2)
        self.assertEqual(self.state()["status"], "done")
        self.assertIn("0/1 iş", sys.stdout.getvalue())
        self.assertIn("100%  1/1 iş", sys.stdout.getvalue())

    # Terminalde sonraki güncelleme aynı satıra yazılır ve önceki uzun metni temizler.
    def test_progress_overwrites_one_line(self):
        with patch.object(sys.stdout, "isatty", return_value=True), patch.object(ui, "width", return_value=32):
            ui.progress_line("Uzun işlem açıklaması")
            ui.progress_line("Bitti")
        lines = sys.stdout.getvalue().split("\r")
        self.assertEqual(len(lines), 3)
        self.assertEqual(lines[-1], "Bitti".ljust(32))
        self.assertNotIn("\n", sys.stdout.getvalue())

    # Hesaplayıcı, dosya ayarlarıyla soru sormadan tek bir dönem sayımı yapar.
    def test_standalone_live_count_with_fake_http(self):
        self.session.get.return_value = reply("gnews", 1)
        with patch.multiple(calc, DATA=self.data, DAYS=1, END_DATE=str(DAY), PROVIDERS=["gnews"],
                            FILTERS={"gnews": [5]}, REFRESH=True, OFFLINE=False), \
             patch("requests.Session") as session, patch.object(sys, "argv", ["request_calculator.py"]), \
             patch("builtins.input", side_effect=AssertionError("prompt")), patch.object(calc, "check_window"):
            session.return_value.__enter__.return_value = self.session
            self.assertEqual(calc.main(), 0)
            self.assertEqual(calc.main(), 0)
            with patch.object(calc, "REFRESH", False):
                self.assertEqual(calc.main(), 0)
            self.assertEqual(self.session.get.call_count, 2)
            self.session.get.return_value = reply("gnews", 1, status=429)
            self.assertEqual(calc.main(), 1)
        self.assertEqual(self.session.get.call_args.kwargs["params"]["max"], 1)
        self.assertEqual(len(list(storage.attempts(self.data))), 3)
        self.assertTrue((self.data / "counts" / f"{DAY}_{DAY}" / "summary.csv").exists())
        self.assertFalse((self.data / "runs").exists())

    # Kayıtlı dönem önizlemesinin dar pencerede bile sayı sütunlarını hizaladığını denetler.
    def test_preview_layout(self):
        start = DAY - timedelta(days=13)
        jobs = calc.queries("gnews", start, DAY)
        for columns in (40, 60, 80, 120):
            with patch("shutil.get_terminal_size", return_value=os.terminal_size((columns, 24))):
                with redirect_stdout(io.StringIO()) as output:
                    calc.preview(calc.DATA / "counts" / f"{start}_{DAY}", jobs, 14)
                lines = output.getvalue().splitlines()
                self.assertTrue(all(len(line) < columns for line in lines))
                records = [line for line in lines if line.startswith(("Q", "Toplam"))]
                self.assertEqual(len(records), 8)
                self.assertEqual(len({len(line) for line in records}), 1)
                self.assertIn("98-183", records[-1])

    # Bağımsız analiz betiği Markdown işaretlerini ve menüleri terminale taşımaz.
    def test_analysis_output(self):
        self.plan("gnews", 2)
        self.execute(reply("gnews", 1), reply("gnews", 2))
        with patch("builtins.input", side_effect=AssertionError("prompt")):
            analysis.analyze("gnews", data=self.data)
        output = sys.stdout.getvalue()
        self.assertIn("GNews / Haberler", output)
        self.assertIn("GNews / Metinler", output)
        self.assertNotIn("##", output)
        self.assertNotIn("|---", output)

    # Dar ekranda ölçümler bölünse bile satır adları ve son sütun korunur.
    def test_compact_table(self):
        with patch("shutil.get_terminal_size", return_value=os.terminal_size((36, 16))):
            body = ui.table(["Deney", "Eşleşme", "Benzersiz", "Etiketli", "Olumsuz"],
                            [[f"Deney {i}", i, i, i, i] for i in range(24)])
        self.assertLess(max(map(len, body.splitlines())), 36)
        self.assertIn("Deney 23", body)
        self.assertIn("Olumsuz", body)

    # İkinci sayfadan sonraki kesintide iki ham dosyanın da tekrar istek yapılmadan kullanıldığını sınar.
    def test_second_page_crash_reuses_both_files(self):
        self.plan("newsapi", choice=(2, 2))
        original = storage.save

        # Seçilen ikinci sayfa arşivlendikten hemen sonra kesinti oluşturur.
        def crash(path, body):
            original(path, body)
            if path.name == "page_2.json":
                raise KeyboardInterrupt

        with patch.object(collection, "save", crash), self.assertRaises(KeyboardInterrupt):
            self.execute(reply("newsapi", 101), reply("newsapi", 101, 2))
        self.assertEqual(self.execute(), {})
        self.assertEqual(self.session.get.call_count, 2)
        self.assertEqual(self.state()["sampled"], 1)

    # Durumda kayıtlı ham dosya silinirse yeniden kota harcanmadan işin incelemeye ayrıldığını doğrular.
    def test_missing_saved_file_never_refetched(self):
        job = self.plan("gnews")
        self.execute(reply("gnews", 3))
        storage.raw_path(self.data, job, 1).unlink()
        self.assertEqual(self.execute(), {})
        self.assertEqual(self.state()["status"], "review")

    # Başarısız bir yazımın eski JSON dosyasını koruduğunu ve geçici dosyayı temizlediğini sınar.
    def test_interrupted_atomic_write(self):
        path = self.data / "state.json"
        storage.save(path, {"old": True})
        with self.assertRaises(TypeError):
            storage.save(path, {"new": object()})
        self.assertEqual(storage.read_json(path), {"old": True})
        self.assertFalse(list(self.data.glob("*.tmp")))

    # Aynı metnin farklı çalışmalarda ayrı kayıt kimlikleri aldığını ve raporun çalışmaya göre süzüldüğünü sınar.
    def test_separate_runs(self):
        for _ in range(2):
            self.plan("gnews")
            self.execute(reply("gnews", 1))
        rows = storage.export(self.data)
        self.assertEqual(len(rows), 2)
        self.assertNotEqual(rows[0]["run_id"], rows[1]["run_id"])
        self.assertNotEqual(rows[0]["record_id"], rows[1]["record_id"])
        self.assertEqual(rows[0]["text_id"], rows[1]["text_id"])
        stats = analysis.analyze("gnews", data=self.data, run_id=rows[0]["run_id"])
        self.assertEqual(stats["combined"]["requests"], 1)
        self.assertEqual(stats["combined"]["sampled"], 1)

    # Erişim süresi dolan günün sonraki erişilebilir günü engellemediğini doğrular.
    def test_shifted_window_skips_expired_day(self):
        start = NOW.date() - timedelta(days=30)
        end = start + timedelta(days=1)
        jobs = calc.queries("gnews", start, end)[:1]
        self.plan_data = collection.make_plan(jobs, start, end)
        self.folder = collection.create_run(self.plan_data, self.data)
        self.execute(reply("gnews", 1, day=end))
        self.assertEqual(self.state()["status"], "restricted")
        self.assertEqual(self.state(1)["status"], "done")
        self.assertEqual(self.session.get.call_count, 1)

    # Tek sorgu seçimini ve tek menü seçeneğinin iki yayıncı grubuna genişletilmesini denetler.
    def test_single_query_and_source_group_selection(self):
        selection = {"gnews": [7], "mediastack": [2, 3]}
        self.assertEqual(calc.selected_queries("gnews", DAY, DAY, selection)[0].name, "q7_systems")
        jobs = calc.selected_queries("mediastack", DAY, DAY, selection)
        self.assertEqual([j.name for j in jobs], ["Technology", "Sources+News 1", "Sources+News 2"])
        with self.assertRaises(ValueError):
            calc.selected_queries("gnews", DAY, DAY, {"gnews": [8]})

    # Yanlış sayfa konumunu ve sayfalar arasında bozulan yayın sırasını ayrı ayrı sınar.
    def test_reject_wrong_offset_and_bad_cross_page_order(self):
        p = "mediastack"
        self.plan(p, choice=(2, 2))
        bad = reply(p, 101, 2)
        bad.json()["pagination"]["offset"] = 0
        self.execute(reply(p, 101), bad)
        self.assertEqual(self.state()["status"], "review")
        self.plan(p, choice=(2, 2))
        bad = reply(p, 101, 2)
        bad.json()["data"][0]["published_at"] = f"{DAY}T23:00:00Z"
        self.execute(reply(p, 101), bad)
        self.assertEqual(self.state()["status"], "review")
