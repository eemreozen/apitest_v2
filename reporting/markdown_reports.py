"""Üç sağlayıcı raporunu ve genel karşılaştırmayı aynı veri anından üretir."""
from collections import Counter
from datetime import datetime, timezone
from itertools import combinations
from math import ceil
from pathlib import Path
from urllib.parse import urlsplit

from reporting.analysis import group, metrics, observations, text_sets
from core.storage import DATA, atomic, runs
from reporting.terms import glossary
from core.terminal_ui import name

FILES = {"mediastack": "mediastack_api.md", "gnews": "gnew_api.md",
         "newsapi": "news_api.md", "general": "genel.md"}
TITLES = {"mediastack": "Mediastack API", "gnews": "GNews API",
          "newsapi": "NewsAPI", "general": "Üç API’nin karşılaştırması"}
ENDPOINTS = {
    "mediastack": ("Haberler", "pagination.total", "data", "https://docs.apilayer.com/mediastack/docs/api-features"),
    "gnews": ("Anahtar kelime araması", "totalArticles", "articles", "https://docs.gnews.io/endpoints/search-endpoint"),
    "newsapi": ("Geçmiş haberlerde arama", "totalResults", "articles", "https://newsapi.org/docs/endpoints/everything"),
}


# Türkçe sayı ve yüzde biçimi kullanır. Payda yoksa oranı sıfır gibi göstermez.
def fmt(value):
    return f"{value:,}".replace(",", ".") if isinstance(value, int) else str(value)


# Eğitim uygunluğu için yalnız değerlendirilmiş metinleri paydaya alır.
def pct(n, d):
    return f"%{100*n/d:.2f}".replace(".", ",") if d else "—"


# Başlık veya yayıncı içindeki ayraçların Markdown tablosunu bozmasını önler.
def safe(value):
    return (" ".join(str(value).split()).replace("\\", "\\\\").replace("|", "\\|")
            .replace("[", "\\[").replace("]", "\\]").replace("<", "&lt;").replace(">", "&gt;"))


# İlk sütunu sola, sayısal sütunları sağa hizalar.
def table(headers, values, left=1):
    lines = [headers, [":---"] * left + ["---:"] * (len(headers)-left)]
    for row in values:
        if len(row) != len(headers):
            raise ValueError(f"Tablo sütunları uyuşmuyor: {headers}")
        lines.append(row)
    return "\n".join("| " + " | ".join(map(fmt, row)) + " |" for row in lines)


# Her deney için ham sayfa, seçilen kayıt ve ortak metin sayılarını birbirinden ayırır.
def breakdown(jobs, rows, field):
    by_row = group(rows, field)
    return {key: (items, by_row[key], metrics(items, by_row[key]))
            for key, items in group(jobs, field).items()}


# Sorgu etiketlerinin tam adını ve günlük tablolardaki kısa biçimini üretir.
def title(key, short=False):
    label = " ".join(name(key).split())
    if short and key.startswith("q"):
        return label.split()[0]
    return {"Sources+News 1": "S1", "Sources+News 2": "S2",
            "Sources + News": "Sources"}.get(label, label) if short else label


# Gerçek arşiv planındaki uç noktayı ve ilk sayfa sonucunu anahtar göstermeden özetler.
def endpoints(providers, plans):
    sections = []
    for provider in providers:
        job = plans[provider][0]
        kind, total, items, link = ENDPOINTS[provider]
        url = urlsplit(job["endpoint"])
        sections.extend([f"### `GET {url.path}` — {kind}",
                         f"[{name(provider)}]({link}) için istek adresi `{job['endpoint']}`. "
                         f"İlk yanıttaki `{total}` eşleşme sayısını, her yanıtın `{items}` alanı o sayfadaki haberleri verir. "
                         f"Sayfa başına en fazla **{job['size']}** kayıt istendi."])
    return sections


