"""Çevrimdışı deney ve sağlayıcı karşılaştırmaları."""
import argparse
from collections import Counter, defaultdict
from itertools import combinations
from math import ceil
from pathlib import Path
from urllib.parse import urlsplit

from reporting.exact_matches import analyze_matches
from core.normalizer import FIELDS, match_id
from api.request_calculator import APIS
from core.storage import DATA, attempts, read_json, runs, save, selected, write_csv
from reporting.terms import glossary
from core.terminal_ui import STATUS_NAMES, details, name, results, table

METHOD = ("Günlük rastgele sayfa örneklemesi. Her bağımsız filtre ve UTC günü için önce "
          "en yeni sayfa, ardından gerekirse seçilen tek sayfa alınır. Haberler yakın saatlerde "
          "kümelenebilir. Saatler eşit temsil edilmez ve haberler bağımsız seçilmez. "
          "Mediastack ve NewsAPI sayfaları 100, GNews sayfaları 10 kayıt alır. "
          "Son sayfa eksik olabilir. Hesap sınırları ve değişen toplamlar karşılaştırmayı etkiler.")


# Satırları seçilen alanın değerine göre gruplar ve grup içindeki kayıt sırasını korur.
def group(rows: list[dict], key: str) -> dict:
    result = defaultdict(list)
    for row in rows:
        result[row[key]].append(row)
    return result


# Çalışma planlarını, günlük istekleri, seçili haberleri ve etiketleri eşleştirir.
def observations(data: Path, provider: str | None, run_id: str | None) -> tuple[list, list, dict]:
    events = list(attempts(data))
    # Aynı iş farklı çalışmalarda tekrarlanabilir. Denemeleri çalışma ve iş kimliğiyle birlikte say.
    calls = Counter((r["run_id"], r["job_id"]) for r in events if r["kind"] == "page")
    costs = Counter(r["provider"] for r in events if r["kind"] == "count"
                    and provider in (None, r["provider"]))
    daily, rows, labels = [], [], {}
    combined_path = data / "labels" / "combined.json"
    combined = read_json(combined_path) if combined_path.is_file() else {}
    for plan, states in runs(data):
        if run_id and run_id != plan["run_id"]:
            continue
        for job in plan["jobs"]:
            name = job["provider"]
            if provider and name != provider:
                continue
            if name not in labels:
                path = data / "labels" / f"{name}.json"
                labels[name] = read_json(path) if path.is_file() else {}
            # Sağlayıcı raporunda deneyler, genel raporda sağlayıcılar karşılaştırılır.
            scope = job["experiment"] if provider else name
            state = states.get(job["job_id"], {})
            subset = selected(data, job, state)
            for row in subset:
                # Aynı metnin tüm kopyalarında ortak kararı, yoksa eski sağlayıcı etiketini kullan.
                key = match_id(row)
                label = combined.get(key, labels[name].get(row["text_id"]))
                row.update(scope=scope, educational=label, usable=key is not None, match_id=key,
                           publisher=row["source"] or urlsplit(row["url"] or "").hostname or "—",
                           hour=int(row["published_at"][11:13]))
            rows.extend(subset)
            meta = {k: job[k] for k in ("run_id", "provider", "experiment", "filter", "source_group",
                                        "day", "size", "account_limit", "endpoint_limit", "job_id")}
            daily.append({**meta, "scope": scope, "status": state.get("status", "pending"),
                          "reason": state.get("reason"), "matches": state.get("total"),
                          "available": state.get("available"), "page_count": state.get("page_count"),
                          "effective_limit": state.get("effective_limit", job["limit"]),
                          "shortfall": sum(p.get("shortfall", 0) for p in state.get("pages", {}).values()),
                          "selected_page": state.get("selected_page"),
                          # Ham indirme sayısına seçilmeyen ilk sayfa da dahildir. Örnek sayısı yalnızca seçili haberleri kapsar.
                          "downloaded": sum(p["count"] for p in state.get("pages", {}).values()),
                          # Filtreyi yalnızca kurayla seçilmiş sayfaya uygula. İstek ve indirme geçmişi değişmez.
                          "github_excluded": state.get("sampled", len(subset)) - len(subset)
                          if state.get("status") == "done" else 0,
                          "sampled": len(subset), "requests": calls[job["run_id"], job["job_id"]]})
    return daily, rows, dict(costs)


