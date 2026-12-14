"""python -m api.request_calculator ile dönem toplamlarını sorgular ve toplama maliyetini hesaplar."""

# Sayım ayarları. Bu dosyayı doğrudan çalıştırdığınızda seçilen API'lere istek gönderilir.
PROVIDERS = ["mediastack", "gnews", "newsapi"]  # Tek API için örnek ["gnews"]
DAYS = 14
END_DATE = None                # Örnek "2026-12-12". None = UTC bugünden iki gün önce.
FILTERS = {}                   # Örnek {"gnews": [1, 5], "mediastack": [3]}. Boşsa tümü.
MAX_REQUESTS = None            # Her sağlayıcı için ayrı üst sınır. None = her filtreye bir istek.
REFRESH = True                 # False yalnızca eksik sayımları getirir.
OFFLINE = False                # True yalnızca kayıtlı sayımları okur.

import argparse
import csv
import hashlib
import json
import random
import time
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Callable

import requests
from dotenv import dotenv_values

from api import gnews_api
from api import mediastack_api
from api import newsapi_api
from core.normalizer import digest, published
from core.storage import DATA, ROOT, log_attempt, read_json, save
from core.terminal_ui import name, note, progress_line, table, width

UTC = timezone.utc
APIS = {"mediastack": mediastack_api, "gnews": gnews_api, "newsapi": newsapi_api}
ENDPOINTS = {name: api.ENDPOINT for name, api in APIS.items()}
PAGE_SIZE = {name: api.SIZE for name, api in APIS.items()}


# Tarih kontrolleri için saat dilimi bilgisi taşıyan geçerli UTC zamanını döndürür.
def utc_now() -> datetime:
    return datetime.now(UTC)


# Toplama ve sayım için ilk ve son günü kapsayan UTC aralığını hesaplar.
def period(days: int, end_date: str | None) -> tuple[date, date]:
    if type(days) is not int or days < 1:
        raise ValueError("DAYS pozitif bir tam sayı olmalı.")
    end = date.fromisoformat(end_date) if end_date else utc_now().date() - timedelta(days=2)
    return end - timedelta(days=days - 1), end


# Başlangıç ve bitiş günlerinin tamamının sağlayıcının erişim aralığında kaldığını doğrular.
def check_window(provider: str, start: date, end: date, now: datetime) -> None:
    if start > end or end >= now.date():
        raise ValueError("Tamamlanmış UTC günlerini seçin.")
    if provider != "mediastack":
        first = datetime.combine(start, datetime.min.time(), UTC)
        # Bitiş dahil olduğundan erişim sınırını ertesi günün başlangıcıyla karşılaştır.
        after = datetime.combine(end + timedelta(days=1), datetime.min.time(), UTC)
        APIS[provider].check_window(first, after, now)


# Her iş için tohum ve iş kimliğinden ayrı bir rastgele sayı üreteci kurar. İş sırası kurayı etkilemez.
def draw_page(seed: str, job_id: str, pages: int) -> int:
    return random.Random(int(digest([seed, job_id]), 16)).randint(1, pages)


@dataclass(frozen=True)
class Query:
    provider: str
    name: str
    params: dict

    # Dönem sayımının önbellek anahtarını uç nokta ve filtre parametrelerinden üretir.
    @property
    def identity(self) -> str:
        # Anahtar değişse bile başarılı sorgular yeniden gönderilmez.
        body = json.dumps([ENDPOINTS[self.provider], self.params], sort_keys=True)
        return hashlib.sha256(body.encode()).hexdigest()



# Sayım ve günlük toplama için aynı yayıncı listesini veya aynı yedi sorguyu kullanır.
def queries(provider: str, start: date, end: date, root: Path = ROOT) -> list[Query]:
    api = APIS[provider]
    if provider == "mediastack":
        config = read_json(root / "mediastack_sources.json")
    else:
        config = read_json(root / "keywords.json")
        if sorted(k.split("_")[0] for k in config) != [f"q{i}" for i in range(1, 8)]:
            raise ValueError("keywords.json içinde Q1–Q7 olmalı.")
        if any(not q.strip() or len(q) > api.QUERY_LENGTH for q in config.values()):
            raise ValueError(f"{provider} sorguları 1–{api.QUERY_LENGTH} karakter olmalı.")
    return [Query(provider, name, params)
            for name, params in api.filters(start, end, config).items()]


# Deney numaralarını bağımsız filtrelere açar. Mediastack'in üçüncü deneyi iki yayıncı grubudur.
def selected_queries(provider: str, start: date, end: date, filters: dict) -> list[Query]:
    jobs = queries(provider, start, end)
    if provider not in filters:
        return jobs
    numbers = filters[provider]
    last = 3 if provider == "mediastack" else 7
    if not numbers or any(type(n) is not int or not 1 <= n <= last for n in numbers):
        raise ValueError(f"{provider} için 1-{last} arasında deney numarası seçin.")
    return [job for i, job in enumerate(jobs, 1) if min(i, last) in numbers]


