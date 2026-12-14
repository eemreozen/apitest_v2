"""Gerçek agy hesabına bağlanmadan sohbet sınırını ve akış protokolünü sınar."""
import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier, Lock, get_ident
from unittest.mock import patch

from labeling import label_agy as app
from core.normalizer import digest, pair
from core.storage import read_json, write_csv


# Sahte süreç her açılışta farklı kimlik verir ve ilk turda geçersiz bir etiket döndürür.
FAKE_AGY = """
import json, sys, uuid
chat = uuid.uuid4().hex
print(json.dumps({"event":"init", "conversation_id":chat}), flush=True)
for turn, line in enumerate(sys.stdin):
    event = json.loads(line)
    assert event['event'] == 'user'
    content = event['message']['content']
    assert 'heading' not in content and '-m labeling.label' not in content
    articles = json.loads(content.splitlines()[-1])
    reply = {a['id']: int(a['title'].split()[-1]) % 2 for a in articles}
    if turn == 0:
        reply[articles[0]['id']] = True
    print(json.dumps({'event':'step_update'}))
    print(json.dumps({'event':'result','result':{'status':'SUCCESS',
          'conversation_id':chat, 'response':json.dumps(reply)}}), flush=True)
"""


class AgyTests(unittest.TestCase):
    # Her deneme için gerçek etiketlerden bağımsız bir CSV üretir.
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "all_articles.csv"
        self.target = self.path.parent / "labels" / "combined.json"
        rows = []
        for n in range(203):
            row = {"provider": "gnews", "title": f"Başlık {n}", "description": "Günlük"}
            rows.append({**row, "text_id": digest(pair(row))})
        self.expected = {row["text_id"]: n % 2 for n, row in enumerate(rows)}
        write_csv(self.path, rows)
        out = redirect_stdout(io.StringIO())
        self.output = out.__enter__()
        self.addCleanup(out.__exit__, None, None, None)
        find = patch.object(app.shutil, "which", return_value="agy")
        find.start()
        self.addCleanup(find.stop)

    # Gerçek stdin/stdout ile 100, 100 ve 3 kayıtta üç ayrı süreç açıldığını doğrular.
    def test_stream_and_fresh_chats(self):
        open_chat = app.conversation
        fake = [sys.executable, "-B", "-X", "utf8", "-u", "-c", FAKE_AGY]
        with patch.object(app, "conversation", side_effect=lambda cmd: open_chat(fake)) as start:
            app.run(self.path, status_only=True)
            start.assert_not_called()
            self.assertFalse(self.target.exists())
            app.run(self.path)
            self.assertEqual(start.call_count, 3)
            for call in start.call_args_list:
                command = call.args[0]
                self.assertEqual(command[command.index("--model")+1], "gemini-4-hydrogen-medium")
                self.assertFalse({"--continue", "-c", "--conversation"} & set(command))
            self.assertEqual(read_json(self.target), self.expected)
            app.run(self.path)
            self.assertEqual(start.call_count, 3)
        self.assertIn(":S3(3/3)", self.output.getvalue())
        self.assertIn("Deneme 2", self.output.getvalue())

    # İkinci turda kota hatası, doğrulanmış ilk grubu kaybettirmemeli.
    def test_error_and_resume(self):
        first, second = sorted(self.expected)[:20], sorted(self.expected)[20:40]
        valid = json.dumps({key[:12]: self.expected[key] for key in first})
        with patch.object(app, "conversation"), patch.object(app, "ask") as ask:
            ask.side_effect = [("first", valid), RuntimeError("quota")]
            with self.assertRaisesRegex(RuntimeError, "quota"):
                app.run(self.path, workers=1)
            self.assertEqual(set(read_json(self.target)), set(first))
            ask.side_effect = RuntimeError("offline")
            with self.assertRaisesRegex(RuntimeError, "offline"):
                app.run(self.path, workers=1)
            group = json.loads(ask.call_args.args[1].splitlines()[-1])
            self.assertEqual([item["id"] for item in group], [k[:12] for k in second])

    # Kimlikler yanlışsa sınırlı sayıda yeniden dener, kayıt dosyası üretmez.
    def test_invalid_reply(self):
        with patch.object(app, "conversation"), patch.object(app, "ask", return_value=("x", "{}")) as ask:
            with self.assertRaisesRegex(RuntimeError, "geçersiz"):
                app.run(self.path, workers=1)
            self.assertEqual(ask.call_count, app.MAX_ATTEMPTS)
            self.assertFalse(self.target.exists())

    # Önceki oturumu açan bir süreçten yanıt kabul edilmez.
    def test_stale_chat(self):
        with patch.object(app, "ask", return_value=("old", '{"x":1}')):
            with self.assertRaisesRegex(RuntimeError, "eski sohbet"):
                app.classify(None, "", {"x": "full"}, None, {"old"}, "test")

    # Üç işçi de ilk isteği göndermeden hiçbiri yanıt alamaz. Aynı kimlik iki kez gönderilmemeli.
    def test_concurrent_batches(self):
        barrier, lock = Barrier(3, timeout=5), Lock()
        received, threads = set(), set()

        # Farklı bitiş sıralarından bağımsız olarak her işçinin aldığı grupları izler.
        def reply(chat, prompt, stop):
            thread = get_ident()
            items = json.loads(prompt.splitlines()[-1])
            ids = {item["id"] for item in items}
            with lock:
                first = thread not in threads
                threads.add(thread)
                self.assertFalse(received & ids)
                received.update(ids)
            if first:
                barrier.wait()
            return str(thread), json.dumps({item["id"]: int(item["title"].split()[-1]) % 2
                                             for item in items})

        with patch.object(app, "conversation"), patch.object(app, "ask", side_effect=reply):
            app.run(self.path, workers=3)
        self.assertEqual(len(threads), 3)
        self.assertEqual(len(received), 203)
        self.assertEqual(read_json(self.target), self.expected)

    # İkinci yazıcı engellenirken salt okunur durum sorgusu ve kilit bırakıldıktan sonra devam çalışır.
    def test_single_writer(self):
        with app.writer_lock(self.path, False):
            with self.assertRaises(OSError):
                app.run(self.path)
            app.run(self.path, status_only=True)
        with app.writer_lock(self.path, False):
            self.assertFalse(self.target.exists())
