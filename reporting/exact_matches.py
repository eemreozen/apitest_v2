"""Ortak CSV'den deney içi tekrarları ve deneyler ile API'ler arasındaki kesişimleri çıkarır."""
import csv
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

from core.normalizer import clean_text, github_project, match_id, pair
from core.storage import DATA, ROOT, atomic, save, write_csv
from reporting.terms import glossary
from core.terminal_ui import name

INPUT_FILE = DATA / "all_articles.csv"
OUTPUT_DIR = ROOT / "reports" / "exact_matches"
SCOPE_FIELDS = ["scope", "records", "excluded", "unique", "repeated_texts", "extra_copies"]
PAIR_FIELDS = ["left", "right", "left_unique", "right_unique", "shared", "left_only", "right_only", "union"]
TRACE_FIELDS = ["match_id", "occurrences", "provider_count", "experiment_count",
                "occurrences_in_experiment", "run_id", "provider", "experiment", "filter",
                "category", "record_id", "text_id", "clean_title", "clean_description",
                "title", "description", "source", "url", "published_at"]


# Deney adının önüne sağlayıcıyı ekler. Örneğin iki API'nin Q1 kayıtları ayrı kümelerde kalır.
def experiment(row: dict) -> str:
    return f"{row['provider']}/{row['experiment']}"


# İki kez geçen metin sayısı ile ilk kayıt dışındaki kopya sayısı farklı ölçümlerdir.
def counts(scope: str, frequencies: Counter, records: int) -> dict:
    valid = sum(frequencies.values())
    return dict(scope=scope, records=records, excluded=records - valid, unique=len(frequencies),
                repeated_texts=sum(n > 1 for n in frequencies.values()),
                extra_copies=valid - len(frequencies))


# Kesişimde oluşum sayısı yerine benzersiz metin kimliklerini kullanır. Sıfır kesişimler de yazılır.
def intersections(groups: dict[str, Counter]) -> list[dict]:
    rows = []
    for a, b in combinations(sorted(groups), 2):
        left, right = groups[a].keys(), groups[b].keys()
        common = len(left & right)
        rows.append(dict(left=a, right=b, left_unique=len(left), right_unique=len(right),
                         shared=common, left_only=len(left) - common, right_only=len(right) - common,
                         union=len(left) + len(right) - common))
    return rows


# Köşegende benzersiz haber sayılarını, diğer hücrelerde ortak haber sayılarını gösterir.
def matrix(groups: dict[str, Counter]) -> list[dict]:
    scopes = sorted(groups)
    return [{"scope": left, **{right: len(groups[left].keys() & groups[right].keys())
                              for right in scopes}} for left in scopes]


# Her ortak haberin hangi deneylerde ve hangi özgün kayıtlarda bulunduğunu izlenebilir kılar.
def matched_records(copies: dict[str, list[dict]]) -> list[dict]:
    result = []
    for key, rows in sorted(copies.items()):
        if len(rows) < 2:
            continue
        experiments = Counter(experiment(r) for r in rows)
        providers = {r["provider"] for r in rows}
        cleaned = {"clean_" + k: clean_text(v) for k, v in pair(rows[0]).items()}
        for row in sorted(rows, key=lambda r: (experiment(r), r["record_id"])):
            result.append({**{k: row.get(k) for k in TRACE_FIELDS}, **cleaned, "match_id": key,
                           "occurrences": len(rows), "provider_count": len(providers),
                           "experiment_count": len(experiments),
                           "occurrences_in_experiment": experiments[experiment(row)]})
    return result


