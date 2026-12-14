# Üç API’nin karşılaştırması — Veri Toplama Deney Raporu

**İnceleme dönemi** 29.11.2026 – 12.12.2026 (14 gün, UTC)  
**Veri kesiti** 14.12.2026 11:40:32 UTC · Etiketleme 5.999/5.999 (%100,00)

[Mediastack API](mediastack_api.md) · [GNews API](gnew_api.md) · [NewsAPI](news_api.md)

## Kullanılan API uç noktaları

### `GET /mediastack/v1/news` — Haberler

[Mediastack](https://docs.apilayer.com/mediastack/docs/api-features) için istek adresi `https://api.apilayer.net/mediastack/v1/news`. İlk yanıttaki `pagination.total` eşleşme sayısını, her yanıtın `data` alanı o sayfadaki haberleri verir. Sayfa başına en fazla **100** kayıt istendi.

### `GET /api/v4/search` — Anahtar kelime araması

[GNews](https://docs.gnews.io/endpoints/search-endpoint) için istek adresi `https://gnews.io/api/v4/search`. İlk yanıttaki `totalArticles` eşleşme sayısını, her yanıtın `articles` alanı o sayfadaki haberleri verir. Sayfa başına en fazla **10** kayıt istendi.

### `GET /v2/everything` — Geçmiş haberlerde arama

[NewsAPI](https://newsapi.org/docs/endpoints/everything) için istek adresi `https://newsapi.org/v2/everything`. İlk yanıttaki `totalResults` eşleşme sayısını, her yanıtın `articles` alanı o sayfadaki haberleri verir. Sayfa başına en fazla **100** kayıt istendi.

## Özet

**6.899 kayıt içinde 5.999 benzersiz metin** bulundu. En fazla benzersiz metin NewsAPI kapsamında görüldü (4.031). Toplam 252 işin 246 tanesi tamamlandı.

Etiketlenen 5.999 metnin **1.809 tanesi (%30,16)** teknik eğitim konusu olarak değerlendirildi. Etiketleme tamamlandı.

## 1. Amaç ve deney tasarımı

Amaç, teknik eğitim konusu olabilecek haberleri hangi kaynak ve sorguların sağladığını ölçmek. Her UTC günü ve filtre için önce en yeni sayfa alındı. Erişilebilir sayfalar arasından seçilen sayfa farklıysa ikinci bir istek yapıldı. Yalnız seçilen sayfadaki haberler örneğe girdi.

### 1.1. Kullanılan ölçütler

- **İş¹** tamamlanan iş sayısını ve planlanan iş sayısını gösterir. **Kapsama** örnek sayısının eşleşme sayısına oranıdır.
- **Eşleşme** günlük ilk yanıtlardaki sonuç sayılarının toplamıdır. Aynı haber birkaç kez eşleşebilir.
- **Ham kayıt** arşivlenen sayfalardaki tüm satırları kapsar. **Örnek** analiz için seçilmiş satırlardır.
- **Benzersiz metin** için başlık ve açıklama ayrı temizlenir. Unicode NFC uygulanır, görünmez ayraçlar kaldırılır, boşluklar sadeleştirilir. Harf büyüklüğü ve noktalama korunur. İki alan da eşleşmelidir.
- **Uygunluk** uygun metin sayısının etiketli benzersiz metin sayısına oranıdır. Bekleyenler paydaya girmez.

## 2. Kategori ve yayıncı filtreleri — Mediastack

All bütün kategorileri, Technology teknoloji akışını kapsar. Sources + News aynı yayıncı listesini iki gruba böler.

| Kapsam | İş¹ | İstek | Eşleşme | Ham kayıt | Örnek | Benzersiz | Kapsama |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | 14/14 | 26 | 7.474 | 2.516 | 1.316 | 1.231 | %17,61 |
| Technology | 14/14 | 14 | 37 | 37 | 37 | 37 | %100,00 |
| Sources+News 1 | 14/14 | 14 | 162 | 162 | 162 | 162 | %100,00 |
| Sources+News 2 | 14/14 | 14 | 4 | 4 | 4 | 4 | %100,00 |

## 3. Anahtar kelime araması — GNews ve NewsAPI

Her satır aynı konu grubunu iki API’de karşılaştırır. Son sütun yalnız o sorgunun iki örneğinde de bulunan metinleri sayar.

| Konu | GNews benzersiz | NewsAPI benzersiz | Ortak |
| :--- | ---: | ---: | ---: |
| Q1 Geliştirme | 90 | 805 | 3 |
| Q2 Web / Mobil | 58 | 754 | 2 |
| Q3 Bulut / DevOps | 22 | 126 | 1 |
| Q4 Veri mühendisliği | 97 | 644 | 6 |
| Q5 Yapay zekâ | 124 | 792 | 2 |
| Q6 Güvenlik | 113 | 587 | 11 |
| Q7 Sistemler | 109 | 832 | 7 |

## 4. Haber hacmi ve dağılımı

### 4.1. Yaklaşımların karşılaştırılması

| Kapsam | İş¹ | İstek | Eşleşme | Ham kayıt | Örnek | Benzersiz | Kapsama |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mediastack | 56/56 | 68 | 7.677 | 2.719 | 1.519 | 1.394 | %19,79 |
| GNews | 98/98 | 147 | 2.767 | 1.131 | 651 | 607 | %23,53 |
| NewsAPI | 92/98 | 124 | 6.229 | 5.329 | 4.729 | 4.031 | %75,92 |

### 4.2. Günlük haber frekansı — API toplamları

| UTC günü | Mediastack | GNews | NewsAPI | Toplam |
| :--- | ---: | ---: | ---: | ---: |
| 2026-11-29 | 349 | 60 | 257 | 666 |
| 2026-11-30 | 586 | 201 | 494† | 1.281 |
| 2026-12-01 | 259 | 312 | 796† | 1.367 |
| 2026-12-02 | 598 | 260 | 545 | 1.403 |
| 2026-12-03 | 592 | 313 | 546† | 1.451 |
| 2026-12-04 | 652 | 187 | 443† | 1.282 |
| 2026-12-05 | 447 | 107 | 206 | 760 |
| 2026-12-06 | 467 | 82 | 217 | 766 |
| 2026-12-07 | 664 | 277 | 565† | 1.506 |
| 2026-12-08 | 944 | 239 | 572 | 1.755 |
| 2026-12-09 | 563 | 268 | 570 | 1.401 |
| 2026-12-10 | 579 | 232 | 454 | 1.265 |
| 2026-12-11 | 595 | 153 | 384† | 1.132 |
| 2026-12-12 | 382 | 76 | 180 | 638 |
| **Toplam** | 7.677 | 2.767 | 6.229 | 16.673 |

### 4.3. Günlük indirilen haber frekansı

| UTC günü | Mediastack | GNews | NewsAPI | Toplam |
| :--- | ---: | ---: | ---: | ---: |
| 2026-11-29 | 112 | 58 | 256 | 426 |
| 2026-11-30 | 224 | 102 | 437† | 763 |
| 2026-12-01 | 204 | 96 | 582† | 882 |
| 2026-12-02 | 220 | 103 | 447 | 770 |
| 2026-12-03 | 216 | 89 | 432† | 737 |
| 2026-12-04 | 216 | 74 | 418† | 708 |
| 2026-12-05 | 113 | 67 | 204 | 384 |
| 2026-12-06 | 206 | 53 | 217 | 476 |
| 2026-12-07 | 216 | 96 | 469† | 781 |
| 2026-12-08 | 215 | 81 | 475 | 771 |
| 2026-12-09 | 163 | 86 | 467 | 716 |
| 2026-12-10 | 220 | 79 | 382 | 681 |
| 2026-12-11 | 212 | 91 | 363† | 666 |
| 2026-12-12 | 182 | 56 | 180 | 418 |
| **Toplam** | 2.719 | 1.131 | 5.329 | 9.179 |

#### Analize giren kayıtlar

| UTC günü | Mediastack | GNews | NewsAPI | Toplam |
| :--- | ---: | ---: | ---: | ---: |
| 2026-11-29 | 112 | 38 | 256 | 406 |
| 2026-11-30 | 124 | 62 | 337† | 523 |
| 2026-12-01 | 104 | 66 | 482† | 652 |
| 2026-12-02 | 120 | 43 | 447 | 610 |
| 2026-12-03 | 116 | 49 | 332† | 497 |
| 2026-12-04 | 116 | 54 | 318† | 488 |
| 2026-12-05 | 113 | 27 | 204 | 344 |
| 2026-12-06 | 106 | 43 | 217 | 366 |
| 2026-12-07 | 116 | 46 | 369† | 531 |
| 2026-12-08 | 115 | 41 | 475 | 631 |
| 2026-12-09 | 63 | 56 | 467 | 586 |
| 2026-12-10 | 120 | 49 | 382 | 551 |
| 2026-12-11 | 112 | 51 | 263† | 426 |
| 2026-12-12 | 82 | 26 | 180 | 288 |
| **Toplam** | 1.519 | 651 | 4.729 | 6.899 |

† Bu hücrede en az bir eksik iş var. İlk sayfadaki eşleşme sayısı biliniyor. Erişilemeyen seçili sayfadan örneğe kayıt eklenmedi.

### 4.4. Kategorilere göre toplam haber frekansı

Konu, haberin toplandığı deneyi gösterir. Aynı haber birden fazla sorguda bulunabilir.

| Deney | Örnek | Benzersiz | Örnek payı |
| :--- | ---: | ---: | ---: |
| All | 1.316 | 1.231 | %19,08 |
| Q7 Sistemler | 989 | 934 | %14,34 |
| Q5 Yapay zekâ | 962 | 914 | %13,94 |
| Q1 Geliştirme | 915 | 892 | %13,26 |
| Q2 Web / Mobil | 843 | 810 | %12,22 |
| Q4 Veri mühendisliği | 783 | 735 | %11,35 |
| Q6 Güvenlik | 725 | 689 | %10,51 |
| Sources + News | 166 | 166 | %2,41 |
| Q3 Bulut / DevOps | 163 | 147 | %2,36 |
| Technology | 37 | 37 | %0,54 |

### 4.5. Yayıncı dağılımı

En çok kayıt sağlayan 10 yayıncı, kayıtlardaki adlarıyla sayıldı. Adı eksik olan yayıncılar için bağlantının alan adı kullanıldı.

| Yayıncı | Örnek | Pay | Benzersiz | Etiketli | Uygun |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Biztoc.com | 474 | %6,87 | 464 | 464 | 43 |
| Github.com | 360 | %5,22 | 294 | 294 | 276 |
| Amazon.com | 191 | %2,77 | 133 | 133 | 123 |
| americanbankingnews | 145 | %2,10 | 145 | 145 | 0 |
| Slashdot.org | 138 | %2,00 | 121 | 121 | 31 |
| Berita Satu | 137 | %1,99 | 137 | 137 | 0 |
| Unity.com | 94 | %1,36 | 84 | 84 | 47 |
| Kernel.org | 94 | %1,36 | 92 | 92 | 5 |
| SiliconANGLE News | 88 | %1,28 | 74 | 74 | 31 |
| The Times of India | 83 | %1,20 | 83 | 83 | 7 |

### 4.6. Seçilen sayfalar ve yayın saatleri

İçinde haber bulunan seçili sayfalar, sayfa numarasına göre sayıldı.

| Sayfa | İş | İş payı |
| :--- | ---: | ---: |
| 1 | 171 | %74,03 |
| 2 | 27 | %11,69 |
| 3 | 9 | %3,90 |
| 4 | 9 | %3,90 |
| 5 | 5 | %2,16 |
| 6 | 2 | %0,87 |
| 7 | 2 | %0,87 |
| 8 | 1 | %0,43 |
| 9 | 1 | %0,43 |
| 10 | 2 | %0,87 |
| 12 | 1 | %0,43 |
| 13 | 1 | %0,43 |

| UTC yayın saati | Kayıt | Örnek payı |
| :--- | ---: | ---: |
| 00.00–03.59 | 770 | %11,16 |
| 04.00–07.59 | 543 | %7,87 |
| 08.00–11.59 | 1.261 | %18,28 |
| 12.00–15.59 | 1.483 | %21,50 |
| 16.00–19.59 | 1.835 | %26,60 |
| 20.00–23.59 | 1.007 | %14,60 |

## 5. Tekrar analizi

### 5.1. API içi tekrarlar

| Kapsam | Örnek | Benzersiz | Tekrarlanan metin | Ek kopya | Tekrar oranı | Yalnız burada |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mediastack | 1.519 | 1.394 | 80 | 125 | %8,23 | 1.393 |
| GNews | 651 | 607 | 25 | 44 | %6,76 | 575 |
| NewsAPI | 4.729 | 4.031 | 503 | 698 | %14,76 | 3.998 |

Bir metin üç kez görüldüğünde bir tekrarlanan metin ve iki ek kopya sayılır. **900 ek kopyanın** 867 tanesi API içinde, 33 tanesi API kapsamları birleştirilirken ortaya çıktı.

### 5.2. API’ler arası kesişim

| A | B | Ortak | Ortak etiketli | Ortak uygun | Ortak / birleşim |
| :--- | :--- | ---: | ---: | ---: | ---: |
| Mediastack | GNews | 0 | 0 | 0 | %0,00 |
| Mediastack | NewsAPI | 1 | 1 | 0 | %0,02 |
| GNews | NewsAPI | 32 | 32 | 3 | %0,69 |

Yalnız burada sütunu, diğer hiçbir grupta görünmeyen metinleri sayar. Bir haber üç grupta görünürse üç ikili kesişime de girer.

Üç API’nin tamamında ortak bir metin bulunmadı. [Deney çiftleri ve ayrıntılı kesişimler](exact_matches/report.md)

## 6. LLM ile eğitim içeriği uygunluğu

Gemini 4 Hydrogen Medium, başlık ve açıklamadan somut bir teknik beceri, araç veya yöntem çıkarılabiliyorsa 1 verir. Konu belirsizse veya teknik bilgi yetersizse karar 0 olur. Aynı metnin bütün kopyaları aynı kararı kullanır.

### 6.1. Kapsama göre uygunluk

| Kapsam | Benzersiz | Etiketli | Bekleyen | Uygun | 0 kararı | Uygunluk | Yalnız burada uygun | Uygun / istek |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mediastack | 1.394 | 1.394 | 0 | 8 | 1.386 | %0,57 | 8 | 0,12 |
| GNews | 607 | 607 | 0 | 93 | 514 | %15,32 | 90 | 0,63 |
| NewsAPI | 4.031 | 4.031 | 0 | 1.711 | 2.320 | %42,45 | 1.708 | 13,80 |

Birleşimde **1.809 uygun**, 4.190 olumsuz veya yetersiz ve 0 bekleyen metin var. Uygunluk yalnız etiketli metinler üzerinden hesaplandı. İstek başına uygun metin sayısı, şu ana kadar doğrulanan uygun metinlerin haber isteği sayısına bölümüdür.

### 6.2. Uygun haberlerin kategorileri

Kategoriler deney konusuna göre verildi. Aynı konudaki metinler kendi içinde tekilleştirildi.

| Konu | En çok uygun metin sağlayan yayıncı | Uygun yayıncı sayısı | Benzersiz | Etiketli | Uygun | Uygunluk |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| All | itnews (2) | 6 | 1.231 | 1.231 | 8 | %0,65 |
| Q1 Geliştirme | Github.com (118) | 202 | 892 | 892 | 513 | %57,51 |
| Q2 Web / Mobil | Github.com (69) | 180 | 810 | 810 | 464 | %57,28 |
| Q3 Bulut / DevOps | Amazon.com (42) | 38 | 147 | 147 | 100 | %68,03 |
| Q4 Veri mühendisliği | Github.com (47) | 127 | 735 | 735 | 302 | %41,09 |
| Q5 Yapay zekâ | Github.com (61) | 151 | 914 | 914 | 350 | %38,29 |
| Q6 Güvenlik | Biztoc.com (17) | 108 | 689 | 689 | 197 | %28,59 |
| Q7 Sistemler | Github.com (25) | 108 | 934 | 934 | 251 | %26,87 |
| Sources + News | Phys.org - News And Articles On Science And Technology (1) | 1 | 166 | 166 | 1 | %0,60 |
| Technology | — | 0 | 37 | 37 | 0 | %0,00 |

### 6.3. Uygun bulunan haber örnekleri

| Kapsam | UTC günü | Yayıncı | Haber başlığı |
| :--- | :--- | :--- | :--- |
| Mediastack | 2026-12-10 | Phys.org - News And Articles On Science And Technology | [Scientists convert CO₂ and waste carbon into CO via electrified catalysis](<https://phys.org/news/2026-12-scientists-carbon-electrified-catalysis.html>) |
| GNews | 2026-12-04 | Natural News | [Weight AI Model Ergo, Entering Coding and Agent Market – NaturalNews.com](<https://www.naturalnews.com/2026-12-04-amazon-releases-ai-model-ergo-coding-agent.html>) |
| NewsAPI | 2026-11-30 | Ubergizmo | [Android Apps Are Back On Windows 11 26H2 Thanks To This Simple Free Tool](<https://www.ubergizmo.com/2026/11/android-apps-windows-11/>) |

## 7. Bulgular ve sınırlılıklar

### 7.1. Temel bulgular

NewsAPI grubunda diğer gruplarda bulunmayan **3.998 metin** var. Örnek genelinde 1.258 yayıncı adı görüldü. 38 kayıtta açıklama eksik.

En büyük kesişim GNews ve NewsAPI arasında görüldü (**32 ortak metin**). Bu kesitte en fazla uygun metni **NewsAPI** sağladı. Etiketlenen 4.031 metnin 1.711 tanesi uygun bulundu. Yayınların en yoğun olduğu saat 17.00–17.59 UTC idi (496 kayıt, %7,19).

### 7.2. Sınırlılıklar

Rastgele sayfa seçimi günün bütün saatlerine eşit ağırlık vermez. Aynı sayfadaki haberler yakın saatlerde yayımlanmış olabilir. Aynı olayı farklı başlık veya açıklamayla aktaran metinler ayrı sayılır.

**6 işte seçilen sayfaya erişilemedi.** İlk sayfa bu işlerde örnek yerine kullanılmadı.

| API | UTC günü | Sorgu | Durum | Seçilen sayfa | Eşleşme | Ham kayıt |
| :--- | :--- | :--- | :--- | ---: | ---: | ---: |
| NewsAPI | 2026-11-30 | Q5 | HTTP 426 maximumResultsReached — sonuç sınırı aşıldı. | 2 | 152 | 100 |
| NewsAPI | 2026-12-01 | Q1 | HTTP 426 maximumResultsReached — sonuç sınırı aşıldı. | 2 | 129 | 100 |
| NewsAPI | 2026-12-03 | Q6 | HTTP 426 maximumResultsReached — sonuç sınırı aşıldı. | 2 | 156 | 100 |
| NewsAPI | 2026-12-04 | Q5 | HTTP 426 maximumResultsReached — sonuç sınırı aşıldı. | 2 | 125 | 100 |
| NewsAPI | 2026-12-07 | Q5 | HTTP 426 maximumResultsReached — sonuç sınırı aşıldı. | 2 | 194 | 100 |
| NewsAPI | 2026-12-11 | Q5 | HTTP 426 maximumResultsReached — sonuç sınırı aşıldı. | 2 | 121 | 100 |

## 8. API istek maliyeti ve 30 günlük tahmin

İstek kaydında **339 haber isteği** ve ayrıca 18 dönem sayımı var. Toplam **357 istek**. Haber istekleri yeniden denemeleri de içerir.

| Kapsam | Planlı iş | Haber isteği | Günlük tepe¹ | 30 gün ilk sayfa | 30 gün gözlenen hız |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Mediastack | 56 | 68 | 5 | 120 | 146 |
| GNews | 98 | 147 | 13 | 210 | 315 |
| NewsAPI | 98 | 124 | 11 | 210 | 266 |
| **Toplam** | 252 | 339 | 29 | 540 | 727 |

¹ Tepe, aynı haber günü için yapılan en yüksek istek sayısıdır. İsteklerin gönderildiği takvim günündeki kota tüketimini göstermez.

İlk sayfa tahmininde her iş bir istek gerektirir. İkinci tahminde gözlenen haber isteği sayısı gün sayısına bölünüp 30 ile çarpılır. Satırlar ve toplam ayrı ayrı yukarı yuvarlanır. Dönem sayımı ve model kullanımı tahminin dışındadır.

## 9. Genel değerlendirme ve sonuç

NewsAPI en geniş örneği sağladı. Diğer iki API birlikte bu örneğe **1.968 farklı metin** ekledi. Bu ek metinlerin **98 tanesi** teknik eğitim için uygun bulundu. Sayfa boyutları ve yayıncı kapsamları farklı olduğu için bu karşılaştırma yalnız incelenen örneği temsil eder.

[Birleşik veri](../data/all_articles.csv) · [İstek günlüğü](../data/requests.jsonl)
