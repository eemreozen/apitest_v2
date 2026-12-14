"""Trend Gap Finder V2. Tek seçimle haber toplamayı başlatır."""
import argparse
from collections import Counter
from pathlib import Path

import requests

from api.collection import FAILED, RETRYABLE, create_run, execute, make_plan
from api.request_calculator import APIS, api_key, check_window, period, selected_queries, utc_now
from core.storage import DATA, read_json, runs
from core.terminal_ui import STATUS_NAMES, name, note, progress_line, screen

# Haber toplama ayarları. None olan bitiş tarihi UTC bugünden iki gün öncesidir.
DAYS = 14
END_DATE = None                 # Örnek "2026-12-12"
FILTERS = {}                    # Örnek {"gnews": [1, 5]}. Boşsa tüm deneyler.
REQUEST_BUDGETS = {}            # Örnek {"gnews": 90}. Boşsa iş başına en çok iki istek.
ACCOUNT_LIMITS = {"newsapi": 100}  # Mevcut hesapta 2. sayfa HTTP 426 ile reddedildi.
NEW_RUN = False                 # True aynı dönem için de yeni kura ve yeni istekler başlatır.


# Tek seçimde bir veya birkaç sağlayıcıyı başlatır. Aynı numara iki kez girilse de bir kez çalışır.
def choose() -> list[str]:
    providers = list(APIS)
    if (set(FILTERS) | set(REQUEST_BUDGETS) | set(ACCOUNT_LIMITS)) - APIS.keys():
        raise SystemExit("Toplama ayarlarında tanınmayan API adı var.")
    error = ""
    while True:
        screen("Trend Gap Finder / Haber toplama")
        for i, provider in enumerate(providers, 1):
            cap = REQUEST_BUDGETS.get(provider)
            suffix = f"    En fazla {cap} istek" if cap is not None else ""
            note(f"  [{i}]  {name(provider)}{suffix}")
        print()
        note("  [t]  Tümü     [q]  Çıkış")
        note(f"{DAYS} gün    Seçimle birlikte toplama başlar ve API kotası kullanılabilir.")
        if error:
            note(error)
        raw = input("API seçin (ör. 1 veya 1,3) > ").strip().lower()
        if raw == "q":
            return []
        if raw == "t":
            return providers
        choices = set(raw.replace(",", " ").split())
        if choices and choices <= {str(i) for i in range(1, len(providers) + 1)}:
            return [p for i, p in enumerate(providers, 1) if str(i) in choices]
        error = "Listeden geçerli bir API numarası seçin."


# Otomatik tarih ilerlese de yarım kalan planın özgün günlerini ve kurasını korur.
def prepare(provider: str, data: Path) -> tuple[dict, Path]:
    start, end = period(DAYS, END_DATE)
    filters = selected_queries(provider, start, end, FILTERS)
    if not NEW_RUN:
        for plan, states in reversed(list(runs(data))):
            jobs = [j for j in plan["jobs"] if j["provider"] == provider]
            if {j["filter"] for j in jobs} != {f.name for f in filters}:
                continue
            same_dates = plan["start"] == str(start) and plan["end"] == str(end)
            unfinished = any(states.get(j["job_id"], {}).get("status", "pending") in RETRYABLE
                             for j in jobs)
            if same_dates or (unfinished and END_DATE is None and len(jobs) == DAYS * len(filters)):
                return plan, data / "runs" / plan["run_id"]
    check_window(provider, start, end, utc_now())
    plan = make_plan(filters, start, end, caps=ACCOUNT_LIMITS)
    return plan, create_run(plan, data)


