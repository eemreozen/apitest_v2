"""Mediastack News filtreleri. Sayım kimliğinde varsayılan sıralama örtüktür."""
from datetime import date

ENDPOINT = "https://api.apilayer.net/mediastack/v1/news"
SIZE = 100
LIMIT = None


# All, Technology ve sırası korunan yayıncı grupları için dönem sayımı filtrelerini hazırlar.
def filters(start: date, end: date, sources: list[str]) -> dict:
    if not sources or len(set(sources)) != len(sources) or not all(sources):
        raise ValueError("Yayıncı listesini kontrol edin.")
    period = str(start) if start == end else f"{start},{end}"
    # Sayımda varsayılan sıralamayı kullanmak eski sayımların sorgu kimliklerini korur.
    base = {"date": period, "languages": "en", "limit": 1, "offset": 0}
    result = {"All": base, "Technology": dict(base, categories="technology")}
    for i in range(0, len(sources), 20):
        result[f"Sources+News {i // 20 + 1}"] = dict(base, sources=",".join(sources[i:i + 20]))
    return result


# Birden başlayan sayfa numarasını sıfırdan başlayan haber konumuna dönüştürür.
def page_params(base: dict, page: int, size: int) -> dict:
    return dict(base, sort="published_desc", limit=size, offset=(page - 1) * size)


# Anahtarı yalnızca gönderilen parametre kopyasına ekleyerek kayıtlı planı korur.
def send(session, params: dict, key: str):
    return session.get(ENDPOINT, params=dict(params, access_key=key), headers={},
                       timeout=(10, 35), allow_redirects=False)


# Yanıttaki konumu, kayıt sayısını, sayfa boyutunu ve varsa teknoloji filtresini doğrular.
def parse(body: dict, params: dict) -> tuple[int, list]:
    meta, rows = body["pagination"], body["data"]
    expected = {"offset": params["offset"], "count": len(rows), "limit": params["limit"]}
    if any(type(meta[k]) is not int or meta[k] != v for k, v in expected.items()):
        raise ValueError("Mediastack sayfa bilgisi uyuşmuyor.")
    if params.get("categories") and any(r.get("category") != "technology" for r in rows):
        raise ValueError("Teknoloji kategorisi uyuşmuyor.")
    return meta["total"], rows
