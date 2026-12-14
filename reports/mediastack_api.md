# Mediastack API — Veri Toplama Deney Raporu

**İnceleme dönemi** 29.11.2026 – 12.12.2026 (14 gün, UTC)  
**Veri kesiti** 14.12.2026 16:09:01 UTC · Etiketleme 1.394/1.394

[GNews API](gnew_api.md) · [NewsAPI](news_api.md) · [Genel rapor](genel.md)

## Terimler ve sayım kuralları

- **Deney** bir sorgu veya filtre grubudur. **İş** bir UTC günü için tek bir filtrenin çalıştırılmasıdır. **İstek** API’ye yapılan her çağrıdır. Bir iş birden fazla istek gerektirebilir.
- **Eşleşme** API’nin bildirdiği sonuç sayısıdır. **Ham kayıt** indirilen sayfalardaki tüm haberleri, **örnek** seçilen sayfalarda kaynak filtresinden geçen haberleri sayar.
- **Kayıt** veri kümesindeki bir satırdır. Başlık ve açıklama temizlendikten sonra iki alan da aynıysa bu satırlar ilgili grupta tek bir **benzersiz metin** sayılır.
- **Tekrarlanan metin** birden fazla kayıtta görülen haberdir. **Ek kopya** ilk kayıttan sonraki her kayıttır. Aynı haber üç kez gelirse 3 kayıt, 1 benzersiz metin, 1 tekrarlanan metin ve 2 ek kopya olur.
- **Kesişim** iki API veya deneyde de bulunan ortak metinleri gösterir. **Birleşim** tüm gruplardaki metinleri bir araya getirir ve her metni bir kez sayar.
- **Etiketli** sütunu modelin değerlendirdiği metinleri, **bekleyen** sütunu henüz değerlendirmediklerini sayar. Model somut bir teknik eğitim konusu belirleyebildiyse **uygun (1)**, bilgi yetersizse veya içerik konu dışıysa **0** verir.
- **Yalnız burada** diğer hiçbir grupta bulunmayan metinleri gösterir. **Yalnız burada uygun** bunların eğitim için uygun bulunan kısmıdır.
- **Uygunluk** etiketlenen metinlerin yüzde kaçının uygun bulunduğunu gösterir. **Uygun / istek** uygun metin sayısının haber isteği sayısına bölümüdür.

## Mediastack API uç noktaları

### `GET /mediastack/v1/news` — Haberler

