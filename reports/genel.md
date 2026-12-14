# Üç API’nin karşılaştırması — Veri Toplama Deney Raporu

**İnceleme dönemi** 29.11.2026 – 12.12.2026 (14 gün, UTC)  
**Veri kesiti** 14.12.2026 16:09:01 UTC · Etiketleme 5.691/5.691

[Mediastack API](mediastack_api.md) · [GNews API](gnew_api.md) · [NewsAPI](news_api.md)

## Terimler ve sayım kuralları

- **Deney** bir sorgu veya filtre grubudur. **İş** bir UTC günü için tek bir filtrenin çalıştırılmasıdır. **İstek** API’ye yapılan her çağrıdır. Bir iş birden fazla istek gerektirebilir.
- **Eşleşme** API’nin bildirdiği sonuç sayısıdır. **Ham kayıt** indirilen sayfalardaki tüm haberleri, **örnek** seçilen sayfalarda kaynak filtresinden geçen haberleri sayar.
- **Kayıt** veri kümesindeki bir satırdır. Başlık ve açıklama temizlendikten sonra iki alan da aynıysa bu satırlar ilgili grupta tek bir **benzersiz metin** sayılır.
- **Tekrarlanan metin** birden fazla kayıtta görülen haberdir. **Ek kopya** ilk kayıttan sonraki her kayıttır. Aynı haber üç kez gelirse 3 kayıt, 1 benzersiz metin, 1 tekrarlanan metin ve 2 ek kopya olur.
- **Kesişim** iki API veya deneyde de bulunan ortak metinleri gösterir. **Birleşim** tüm gruplardaki metinleri bir araya getirir ve her metni bir kez sayar.
- **Etiketli** sütunu modelin değerlendirdiği metinleri, **bekleyen** sütunu henüz değerlendirmediklerini sayar. Model somut bir teknik eğitim konusu belirleyebildiyse **uygun (1)**, bilgi yetersizse veya içerik konu dışıysa **0** verir.
- **Yalnız burada** diğer hiçbir grupta bulunmayan metinleri gösterir. **Yalnız burada uygun** bunların eğitim için uygun bulunan kısmıdır.
- **Uygunluk** etiketlenen metinlerin yüzde kaçının uygun bulunduğunu gösterir. **Uygun / istek** uygun metin sayısının haber isteği sayısına bölümüdür.

## Kullanılan API uç noktaları

### `GET /mediastack/v1/news` — Haberler