# Kullanılan parametreleri arşivdeki plandan seçer. Kimlik doğrulama alanlarını rapora taşımaz.
def settings(p, plans):
    params = plans[p][0]["params"]
    fields = ("languages", "limit", "sort", "lang", "max", "in", "nullable", "sortby",
              "language", "pageSize", "searchIn", "excludeDomains", "sortBy")
    return ", ".join(f"`{k}={params[k]}`" for k in fields if k in params)


COUNT_ORDER = "**API’nin bildirdiği / indirilen / analize giren**"


# Haber sayılarının sırasını günlük ve dönemlik tablolarda aynı tutar.
def counts(matches, downloaded, sampled):
    return "/".join(fmt(n) if n is not None else "—" for n in (matches, downloaded, sampled))


# Birden fazla filtre aynı güne denk geldiğinde her aşamayı kendi içinde toplar.
def job_counts(jobs):
    if not jobs:
        return "—"
    known = [j["matches"] for j in jobs if j["matches"] is not None]
    return counts(sum(known) if known else None, sum(j["downloaded"] for j in jobs),
                  sum(j["sampled"] for j in jobs))


# Sıfır eşleşmeli günlerle erişim hatası olan günleri farklı işaretler.
def daily_table(parts):
    daily = {k: group(jobs, "day") for k, (jobs, _, _) in parts.items()}
    values = []
    for day in sorted(set().union(*daily.values())):
        row, day_jobs = [day], []
        for days in daily.values():
            items = days[day]
            day_jobs.extend(items)
            missing = any(j["status"] != "done" for j in items)
            row.append(job_counts(items) + ("†" if missing else ""))
        values.append([*row, job_counts(day_jobs)])
    batches = [jobs for jobs, _, _ in parts.values()]
    values.append(["**Toplam**", *map(job_counts, batches),
                   job_counts([j for jobs in batches for j in jobs])])
    return table(["UTC günü", *[title(k, True) for k in parts], "Toplam"], values)


# Tüm kapsamlar aynı haber hacmi tanımlarını kullanır.
def volume(parts, details=False):
    headers = ["Kapsam", "Biten / planlanan iş", "İstek", "Haber sayıları", "Benzersiz"]
    if details:
        headers.extend(["Yayıncı", "Açıklamasız", "Örnek alınan gün", "Benzersiz / istek"])
    values = []
    for k, (_, items, s) in parts.items():
        row = [title(k), f"{s['completed']}/{s['jobs']}", s["requests"],
               counts(s["known_matches"], s["downloaded"], s["sampled"]), s["unique"]]
        if details:
            row.extend([s["publishers"], s["without_description"], len({r["day"] for r in items}),
                        f"{s['unique']/s['requests']:.2f}".replace(".", ",") if s["requests"] else "—"])
        values.append(row)
    return f"“Haber sayıları” sütununda sırasıyla {COUNT_ORDER} kayıt sayıları yer alır.\n\n" + table(headers, values)


