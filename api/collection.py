"""Sabit çalışma planı ve kesintiye dayanıklı günlük örnekleme."""
import secrets
import time
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from typing import Callable
from uuid import uuid4

from core.normalizer import digest, published
from api.request_calculator import (APIS, PAGE_SIZE, PageLimit, Query, Restricted, StopProvider,
                                api_key, check_window, draw_page, receive, utc_now,
                                validate)
from core.storage import DATA, export, log_attempt, raw_path, read_json, save

RETRYABLE = {"pending", "paused"}
FAILED = {"review", "restricted", "paused"}


class OutsideWindow(Restricted):
    """Eski bir günün erişim süresi dolsa da sonraki günler erişilebilir olabilir."""


# Her UTC günü ve bağımsız filtre için bir iş oluşturur. İstek ayarlarını çalışma boyunca sabitler.
def make_plan(filters: list[Query], start: date, end: date, seed: str | None = None,
              caps: dict | None = None, clock: Callable = utc_now) -> dict:
    if not filters or start > end:
        raise ValueError("Çalışma aralığı veya filtreler geçersiz.")
    run_id = clock().strftime("%Y%m%dT%H%M%SZ_") + uuid4().hex[:10]
    jobs = []
    for delta in range((end - start).days + 1):
        day = str(start + timedelta(days=delta))
        for query in filters:
            provider, name = query.provider, query.name
            api, size = APIS[provider], PAGE_SIZE[provider]
            cap = (caps or {}).get(provider)
            if cap is not None and cap < 1:
                raise ValueError("Sonuç sınırı pozitif olmalı.")
            # Hesap ve uç nokta sınırlarından bilinenlerin en küçüğü geçerlidir.
            bounds = [x for x in (api.LIMIT, cap) if x is not None]
            params = api.page_params(query.params, 1, size)
            group = None
            if provider == "mediastack":
                params["date"] = day
                if "sources" in params:
                    group = int(name.split()[-1])
            else:
                # Yalnız tarihi değiştirerek her sağlayıcının saat ve milisaniye biçimini koru.
                params["from"] = day + params["from"][10:]
                params["to"] = day + params["to"][10:]
            # İş kimliği çalışma kimliğinden bağımsızdır. Aynı tohum ve aynı iş aynı kurayı verir.
            jobs.append({
                "run_id": run_id, "provider": provider, "endpoint": api.ENDPOINT,
                "experiment": "sources_news" if group else name.lower(), "filter": name,
                "query_id": query.identity, "source_group": group, "day": day, "params": params,
                "size": size, "account_limit": cap, "endpoint_limit": api.LIMIT,
                "limit": min(bounds) if bounds else None,
                "job_id": digest([provider, name, day, params]),
            })
    if len({job["job_id"] for job in jobs}) != len(jobs):
        raise ValueError("Yinelenen filtre.")
    return {"run_id": run_id, "start": str(start), "end": str(end),
            "seed": seed or secrets.token_hex(16), "jobs": jobs,
            "query_version": digest([q.identity for q in filters])}


# Planı ilk ağ isteğinden önce ayrı bir çalışma dizinine kaydeder.
def create_run(plan: dict, data: Path = DATA) -> Path:
    folder = data / "runs" / plan["run_id"]
    folder.mkdir(parents=True, exist_ok=False)
    save(folder / "plan.json", plan)
    return folder


# Bekleyen işleri ve ham dosyası eksildiği için denetlenmesi gereken tamamlanmış işleri bulur.
def pending(job: dict, state: dict, data: Path) -> bool:
    if state.get("status", "pending") in RETRYABLE:
        return True
    return (state.get("status") == "done" and
            any(not raw_path(data, job, int(p)).exists() for p in state["pages"]))


