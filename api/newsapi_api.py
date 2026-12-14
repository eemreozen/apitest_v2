"""NewsAPI Everything. Sayfa boyutu ve hesap sınırı bağımsızdır."""
from calendar import monthrange
from datetime import date, datetime, timedelta
from urllib.parse import urlsplit

ENDPOINT = "https://newsapi.org/v2/everything"
SIZE = 100
LIMIT = None
QUERY_LENGTH = 500


# Developer planının bir aylık geçmiş ve 24 saatlik gecikme sınırlarını denetler.
def check_window(first: datetime, after: datetime, now: datetime) -> None:
    year, month = (now.year, now.month - 1) if now.month > 1 else (now.year - 1, 12)
    # Önceki ay daha kısaysa aynı gün yerine o ayın son geçerli gününü kullan.
    earliest = now.replace(year=year, month=month, day=min(now.day, monthrange(year, month)[1]))
    if first < earliest or after > now - timedelta(hours=24):
        raise ValueError("NewsAPI Developer için son bir ay ve 24 saat gecikme sınırı aşıldı.")


# Her sorgu için başlık ve açıklamayı tarayan, PyPI alan adını dışlayan filtre oluşturur.
def filters(start: date, end: date, words: dict) -> dict:
    base = {"from": f"{start}T00:00:00Z", "to": f"{end}T23:59:59Z", "page": 1,
            "language": "en", "pageSize": 1, "searchIn": "title,description",
            "excludeDomains": "pypi.org", "sortBy": "publishedAt"}
    return {name: dict(base, q=q) for name, q in sorted(words.items())}


# Everything isteğine sayfa numarasını, sayfa boyutunu ve yayın sırasını ekler.
def page_params(base: dict, page: int, size: int) -> dict:
    return dict(base, sortBy="publishedAt", page=page, pageSize=size)


# NewsAPI anahtarını HTTP başlığında iletir ve yönlendirmeleri izlemez.
def send(session, params: dict, key: str):
    return session.get(ENDPOINT, params=params, headers={"X-Api-Key": key},
                       timeout=(10, 35), allow_redirects=False)


# Başarı durumunu ve PyPI dışlamasını doğruladıktan sonra toplamı ve haberleri döndürür.
def parse(body: dict, params: dict) -> tuple[int, list]:
    if body["status"] != "ok":
        raise ValueError("NewsAPI yanıtı başarısız.")
    for row in body["articles"]:
        host = (urlsplit(row.get("url") or "").hostname or "").lower().rstrip(".")
        source = (row.get("source") or {}).get("name")
        if host == "pypi.org" or host.endswith(".pypi.org") or str(source).lower() == "pypi.org":
            raise ValueError("PyPI filtresi uyuşmuyor.")
    return body["totalResults"], body["articles"]