# Her veri kaynağının gerçekten yürütülen deneylerini iki yöntem bölümünde açıklar.
def design(p, jobs, rows, plans):
    sections = []
    if p == "general":
        sections.extend(["## 2. Kategori ve yayıncı filtreleri — Mediastack",
                         "All bütün kategorileri, Technology teknoloji akışını kapsar. Sources + News aynı yayıncı listesini iki gruba böler.",
                         volume(breakdown([j for j in jobs if j["provider"] == "mediastack"],
                                          [r for r in rows if r["provider"] == "mediastack"], "filter")),
                         "## 3. Anahtar kelime araması — GNews ve NewsAPI",
                         "Her satır aynı konu grubunu iki API’de karşılaştırır. Son sütun yalnız o sorgunun iki örneğinde de bulunan metinleri sayar."])
        by_api = group(rows, "provider")
        a, b = [group(by_api[k], "experiment") for k in ("gnews", "newsapi")]
        values = []
        for k in sorted({j["experiment"] for j in jobs if j["provider"] in ("gnews", "newsapi")}):
            x, y = text_sets(a[k])[0], text_sets(b[k])[0]
            values.append([title(k), len(x), len(y), len(x & y)])
        sections.append(table(["Konu", "GNews benzersiz", "NewsAPI benzersiz", "Ortak"], values))
    elif p == "mediastack":
        filters = breakdown(jobs, rows, "filter")
        sources = [j for j in plans[p] if j["params"].get("sources")]
        codes = {j["filter"]: j["params"]["sources"].split(",") for j in sources}
        sections.extend(["## 2. Yaklaşım A — Doğrudan haber toplama (`/news`)",
                         settings(p, plans),
                         "All için kategori alanı boş bırakıldı. Technology için `categories=technology` kullanıldı. "
                         "Her gün `date` değişti. Seçilen sayfanın başlangıç kaydı `offset` ile belirlendi.",
                         "## 3. Yaklaşım B — Yayıncı listesiyle haber toplama",
                         "### 3.1. Kaynak seçimi",
                         f"Bu dönem `/sources` çağrısı yapılmadı. Hazır listedeki **{len(set().union(*codes.values()))} yayıncı kodu** iki bağımsız filtreye ayrıldı.",
                         table(["Grup", "Yayıncı kodları", "Sayı"], [[title(k, True), ", ".join(v), len(v)] for k,v in codes.items()], 2),
                         "### 3.2. Yayıncı filtrelerinin sonuçları (`/news`)",
                         volume({k:v for k,v in filters.items() if k in codes}),
                         "S1 ve S2, dağılım ve tekrar tablolarında tek bir Sources + News deneyi olarak birleştirildi."])
    else:
        path = urlsplit(plans[p][0]["endpoint"]).path
        queries = {j["experiment"]: j["params"]["q"] for j in plans[p]}
        sections.extend([f"## 2. Arama kapsamı ve sayfa seçimi (`{path}`)",
                         "### 2.1. Ortak sorgu parametreleri", settings(p, plans),
                         "Başlık ve açıklama alanlarında İngilizce arama yapıldı. Her sorgu için `from` ve `to` aynı UTC gününü kapsadı. "
                         + ("NewsAPI aramasında pypi.org dışarıda bırakıldı." if p == "newsapi" else "Ülke filtresi kullanılmadı."),
                         "### 2.2. Sayfa seçiminin sonuçları",
                         "Bu çalışma geçmiş haberlerin günlük aramasını kapsıyor. Manşet ve yayıncı keşfi için ayrı veri toplanmadı.",
                         table(["Sonuç", "İş sayısı"], [
                             ["İlk sayfadan örnek alındı", sum(j["selected_page"] == 1 and j["sampled"] > 0 for j in jobs)],
                             ["Sonraki sayfalardan örnek alındı", sum((j["selected_page"] or 0) > 1 and j["sampled"] > 0 for j in jobs)],
                             ["Tamamlandı, örnek boş", sum(j["status"] == "done" and not j["sampled"] for j in jobs)],
                             ["Tamamlanamadı", sum(j["status"] != "done" for j in jobs)]]),
                         f"## 3. Anahtar kelimeyle haber toplama (`{path}`)",
                         table(["Deney", "Arama ifadesi (`q`)", "Karakter"], [[title(k), f"`{safe(v)}`",len(v)] for k,v in queries.items()], 2)])
    return sections