# Kullanılabilir, etiketli ve olumlu metinlerin benzersiz kimliklerini ayrı kümelerde toplar.
def text_sets(rows: list[dict]) -> tuple[set, set, set]:
    votes = defaultdict(set)
    for row in rows:
        if row["usable"]:
            decisions = votes[row["match_id"]]
            if row["educational"] is not None:
                decisions.add(row["educational"])
    # Sağlayıcılar arası çelişen kararları pozitif veya negatif kabul etme.
    labelled = {k for k, v in votes.items() if len(v) == 1}
    positive = {k for k, v in votes.items() if v == {1}}
    return set(votes), labelled, positive


# Bir kapsamın haber hacmini, metin tekrarlarını, etiket durumunu ve istek maliyetini hesaplar.
def metrics(jobs: list, rows: list) -> dict:
    ids, labelled, positive = text_sets(rows)
    # Eksik işlerin toplamını sıfır varsaymak dönem toplamını ve maliyet tahminlerini düşürür.
    done = all(j["status"] == "done" for j in jobs)
    dates = {(j["run_id"], j["day"]) for j in jobs}
    requests = sum(j["requests"] for j in jobs)
    # Sıfır eşleşme de ancak bir ilk sayfa isteğiyle öğrenilebilir.
    full = sum(max(1, j["page_count"] or 0) for j in jobs)
    valid = sum(r["usable"] for r in rows)
    return {
        "jobs": len(jobs), "completed": sum(j["status"] == "done" for j in jobs),
        "matches": sum(j["matches"] for j in jobs) if done else None,
        "known_matches": sum(j["matches"] or 0 for j in jobs),
        "downloaded": sum(j["downloaded"] for j in jobs), "sampled": len(rows),
        "github_excluded": sum(j.get("github_excluded", 0) for j in jobs),
        "skipped": len(rows) - valid, "unique": len(ids), "duplicates": valid - len(ids),
        "labelled": len(labelled), "unlabelled": len(ids - labelled),
        "educational": len(positive), "negative": len(labelled - positive),
        "publishers": len({r["publisher"] for r in rows} - {"—"}),
        "without_description": sum(not r["description"] for r in rows),
        "requests": requests, "full_requests": full if done else None,
        "sample_30d": ceil(requests * 30 / len(dates)) if done else None,
        "first_page_30d": ceil(len(jobs) * 30 / len(dates)) if done else None,
        "full_30d": ceil(full * 30 / len(dates)) if done else None,
    }


# Deneylerin veya sağlayıcıların ortak ve yalnız kendilerinde bulunan metinlerini karşılaştırır.
def compare(daily: list, rows: list, provider: str | None) -> dict:
    groups, samples = group(daily, "scope"), group(rows, "scope")
    sets = {s: text_sets(samples[s]) for s in sorted(groups)}
    stats, pairs, matrix = [], [], []
    for s, (ids, labels, yes) in sets.items():
        # Bir metnin yalnızca bu kapsamda olup olmadığını diğer tüm kapsamların birleşimiyle denetle.
        others = set().union(*(v[0] for k, v in sets.items() if k != s))
        item = dict(scope=s, **metrics(groups[s], samples[s]), exclusive=len(ids - others),
                    exclusive_educational=len(yes - others))
        if provider in ("newsapi", "gnews"):
            item["suitability_pct"] = round(100 * len(yes) / len(labels), 2) if labels else None
            item["educational_per_request"] = (round(len(yes) / item["requests"], 3)
                                               if labels and item["requests"] else None)
        stats.append(item)
        matrix.append({"scope": s, **{other: len(ids & v[0]) for other, v in sets.items()}})
    for left, right in combinations(sets, 2):
        a, b = sets[left], sets[right]
        pairs.append({"left": left, "right": right, "shared": len(a[0] & b[0]),
                      "shared_labelled": len(a[1] & b[1]), "shared_educational": len(a[2] & b[2])})
    by_run = group(rows, "run_id")
    # Kapsamların benzersiz sayılarını toplamak ortak metinleri birden fazla kez sayar.
    combined = metrics(daily, rows)
    if combined["completed"] == combined["jobs"]:
        for key in ("sample_30d", "first_page_30d", "full_30d"):
            combined[key] = sum(s[key] for s in stats)
    return {"combined": combined, "comparison": stats, "intersections": pairs,
            "overlap": matrix, "status": dict(Counter(j["status"] for j in daily)),
            "pages": dict(Counter(str(j["selected_page"]) for j in daily if j["sampled"])),
            "hours": dict(Counter(str(r["hour"]).zfill(2) for r in rows)),
            "categories": dict(Counter(r["category"] for r in rows if r["category"])),
            "top_publishers": dict(Counter(r["publisher"] for r in rows).most_common(10)),
            "days": {k: sum(j["sampled"] for j in v) for k, v in sorted(group(daily, "day").items())},
            "runs": [dict(run_id=k, **metrics(v, by_run[k])) for k, v in group(daily, "run_id").items()]}


