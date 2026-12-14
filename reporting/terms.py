"""Markdown raporlarında aynı sayım kurallarını aynı terimlerle açıklar."""

COUNTS = (
    "- **Kayıt** veri kümesindeki bir satırdır. Başlık ve açıklama temizlendikten sonra iki alan da "
    "aynıysa bu satırlar ilgili grupta tek bir **benzersiz metin** sayılır.",
    "- **Tekrarlanan metin** birden fazla kayıtta görülen haberdir. **Ek kopya** ilk kayıttan sonraki "
    "her kayıttır. Aynı haber üç kez gelirse 3 kayıt, 1 benzersiz metin, 1 tekrarlanan metin ve 2 ek kopya olur.",
    "- **Kesişim** iki API veya deneyde de bulunan ortak metinleri gösterir. "
    "**Birleşim** tüm gruplardaki metinleri bir araya getirir ve her metni bir kez sayar.",
)

COLLECTION = (
    "- **Deney** bir sorgu veya filtre grubudur. **İş** bir UTC günü için tek bir filtrenin çalıştırılmasıdır. "
    "**İstek** API’ye yapılan her çağrıdır. Bir iş birden fazla istek gerektirebilir.",
    "- **Eşleşme** API’nin bildirdiği sonuç sayısıdır. **Ham kayıt** indirilen sayfalardaki tüm haberleri, "
    "**örnek** seçilen sayfalarda kaynak filtresinden geçen haberleri sayar.",
)

LABELS = (
    "- **Etiketli** sütunu modelin değerlendirdiği metinleri, **bekleyen** sütunu henüz değerlendirmediklerini sayar. "
    "Model somut bir teknik eğitim konusu belirleyebildiyse **uygun (1)**, bilgi yetersizse veya içerik konu dışıysa **0** verir.",
)


# Her raporda ilk sonuçtan önce yalnız o raporda kullanılan terimleri gösterir.
def glossary(*, matches_only: bool = False, detailed: bool = False) -> str:
    if matches_only:
        entries = (*COUNTS,
                   "- **Yalnız A** ve **Yalnız B** karşılaştırılan iki gruptan sadece birinde görülen metinlerdir. "
                   "**Kapsam dışı** kayıtların metni boş veya kaldırılmıştır.")
    else:
        entries = (*COLLECTION, *COUNTS, *LABELS)
        if detailed:
            entries += (
                "- **Yalnız burada** diğer hiçbir grupta bulunmayan metinleri gösterir. "
                "**Yalnız burada uygun** bunların eğitim için uygun bulunan kısmıdır.",
                "- **Uygunluk** etiketlenen metinlerin yüzde kaçının uygun bulunduğunu gösterir. "
                "**Uygun / istek** uygun metin sayısının haber isteği sayısına bölümüdür.",
            )
    return "## Terimler ve sayım kuralları\n\n" + "\n".join(entries)
