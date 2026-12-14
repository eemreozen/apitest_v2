"""GNews Search, Free planı."""
from datetime import date, datetime, timedelta

ENDPOINT = "https://gnews.io/api/v4/search"
SIZE = 10
LIMIT = 1000
QUERY_LENGTH = 200


# İstenen tam günlerin 30 günlük geçmişe ve 12 saatlik yayın gecikmesine uyduğunu denetler.
def check_window(first: datetime, after: datetime, now: datetime) -> None:
    if first < now - timedelta(days=30) or after > now - timedelta(hours=12):
        raise ValueError("GNews Free için son 30 gün ve 12 saat gecikme sınırı aşıldı.")


# Her anahtar kelime sorgusu için başlık ve açıklamada arama yapan dönem filtresini kurar.
def filters(start: date, end: date, words: dict) -> dict:
    base = {"from": f"{start}T00:00:00Z", "to": f"{end}T23:59:59.999Z",
            "page": 1, "lang": "en", "max": 1, "in": "title,description",
            "nullable": "description,content,image", "sortby": "publishedAt"}
    return {name: dict(base, q=q) for name, q in sorted(words.items())}


# Sayım filtresini seçilen sayfaya uyarlar ve GNews sıralama parametresini açıkça gönderir.
def page_params(base: dict, page: int, size: int) -> dict:
    return {**base, "sortby": "publishedAt", "page": page, "max": size}


# API anahtarını HTTP başlığına ekleyerek GNews Search isteğini gönderir.
def send(session, params: dict, key: str):
    return session.get(ENDPOINT, params=params, headers={"X-Api-Key": key},
                       timeout=(10, 35), allow_redirects=False)


# GNews toplamını ve haberleri ayırır. Sağlayıcının eksilttiği sayfaları reddeder.
def parse(body: dict, params: dict) -> tuple[int, list]:
    if body.get("articlesRemovedFromResponse"):
        raise ValueError("GNews bazı kayıtları yanıttan çıkardı.")
    return body["totalArticles"], body["articles"]