# Haber kategorilerini seçilen sütunlara göre kayıt veya benzersiz metin düzeyinde sayar.
def frequencies(rows: list, key: str, columns: list, unique: bool = False) -> list:
    result = []
    for category, items in sorted(group(rows, "category").items()):
        values = group(items, key)
        result.append({"category": category, **{
            k: len(text_sets(values[k])[0]) if unique else len(values[k]) for k in columns}})
    return result


# Ayrıntılı CSV dosyalarını üretir ve grafikler için kategori dağılımlarını döndürür.
def tables(folder: Path, stats: dict, daily: list, rows: list) -> dict:
    # Veri yoksa yalnızca sütunları önceden tanımlanmış tabloların başlıklarını yazar.
    def table(name: str, values: list, fields: list | None = None) -> None:
        if values or fields:
            write_csv(folder / f"{name}.csv", values, fields)

    table("daily_counts", daily)
    table("experiment_comparison", stats["comparison"])
    table("runs", stats["runs"])
    table("intersections", stats["intersections"])
    if stats["intersections"]:
        table("experiment_overlap", stats["overlap"])
    fields = FIELDS + ["scope", "publisher", "hour", "usable", "educational", "match_id"]
    table("all_news_with_labels", rows, fields)
    table("educational_articles", [r for r in rows if r["educational"] == 1], fields)
    unique = []
    # Her metin için tek satır yazarken görüldüğü bütün deneyleri koru.
    for copies in group(rows, "match_id").values():
        if not copies[0]["usable"]:
            continue
        _, labelled, positives = text_sets(copies)
        decision = int(bool(positives)) if labelled else None
        experiments = sorted({r["provider"] + "/" + r["experiment"] for r in copies})
        unique.append({**copies[0], "educational": decision, "experiments": ", ".join(experiments)})
    for label, name in ((1, "educational"), (None, "unlabelled")):
        table(name + "_unique_texts", [r for r in unique if r["educational"] == label],
              fields + ["experiments"])
    scopes = [s["scope"] for s in stats["comparison"]]
    if "suitability_pct" in stats["comparison"][0]:
        table("suitability", stats["comparison"])
    publishers, hours, categories, daily_categories = [], [], [], {}
    for scope, samples in group(rows, "scope").items():
        for publisher, records in group(samples, "publisher").items():
            ids, labels, yes = text_sets(records)
            publishers.append(dict(scope=scope, publisher=publisher, records=len(records),
                                   unique=len(ids), labelled=len(labels), educational=len(yes)))
        counts = Counter(r["hour"] for r in samples)
        hours.extend(dict(scope=scope, utc_hour=i, records=counts[i]) for i in range(24))
        with_category = [r for r in samples if r["category"]]
        if with_category:
            for cat, items in group(with_category, "category").items():
                categories.append(dict(scope=scope, category=cat, records=len(items),
                                       share_pct=round(100 * len(items) / len(samples), 2)))
            dates = sorted({j["day"] for j in daily if j["scope"] == scope and j["status"] == "done"})
            grid = frequencies(with_category, "day", dates)
            daily_categories[scope] = grid
            table("daily_categories_" + scope, grid)
    table("hours", hours)
    table("publishers", sorted(publishers, key=lambda r: -r["records"]))
    table("category_distribution", categories)
    categorized = [r for r in rows if r["category"]]
    grid = frequencies(categorized, "scope", scopes)
    table("category_frequency_by_experiment", grid)
    table("unique_category_frequency_by_experiment", frequencies(categorized, "scope", scopes, True))
    return {"categories": categories, "grid": grid, "daily_categories": daily_categories}