# Tek geçişte sağlayıcı, deney ve haberin özgün kategorisi için ayrı sayaçlar kurar.
def calculate(rows: list[dict]) -> tuple[dict, dict, dict]:
    # Önceden oluşturulmuş bir CSV ile çalışırken de aynı kaynak kuralını uygula.
    rows = [row for row in rows if not github_project(row.get("url"))]
    groups = {level: defaultdict(Counter) for level in ("provider", "experiment", "category")}
    totals = {level: Counter() for level in groups}
    copies = defaultdict(list)
    changed = 0
    for row in rows:
        key = match_id(row)
        scopes = {"provider": row["provider"], "experiment": experiment(row)}
        if row.get("category"):
            scopes["category"] = f"{row['provider']}/{row['category']}"
        for level, scope in scopes.items():
            totals[level][scope] += 1
            counter = groups[level][scope]
            if key:
                counter[key] += 1
        if key:
            copies[key].append(row)
            changed += any(clean_text(v) != (row.get(k) or "") for k, v in pair(row).items())

    summary = {level: [counts(k, values[k], totals[level][k]) for k in sorted(values)]
               for level, values in groups.items()}
    summary["combined"] = counts("all", Counter({k: len(v) for k, v in copies.items()}), len(rows))
    days = [row["day"] for row in rows if row.get("day")]
    if days:
        summary["period"] = [min(days), max(days)]
    # Her aşamada yalnızca önceki aşamada kalmış benzersiz haberleri birleştir.
    # Böylece üç deneyde tekrarlanan metinlerin ikili kesişimleri fazladan sayılmaz.
    within = sum(r["extra_copies"] for r in summary["experiment"])
    per_api = sum(r["extra_copies"] for r in summary["provider"])
    summary["extra_copies_by_stage"] = {
        "within_experiment": within, "between_experiments": per_api - within,
        "between_providers": summary["combined"]["extra_copies"] - per_api,
    }
    summary["cleaned_records"] = changed
    summary["provider_intersections"] = intersections(groups["provider"])
    pairs = intersections(groups["experiment"])
    summary["within_provider"] = [r for r in pairs if r["left"].split("/")[0] == r["right"].split("/")[0]]
    summary["across_providers"] = [r for r in pairs if r["left"].split("/")[0] != r["right"].split("/")[0]]
    summary["category_intersections"] = intersections(groups["category"])
    # Üç API'de bulunan bir haber, üç ikili kesişime girse de birleşik sonuçta bir kez sayılır.
    memberships = Counter(tuple(sorted({r["provider"] for r in items})) for items in copies.values())
    summary["shared_by_multiple"] = sum(n for members, n in memberships.items() if len(members) > 1)
    providers = tuple(sorted(groups["provider"]))
    summary["shared_by_all"] = memberships[providers] if len(providers) > 1 else None
    summary["membership"] = [{"providers": " + ".join(k), "unique": v} for k, v in sorted(memberships.items())]
    return summary, groups, copies


# Deney kimliklerini raporda okunabilen kısa adlara çevirir.
def display(scope: str) -> str:
    return " / ".join(name(part) for part in scope.split("/"))