# Sağlayıcının güncel anahtarını V2 dizinindeki .env dosyasından okur.
def api_key(provider: str, root: Path = ROOT) -> str:
    name = provider.upper() + "_API_KEY"
    values = dotenv_values(root / ".env", encoding="utf-8-sig", interpolate=False)
    return (values.get(name) or "").strip()


class StopProvider(ValueError):
    """Aynı sağlayıcı için yeni istek göndermeyi durdur."""


class Restricted(ValueError):
    """Sayfa veya dönem erişimine izin verilmedi."""


class PageLimit(Restricted):
    """Hesabın tek bir sorguda erişebildiği sonuç sayısı aşıldı."""


# İsteği gönderir ve sağlayıcı hatalarını devam kararında kullanılacak hata türlerine ayırır.
def receive(session, provider: str, params: dict, key: str) -> dict:
    try:
        response = APIS[provider].send(session, params, key)
    # Bağlantı hatasının özgün metni anahtarı içeren istek adresini açığa çıkarabilir.
    except (requests.RequestException, OSError):
        raise StopProvider("Bağlantı hatası.") from None
    status = response.status_code
    try:
        body = response.json()
    except ValueError:
        body = None
    obj = body if isinstance(body, dict) else {}
    error = obj.get("error")
    code = error.get("code") if isinstance(error, dict) else obj.get("code")
    # Bazı sağlayıcılar kota hatasını HTTP durumu yerine JSON içindeki kodla bildirir.
    if status == 429 or code in (104, 106, "rateLimited", "apiKeyExhausted"):
        raise StopProvider(f"HTTP {status} — hız veya kota sınırı.")
    if code == "maximumResultsReached":
        # Yanıtın serbest metnini kaydetme. Yalnızca bilinen kodu ve açıkça bildirilen sınırı kullan.
        message = str(obj.get("message", "")).lower()
        limit = " İlk 100 sonuç erişilebilir." if "first 100 results" in message else ""
        raise PageLimit(f"HTTP {status} maximumResultsReached — sonuç sınırı aşıldı.{limit}")
    if code in ("parameterInvalid", 105, 609, 610):
        raise Restricted(f"HTTP {status} {code} — hesap veya sorgu parametresi kısıtlı.")
    if status in (401, 402, 403) or code in (101, 102, 103, "apiKeyInvalid", "apiKeyDisabled"):
        raise StopProvider(f"HTTP {status} — yetki veya hesap sınırı.")
    if status in (400, 416, 422, 426):
        raise Restricted(f"HTTP {status} — istek reddedildi.")
    if status != 200 or "error" in obj or "errors" in obj or obj.get("status") == "error":
        raise StopProvider(f"HTTP {status} — sağlayıcı hatası.")
    if not obj or (len(key) >= 8 and key in json.dumps(obj, ensure_ascii=False)):
        raise ValueError("Yanıt güvenle kaydedilemedi.")
    return obj


# Sayım ve örnekleme yanıtlarında toplamı, sayfa boyutunu, UTC tarihlerini ve haber sırasını doğrular.
def validate(provider: str, body: dict, params: dict, start: date, end: date,
             size: int, page: int, cap: int | None = None) -> tuple[int, list]:
    try:
        total, rows = APIS[provider].parse(body, params)
        if type(total) is not int or total < 0 or not isinstance(rows, list):
            raise ValueError("Toplam veya haber listesi geçersiz.")
        offset = (page - 1) * size
        available = min(total, cap) if cap else total
        expected = min(size, available - offset)
        # Son sayfa hesap sınırında kesilebilir veya sağlayıcı sayfayı tam gönderebilir.
        # NewsAPI bazen toplamı değiştirmeden bir veya iki kaydı eksik gönderiyor.
        # Yalnızca gözlenen küçük farkı kabul et. Boş, taşan veya yanlış sayfayı reddet.
        short = provider == "newsapi" and bool(rows) and 1 <= expected - len(rows) <= 2
        if (offset and offset >= available) or (not short and len(rows) not in (expected, min(size, total - offset))):
            raise ValueError(f"Sayfa {page} için toplam {total}, beklenen {expected}, gelen {len(rows)}.")
        if body.get("page", page) != page or body.get("pageSize", size) != size:
            raise ValueError("Yanıttaki sayfa numarası veya boyutu istekle uyuşmuyor.")
        previous = None
        for index, row in enumerate(rows, 1):
            if not isinstance(row, dict) or not ("title" in row or "description" in row):
                raise ValueError(f"{index}. haberde başlık ve açıklama alanları yok.")
            if any(row.get(k) is not None and not isinstance(row[k], str)
                   for k in ("title", "description", "url", "category")):
                raise ValueError(f"{index}. haberin metin alanları geçersiz.")
            source = row.get("source")
            if source is not None and not isinstance(source, (str, dict)):
                raise ValueError(f"{index}. haberin yayıncı alanı geçersiz.")
            if isinstance(source, dict) and any(source.get(k) is not None and not isinstance(source[k], str)
                                                 for k in ("id", "name", "url", "country")):
                raise ValueError(f"{index}. haberin yayıncı bilgileri geçersiz.")
            language = row.get("lang") or row.get("language")
            if language and language != "en":
                raise ValueError(f"{index}. haber dil filtresine uymuyor.")
            try:
                stamp = published(row)
            except (ValueError, OverflowError):
                raise ValueError(f"{index}. haberin yayın zamanı geçersiz.") from None
            if not start <= stamp.date() <= end:
                raise ValueError(f"{index}. haber istenen UTC aralığı dışında ({stamp.date()}).")
            if previous and stamp > previous:
                raise ValueError(f"{index}. haberde yayın sırası bozuk.")
            previous = stamp
        return total, rows
    except (AttributeError, IndexError, KeyError, TypeError, OverflowError):
        raise ValueError("Sağlayıcının yanıt şeması geçersiz.") from None