# Örnek, maliyet, etiket ve zaman dağılımlarını ekran gerektirmeyen PNG grafiklerine dönüştürür.
def charts(folder: Path, stats: dict, daily: list, rows: list, extra: dict) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    folder.mkdir(parents=True, exist_ok=True)
    items = stats["comparison"]
    colors = ["#1e547b", "#098279", "#b15e20", "#745597", "#417b42", "#aa4055", "#5f7286"]

    # Ortak grafik biçimini uygular, PNG dosyasını kaydeder ve belleği serbest bırakır.
    def finish(fig, ax, name: str, title: str) -> None:
        ax.set_title(title, loc="left", pad=14, fontsize=13, fontweight="bold", color="#17324d")
        ax.spines[["right", "top"]].set_visible(False)
        fig.tight_layout()
        fig.savefig(folder / f"{name}.png", dpi=130, bbox_inches="tight")
        plt.close(fig)

    # Değeri bilinen ölçümleri yatay çubuklarla gösterir. Gerçek sıfırları grafikte tutar.
    def bars(name: str, title: str, values: dict) -> None:
        values = {k: v for k, v in values.items() if v is not None}
        if not values:
            return
        fig, ax = plt.subplots(figsize=(9, max(3, 1.4 + len(values) * .48)))
        bars = ax.barh(list(values), list(values.values()), color=colors)
        ax.bar_label(bars, padding=4)
        ax.margins(x=.18)
        ax.invert_yaxis()
        finish(fig, ax, name, title)

    # İlk sütunu satır adı olarak kullanır ve sayısal hücreleri renk yoğunluğuyla gösterir.
    def heat(name: str, title: str, grid: list) -> None:
        if not grid:
            return
        ticks = list(grid[0])
        matrix = [[row[k] for k in ticks[1:]] for row in grid]
        fig, ax = plt.subplots(figsize=(max(8, len(ticks) * .82), max(3, len(grid) * .52 + 1.6)))
        ax.imshow(matrix, cmap="Blues", aspect="auto", vmin=0)
        ax.set_xticks(range(len(ticks) - 1), ticks[1:], rotation=35, ha="right")
        ax.set_yticks(range(len(grid)), [r[ticks[0]] for r in grid])
        threshold = max(map(max, matrix)) * .6
        for y, line in enumerate(matrix):
            for x, n in enumerate(line):
                ax.text(x, y, str(n), ha="center", va="center", color="white" if n > threshold else "#17324d")
        finish(fig, ax, name, title)

    for key, title in (("matches", "Bildirilen eşleşmeler"), ("downloaded", "Ham indirilen haberler"),
                       ("sampled", "Örnekleme giren haberler"), ("unique", "Benzersiz metinler"),
                       ("requests", "Fiilî toplama istekleri"), ("full_30d", "30 gün için tam indirme tahmini"),
                       ("sample_30d", "30 gün için örnekleme tahmini"),
                       ("labelled", "Etiketlenmiş metinler"), ("educational", "Eğitim konusu olabilecek metinler"),
                       ("suitability_pct", "Etiketli metinlerde olumlu karar (%)")):
        if key == "educational" and not stats["combined"]["labelled"]:
            continue
        bars(key, title, {r["scope"]: r.get(key) for r in items})
    if stats["intersections"]:
        heat("overlap", "Deneyler veya sağlayıcılar arasında ortak metinler", stats["overlap"])
    heat("category_distribution", "Örnekteki haberlerin kategorileri", extra["grid"])
    for scope, grid in extra["daily_categories"].items():
        heat("daily_categories_" + scope, f"{scope} · Günlük kategori sayıları", grid)
        bars("category_shares_" + scope, f"{scope} · Kategori payları (%)",
             {r["category"]: r["share_pct"] for r in extra["categories"] if r["scope"] == scope})
    if rows:
        bars("publishers", "En çok haber yayımlayan 15 kaynak",
             dict(Counter(r["publisher"] for r in rows).most_common(15)))
        fig, ax = plt.subplots(figsize=(11, 4))
        bottom = [0] * 24
        for scope, samples in group(rows, "scope").items():
            counts = Counter(r["hour"] for r in samples)
            values = [counts[h] for h in range(24)]
            ax.bar(range(24), values, bottom=bottom, label=scope)
            bottom = [a + b for a, b in zip(bottom, values)]
        ax.set_xticks(range(24))
        ax.legend(loc="upper left", bbox_to_anchor=(1, 1))
        finish(fig, ax, "hours", "Örneklenen haberlerin yayın saati (UTC)")
        bars("selected_pages", "Seçilen sayfa numarası ve iş sayısı",
             {str(k): v for k, v in sorted(Counter(j["selected_page"] for j in daily if j["sampled"]).items())})
    for key, title in (("matches", "Günlük eşleşmeler"), ("sampled", "Günlük örnek sayıları")):
        days = sorted({j["day"] for j in daily})
        fig, ax = plt.subplots(figsize=(11, 4.5))
        for scope, jobs in group(daily, "scope").items():
            by_day = group(jobs, "day")
            # Tamamlanmamış günlerde çizgiyi kes. Sıfır değerini yalnızca ölçülmüş günlerde göster.
            values = [sum(j[key] for j in by_day[d]) if by_day[d] and
                      all(j["status"] == "done" for j in by_day[d]) else None for d in days]
            ax.plot(days, values, marker="o", label=scope)
        ax.tick_params(axis="x", labelrotation=45)
        ax.legend(loc="upper left", bbox_to_anchor=(1, 1))
        finish(fig, ax, "daily_" + key, title + " (UTC)")