# Günlük sayıları tek tabloda, sayfa ve saat dağılımlarını kendi birimleriyle gösterir.
def distribution(p, jobs, rows, parts):
    hh = Counter(r["hour"] for r in rows)
    pages = Counter(j["selected_page"] for j in jobs if j["sampled"])
    publishers = group(rows, "publisher")
    comparison = volume(parts, details=p in ("gnews", "newsapi"))
    result = ["## 4. Haber hacmi ve dağılımı", "### 4.1. Yaklaşımların karşılaştırılması",
              comparison,
              "### 4.2. Günlük haber sayıları",
              f"Her hücrede sırasıyla {COUNT_ORDER} kayıt sayıları gösterilir.",
              daily_table(parts)]
    if any(j["status"] != "done" for j in jobs):
        result.append("† En az bir iş tamamlanamadı. Bilinen eşleşmeler ve indirilen kayıtlar toplama dahil. "
                      "Erişilemeyen sayfadan analize kayıt eklenmedi.")
    if p == "mediastack":
        cats = group(rows, "category")
        by_day = group(parts["all"][1], "day")
        keys = sorted(cats, key=lambda key: -len(cats[key]))
        result.extend(["#### All deneyinde günlük kategori frekansları",
                       table(["UTC günü", *keys, "Toplam"], [[day, *[counts[key] for key in keys], len(by_day[day])]
                             for day in sorted({j["day"] for j in jobs})
                             for counts in [Counter(r["category"] for r in by_day[day])]])])
    result.extend(["### 4.3. Yayıncı dağılımı",
                   "En çok kayıt sağlayan 10 yayıncı, kayıtlardaki adlarıyla sayıldı. Adı eksik olan yayıncılar için bağlantının alan adı kullanıldı.",
                   table(["Yayıncı", "Örnek", "Benzersiz", "Etiketli", "Uygun"],
                         [[safe(k),len(items),*map(len, text_sets(items))]
                          for k,items in sorted(publishers.items(), key=lambda item: -len(item[1]))[:10]]),
                   "### 4.4. Seçilen sayfalar ve yayın saatleri",
                   "İçinde haber bulunan seçili sayfalar, sayfa numarasına göre sayıldı.",
                   table(["Sayfa", *sorted(pages)], [["İş", *[pages[k] for k in sorted(pages)]]])
                   if pages else "Örnek alınan sayfa yok.",
                   table(["Yayın saati (UTC)", *[f"{h:02d}.00–{h+3:02d}.59" for h in range(0,24,4)]],
                         [["Kayıt", *[sum(hh[i] for i in range(h,h+4)) for h in range(0,24,4)]]])])
    return result


# Çapraz tabloda tüm çiftler bulunur. Yalnız o gruba ait haberler diğer grupların birleşiminden çıkarılır.
def overlaps(parts, unique, labelled, total, general):
    repeat, pairs = [], []
    for key, (_, items, s) in parts.items():
        counts = Counter(r["match_id"] for r in items if r["usable"])
        repeat.append([title(key), s["sampled"],s["unique"],sum(v>1 for v in counts.values()),
                       s["duplicates"],len(unique[key])])
    for a,b in combinations(parts,2):
        x,y = labelled[a], labelled[b]
        pairs.append([title(a,True),title(b,True),len(x[0]&y[0]),len(x[1]&y[1]),len(x[2]&y[2])])
    internal = sum(s["duplicates"] for _,_,s in parts.values())
    unit = "API" if general else "deney"
    result = ["## 5. Tekrar analizi", f"### 5.1. {unit.capitalize() if not general else unit} içi tekrarlar",
              table(["Kapsam", "Örnek", "Benzersiz", "Tekrarlanan metin", "Ek kopya", "Yalnız burada"],repeat),
              f"**{fmt(total['duplicates'])} ek kopyanın** {fmt(internal)} tanesi {unit} içinde, "
              f"{fmt(total['duplicates']-internal)} tanesi {unit} kapsamları birleştirilirken ortaya çıktı.",
              "### 5.2. " + ("API’ler" if general else "Deneyler") + " arası kesişim",
              table(["A", "B", "Ortak", "Ortak etiketli", "Ortak uygun"], pairs, 2),
              "Bir haber üç grupta görünürse üç ikili kesişime de girer."]
    if general:
        triple = set.intersection(*(v[0] for v in labelled.values()))
        result.append((f"Üç API’nin tamamında **{len(triple)}** ortak metin var. " if triple else
                       "Üç API’nin tamamında ortak bir metin bulunmadı. ") +
                      "[Deney çiftleri ve ayrıntılı kesişimler](exact_matches/report.md)")
    return result


