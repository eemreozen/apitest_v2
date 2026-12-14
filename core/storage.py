"""Atomik dosyalar ve seçilen sayfalardan yeniden üretilebilen çıktılar."""
import csv
import json
import os
from collections import defaultdict
from contextlib import contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Iterator, TextIO

from core.normalizer import FIELDS, digest, github_project, normalize

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


# UTF-8 JSON dosyalarını başlangıçta bayt sırası işareti bulunsa da okur.
def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


# Geçici dosya tamamen yazılıp kapatıldıktan sonra hedefi tek işlemde değiştirir.
@contextmanager
def atomic(path: Path, encoding: str = "utf-8") -> Iterator[TextIO]:
    path.parent.mkdir(parents=True, exist_ok=True)
    # Aynı dizinde oluşturulan geçici dosya hedefle aynı dosya sisteminde kalır.
    stream = NamedTemporaryFile(mode="w", dir=path.parent, suffix=".tmp", encoding=encoding,
                                newline="", delete=False)
    temp = Path(stream.name)
    try:
        with stream:
            yield stream
            stream.flush()
            os.fsync(stream.fileno())
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


# JSON verisini Türkçe karakterleri koruyarak atomik biçimde kaydeder.
def save(path: Path, data: object) -> None:
    with atomic(path) as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


# Sütunları verilen sırayla veya ilk satırdaki alan sırasıyla CSV dosyasına yazar.
def write_csv(path: Path, rows: list[dict], fields: list[str] | None = None) -> None:
    with atomic(path, "utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields or list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


# Denemeyi ağ çağrısından önce günlüğe ekler ve kaydın diske yazılmasını sağlar.
def log_attempt(data: Path, event: dict) -> None:
    data.mkdir(parents=True, exist_ok=True)
    with (data / "requests.jsonl").open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(event, ensure_ascii=False) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


# İstek günlüğünü satır satır okur. Günlük henüz oluşmadıysa kayıt üretmez.
def attempts(data: Path) -> Iterator[dict]:
    path = data / "requests.jsonl"
    if path.exists():
        with path.open(encoding="utf-8") as stream:
            for line in stream:
                yield json.loads(line)


# Her çalışma planını mevcut ilerleme kaydıyla eşleştirir.
def runs(data: Path) -> Iterator[tuple[dict, dict]]:
    for path in sorted((data / "runs").glob("*/plan.json")):
        state = path.with_name("state.json")
        yield read_json(path), read_json(state) if state.exists() else {}


# Çalışma, sağlayıcı, bağımsız filtre, UTC günü ve sayfa için ham dosya yolunu oluşturur.
def raw_path(data: Path, job: dict, page: int) -> Path:
    return (data / "raw" / job["run_id"] / job["provider"] / job["filter"] /
            job["day"] / f"page_{page}.json")


# Tamamlanan işin seçili sayfasını doğrular ve örneğe alınan kayıtları ortak modele çevirir.
def selected(data: Path, job: dict, state: dict) -> list[dict]:
    if state.get("status") != "done" or not state.get("selected_page"):
        return []
    page = state["selected_page"]
    body = read_json(raw_path(data, job, page))
    # Arşiv sonradan değiştiyse farklı içerikten aynı çalışma adına rapor oluşturma.
    if digest(body) != state["pages"][str(page)]["sha256"]:
        raise ValueError("Ham sayfa değişmiş. Çalışmayı kontrol edin.")
    rows = body["data" if job["provider"] == "mediastack" else "articles"]
    # Sayfa ve erişim sınırı seçimden önce belirlenmiştir. Kalan haberlerin özgün ham sıra numarası korunur.
    return [normalize(row, job, state, i) for i, row in enumerate(rows[:state["sampled"]])
            if not github_project(row.get("url"))]


# Tüm çalışmaların seçili kayıtlarından deney JSON dosyalarını ve ortak CSV’yi yeniden oluşturur.
def export(data: Path = DATA) -> list[dict]:
    groups = defaultdict(list)
    for plan, states in runs(data):
        for job in plan["jobs"]:
            # İki yayıncı grubunu aynı deneyde topla. Grup kimliği her haberin üzerinde kalır.
            group = groups[job["provider"], job["experiment"]]
            group.extend(selected(data, job, states.get(job["job_id"], {})))
    for (provider, experiment), rows in groups.items():
        save(data / provider / f"{experiment}.json", rows)
    articles = [row for rows in groups.values() for row in rows]
    write_csv(data / "all_articles.csv", articles, FIELDS)
    return articles


if __name__ == "__main__":
    print(f"{len(export())} kayıt dışa aktarıldı.")