[Mediastack](https://docs.apilayer.com/mediastack/docs/api-features) için istek adresi `https://api.apilayer.net/mediastack/v1/news`. İlk yanıttaki `pagination.total` eşleşme sayısını, her yanıtın `data` alanı o sayfadaki haberleri verir. Sayfa başına en fazla **100** kayıt istendi.

## Özet

**1.519 kayıt içinde 1.394 benzersiz metin** bulundu. En fazla benzersiz metin All kapsamında görüldü (1.231). Toplam 56 işin 56 tanesi tamamlandı.

Etiketlenen 1.394 metnin **8 tanesi (%0,57)** teknik eğitim konusu olarak değerlendirildi. Etiketleme tamamlandı.

## 1. Amaç ve deney tasarımı

Amaç, teknik eğitim konusu olabilecek haberleri hangi kaynak ve sorguların sağladığını ölçmek. Her UTC günü ve filtre için önce en yeni sayfa alındı. Erişilebilir sayfalar arasından seçilen sayfa farklıysa ikinci bir istek yapıldı. Yalnız seçilen sayfadaki haberler örneğe girdi.

### 1.1. Haberleri nasıl karşılaştırdık?

Başlığı ve açıklamayı ayrı ayrı temizledik. Unicode NFC uyguladık, görünmez ayraçları kaldırdık ve art arda gelen boşlukları tek boşluğa indirdik. Harf büyüklüğünü ve noktalama işaretlerini koruduk. Bir haberin iki kaydını aynı saymak için her iki alanın da eşleşmesini şart koştuk.

## 2. Yaklaşım A — Doğrudan haber toplama (`/news`)

`languages=en`, `limit=100`, `sort=published_desc`

All için kategori alanı boş bırakıldı. Technology için `categories=technology` kullanıldı. Her gün `date` değişti. Seçilen sayfanın başlangıç kaydı `offset` ile belirlendi.

## 3. Yaklaşım B — Yayıncı listesiyle haber toplama

### 3.1. Kaynak seçimi

Bu dönem `/sources` çağrısı yapılmadı. Hazır listedeki **28 yayıncı kodu** iki bağımsız filtreye ayrıldı.

| Grup | Yayıncı kodları | Sayı |
| :--- | :--- | ---: |
| S1 | advancedsciencenews, ars-technica, bbc, bermuda-wired, cnn, eos, eurekalert, foxnews, google-news, haaretz, independentsciencenews, livescience, phys, popsci, scidev, scienceandtechnologyresearchnews, sciencemag, sciencenewsforstudents, sciencenewsjournal, scitechdaily | 20 |
| S2 | sciworthy, skynews, tech, the-christian-science-monitor, theregister, undark, wired, xplorelifescience | 8 |

### 3.2. Yayıncı filtrelerinin sonuçları (`/news`)

“Haber sayıları” sütununda sırasıyla **API’nin bildirdiği / indirilen / analize giren** kayıt sayıları yer alır.

| Kapsam | Biten / planlanan iş | İstek | Haber sayıları | Benzersiz |
| :--- | ---: | ---: | ---: | ---: |
| Sources+News 1 | 14/14 | 14 | 162/162/162 | 162 |
| Sources+News 2 | 14/14 | 14 | 4/4/4 | 4 |

S1 ve S2, dağılım ve tekrar tablolarında tek bir Sources + News deneyi olarak birleştirildi.

## 4. Haber hacmi ve dağılımı

### 4.1. Yaklaşımların karşılaştırılması

“Haber sayıları” sütununda sırasıyla **API’nin bildirdiği / indirilen / analize giren** kayıt sayıları yer alır.

| Kapsam | Biten / planlanan iş | İstek | Haber sayıları | Benzersiz |
| :--- | ---: | ---: | ---: | ---: |
| All | 14/14 | 26 | 7.474/2.516/1.316 | 1.231 |
| Technology | 14/14 | 14 | 37/37/37 | 37 |
| Sources + News | 28/28 | 28 | 166/166/166 | 166 |

### 4.2. Günlük haber sayıları

Her hücrede sırasıyla **API’nin bildirdiği / indirilen / analize giren** kayıt sayıları gösterilir.

| UTC günü | All | Technology | Sources | Toplam |
| :--- | ---: | ---: | ---: | ---: |
| 2026-11-29 | 337/100/100 | 3/3/3 | 9/9/9 | 349/112/112 |
| 2026-11-30 | 562/200/100 | 6/6/6 | 18/18/18 | 586/224/124 |
| 2026-12-01 | 255/200/100 | 1/1/1 | 3/3/3 | 259/204/104 |
| 2026-12-02 | 578/200/100 | 6/6/6 | 14/14/14 | 598/220/120 |
| 2026-12-03 | 576/200/100 | 1/1/1 | 15/15/15 | 592/216/116 |
| 2026-12-04 | 636/200/100 | 4/4/4 | 12/12/12 | 652/216/116 |
| 2026-12-05 | 434/100/100 | 2/2/2 | 11/11/11 | 447/113/113 |
| 2026-12-06 | 461/200/100 | 0/0/0 | 6/6/6 | 467/206/106 |
| 2026-12-07 | 648/200/100 | 2/2/2 | 14/14/14 | 664/216/116 |
| 2026-12-08 | 929/200/100 | 2/2/2 | 13/13/13 | 944/215/115 |
| 2026-12-09 | 541/141/41 | 5/5/5 | 17/17/17 | 563/163/63 |
| 2026-12-10 | 559/200/100 | 1/1/1 | 19/19/19 | 579/220/120 |
| 2026-12-11 | 583/200/100 | 3/3/3 | 9/9/9 | 595/212/112 |
| 2026-12-12 | 375/175/75 | 1/1/1 | 6/6/6 | 382/182/82 |
| **Toplam** | 7.474/2.516/1.316 | 37/37/37 | 166/166/166 | 7.677/2.719/1.519 |

#### All deneyinde günlük kategori frekansları

| UTC günü | general | sports | technology | business | entertainment | health | science | politics | Toplam |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2026-11-29 | 87 | 10 | 1 | 1 | 1 | 0 | 0 | 0 | 100 |
| 2026-11-30 | 86 | 6 | 3 | 5 | 0 | 0 | 0 | 0 | 100 |
| 2026-12-01 | 90 | 6 | 1 | 1 | 2 | 0 | 0 | 0 | 100 |
| 2026-12-02 | 95 | 2 | 0 | 2 | 1 | 0 | 0 | 0 | 100 |
| 2026-12-03 | 92 | 3 | 0 | 1 | 3 | 1 | 0 | 0 | 100 |
| 2026-12-04 | 92 | 4 | 1 | 2 | 0 | 1 | 0 | 0 | 100 |
| 2026-12-05 | 93 | 4 | 0 | 0 | 2 | 0 | 0 | 1 | 100 |
| 2026-12-06 | 84 | 4 | 0 | 6 | 3 | 0 | 1 | 2 | 100 |
| 2026-12-07 | 93 | 5 | 0 | 2 | 0 | 0 | 0 | 0 | 100 |
| 2026-12-08 | 99 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 100 |
| 2026-12-09 | 40 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 41 |
| 2026-12-10 | 87 | 7 | 0 | 2 | 2 | 0 | 1 | 1 | 100 |
| 2026-12-11 | 97 | 2 | 0 | 1 | 0 | 0 | 0 | 0 | 100 |
| 2026-12-12 | 68 | 6 | 1 | 0 | 0 | 0 | 0 | 0 | 75 |

### 4.3. Yayıncı dağılımı

En çok kayıt sağlayan 10 yayıncı, kayıtlardaki adlarıyla sayıldı. Adı eksik olan yayıncılar için bağlantının alan adı kullanıldı.

| Yayıncı | Örnek | Benzersiz | Etiketli | Uygun |
| :--- | ---: | ---: | ---: | ---: |
| americanbankingnews | 145 | 145 | 145 | 0 |
| Berita Satu | 137 | 137 | 137 | 0 |
| dailymail | 81 | 78 | 78 | 0 |
| dvidshub | 69 | 69 | 69 | 0 |
| Jerusalem Post | 43 | 43 | 43 | 0 |
| Post | 28 | 28 | 28 | 0 |
| BBC | 25 | 21 | 21 | 0 |
| The Age | 22 | 18 | 18 | 0 |
| The Hindu | 21 | 21 | 21 | 0 |
| mailonsunday | 20 | 20 | 20 | 0 |

### 4.4. Seçilen sayfalar ve yayın saatleri

İçinde haber bulunan seçili sayfalar, sayfa numarasına göre sayıldı.

| Sayfa | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| İş | 33 | 4 | 2 | 3 | 1 | 1 | 1 |

| Yayın saati (UTC) | 00.00–03.59 | 04.00–07.59 | 08.00–11.59 | 12.00–15.59 | 16.00–19.59 | 20.00–23.59 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Kayıt | 126 | 84 | 449 | 170 | 541 | 149 |

## 5. Tekrar analizi

### 5.1. Deney içi tekrarlar

| Kapsam | Örnek | Benzersiz | Tekrarlanan metin | Ek kopya | Yalnız burada |
| :--- | ---: | ---: | ---: | ---: | ---: |
| All | 1.316 | 1.231 | 41 | 85 | 1.200 |
| Technology | 37 | 37 | 0 | 0 | 22 |
| Sources + News | 166 | 166 | 0 | 0 | 133 |

**125 ek kopyanın** 85 tanesi deney içinde, 40 tanesi deney kapsamları birleştirilirken ortaya çıktı.

### 5.2. Deneyler arası kesişim

| A | B | Ortak | Ortak etiketli | Ortak uygun |
| :--- | :--- | ---: | ---: | ---: |
| All | Technology | 7 | 7 | 0 |
| All | Sources | 25 | 25 | 1 |
| Technology | Sources | 9 | 9 | 0 |

Bir haber üç grupta görünürse üç ikili kesişime de girer.

## 6. LLM ile eğitim içeriği uygunluğu

Gemini 4 Hydrogen Medium, başlık ve açıklamadan somut bir teknik beceri, araç veya yöntem çıkarılabiliyorsa 1 verir. Konu belirsizse veya teknik bilgi yetersizse karar 0 olur. Aynı metnin bütün kopyaları aynı kararı kullanır.

### 6.1. Deney bazında uygunluk

| Kapsam | Benzersiz | Etiketli / bekleyen | Uygun / 0 kararı | Uygunluk | Yalnız burada uygun | Uygun / istek |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| All | 1.231 | 1.231/0 | 8/1.223 | %0,65 | 7 | 0,31 |
| Technology | 37 | 37/0 | 0/37 | %0,00 | 0 | 0,00 |
| Sources + News | 166 | 166/0 | 1/165 | %0,60 | 0 | 0,04 |

Birleşimde **8 uygun**, 1.386 olumsuz veya yetersiz ve 0 bekleyen metin var.

### 6.2. Kategorilere göre haber sayıları ve uygunluk

Kategoriler Mediastack’in haberle birlikte döndürdüğü değerlerdir.

| Kategori | Örnek | Benzersiz | Etiketli | Uygun | Uygunluk | Uygun yayıncı | En çok uygun metin sağlayan yayıncı |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| General | 1.283 | 1.199 | 1.199 | 7 | %0,58 | 5 | itnews (2) |
| Sports | 73 | 69 | 69 | 0 | %0,00 | 0 | — |
| Technology | 53 | 37 | 37 | 0 | %0,00 | 0 | — |
| Business | 43 | 41 | 41 | 0 | %0,00 | 0 | — |
| Entertainment | 28 | 22 | 22 | 0 | %0,00 | 0 | — |
| Health | 18 | 16 | 16 | 0 | %0,00 | 0 | — |
| Science | 14 | 13 | 13 | 1 | %7,69 | 1 | Phys.org - News And Articles On Science And Technology (1) |
| Politics | 7 | 5 | 5 | 0 | %0,00 | 0 | — |

### 6.3. Uygun bulunan haber örnekleri

| Kapsam | UTC günü | Yayıncı | Haber başlığı |
| :--- | :--- | :--- | :--- |
| All | 2026-12-10 | Phys.org - News And Articles On Science And Technology | [Scientists convert CO₂ and waste carbon into CO via electrified catalysis](<https://phys.org/news/2026-12-scientists-carbon-electrified-catalysis.html>) |

## 7. Bulgular ve sınırlılıklar

### 7.1. Temel bulgular

All grubunda diğer gruplarda bulunmayan **1.200 metin** var. Örnek genelinde 293 yayıncı adı görüldü. 14 kayıtta açıklama eksik.

En büyük kesişim All ve Sources + News arasında görüldü (**25 ortak metin**). Bu kesitte en fazla uygun metni **All** sağladı. Etiketlenen 1.231 metnin 8 tanesi uygun bulundu. Yayınların en yoğun olduğu saat 09.00–09.59 UTC idi (177 kayıt).

### 7.2. Sınırlılıklar

Rastgele sayfa seçimi günün bütün saatlerine eşit ağırlık vermez. Aynı sayfadaki haberler yakın saatlerde yayımlanmış olabilir. Aynı olayı farklı başlık veya açıklamayla aktaran metinler ayrı sayılır.

## 8. API istek maliyeti ve 30 günlük tahmin

İstek kaydında **68 haber isteği** ve ayrıca 4 dönem sayımı var. Toplam **72 istek**. Haber istekleri yeniden denemeleri de içerir.

| Kapsam | Planlı iş | Haber isteği | Günlük tepe¹ | 30 gün ilk sayfa | 30 gün gözlenen hız |
| :--- | ---: | ---: | ---: | ---: | ---: |
| All | 14 | 26 | 2 | 30 | 56 |
| Technology | 14 | 14 | 1 | 30 | 30 |
| Sources + News | 28 | 28 | 2 | 60 | 60 |
| **Toplam** | 56 | 68 | 5 | 120 | 146 |

¹ Tepe, aynı haber günü için yapılan en yüksek istek sayısıdır. İsteklerin gönderildiği takvim günündeki kota tüketimini göstermez.

İlk sayfa tahmininde her iş bir istek gerektirir. İkinci tahminde gözlenen haber isteği sayısı gün sayısına bölünüp 30 ile çarpılır. Satırlar ve toplam ayrı ayrı yukarı yuvarlanır. Dönem sayımı ve model kullanımı tahminin dışındadır.

## 9. Genel değerlendirme ve sonuç

All örneği 1.231 benzersiz metin sağladı. Technology ve yayıncı filtreleri bu örneğe **163 ek metin** kazandırdı. Bu sayı, dar filtrelerin günlük All örneğinde kaçan haberleri ne ölçüde yakaladığını gösterir.

Yalnız **All** kullanılsaydı 8 uygun metnin 8 tanesine ulaşılacaktı. Diğer gruplar 0 ek uygun metin sağladı.

[Birleşik veri](../data/all_articles.csv) · [İstek günlüğü](../data/requests.jsonl)