# Yalnızca kaydedilmiş olumlu kararlardan, mümkün olduğunca farklı haberler seçer.
def examples(parts):
    used, values = set(), []
    for key, (_, items, _) in parts.items():
        candidates = [r for r in items if r["educational"] == 1 and r["match_id"] not in used
                      and r["title"] and urlsplit(r["url"] or "").scheme in ("https","http")]
        if candidates:
            row = min(candidates, key=lambda r: (not r["description"], abs(len(r["title"])-72), r["match_id"]))
            used.add(row["match_id"])
            url = row["url"].replace("|","%7C").replace(">","%3E").replace("<","%3C")
            values.append([title(key),row["published_at"][:10],safe(row["publisher"]),f"[{safe(row['title'])}](<{url}>)"])
    return table(["Kapsam", "UTC günü", "Yayıncı", "Haber başlığı"],values,4) if values else "Henüz uygun örnek yok."


# Her yayıncının uygun metinlerini kendi içinde tekilleştirir.
def suitable_publishers(items, yes):
    publishers = group([r for r in items if r["match_id"] in yes], "publisher")
    sizes = {pub: len(text_sets(batch)[0]) for pub, batch in publishers.items()}
    if not sizes:
        return [0, "—"]
    leading = max(sizes, key=sizes.get)
    return [len(sizes), f"{safe(leading)} ({sizes[leading]})"]


# Sorgu ve konu aynıysa yayıncı bilgilerini ayrı bir tabloda tekrarlamaz.
def suitability(p, parts, unique, labels, total, rows):
    by_query = p in ("gnews", "newsapi")
    publisher_headers = ["Uygun yayıncı", "En çok uygun metin sağlayan yayıncı"]
    headers = ["Kapsam", "Benzersiz", "Etiketli / bekleyen", "Uygun / 0 kararı",
               "Uygunluk", "Yalnız burada uygun", "Uygun / istek"]
    if by_query:
        headers.extend(publisher_headers)
    values = []
    for k, (_, items, s) in parts.items():
        row = [title(k), s["unique"], f"{fmt(s['labelled'])}/{fmt(s['unlabelled'])}",
               f"{fmt(s['educational'])}/{fmt(s['negative'])}", pct(s["educational"],s["labelled"]),
               len(unique[k]&labels[k][2]),
               f"{s['educational']/s['requests']:.2f}".replace(".",",") if s["requests"] and s["labelled"] else "—"]
        if by_query:
            row.extend(suitable_publishers(items, labels[k][2]))
        values.append(row)
    result = ["## 6. LLM ile eğitim içeriği uygunluğu",
            "Gemini 4 Hydrogen Medium, başlık ve açıklamadan somut bir teknik beceri, araç veya yöntem çıkarılabiliyorsa 1 verir. "
            "Konu belirsizse veya teknik bilgi yetersizse karar 0 olur. Aynı metnin bütün kopyaları aynı kararı kullanır.",
            "### 6.1. API bazında uygunluk" if p == "general" else "### 6.1. Deney bazında uygunluk",
            table(headers, values),
            f"Birleşimde **{fmt(total['educational'])} uygun**, {fmt(total['negative'])} olumsuz veya yetersiz ve "
            f"{fmt(total['unlabelled'])} bekleyen metin var."]
    if not by_query:
        field = "category" if p == "mediastack" else "experiment"
        topics = []
        for k, items in sorted(group(rows, field).items(), key=lambda pair: -len(pair[1])):
            ids, done, yes = text_sets(items)
            topics.append([title(k), len(items), len(ids), len(done), len(yes), pct(len(yes),len(done)),
                           *suitable_publishers(items, yes)])
        result.extend(["### 6.2. Kategorilere göre haber sayıları ve uygunluk",
                       "Kategoriler Mediastack’in haberle birlikte döndürdüğü değerlerdir." if p == "mediastack" else
                       "Konu, haberin toplandığı deneyi gösterir. Aynı haber birden fazla sorguda bulunabilir.",
                       table(["Kategori" if p == "mediastack" else "Konu", "Örnek", "Benzersiz", "Etiketli",
                              "Uygun", "Uygunluk", *publisher_headers], topics)])
    result.extend([f"### 6.{2 if by_query else 3}. Uygun bulunan haber örnekleri", examples(parts)])
    return result



