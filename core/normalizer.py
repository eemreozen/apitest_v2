"""Kayıt ve metin kimlikleri ayrı tutulur."""
import hashlib
import json
import re
import unicodedata
from datetime import datetime, timezone
from urllib.parse import urlsplit

FIELDS = ("run_id provider endpoint experiment filter query_id query query_category source_group "
          "day job_id request_id record_id text_id selected_page raw_file raw_index article_id "
          "title description content url image author published_at language country category "
          "source source_id source_url").split()


# Yalnızca haberin kendi adresine bakar. Metinde veya görselde geçen GitHub bağlantıları haberin kaynağını değiştirmez.
def github_project(url: str | None) -> bool:
    try:
        address = urlsplit(url or "")
        host = (address.hostname or "").lower().rstrip(".")
    except ValueError:
        return False
    path = address.path.strip("/")
    if host == "blog.github.com":
        return not path
    if host in ("github.com", "www.github.com"):
        # Yalnızca tekil tartışmalar kabul edilir. Depo, commit, dosya ve sürüm sayfaları dışarıda kalır.
        return not re.fullmatch(r"[^/]+/[^/]+/discussions/[0-9]+", path, re.IGNORECASE)
    if host == "github.io" or host.endswith(".github.io"):
        # GitHub Pages üzerinde tarihli yazılar ile açık blog ve makale yollarını proje sitelerinden ayırır.
        return not re.search(r"(?:^|/)(?:blog|posts?|articles?|\d{4}/\d{2})/[^/]", path, re.IGNORECASE)
    return host.endswith((".github.com", ".githubusercontent.com")) or host == "githubusercontent.com"


# Aynı JSON verisi farklı alan sıralarıyla geldiğinde de aynı SHA-256 özetini üretir.
def digest(value: object) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


# Metin kimliği için başlık ve açıklamayı kırpar, eksik değerleri boş dizgeye çevirir.
def pair(article: dict) -> dict:
    return {k: "" if article.get(k) is None else str(article[k]).strip()
            for k in ("title", "description")}


# En az bir dolu metin alanı bulunan ve kaldırılmamış haberleri etiketlemeye kabul eder.
def usable(article: dict) -> bool:
    values = pair(article).values()
    return any(values) and all(v.casefold() != "[removed]" for v in values)


# Karşılaştırma ve etiketleme için görünmez ayraçları ve yinelenen boşlukları temizler.
def clean_text(value: str) -> str:
    text = unicodedata.normalize("NFC", value.replace("\ufeff", "").replace("\u200b", ""))
    return " ".join(text.split())


# Terminalde tam olarak karşılaştırmaya giren iki metin alanını gösteririz.
def clean_pair(article: dict) -> dict:
    return {key: clean_text(value) for key, value in pair(article).items()}


# Özgün text_id değerini değiştirmeden karşılaştırma ve ortak etiketler için kimlik üretir.
def match_id(article: dict) -> str | None:
    cleaned = clean_pair(article)
    return digest(cleaned) if usable(cleaned) else None


# Sağlayıcının yayın zamanını UTC’ye çevirir. Saat dilimi belirsiz tarihleri reddeder.
def published(row: dict) -> datetime:
    stamp = row.get("published_at") or row.get("publishedAt")
    if not isinstance(stamp, str):
        raise ValueError("Yayın zamanı eksik.")
    stamp = stamp.replace("Z", "+00:00")
    # Mediastack bazen +0000, Python 3.10 ise +00:00 bekler.
    if stamp[-5:-4] in ("+", "-") and stamp[-4:].isdigit():
        stamp = stamp[:-2] + ":" + stamp[-2:]
    dt = datetime.fromisoformat(stamp)
    if dt.tzinfo is None:
        raise ValueError("Saat dilimi eksik.")
    return dt.astimezone(timezone.utc)


# Ham bir haberi çalışma, deney ve kaynak dosya bilgilerini koruyarak ortak modele dönüştürür.
def normalize(row: dict, job: dict, state: dict, index: int) -> dict:
    text = pair(row)
    source = row.get("source")
    # Mediastack yayıncıyı ad olarak, arama servisleri ise iç içe alanlarla verebilir.
    info = source if isinstance(source, dict) else {"name": source}
    meta = {k: job[k] for k in ("run_id", "provider", "endpoint", "experiment", "filter",
                                "query_id", "source_group", "day", "job_id")}
    request = state["pages"][str(state["selected_page"])]
    return {
        **meta, "query": job["params"].get("q"),
        "query_category": job["experiment"].split("_", 1)[-1] if "q" in job["params"]
        else job["params"].get("categories"),
        "request_id": request["request_id"], "selected_page": state["selected_page"],
        "raw_file": request["raw_file"], "raw_index": index,
        # Kayıt kimliği her oluşuma özeldir. Metin kimliği farklı deneylerdeki aynı içeriği birleştirir.
        "record_id": digest([job["run_id"], request["request_id"], index, row]),
        "text_id": digest(text), "article_id": row.get("id"),
        "title": text["title"] or None, "description": text["description"] or None,
        "content": row.get("content"), "url": row.get("url"),
        "image": row.get("image") or row.get("urlToImage"), "author": row.get("author"),
        "published_at": published(row).isoformat(), "language": row.get("language") or row.get("lang"),
        "country": row.get("country") or info.get("country"), "category": row.get("category"),
        "source": info.get("name"), "source_id": info.get("id"), "source_url": info.get("url"),
    }
