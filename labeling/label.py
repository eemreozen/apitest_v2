"""Birleşik haberleri sınırlı oturumlarda terminal üzerinden etiketle."""
import argparse
import csv
from collections import defaultdict
import json
import os
from contextlib import contextmanager
from pathlib import Path
from typing import Callable

from core.normalizer import clean_pair, digest, github_project, pair, usable
from core.storage import ROOT, read_json, save

INPUT_FILE = "data/all_articles.csv"
BATCH_SIZE = 20       # Tek bir JSON yanıtında istenecek en fazla haber sayısı.
SESSION_LIMIT = 100   # Bir çalıştırmada kaydedilecek en fazla yeni etiket sayısı.

PROVIDERS = ("mediastack", "gnews", "newsapi")


# JSON ayrıştırıcısı aynı anahtarın önceki değerini ezmeden yinelenen kimlikleri yakalar.
def unique_object(pairs: list) -> dict:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Yinelenen kimlik.")
    return result


# Yanıttaki kimlikleri ve kararları doğrular, kısa kimlikleri tam metin kimliklerine çevirir.
def validate_input(raw: str, ids: dict) -> dict:
    result = json.loads(raw, object_pairs_hook=unique_object)
    if not isinstance(result, dict) or result.keys() != ids.keys():
        raise ValueError("Kimlikler gösterilenlerle birebir eşleşmeli.")
    # Python’da bool, int türünün alt sınıfıdır. Tam tür kontrolü true ve false değerlerini dışlar.
    if any(type(v) is not int or v not in (0, 1) for v in result.values()):
        raise ValueError("Yalnız 0 veya 1 tamsayıları geçerli.")
    return {ids[k]: v for k, v in result.items()}


# Bozuk bir kayıt dosyasının üzerine yeni oturum sonuçları yazılmasını önler.
def read_labels(path: Path) -> dict:
    if not path.exists():
        return {}
    labels = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object)
    if not isinstance(labels, dict) or any(type(v) is not int or v not in (0, 1)
                                           for v in labels.values()):
        raise ValueError(f"Geçersiz etiket dosyası: {path}")
    return labels


# Ortak CSV'de aynı temiz metni tek kez tutar ve eski sağlayıcı kararlarını bir araya getirir.
def combined_groups(path: Path) -> tuple[dict, dict]:
    folder = path.parent / "labels"
    previous = {name: read_labels(folder / f"{name}.json") for name in PROVIDERS}
    groups, votes = {}, defaultdict(set)
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not {"provider", "text_id", "title", "description"}.issubset(reader.fieldnames or []):
            raise ValueError("Birleşik CSV'de gerekli haber sütunları eksik.")
        for row in reader:
            if github_project(row.get("url")):
                continue
            provider = row["provider"]
            if provider not in previous or digest(pair(row)) != row["text_id"]:
                raise ValueError(f"CSV satırı {reader.line_num}: sağlayıcı veya metin kimliği hatalı.")
            text = clean_pair(row)
            if not usable(text):
                continue
            key = digest(text)  # Analizdeki match_id ile aynı temiz başlık ve açıklama.
            groups[key] = text
            decision = previous[provider].get(row["text_id"])
            if decision is not None:
                votes[key].add(decision)
    # Eski kararlar çelişiyorsa metni tekrar sor. Varsa ortak dosyadaki karar her zaman öncelikli.
    inherited = {key: next(iter(values)) for key, values in votes.items() if len(values) == 1}
    return groups, inherited


# Önceden tek deney JSON'u ile label() çağıran kodlar için özgün kimlikleri korur.
def experiment_groups(path: Path) -> dict:
    provider = path.parent.name
    if provider not in PROVIDERS or path.suffix != ".json":
        raise ValueError("Birleşik CSV veya deney JSON dosyası bekleniyor.")
    groups = {}
    for row in read_json(path):
        if row["provider"] != provider or digest(pair(row)) != row["text_id"]:
            raise ValueError("Sağlayıcı veya metin kimliği uyuşmuyor.")
        if usable(row) and not github_project(row.get("url")):
            groups[row["text_id"]] = pair(row)
    return groups