# Dönem sayımını haber isteklerinden ayırır. Aylık tahmin gözlenen yeniden denemeleri içerir.
def costs_table(p, jobs, parts, costs):
    values = []
    for k, (batch, _, s) in parts.items():
        days = group(batch, "day")
        peak = max(sum(j["requests"] for j in daily) for daily in days.values())
        values.append([title(k),s["jobs"],s["requests"],peak,ceil(30*s["jobs"]/len(days)),
                       ceil(30*s["requests"]/len(days))])
    days = group(jobs,"day")
    requests = sum(j["requests"] for j in jobs)
    count = sum(costs.values()) if p=="general" else costs.get(p,0)
    values.append(["**Toplam**",len(jobs),requests,max(sum(j["requests"] for j in day) for day in days.values()),
                   ceil(len(jobs)*30/len(days)),ceil(requests*30/len(days))])
    return ["## 8. API istek maliyeti ve 30 günlük tahmin",
            f"İstek kaydında **{requests} haber isteği** ve ayrıca {count} dönem sayımı var. Toplam **{requests+count} istek**. "
            "Haber istekleri yeniden denemeleri de içerir.",
            table(["Kapsam","Planlı iş","Haber isteği","Günlük tepe¹","30 gün ilk sayfa","30 gün gözlenen hız"],values),
            "¹ Tepe, aynı haber günü için yapılan en yüksek istek sayısıdır. İsteklerin gönderildiği takvim günündeki kota tüketimini göstermez.",
            "İlk sayfa tahmininde her iş bir istek gerektirir. İkinci tahminde gözlenen haber isteği sayısı gün sayısına bölünüp 30 ile çarpılır. "
            "Satırlar ve toplam ayrı ayrı yukarı yuvarlanır. Dönem sayımı ve model kullanımı tahminin dışındadır."]


# En güçlü kesişimi ve gözlenen eğitim içeriği verimini aynı kapsamlar üzerinden açıklar.
def findings(parts, sets, total, rows):
    pairs = [(len(sets[a][0] & sets[b][0]), a, b) for a,b in combinations(parts,2)]
    notes = []
    if pairs:
        n,a,b = max(pairs)
        notes.append(f"En büyük kesişim {title(a)} ve {title(b)} arasında görüldü (**{fmt(n)} ortak metin**).")
    if total["educational"]:
        best = max(parts, key=lambda k:len(sets[k][2]))
        notes.append(f"Bu kesitte en fazla uygun metni **{title(best)}** sağladı. "
                     f"Etiketlenen {fmt(len(sets[best][1]))} metnin {fmt(len(sets[best][2]))} tanesi uygun bulundu.")
    if rows:
        h,n = Counter(r["hour"] for r in rows).most_common(1)[0]
        notes.append(f"Yayınların en yoğun olduğu saat {h:02d}.00–{h:02d}.59 UTC idi "
                     f"({fmt(n)} kayıt).")
    return " ".join(notes)