# İlerlemeyi günlük filtre işleri üzerinden ölçer. İstek sayısı seçilen sayfaya göre değişir.
def collect(provider: str, session, data: Path, retry: Path | None = None) -> None:
    if not api_key(provider, data.parent):
        raise ValueError(f".env dosyasında {provider.upper()}_API_KEY eksik.")
    budget = REQUEST_BUDGETS.get(provider)
    if budget is not None and (type(budget) is not int or budget < 0):
        raise ValueError("İstek bütçesi sıfır veya pozitif bir tam sayı olmalı.")
    if retry is None:
        plan, folder = prepare(provider, data)
    else:
        folder = retry
        plan = read_json(folder / "plan.json")
    jobs = [j for j in plan["jobs"] if j["provider"] == provider]
    path = folder / "state.json"
    previous = read_json(path) if path.exists() else {}
    statuses = FAILED if retry else RETRYABLE
    active = [j for j in jobs if previous.get(j["job_id"], {}).get("status", "pending") in statuses]
    maximum = 0
    for job in active:
        state = previous.get(job["job_id"], {})
        cap = state.get("effective_limit") or job["limit"] or ACCOUNT_LIMITS.get(provider)
        maximum += 1 if state.get("selected_page") or (cap and cap <= job["size"]) else 2
    limit = maximum if budget is None else min(maximum, budget)
    note(f"{plan['start']} - {plan['end']} UTC    {len(active)} iş    En fazla {limit} istek")

    # Sayfa gönderilirken ve iş diske kaydedildiğinde aynı satırı günceller.
    def update(job: dict, page: int | None, states: dict, attempts: int) -> None:
        done = sum(states.get(j["job_id"], {}).get("status") == "done" for j in jobs)
        current = f"Sayfa {page}" if page else STATUS_NAMES[states[job["job_id"]]["status"]]
        progress_line(f"{done * 100 // len(jobs):3}%  {done}/{len(jobs)} iş  {attempts} istek  "
                      f"{job['day']}  {name(job['filter'])}  {current}")

    spent = execute(folder, session, {provider: limit}, progress=update,
                    retry_statuses=FAILED if retry else None, account_limits=ACCOUNT_LIMITS)
    states = read_json(folder / "state.json")
    selected = [states.get(j["job_id"], {}) for j in jobs]
    counts = Counter(s.get("status", "pending") for s in selected)
    sampled = sum(s.get("sampled", 0) for s in selected if s.get("status") == "done")
    print()
    note("    ".join(f"{label} {counts[k]}" for k, label in STATUS_NAMES.items() if counts[k]))
    note(f"{sampled} haber    Bu oturumda {spent.get(provider, 0)} istek    {plan['run_id']}")
    short = [p for s in selected for p in s.get("pages", {}).values() if p.get("shortfall")]
    if short:
        note(f"{len(short)} sayfada beklenenden toplam {sum(p['shortfall'] for p in short)} az haber döndü.")
    if not retry and any(counts[k] for k in ("review", "restricted")):
        note(f"Sorun giderildikten sonra tekrar denemek için python main.py --retry-failed {plan['run_id']}")
    for reason in sorted({s.get("reason") for s in selected} - {None}):
        note(reason)


# Mevcut çalışmayı kimliğiyle seçer. Bu seçenek yeni bir çalışma başlatamaz.
def retry_run(run_id: str) -> None:
    folder = DATA / "runs" / run_id
    if folder.name != run_id or run_id in (".", "..") or not (folder / "state.json").is_file():
        raise SystemExit("Geçerli bir çalışma kimliği girin.")
    plan = read_json(folder / "plan.json")
    if plan["run_id"] != run_id:
        raise SystemExit("Plan ve çalışma kimliği uyuşmuyor.")
    with requests.Session() as session:
        for provider in dict.fromkeys(j["provider"] for j in plan["jobs"]):
            note(f"{name(provider)} / Başarısız işleri yeniden dene")
            collect(provider, session, DATA, retry=folder)


# Bir sağlayıcı durduğunda seçilen diğer sağlayıcıları çalıştırmaya devam eder.
def main() -> None:
    providers = choose()
    if not providers:
        return
    screen("Haber toplama")
    with requests.Session() as session:
        for i, provider in enumerate(providers, 1):
            print(f"\n[{i}/{len(providers)}] {name(provider)}")
            try:
                collect(provider, session, DATA)
            except (OSError, ValueError) as exc:
                note(f"Durduruldu. {exc}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--retry-failed", metavar="RUN_ID", help="Yalnızca seçilen çalışmanın hatalarını dene")
    args = parser.parse_args()
    try:
        if args.retry_failed:
            retry_run(args.retry_failed)
        else:
            main()
    except (EOFError, KeyboardInterrupt):
        print("\nDurduruldu.")
    except (ValueError, OSError) as exc:
        raise SystemExit(str(exc)) from None