# Sayfa parametrelerini kurar ve kimlik doğrulama bilgilerini içermeyen istek kimliğini üretir.
def request_info(job: dict, page: int) -> tuple[dict, dict]:
    provider = job["provider"]
    api = APIS[provider]
    params = api.page_params(job["params"], page, job["size"])
    if job["endpoint"] != api.ENDPOINT or api.page_params(job["params"], 1, job["size"]) != job["params"]:
        raise ValueError("Kayıtlı istek sürümü değişmiş.")
    info = {k: job[k] for k in ("provider", "endpoint", "filter", "day", "size")}
    info["page"] = page
    info["request_id"] = digest([info, params])
    return info, params


# Ham sayfayı varsa diskten, yoksa sağlayıcıdan alır ve aynı doğrulama kurallarını uygular.
def page_data(data: Path, job: dict, state: dict, page: int, send: Callable) -> tuple[int, list]:
    path = raw_path(data, job, page)
    info, params = request_info(job, page)
    previous = state["pages"].get(str(page))
    cached = path.is_file()
    # Daha önce kaydedilmiş bir dosya kayıpsa tekrar kota harcamadan işi incelemeye ayır.
    if previous and not cached:
        raise ValueError("Kayıtlı ham dosya eksik.")
    day = date.fromisoformat(job["day"])
    rejected = data / "runs" / job["run_id"] / "review" / f"{info['request_id']}.json"
    body = read_json(path) if cached else None
    # Doğrulama kuralı düzeltildiyse önceden indirilen yanıtı kotaya dokunmadan kurtar.
    if not cached and rejected.is_file():
        candidate = read_json(rejected)
        try:
            validate(job["provider"], candidate, params, day, day, job["size"], page, job["limit"])
        except ValueError:
            pass
        else:
            body = candidate
    if body is None:
        body = send(job, info, params)
    try:
        total, rows = validate(job["provider"], body, params, day, day, job["size"], page, job["limit"])
    except ValueError:
        # Geçersiz sayfaları ayrı tut. İnceleme için aynı isteği yeniden göndermek gerekmesin.
        if not cached:
            save(rejected, body)
        raise
    meta = {"request_id": info["request_id"], "sha256": digest(body), "count": len(rows),
            "raw_file": path.relative_to(data).as_posix()}
    accessible = min(total, job["limit"] or total)
    expected = min(job["size"], accessible - (page - 1) * job["size"])
    if len(rows) < expected:
        meta["shortfall"] = expected - len(rows)
    if previous and meta != previous:
        raise ValueError("Kayıtlı ham sayfa tutarsız.")
    # Önce ham yanıtı kalıcılaştır. Durum yazılmadan kesinti olursa dosya sonraki açılışta bulunur.
    if not cached:
        save(path, body)
    state["pages"][str(page)] = meta
    return total, rows


# Bir günlük filtre için erişilebilir sayfalardan birini seçer ve örneğe girecek kayıt sayısını belirler.
def sample(data: Path, job: dict, state: dict, seed: str, send: Callable, checkpoint: Callable) -> None:
    total, first = page_data(data, job, state, 1, send)
    available = min(total, job["limit"]) if job["limit"] else total
    pages = (available + job["size"] - 1) // job["size"]
    if "total" in state and total != state["total"]:
        raise ValueError("İlk sayfanın toplamı değişmiş.")
    # Alan yoksa kura henüz yapılmamıştır. Kayıtlı None değeri ise sıfır eşleşme anlamına gelir.
    if "selected_page" not in state:
        choice = draw_page(seed, job["job_id"], pages) if pages else None
        # İkinci istek başarısız olsa bile aynı sayfadan devam edebilmek için kurayı şimdi kaydet.
        state.update(total=total, available=available, page_count=pages, selected_page=choice)
        checkpoint()
    choice = state["selected_page"]
    if choice and choice > 1:
        other_total, rows = page_data(data, job, state, choice, send)
        if other_total != total:
            raise ValueError("Günlük toplam iki sayfa arasında değişti.")
        # Sonraki sayfanın en yeni haberi ilk sayfanın en eski haberinden daha yeni olamaz.
        if published(rows[0]) > published(first[-1]) or rows == first:
            raise ValueError("İkinci yanıt beklenen sırada veya sayfada değil.")
    else:
        rows = first
    # Erişim sınırı sayfanın ortasında bitebilir. Sınırı aşan kayıtlar ham arşivde kalır.
    count = min(len(rows), available - ((choice or 1) - 1) * job["size"])
    state.update(status="done", sampled=count, reason=None)