# Her raporu aynı anlık veriden üretir. Kısıtlı işlerin ilk sayfa toplamını korur.
def render(p, jobs, rows, plans, costs, stamp):
    general = p == "general"
    parts = breakdown(jobs,rows,"provider" if general else "experiment")
    sets = {k:text_sets(v[1]) for k,v in parts.items()}
    unique = {k:v[0]-set().union(*(other[0] for key,other in sets.items() if key!=k)) for k,v in sets.items()}
    s = metrics(jobs,rows)
    dates = sorted({j["day"] for j in jobs})
    providers = list(parts) if general else [p]
    label = " · Ön rapor" if s["unlabelled"] else ""
    headline = f"# {TITLES[p]} — Veri Toplama Deney Raporu{label}"
    start,end = [datetime.fromisoformat(d).strftime("%d.%m.%Y") for d in (dates[0],dates[-1])]
    largest = max(parts,key=lambda k:len(sets[k][0]))
    extra = max(parts,key=lambda k:len(unique[k]))
    missing = [j for j in jobs if j["status"]!="done"]
    excluded = s["github_excluded"]
    filter_note = []
    if excluded:
        filter_note = [
            "### GitHub kaynak filtresi",
            f"Seçilen sayfalardaki {fmt(s['sampled'] + excluded)} kayıttan **{fmt(excluded)} GitHub proje kaydını** "
            "çıkardık. Depo, commit, Gist, sürüm ve proje sayfalarını haber olarak saymadık. "
            "GitHub Blog yazılarını, tekil Discussions gönderilerini ve GitHub Pages üzerindeki "
            "yazı biçimli bağlantıları koruduk. Başka yayıncıların GitHub hakkında yazdığı haberler de örnekte kaldı. "
            "Filtreyi haber adresine göre uyguladık. API eşleşmeleri, ham indirme ve istek sayıları değişmedi."
        ]
    text = [headline, f"**İnceleme dönemi** {start} – {end} ({len(dates)} gün, UTC)  \n"
            f"**Veri kesiti** {stamp} UTC · Etiketleme {fmt(s['labelled'])}/{fmt(s['unique'])}",
            " · ".join(f"[{TITLES[k] if k!='general' else 'Genel rapor'}]({file})" for k,file in FILES.items() if k!=p),
            glossary(detailed=True),
            "## " + ("Kullanılan API uç noktaları" if general else TITLES[p]+" uç noktaları"),
            *endpoints(providers,plans),
            "## Özet",
            f"**{fmt(s['sampled'])} kayıt içinde {fmt(s['unique'])} benzersiz metin** bulundu. "
            f"En fazla benzersiz metin {title(largest)} kapsamında görüldü ({fmt(len(sets[largest][0]))}). "
            f"Toplam {s['jobs']} işin {s['completed']} tanesi tamamlandı.",
            f"Etiketlenen {fmt(s['labelled'])} metnin **{fmt(s['educational'])} tanesi ({pct(s['educational'],s['labelled'])})** "
            "teknik eğitim konusu olarak değerlendirildi. " +
            (f"{fmt(s['unlabelled'])} metin bekliyor. Uygunluk oranı değişebilir." if s["unlabelled"] else "Etiketleme tamamlandı."),
            "## 1. Amaç ve deney tasarımı",
            "Amaç, teknik eğitim konusu olabilecek haberleri hangi kaynak ve sorguların sağladığını ölçmek. "
            "Her UTC günü ve filtre için önce en yeni sayfa alındı. Erişilebilir sayfalar arasından seçilen sayfa farklıysa ikinci bir istek yapıldı. "
            "Yalnız seçilen sayfadaki haberler örneğe girdi.",
            *filter_note,
            "### 1.1. Haberleri nasıl karşılaştırdık?",
            "Başlığı ve açıklamayı ayrı ayrı temizledik. Unicode NFC uyguladık, görünmez ayraçları kaldırdık "
            "ve art arda gelen boşlukları tek boşluğa indirdik. Harf büyüklüğünü ve noktalama işaretlerini koruduk. "
            "Bir haberin iki kaydını aynı saymak için her iki alanın da eşleşmesini şart koştuk.",
            *design(p,jobs,rows,plans),*distribution(p,jobs,rows,parts),
            *overlaps(parts,unique,sets,s,general),*suitability(p,parts,unique,sets,s,rows),
            "## 7. Bulgular ve sınırlılıklar","### 7.1. Temel bulgular",
            f"{title(extra)} grubunda diğer gruplarda bulunmayan **{fmt(len(unique[extra]))} metin** var. "
            f"Örnek genelinde {fmt(s['publishers'])} yayıncı adı görüldü. {fmt(s['without_description'])} kayıtta açıklama eksik.",
            findings(parts,sets,s,rows),
            "### 7.2. Sınırlılıklar",
            "Rastgele sayfa seçimi günün bütün saatlerine eşit ağırlık vermez. Aynı sayfadaki haberler yakın saatlerde yayımlanmış olabilir. "
            "Aynı olayı farklı başlık veya açıklamayla aktaran metinler ayrı sayılır."]
    if missing:
        text.extend([f"**{len(missing)} işte seçilen sayfaya erişilemedi.** İlk sayfa bu işlerde örnek yerine kullanılmadı.",
                     table(["API","UTC günü","Sorgu","Durum","Seçilen sayfa","Eşleşme","Ham kayıt"],
                           [[name(j["provider"]),j["day"],title(j["filter"],True),safe(j["reason"] or j["status"]),
                             j["selected_page"] or "—",j["matches"] if j["matches"] is not None else "—",j["downloaded"]] for j in missing],4)])
    if s["unlabelled"]:
        text.append("Etiketleme devam ediyor. Grupların tamamlanma oranları farklı olduğundan uygunluk yüzdeleriyle kesin bir sıralama yapılamaz.")
    text.extend(costs_table(p,jobs,parts,costs))
    text.append("## 9. Genel değerlendirme ve sonuç")
    if general:
        gain = s["educational"] - len(sets[largest][2])
        text.append(f"{name(largest)} en geniş örneği sağladı. Diğer iki API birlikte bu örneğe "
                    f"**{fmt(s['unique']-len(sets[largest][0]))} farklı metin** ekledi. "
                    f"Bu ek metinlerin **{fmt(gain)} tanesi** teknik eğitim için uygun bulundu. "
                    "Sayfa boyutları ve yayıncı kapsamları farklı olduğu için bu karşılaştırma yalnız incelenen örneği temsil eder.")
    elif p=="mediastack":
        text.append(f"All örneği {fmt(len(sets['all'][0]))} benzersiz metin sağladı. Technology ve yayıncı filtreleri "
                    f"bu örneğe **{fmt(s['unique']-len(sets['all'][0]))} ek metin** kazandırdı. "
                    "Bu sayı, dar filtrelerin günlük All örneğinde kaçan haberleri ne ölçüde yakaladığını gösterir.")
    else:
        text.append(f"{title(largest)} sorgusunda {fmt(len(sets[largest][0]))} benzersiz metin bulundu. "
                    f"Bunların {fmt(len(unique[largest]))} tanesi yalnız bu sorguda görüldü. "
                    + ("İkinci sayfaya erişim kısıtları özellikle yüksek hacimli sorguların temsilini azaltıyor." if missing else
                       "Küçük sayfa boyutu, yüksek hacimli sorgularda günlük sonuçların daha küçük bir bölümünü örneğe taşıyor."))
    if not general and not s["unlabelled"] and s["educational"]:
        best = max(parts,key=lambda k:len(sets[k][2]))
        other = s["educational"]-len(sets[best][2])
        text.append(f"Yalnız **{title(best)}** kullanılsaydı {fmt(s['educational'])} uygun metnin "
                    f"{fmt(len(sets[best][2]))} tanesine ulaşılacaktı. "
                    f"Diğer gruplar {fmt(other)} ek uygun metin sağladı.")
    text.append("[Birleşik veri](../data/all_articles.csv) · [İstek günlüğü](../data/requests.jsonl)")
    return "\n\n".join(text)+"\n"


# Dört metni bellekte tamamladıktan sonra yalnız rapor klasöründeki Markdown dosyalarını yeniler.
def generate(data: Path = DATA):
    jobs, rows, costs = observations(data,None,None)
    stamp = datetime.now(timezone.utc).strftime("%d.%m.%Y %H:%M:%S")
    plans = group([j for plan,_ in runs(data) for j in plan["jobs"]],"provider")
    by_api, by_job = group(rows,"provider"),group(jobs,"provider")
    by_api["general"],by_job["general"] = rows,jobs
    reports = {file:render(p,by_job[p],by_api[p],plans,costs,stamp) for p,file in FILES.items()}
    for file, text in reports.items():
        with atomic(data.parent/"reports"/file) as out:
            out.write(text)
    print(stamp, metrics(jobs,rows))


if __name__ == "__main__":
    generate()