# Tek haberlik dönem yanıtını doğrular ve yalnızca bildirilen eşleşme toplamını döndürür.
def fetch(session, query: Query, key: str, start: date, end: date) -> int:
    body = receive(session, query.provider, query.params, key)
    return validate(query.provider, body, query.params, start, end, 1, 1)[0]


# Dönem toplamından tam indirme ve günlük rastgele örnekleme için istek sınırlarını hesaplar.
def estimate(total: int, size: int, days: int) -> dict:
    # Dönem sayısı günlük dağılımı vermez. Her gün için en az bir kontrol gerekir.
    pages = (total + size - 1) // size
    # Bir günde ikinci sayfanın olabilmesi için en az sayfa boyutu artı bir eşleşme gerekir.
    extra_days = min(days, total // (size + 1))
    return {
        "matches": total,
        "period_pages": pages,
        "daily_full_min": max(days, pages),
        "daily_full_max": days + max(0, total - 1) // size,
        "random_min": days,
        "random_max": days + extra_days,
    }



# Yalnızca güncel filtreyle aynı sorgu kimliğini taşıyan dönem sayımlarını okur.
def cached_counts(folder: Path, jobs: list[Query]) -> dict:
    path = folder / f"{jobs[0].provider}.json"
    saved = read_json(path) if path.exists() else {}
    return {j.name: saved[j.name]["matches"] for j in jobs
            if saved.get(j.name, {}).get("id") == j.identity}


# Ağa çıkmadan filtre başına tahminleri gösterir ve tamamlanan filtre sayısıyla bütçe aralığını döndürür.
def preview(folder: Path, jobs: list[Query], days: int) -> tuple[int, int, int]:
    cache = cached_counts(folder, jobs)
    provider = jobs[0].provider
    size = PAGE_SIZE[provider]
    low, high = 0, 0
    rows = []
    note(f"{name(provider)}    {size} haber/sayfa    Kayıtlı filtre {len(cache)}/{len(jobs)}")
    for job in jobs:
        total = cache.get(job.name)
        # Toplam bilinmiyorsa her gün için ilk sayfayı ve olası bir ek sayfayı hesaba kat.
        upper = 2 * days if total is None else estimate(total, size, days)["random_max"]
        low += days
        high += upper
        rows.append([name(job.name), total, f"{days}-{upper}"])
    matches = sum(cache.values()) if len(cache) == len(jobs) else None
    rows.append(["Toplam", matches, f"{low}-{high}"])
    heading = "İstek aralığı" if width() >= 45 else "İstek"
    print(table(["Filtre", "Eşleşme", heading], rows, total=True))
    if matches is None:
        note("Tire ile gösterilen eşleşme sayıları henüz bilinmiyor.")
    return len(cache), low, high


# Denenen çağrıları ve başarıyla kaydedilen sayımları ayrı döndürür.
def run_provider(session, jobs: list[Query], start: date, end: date, folder: Path,
                 refresh: bool = False, budget: int | None = None,
                 clock: Callable = utc_now, sleep: Callable = time.sleep) -> tuple[int, int]:
    provider = jobs[0].provider
    path = folder / f"{provider}.json"
    saved = read_json(path) if path.exists() else {}
    key = api_key(provider, folder.parents[2])
    attempts = updated = 0
    for job in jobs:
        if not refresh and saved.get(job.name, {}).get("id") == job.identity:
            continue
        if budget is not None and attempts >= budget:
            break
        try:
            if not key:
                raise ValueError("API anahtarı eksik.")
            if attempts and provider != "mediastack":
                sleep(1.2)
            check_window(provider, start, end, clock())
            log_attempt(folder.parents[1], {"kind": "count", "provider": provider,
                        "endpoint": ENDPOINTS[provider], "filter": job.name, "page": 1,
                        "size": 1, "start": str(start), "end": str(end),
                        "request_id": job.identity, "at": clock().isoformat()})
            attempts += 1
            progress_line(f"{name(provider)}    İstek {attempts}    {name(job.name)}")
            total = fetch(session, job, key, start, end)
        except ValueError as exc:
            print()
            note(f"{name(job.name)} durduruldu ({exc})")
            break
        saved[job.name] = {"id": job.identity, "params": job.params,
                           "checked_at": clock().isoformat(),
                           **estimate(total, PAGE_SIZE[provider], (end - start).days + 1)}
        # Kesinti olursa önceki başarılı filtreleri tekrar saymamak için her sonucu hemen sakla.
        save(path, saved)
        updated += 1
    if attempts:
        print()
    return attempts, updated


# Tüm sağlayıcıların kayıtlı dönem sayımlarını ortak bir CSV dosyasında birleştirir.
def export_summary(folder: Path, start: date, end: date) -> None:
    """Bekleyen filtreleri sıfır eşleşmeyle karıştırmamak için sayıları boş bırak."""
    if not folder.exists():
        return
    path = folder / "summary.csv"
    temp = path.with_suffix(".tmp")
    metrics = list(estimate(0, 1, 1))
    with temp.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["provider", "filter", "start", "end", "status", "page_size",
                         *metrics, "checked_at"])
        for provider in ENDPOINTS:
            source = folder / f"{provider}.json"
            saved = read_json(source) if source.exists() else {}
            for job in queries(provider, start, end):
                data = saved.get(job.name, {})
                if data.get("id") != job.identity:
                    data = {}
                writer.writerow([provider, job.name, start, end, "ok" if data else "pending",
                                 PAGE_SIZE[provider], *(data.get(k) for k in metrics),
                                 data.get("checked_at")])
    temp.replace(path)