# Sayım yöntemi ve en önemli sonuçları, yeniden üretilebilen Türkçe bir raporda toplar.
def report(summary: dict) -> str:
    total = summary["combined"]
    stages = summary["extra_copies_by_stage"]
    lines = ["# Birebir haber karşılaştırması", ""]
    if "period" in summary:
        lines += [" – ".join(summary["period"]) + " UTC", ""]
    lines += [glossary(matches_only=True), "", "## Özet", "",
             f"{total['records']} kayıt içinde **{total['unique']} benzersiz haber**, "
             f"{total['extra_copies']} ek kopya ve {total['excluded']} kapsam dışı kayıt var.",
             "", f"{total['repeated_texts']} farklı haber birden çok kez görüldü. Ek kopyaların "
             f"{stages['within_experiment']} tanesi aynı deney içinde, "
             f"{stages['between_experiments']} tanesi aynı API’nin farklı deneylerinde, "
             f"{stages['between_providers']} tanesi farklı API’ler birleştirilirken ortaya çıktı.",
             "", "Başlık ve açıklama ayrı ayrı temizlenir. Unicode NFC, görünmez boşlukların "
             "temizlenmesi, uç boşlukların kırpılması ve boşluk dizilerinin tek boşluğa indirilmesi "
             "sonrasında iki alan da birebir aynı olmalıdır. Harf büyüklüğü ve noktalama korunur. "
             "Boş veya kaldırılmış metinler dışarıda kalır. Yalnızca örneğe giren haberler karşılaştırılır. "
             "Kesişimler sağlayıcıların tüm yayın arşivlerine genellenemez.",
             "", "## API bazında sonuçlar", "",
             "| API | Kayıt | Benzersiz | Tekrarlanan metin | Ek kopya |",
             "|---|---:|---:|---:|---:|"]
    for row in summary["provider"]:
        lines.append(f"| {name(row['scope'])} | {row['records']} | {row['unique']} | "
                     f"{row['repeated_texts']} | {row['extra_copies']} |")
    if summary["provider_intersections"]:
        lines.extend(["", "## API kesişimleri", "",
                      "| API A | API B | Ortak haber | Yalnız A | Yalnız B | Birleşim |",
                      "|---|---|---:|---:|---:|---:|"])
        for r in summary["provider_intersections"]:
            lines.append(f"| {name(r['left'])} | {name(r['right'])} | {r['shared']} | "
                         f"{r['left_only']} | {r['right_only']} | {r['union']} |")
        lines += ["", f"En az iki API'de {summary['shared_by_multiple']}, "
                  f"tüm API'lerde {summary['shared_by_all']} ortak haber var."]
    lines.extend(["", "## Deney içindeki tekrarlar", "",
                  "| Deney | Kayıt | Benzersiz | Tekrarlanan metin | Ek kopya |",
                  "|---|---:|---:|---:|---:|"])
    for row in summary["experiment"]:
        lines.append(f"| {display(row['scope'])} | {row['records']} | {row['unique']} | "
                     f"{row['repeated_texts']} | {row['extra_copies']} |")
    for key, title in [("within_provider", "Aynı API’nin deneyleri"), ("across_providers", "Farklı API’lerin deneyleri")]:
        lines.extend(["", f"## {title}", "", f"[Sıfırlar dahil tüm çiftler]({key}.csv)", ""])
        common = [r for r in summary[key] if r["shared"]]
        if common:
            lines.extend(["| Deney A | Deney B | Ortak haber |", "|---|---|---:|"])
            for r in sorted(common, key=lambda r: -r["shared"]):
                lines.append(f"| {display(r['left'])} | {display(r['right'])} | {r['shared']} |")
        else:
            lines.append("Ortak haber bulunmadı.")
    lines += ["", "Bir metin birden fazla deney çiftinde görülebilir. API toplamları kendi "
              "kapsamlarında yeniden tekilleştirilir.", "",
              "[Deney matrisi](experiment_matrix.csv) · [Eşleşen kayıtlar](matched_records.csv) · "
              "[Kategori kesişimleri](category_intersections.csv)"]
    return "\n".join(lines) + "\n"


# Dosyaları baştan yazar. Aynı girdiyi yeniden işlemek raporlara kayıt eklemez.
def analyze_matches(rows: list[dict], folder: Path) -> dict:
    summary, groups, copies = calculate(rows)
    for level, values in groups.items():
        write_csv(folder / f"{level}_summary.csv", summary[level], SCOPE_FIELDS)
        write_csv(folder / f"{level}_matrix.csv", matrix(values), ["scope", *sorted(values)])
    for key in ("provider_intersections", "within_provider", "across_providers", "category_intersections"):
        write_csv(folder / f"{key}.csv", summary[key], PAIR_FIELDS)
    write_csv(folder / "membership.csv", summary["membership"], ["providers", "unique"])
    write_csv(folder / "matched_records.csv", matched_records(copies), TRACE_FIELDS)
    save(folder / "summary.json", summary)
    with atomic(folder / "report.md") as stream:
        stream.write(report(summary))
    return summary


# Ortak CSV'yi salt okunur açar. API anahtarı, ağ bağlantısı veya etiket dosyası gerekmez.
def main() -> None:
    with INPUT_FILE.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        required = {"record_id", "provider", "experiment", "title", "description"}
        if not required.issubset(reader.fieldnames or []):
            raise SystemExit("Girdi dosyasında ortak haber sütunları eksik.")
        rows = list(reader)
    if not rows:
        raise SystemExit("Karşılaştırılacak kayıt bulunamadı.")
    summary = analyze_matches(rows, OUTPUT_DIR)
    total = summary["combined"]
    print(f"{total['records']} kayıt | {total['unique']} benzersiz | {total['extra_copies']} ek kopya")
    for item in summary["provider_intersections"]:
        print(f"{name(item['left'])} + {name(item['right'])}    {item['shared']} ortak haber")
    print(OUTPUT_DIR / "report.md")


if __name__ == "__main__":
    main()