# Planı kaldığı yerden yürütür ve her sağlayıcının bu oturumda denediği istek sayısını döndürür.
def execute(folder: Path, session, budgets: dict[str, int], clock: Callable = utc_now,
            sleep: Callable = time.sleep, progress: Callable | None = None,
            *, retry_statuses: set[str] | None = None, account_limits: dict | None = None) -> dict:
    data = folder.parents[1]
    plan = read_json(folder / "plan.json")
    path = folder / "state.json"
    states = read_json(path) if path.exists() else {}
    spent, stopped, keys = Counter(), set(), {}
    for provider in budgets:
        keys[provider] = api_key(provider, data.parent)

    # Kura ve iş durumlarını birlikte kaydeder. Sonraki oturum bu dosyadan devam eder.
    def checkpoint() -> None:
        save(path, states)

    # Ağa çıkmadan önce ilgili sağlayıcının yerel bütçesini, anahtarını ve tarih erişimini denetler.
    def send(job: dict, info: dict, params: dict) -> dict:
        provider = job["provider"]
        if spent[provider] >= budgets[provider]:
            raise StopProvider("Yerel istek bütçesi doldu.")
        if not keys[provider]:
            raise StopProvider("V2 API anahtarı eksik.")
        if spent[provider] and provider != "mediastack":
            sleep(1.2)
        day = date.fromisoformat(job["day"])
        try:
            check_window(provider, day, day, clock())
        except ValueError as exc:
            raise OutsideWindow(str(exc)) from None
        # Yanıt alınamayan denemeler de maliyete dahildir.
        log_attempt(data, {**info, "kind": "page", "at": clock().isoformat(),
                           "run_id": plan["run_id"], "job_id": job["job_id"]})
        spent[provider] += 1
        if progress:
            progress(job, info["page"], states, spent[provider])
        return receive(session, provider, params, keys[provider])

    for job in plan["jobs"]:
        provider = job["provider"]
        if provider in stopped or provider not in budgets:
            continue
        state = states.setdefault(job["job_id"], {"status": "pending", "pages": {}})
        # Açık tekrar isteğinde yalnızca başarısız işleri işle. Kayıtlı kura ve ham sayfaları koru.
        if retry_statuses is not None:
            if state["status"] not in FAILED or state["status"] not in retry_statuses:
                continue
        elif not pending(job, state, data):
            continue
        # İlk geçerli yanıtı henüz alınmamış işlerde sonradan öğrenilen hesap sınırı kullanılabilir.
        # Önceden seçilmiş sayfalar, erişim reddi alınmış olsa bile asla değiştirilmez.
        cap = (account_limits or {}).get(provider)
        if cap is not None and job["limit"] is None and "selected_page" not in state:
            if type(cap) is not int or cap < 1:
                raise ValueError("Hesap sonuç sınırı pozitif bir tam sayı olmalı.")
            state.setdefault("effective_limit", cap)
        if "effective_limit" in state:
            job = dict(job, limit=state["effective_limit"])
        try:
            sample(data, job, state, plan["seed"], send, checkpoint)
        except StopProvider as exc:
            state.update(status="paused", reason=str(exc))
            stopped.add(provider)
        # Gün veya sayfa sınırı yalnız bu işi etkiler. Kota ve yetki hataları sağlayıcıyı durdurur.
        except (OutsideWindow, PageLimit) as exc:
            state.update(status="restricted", reason=str(exc))
        except Restricted as exc:
            state.update(status="restricted", reason=str(exc))
            stopped.add(provider)
        except ValueError as exc:
            state.update(status="review", reason=str(exc))
        checkpoint()
        if progress:
            progress(job, None, states, spent[provider])
    export(data)
    return dict(spent)