# Dosyanın başındaki ayarlarla doğrudan çalışır. İstenirse tek çalıştırma için tarih değiştirilebilir.
def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=int, default=DAYS)
    parser.add_argument("--end", default=END_DATE)
    parser.add_argument("--offline", action="store_true", default=OFFLINE)
    parser.add_argument("--provider", choices=["all", *APIS])
    args = parser.parse_args()
    providers = PROVIDERS
    if args.provider:
        providers = list(APIS) if args.provider == "all" else [args.provider]
    if not providers or any(p not in APIS for p in providers) or set(FILTERS) - APIS.keys():
        parser.error("PROVIDERS ve FILTERS içinde geçerli API adları kullanın.")
    if MAX_REQUESTS is not None and (type(MAX_REQUESTS) is not int or MAX_REQUESTS < 0):
        parser.error("MAX_REQUESTS sıfır veya pozitif bir tam sayı olmalı.")
    start, end = period(args.days, args.end)
    plans = [selected_queries(p, start, end, FILTERS) for p in dict.fromkeys(providers)]
    folder = DATA / "counts" / f"{start}_{end}"
    note(f"{start} - {end} UTC    {args.days} gün")
    pending = [len(jobs) - (0 if REFRESH else len(cached_counts(folder, jobs))) for jobs in plans]
    limit = sum(min(n, MAX_REQUESTS) if MAX_REQUESTS is not None else n for n in pending)
    calls = updated = 0
    if not args.offline and limit:
        print(f"En fazla {limit} dönem sayımı isteği", flush=True)
        with requests.Session() as session:
            for jobs in plans:
                attempted, saved = run_provider(session, jobs, start, end, folder, REFRESH, MAX_REQUESTS)
                calls += attempted
                updated += saved
        if updated:
            export_summary(folder, start, end)
        print(f"Güncellenen filtre {updated}/{sum(pending)}")
        if updated < sum(pending):
            note("Eksik güncelleme var. Tabloda önceki sayımlar da bulunabilir.")

    # Dönem sayımı istekleri ile daha sonra yapılacak günlük toplama isteklerini ayrı göster.
    totals = []
    for jobs in plans:
        print()
        totals.append(preview(folder, jobs, args.days))
    complete, low, high = map(sum, zip(*totals))
    count = sum(map(len, plans))
    print()
    note(f"Tamamlanan filtre {complete}/{count}    Günlük rastgele sayfa örneklemesi {low}-{high}")
    note("Eşleşmeler tekrarlı olabilir. Sayım ve yeniden denemeler örnekleme dışında.")
    print(f"Denenen istek {calls}")
    return int(complete < count or (not args.offline and updated < sum(pending)))


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError) as exc:
        raise SystemExit(str(exc)) from None