[Mediastack](https://docs.apilayer.com/mediastack/docs/api-features) için istek adresi `https://api.apilayer.net/mediastack/v1/news`. İlk yanıttaki `pagination.total` eşleşme sayısını, her yanıtın `data` alanı o sayfadaki haberleri verir. Sayfa başına en fazla **100** kayıt istendi.

### `GET /api/v4/search` — Anahtar kelime araması

[GNews](https://docs.gnews.io/endpoints/search-endpoint) için istek adresi `https://gnews.io/api/v4/search`. İlk yanıttaki `totalArticles` eşleşme sayısını, her yanıtın `articles` alanı o sayfadaki haberleri verir. Sayfa başına en fazla **10** kayıt istendi.

### `GET /v2/everything` — Geçmiş haberlerde arama

[NewsAPI](https://newsapi.org/docs/endpoints/everything) için istek adresi `https://newsapi.org/v2/everything`. İlk yanıttaki `totalResults` eşleşme sayısını, her yanıtın `articles` alanı o sayfadaki haberleri verir. Sayfa başına en fazla **100** kayıt istendi.

## Özet

**6.525 kayıt içinde 5.691 benzersiz metin** bulundu. En fazla benzersiz metin NewsAPI kapsamında görüldü (3.723). Toplam 252 işin 246 tanesi tamamlandı.

Etiketlenen 5.691 metnin **1.523 tanesi (%26,76)** teknik eğitim konusu olarak değerlendirildi. Etiketleme tamamlandı.

## 1. Amaç ve deney tasarımı

Amaç, teknik eğitim konusu olabilecek haberleri hangi kaynak ve sorguların sağladığını ölçmek. Her UTC günü ve filtre için önce en yeni sayfa alındı. Erişilebilir sayfalar arasından seçilen sayfa farklıysa ikinci bir istek yapıldı. Yalnız seçilen sayfadaki haberler örneğe girdi.

### GitHub kaynak filtresi

Seçilen sayfalardaki 6.899 kayıttan **374 GitHub proje kaydını** çıkardık. Depo, commit, Gist, sürüm ve proje sayfalarını haber olarak saymadık. GitHub Blog yazılarını, tekil Discussions gönderilerini ve GitHub Pages üzerindeki yazı biçimli bağlantıları koruduk. Başka yayıncıların GitHub hakkında yazdığı haberler de örnekte kaldı. Filtreyi haber adresine göre uyguladık. API eşleşmeleri, ham indirme ve istek sayıları değişmedi.

### 1.1. Haberleri nasıl karşılaştırdık?

Başlığı ve açıklamayı ayrı ayrı temizledik. Unicode NFC uyguladık, görünmez ayraçları kaldırdık ve art arda gelen boşlukları tek boşluğa indirdik. Harf büyüklüğünü ve noktalama işaretlerini koruduk. Bir haberin iki kaydını aynı saymak için her iki alanın da eşleşmesini şart koştuk.

## 2. Kategori ve yayıncı filtreleri — Mediastack

All bütün kategorileri, Technology teknoloji akışını kapsar. Sources + News aynı yayıncı listesini iki gruba böler.

“Haber sayıları” sütununda sırasıyla **API’nin bildirdiği / indirilen / analize giren** kayıt sayıları yer alır.

| Kapsam | Biten / planlanan iş | İstek | Haber sayıları | Benzersiz |
| :--- | ---: | ---: | ---: | ---: |
| All | 14/14 | 26 | 7.474/2.516/1.316 | 1.231 |
| Technology | 14/14 | 14 | 37/37/37 | 37 |
| Sources+News 1 | 14/14 | 14 | 162/162/162 | 162 |
| Sources+News 2 | 14/14 | 14 | 4/4/4 | 4 |

## 3. Anahtar kelime araması — GNews ve NewsAPI

Her satır aynı konu grubunu iki API’de karşılaştırır. Son sütun yalnız o sorgunun iki örneğinde de bulunan metinleri sayar.

| Konu | GNews benzersiz | NewsAPI benzersiz | Ortak |
| :--- | ---: | ---: | ---: |
| Q1 Geliştirme | 90 | 663 | 3 |
| Q2 Web / Mobil | 58 | 684 | 2 |
| Q3 Bulut / DevOps | 22 | 119 | 1 |
| Q4 Veri mühendisliği | 97 | 594 | 6 |
| Q5 Yapay zekâ | 124 | 727 | 2 |
| Q6 Güvenlik | 113 | 573 | 11 |
| Q7 Sistemler | 109 | 806 | 7 |

## 4. Haber hacmi ve dağılımı

### 4.1. Yaklaşımların karşılaştırılması

“Haber sayıları” sütununda sırasıyla **API’nin bildirdiği / indirilen / analize giren** kayıt sayıları yer alır.

| Kapsam | Biten / planlanan iş | İstek | Haber sayıları | Benzersiz |
| :--- | ---: | ---: | ---: | ---: |
| Mediastack | 56/56 | 68 | 7.677/2.719/1.519 | 1.394 |
| GNews | 98/98 | 147 | 2.767/1.131/651 | 607 |
| NewsAPI | 92/98 | 124 | 6.229/5.329/4.355 | 3.723 |

### 4.2. Günlük haber sayıları

Her hücrede sırasıyla **API’nin bildirdiği / indirilen / analize giren** kayıt sayıları gösterilir.

| UTC günü | Mediastack | GNews | NewsAPI | Toplam |
| :--- | ---: | ---: | ---: | ---: |
| 2026-11-29 | 349/112/112 | 60/58/38 | 257/256/242 | 666/426/392 |
| 2026-11-30 | 586/224/124 | 201/102/62 | 494/437/309† | 1.281/763/495 |
| 2026-12-01 | 259/204/104 | 312/96/66 | 796/582/467† | 1.367/882/637 |
| 2026-12-02 | 598/220/120 | 260/103/43 | 545/447/400 | 1.403/770/563 |
| 2026-12-03 | 592/216/116 | 313/89/49 | 546/432/294† | 1.451/737/459 |
| 2026-12-04 | 652/216/116 | 187/74/54 | 443/418/300† | 1.282/708/470 |
| 2026-12-05 | 447/113/113 | 107/67/27 | 206/204/189 | 760/384/329 |
| 2026-12-06 | 467/206/106 | 82/53/43 | 217/217/202 | 766/476/351 |
| 2026-12-07 | 664/216/116 | 277/96/46 | 565/469/346† | 1.506/781/508 |
| 2026-12-08 | 944/215/115 | 239/81/41 | 572/475/430 | 1.755/771/586 |
| 2026-12-09 | 563/163/63 | 268/86/56 | 570/467/418 | 1.401/716/537 |
| 2026-12-10 | 579/220/120 | 232/79/49 | 454/382/358 | 1.265/681/527 |
| 2026-12-11 | 595/212/112 | 153/91/51 | 384/363/238† | 1.132/666/401 |
| 2026-12-12 | 382/182/82 | 76/56/26 | 180/180/162 | 638/418/270 |
| **Toplam** | 7.677/2.719/1.519 | 2.767/1.131/651 | 6.229/5.329/4.355 | 16.673/9.179/6.525 |

† En az bir iş tamamlanamadı. Bilinen eşleşmeler ve indirilen kayıtlar toplama dahil. Erişilemeyen sayfadan analize kayıt eklenmedi.

### 4.3. Yayıncı dağılımı

En çok kayıt sağlayan 10 yayıncı, kayıtlardaki adlarıyla sayıldı. Adı eksik olan yayıncılar için bağlantının alan adı kullanıldı.

| Yayıncı | Örnek | Benzersiz | Etiketli | Uygun |
| :--- | ---: | ---: | ---: | ---: |
| Biztoc.com | 474 | 464 | 464 | 43 |
| Amazon.com | 191 | 133 | 133 | 123 |
| americanbankingnews | 145 | 145 | 145 | 0 |
| Slashdot.org | 138 | 121 | 121 | 31 |
| Berita Satu | 137 | 137 | 137 | 0 |
| Unity.com | 94 | 84 | 84 | 47 |
| Kernel.org | 94 | 92 | 92 | 5 |
| SiliconANGLE News | 88 | 74 | 74 | 31 |
| The Times of India | 83 | 83 | 83 | 7 |
| dailymail | 81 | 78 | 78 | 0 |

### 4.4. Seçilen sayfalar ve yayın saatleri

İçinde haber bulunan seçili sayfalar, sayfa numarasına göre sayıldı.

| Sayfa | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 12 | 13 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| İş | 170 | 27 | 9 | 9 | 5 | 2 | 2 | 1 | 1 | 2 | 1 | 1 |

| Yayın saati (UTC) | 00.00–03.59 | 04.00–07.59 | 08.00–11.59 | 12.00–15.59 | 16.00–19.59 | 20.00–23.59 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Kayıt | 752 | 520 | 1.224 | 1.351 | 1.749 | 929 |

## 5. Tekrar analizi

### 5.1. API içi tekrarlar

| Kapsam | Örnek | Benzersiz | Tekrarlanan metin | Ek kopya | Yalnız burada |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Mediastack | 1.519 | 1.394 | 80 | 125 | 1.393 |
| GNews | 651 | 607 | 25 | 44 | 575 |
| NewsAPI | 4.355 | 3.723 | 446 | 632 | 3.690 |

**834 ek kopyanın** 801 tanesi API içinde, 33 tanesi API kapsamları birleştirilirken ortaya çıktı.

### 5.2. API’ler arası kesişim

| A | B | Ortak | Ortak etiketli | Ortak uygun |
| :--- | :--- | ---: | ---: | ---: |
| Mediastack | GNews | 0 | 0 | 0 |
| Mediastack | NewsAPI | 1 | 1 | 0 |
| GNews | NewsAPI | 32 | 32 | 3 |

Bir haber üç grupta görünürse üç ikili kesişime de girer.

Üç API’nin tamamında ortak bir metin bulunmadı. [Deney çiftleri ve ayrıntılı kesişimler](exact_matches/report.md)

## 6. LLM ile eğitim içeriği uygunluğu

Gemini 4 Hydrogen Medium, başlık ve açıklamadan somut bir teknik beceri, araç veya yöntem çıkarılabiliyorsa 1 verir. Konu belirsizse veya teknik bilgi yetersizse karar 0 olur. Aynı metnin bütün kopyaları aynı kararı kullanır.

### 6.1. API bazında uygunluk

| Kapsam | Benzersiz | Etiketli / bekleyen | Uygun / 0 kararı | Uygunluk | Yalnız burada uygun | Uygun / istek |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mediastack | 1.394 | 1.394/0 | 8/1.386 | %0,57 | 8 | 0,12 |
| GNews | 607 | 607/0 | 93/514 | %15,32 | 90 | 0,63 |
| NewsAPI | 3.723 | 3.723/0 | 1.425/2.298 | %38,28 | 1.422 | 11,49 |

Birleşimde **1.523 uygun**, 4.168 olumsuz veya yetersiz ve 0 bekleyen metin var.

### 6.2. Kategorilere göre haber sayıları ve uygunluk

Konu, haberin toplandığı deneyi gösterir. Aynı haber birden fazla sorguda bulunabilir.

| Konu | Örnek | Benzersiz | Etiketli | Uygun | Uygunluk | Uygun yayıncı | En çok uygun metin sağlayan yayıncı |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | 1.316 | 1.231 | 1.231 | 8 | %0,65 | 6 | itnews (2) |
| Q7 Sistemler | 963 | 908 | 908 | 225 | %24,78 | 106 | Lockergnome.com (12) |
| Q5 Yapay zekâ | 897 | 849 | 849 | 285 | %33,57 | 149 | Amazon.com (27) |
| Q1 Geliştirme | 773 | 750 | 750 | 391 | %52,13 | 202 | Lockergnome.com (30) |
| Q2 Web / Mobil | 773 | 740 | 740 | 396 | %53,51 | 180 | Amazon.com (50) |
| Q4 Veri mühendisliği | 733 | 685 | 685 | 253 | %36,93 | 126 | Amazon.com (38) |
| Q6 Güvenlik | 711 | 675 | 675 | 183 | %27,11 | 107 | Biztoc.com (17) |
| Sources + News | 166 | 166 | 166 | 1 | %0,60 | 1 | Phys.org - News And Articles On Science And Technology (1) |
| Q3 Bulut / DevOps | 156 | 140 | 140 | 93 | %66,43 | 37 | Amazon.com (42) |
| Technology | 37 | 37 | 37 | 0 | %0,00 | 0 | — |

### 6.3. Uygun bulunan haber örnekleri

| Kapsam | UTC günü | Yayıncı | Haber başlığı |
| :--- | :--- | :--- | :--- |
| Mediastack | 2026-12-10 | Phys.org - News And Articles On Science And Technology | [Scientists convert CO₂ and waste carbon into CO via electrified catalysis](<https://phys.org/news/2026-12-scientists-carbon-electrified-catalysis.html>) |
| GNews | 2026-12-04 | Natural News | [Weight AI Model Ergo, Entering Coding and Agent Market – NaturalNews.com](<https://www.naturalnews.com/2026-12-04-amazon-releases-ai-model-ergo-coding-agent.html>) |
| NewsAPI | 2026-11-30 | Ubergizmo | [Android Apps Are Back On Windows 11 26H2 Thanks To This Simple Free Tool](<https://www.ubergizmo.com/2026/11/android-apps-windows-11/>) |

## 7. Bulgular ve sınırlılıklar

### 7.1. Temel bulgular

NewsAPI grubunda diğer gruplarda bulunmayan **3.690 metin** var. Örnek genelinde 1.258 yayıncı adı görüldü. 38 kayıtta açıklama eksik.

En büyük kesişim GNews ve NewsAPI arasında görüldü (**32 ortak metin**). Bu kesitte en fazla uygun metni **NewsAPI** sağladı. Etiketlenen 3.723 metnin 1.425 tanesi uygun bulundu. Yayınların en yoğun olduğu saat 17.00–17.59 UTC idi (480 kayıt).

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
