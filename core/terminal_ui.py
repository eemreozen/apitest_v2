"""CMD ve diğer terminaller için ortak ekran düzeni."""
import os
import shutil
import sys
from textwrap import fill

PROVIDER_NAMES = {"mediastack": "Mediastack", "gnews": "GNews", "newsapi": "NewsAPI"}
STATUS_NAMES = {"done": "Tamamlandı", "pending": "Bekliyor", "paused": "Duraklatıldı",
                "restricted": "Erişim kısıtlı", "review": "İnceleme gerekli"}
TOPICS = {"development": "Geliştirme", "web_mobile": "Web / Mobil", "cloud_devops": "Bulut / DevOps",
          "data": "Veri mühendisliği", "ai_ml": "Yapay zekâ", "security": "Güvenlik", "systems": "Sistemler"}


# Son sütunu boş bırakarak CMD'nin satır sonunda kendiliğinden alt satıra geçmesini önler.
def width() -> int:
    return max(16, min(96, shutil.get_terminal_size().columns - 1))


# CMD'de yerleşik temizleme komutunu kullanır. Dosyaya yönlendirilen çıktıya kontrol kodu yazmaz.
def clear_screen() -> None:
    if not sys.stdout.isatty():
        return
    sys.stdout.flush()
    if os.name == "nt" and os.system("cls") == 0:
        return
    print("\033[2J\033[H", end="", flush=True)


# Yeni ekranı önceki menüden bağımsız çizer. Genişlik her geçişte yeniden ölçülür.
def screen(title: str) -> None:
    clear_screen()
    print(fill(title, width()))
    print("=" * width())


# Uzun yolları ve açıklamaları terminalin görünen alanına sığdırır.
def note(message: str) -> None:
    print(fill(message, width(), break_on_hyphens=False))


# Kayıt kimliklerini değiştirmeden deneylere ve sağlayıcılara okunaklı ekran adları verir.
def name(value: str) -> str:
    if value in PROVIDER_NAMES:
        return PROVIDER_NAMES[value]
    if value == "sources_news":
        return "Sources + News"
    if value.startswith("q") and "_" in value:
        number, topic = value.split("_", 1)
        return f"{number.upper()}  {TOPICS.get(topic, topic)}"
    return value[:1].upper() + value[1:]


# Uzun metinleri değer sütununda devam ettirerek anahtarları aynı hizada tutar.
def details(items: dict) -> str:
    size = width()
    label = min(max(map(len, items)), size // 2)
    lines = []
    for key, value in items.items():
        if len(key) > label:
            lines.extend([fill(key, size), fill(str(value), size, initial_indent="  ", subsequent_indent="  ")])
        else:
            lines.append(fill(str(value), size, initial_indent=f"{key:<{label}}  ",
                              subsequent_indent=" " * (label + 2), break_on_hyphens=False))
    return "\n".join(lines)


# İlk sütunu sola, ölçümleri sağa hizalar. Dar ekranda satırları etiketli alanlara dönüştürür.
def table(headers: list[str], rows: list, total: bool = False) -> str:
    values = [["-" if v is None else str(v) for v in row] for row in rows]
    widths = [max(map(len, col)) for col in zip(headers, *values)]
    size = width()
    gap = 2 if sum(widths) + 2 * (len(headers) - 1) <= size else 1
    if sum(widths) + gap * (len(headers) - 1) > size:
        # Uzun bir deney adının bütün tabloyu bozmasını önlemek için sütunları gruplara ayır.
        if len(headers) > 2:
            split = len(headers) - 1
            while split > 2 and sum(widths[:split]) + split - 1 > size:
                split -= 1
            left = table(headers[:split], [row[:split] for row in values], total)
            right = table([headers[0], *headers[split:]], [[row[0], *row[split:]] for row in values], total)
            return left + "\n\n" + right
        return "\n\n".join(details(dict(zip(headers, row))) for row in values)
    lines = []
    for i, row in enumerate([headers, *values]):
        cells = [v.rjust(w) if j else v.ljust(w) for j, (v, w) in enumerate(zip(row, widths))]
        if i == 1 or (total and i == len(values)):
            lines.append((" " * gap).join("-" * w for w in widths))
        lines.append((" " * gap).join(cells))
    return "\n".join(lines)


# Terminalde tek satırı yeniler. Dosyaya yönlendirilen çıktıda her adım ayrı satırda kalır.
def progress_line(message: str) -> None:
    if sys.stdout.isatty():
        size = width()
        print("\r" + message[:size].ljust(size), end="", flush=True)
    else:
        print(message, flush=True)


# Bağımsız analiz betiğinin sonuçlarını kullanıcı girdisi beklemeden yazdırır.
def results(sections: list[tuple[str, str]]) -> None:
    for title, body in sections:
        print("\n" + fill(title, width()))
        print(body)