# Özet tabloları, dağılımları ve örneklemenin sınırlarını Markdown raporunda bir araya getirir.
def report(stats: dict, daily: list) -> str:
    excluded = stats["combined"]["github_excluded"]
    note = (f" Seçilen sayfalardaki {excluded} GitHub proje kaydı analizden çıkarıldı. "
            "API’nin bildirdiği eşleşmeler, indirme ve istek sayıları filtre öncesine aittir.") if excluded else ""
    lines = ["# Trend Gap Finder", "",
             f"UTC dönemi {min(j['day'] for j in daily)} – {max(j['day'] for j in daily)}. "
             f"Çalışma sayısı {len(stats['runs'])}.",
             "", glossary(), "", "## Örnekleme", "", METHOD + note, "", "## Sonuçlar", "",
             "| Kapsam | Eşleşme | Ham kayıt | Örnek | Benzersiz | Ek kopya | Etiketli | Uygun | Bekleyen etiket | İstek |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for item in [*stats["comparison"], dict(scope="Birleşik", **stats["combined"])]:
        values = [item[k] for k in ("scope", "matches", "downloaded", "sampled", "unique",
                                     "duplicates", "labelled", "educational", "unlabelled", "requests")]
        lines.append("| " + " | ".join("—" if v is None else str(v) for v in values) + " |")
    lines += ["", "Eşleşmeler filtreler ve çalışmalar arasında tekrar içerebilir. Eksik iş varsa "
              "toplam eşleşme bilinmiyor (—). Ham sayı doğrulanarak arşivlenen tüm sayfaları içerir. "
              "Metin sayıları seçilen sayfalardaki boş ve kaldırılmış kayıtları dışarıda bırakır. "
              "Başlık ve açıklama, Unicode ve boşluk temizliğinden sonra birebir karşılaştırılır. "
              "Etiketsiz ve çelişkili kararlar negatif sayılmaz."]
    if stats["intersections"]:
        lines += ["", "## Kesişimler", "",
                  "| Kapsam A | Kapsam B | Ortak metin | Ortak etiketli | Ortak uygun |",
                  "|---|---|---:|---:|---:|"]
        for pair in stats["intersections"]:
            lines.append("| " + " | ".join(map(str, pair.values())) + " |")
    lines += ["", "## Dağılımlar", ""]
    for key, title in (("top_publishers", "İlk 10 yayıncı"), ("categories", "Haber kategorileri"),
                       ("days", "Günlük örnek sayıları"), ("hours", "Yayın saati (UTC)"),
                       ("pages", "Seçilen sayfa ve iş sayısı"), ("status", "İş durumları"),
                       ("count_attempts_all_periods", "Günlükteki tüm dönem sayımı istekleri")):
        if stats[key]:
            lines += [f"**{title}**", "", " · ".join(f"{k} ({v})" for k, v in stats[key].items()), ""]
    lines += ["## İşler ve maliyet", "",
              "İstekler yeniden denemeleri içerir. Dönem sayımları ayrı tutulur. "
              "30 günlük tahminler tamamlanan dönemdeki günlük ortalamaya dayanır. "
              "Tam indirme senaryosu bilinen erişim sınırlarını kullanır.",
              "", "Günlük filtre, durum, seçilen sayfa ve istekler için [günlük tablo](tables/daily_counts.csv), "
              "deney bazında karşılaştırma için [özet](tables/experiment_comparison.csv)."]
    return "\n".join(lines)


# Terminalde geniş Markdown tablosunu haber, metin ve etiket ölçümlerine ayırır.
def console_sections(stats: dict, daily: list, provider: str | None, report_path: Path | None) -> list:
    scope = name(provider) if provider else "Genel"
    dates = [job["day"] for job in daily]
    period = f"{min(dates)} - {max(dates)} UTC"
    titles = {"Haberler": {"matches": "Eşleşme", "downloaded": "Ham", "sampled": "Örnek",
                           "requests": "İstek"},
              "Metinler": {"unique": "Benzersiz", "duplicates": "Tekrar", "skipped": "Atlanan"},
              "Etiketler": {"labelled": "Etiketli", "educational": "Olumlu", "negative": "Olumsuz",
                            "unlabelled": "Bekleyen"}}
    sections = []
    entries = [*stats["comparison"], dict(scope="Birleşik", **stats["combined"])]
    for title, columns in titles.items():
        rows = [[name(item["scope"]), *(item[k] for k in columns)] for item in entries]
        body = table(["Deney" if provider else "Sağlayıcı", *columns.values()], rows, total=True)
        if title == "Haberler":
            body += "\n\n" + details({"Dönem": period, "Çalışma": len(stats["runs"])})
            if report_path:
                body += "\n" + details({"Rapor": report_path})
        sections.append((f"{scope} / {title}", body))

    # Ortak etiket sayıları, her iki kapsamda da etiketlenmiş aynı metinleri gösterir.
    if stats["intersections"]:
        # Konu adları önceki tablolarda yer alır. İkili karşılaştırmalarda Q1 + Q2 gibi kısa adlar kullan.
        short = {r["scope"]: name(r["scope"]).split("  ")[0] for r in entries}
        overlaps = [[f"{short[r['left']]} + {short[r['right']]}", r["shared"],
                     r["shared_labelled"], r["shared_educational"]] for r in stats["intersections"]]
        sections.append(("Kesişimler", table(["Kapsamlar", "Ortak", "Etiketli", "Olumlu"], overlaps)))
    for key, title in (("status", "İş durumları"), ("top_publishers", "İlk 10 yayıncı"),
                       ("categories", "Kategoriler"), ("days", "Günlük örnek"),
                       ("hours", "Yayın saati (UTC)"), ("pages", "Seçilen sayfa"),
                       ("count_attempts_all_periods", "Tüm dönemlerin sayım istekleri")):
        if not stats[key]:
            continue
        values = stats[key].items()
        if key in ("hours", "pages"):
            values = sorted(values, key=lambda pair: int(pair[0]))
        labels = {STATUS_NAMES.get(k, k) if key == "status" else k: v for k, v in values}
        sections.append((title, details(labels)))
    return sections


# Seçilen kapsamı çevrimdışı özetler ve istenirse rapor dosyalarını oluşturur.
def analyze(provider: str | None, detailed: bool = False, data: Path = DATA,
            run_id: str | None = None) -> dict:
    daily, rows, costs = observations(data, provider, run_id)
    if not daily:
        results([("Analiz", "Bu kapsamda V2 çalışması bulunamadı.")])
        return {}
    stats = compare(daily, rows, provider)
    stats["method"] = METHOD
    stats["count_attempts_all_periods"] = costs
    report_path = None
    if detailed:
        summary = report(stats, daily)
        folder = data.parent / "reports" / (provider or "general")
        if run_id:
            folder = folder / run_id
        if provider is None and run_id is None:
            analyze_matches(rows, folder.parent / "exact_matches")
            summary += "\n\n[Deney ve API kesişimleri](../exact_matches/report.md)"
        extra = tables(folder / "tables", stats, daily, rows)
        charts(folder / "figures", stats, daily, rows, extra)
        save(folder / "statistics.json", stats)
        images = [f"![{p.stem}](figures/{p.name})" for p in sorted((folder / "figures").glob("*.png"))]
        report_path = folder / "report.md"
        report_path.write_text("\n\n".join([summary, *images]), encoding="utf-8", newline="\n")
    results(console_sections(stats, daily, provider, report_path))
    return stats


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", choices=list(APIS))
    parser.add_argument("--run-id")
    parser.add_argument("--details", action="store_true")
    args = parser.parse_args()
    analyze(args.provider, args.details, run_id=args.run_id)