# İkinci Python komutunun aynı kayıtları tekrar dağıtmasını veya ezmesini engeller.
@contextmanager
def writer_lock(path: Path, status_only: bool):
    if status_only:
        yield
        return
    data = path.parent if path.suffix == ".csv" else path.parent.parent
    folder = data / "labels"
    folder.mkdir(parents=True, exist_ok=True)
    # Süreç kapanınca işletim sistemi kilidi bırakır. Dosyanın varlığı kilit anlamına gelmez.
    with (folder / ".writer.lock").open("a+b") as handle:
        try:
            if os.name == "nt":
                import msvcrt
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise OSError("Etiket dosyası kilitlenemedi. Başka bir etiketleme işlemi açık olabilir.") from exc
        yield


# Manuel giriş ve agy aynı temiz metinleri, kimlikleri ve kayıt dosyasını kullanır.
def prepare_labels(path: Path, status_only: bool) -> tuple[Path, dict, dict, list[str]]:
    if path.suffix == ".csv":
        target = path.parent / "labels" / "combined.json"
        groups, inherited = combined_groups(path)
    else:
        target = path.parent.parent / "labels" / f"{path.parent.name}.json"
        groups, inherited = experiment_groups(path), {}
    # Kısa kimlikler çakışırsa yanıtın hangi metne ait olduğu güvenle belirlenemez.
    if len({k[:12] for k in groups}) != len(groups):
        raise ValueError("Kısa kimlikler çakışıyor.")
    stored = read_labels(target)
    labels = inherited | stored
    pending = sorted(groups.keys() - labels.keys())
    if not status_only and labels != stored:
        save(target, labels)
    return target, groups, labels, pending


# Modele veya terminale sadece o turdaki kısa kimlik, başlık ve açıklamayı aktarır.
def batch_data(groups: dict, keys: list[str]) -> tuple[dict, str]:
    ids = {k[:12]: k for k in keys}
    articles = [{"id": short, **groups[key]} for short, key in ids.items()]
    return ids, json.dumps(articles, ensure_ascii=False, separators=(",", ":"))


# Her çalıştırmada kuyruk kaydedilen kimliklerden yeniden kurulur. CSV sırası değişebilir.
def label(path: Path, batch_size: int = BATCH_SIZE, ask: Callable = input,
          session_limit: int = SESSION_LIMIT, status_only: bool = False) -> None:
    if min(batch_size, session_limit) < 1:
        raise ValueError("Parti ve oturum sınırları pozitif olmalı.")
    target, groups, labels, pending = prepare_labels(path, status_only)
    remaining = len(pending)
    session = pending[:session_limit]
    print(f"Unique {len(groups)} | Labelled {len(groups) - remaining} | Remaining {remaining} "
          f"| This session {len(session)} | Batch size {batch_size}", flush=True)
    if status_only:
        return

    for offset in range(0, len(session), batch_size):
        ids, payload = batch_data(groups, session[offset:offset + batch_size])
        print(payload, flush=True)
        while True:
            raw = ask("LABELS> ").strip()
            if raw.lower() in ("q", "quit", "b"):
                print(f"STOPPED | Session {offset} | Remaining {remaining}")
                return
            try:
                labels.update(validate_input(raw, ids))
                break
            except ValueError as exc:
                print(f"INVALID INPUT {exc}", flush=True)
        # Yalnızca eksiksiz doğrulanıp diske yazılan parti oturum sınırından düşülür.
        save(target, labels)
        remaining -= len(ids)
        print(f"SAVED {len(ids)} | Session {offset + len(ids)}/{len(session)} "
              f"| Remaining {remaining}", flush=True)
    result = "SESSION_LIMIT_REACHED" if remaining else "COMPLETE"
    print(f"{result} | Session {len(session)} | Remaining {remaining}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--status", action="store_true", help="Etiket yazmadan ilerlemeyi göster.")
    args = parser.parse_args()
    try:
        with writer_lock(ROOT / INPUT_FILE, args.status):
            label(ROOT / INPUT_FILE, status_only=args.status)
    except (KeyboardInterrupt, EOFError):
        print("STOPPED | Son kaydedilen partiden devam edilebilir.")
    except (ValueError, OSError, csv.Error) as error:
        raise SystemExit(str(error))
