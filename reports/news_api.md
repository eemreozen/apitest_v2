# NewsAPI — Veri Toplama Deney Raporu

**İnceleme dönemi** 29.11.2026 – 12.12.2026 (14 gün, UTC)  
**Veri kesiti** 14.12.2026 16:09:01 UTC · Etiketleme 3.723/3.723

[Mediastack API](mediastack_api.md) · [GNews API](gnew_api.md) · [Genel rapor](genel.md)

## Terimler ve sayım kuralları

- **Deney** bir sorgu veya filtre grubudur. **İş** bir UTC günü için tek bir filtrenin çalıştırılmasıdır. **İstek** API’ye yapılan her çağrıdır. Bir iş birden fazla istek gerektirebilir.
- **Eşleşme** API’nin bildirdiği sonuç sayısıdır. **Ham kayıt** indirilen sayfalardaki tüm haberleri, **örnek** seçilen sayfalarda kaynak filtresinden geçen haberleri sayar.
- **Kayıt** veri kümesindeki bir satırdır. Başlık ve açıklama temizlendikten sonra iki alan da aynıysa bu satırlar ilgili grupta tek bir **benzersiz metin** sayılır.
- **Tekrarlanan metin** birden fazla kayıtta görülen haberdir. **Ek kopya** ilk kayıttan sonraki her kayıttır. Aynı haber üç kez gelirse 3 kayıt, 1 benzersiz metin, 1 tekrarlanan metin ve 2 ek kopya olur.
- **Kesişim** iki API veya deneyde de bulunan ortak metinleri gösterir. **Birleşim** tüm gruplardaki metinleri bir araya getirir ve her metni bir kez sayar.
- **Etiketli** sütunu modelin değerlendirdiği metinleri, **bekleyen** sütunu henüz değerlendirmediklerini sayar. Model somut bir teknik eğitim konusu belirleyebildiyse **uygun (1)**, bilgi yetersizse veya içerik konu dışıysa **0** verir.
- **Yalnız burada** diğer hiçbir grupta bulunmayan metinleri gösterir. **Yalnız burada uygun** bunların eğitim için uygun bulunan kısmıdır.
- **Uygunluk** etiketlenen metinlerin yüzde kaçının uygun bulunduğunu gösterir. **Uygun / istek** uygun metin sayısının haber isteği sayısına bölümüdür.

## NewsAPI uç noktaları

### `GET /v2/everything` — Geçmiş haberlerde arama

[NewsAPI](https://newsapi.org/docs/endpoints/everything) için istek adresi `https://newsapi.org/v2/everything`. İlk yanıttaki `totalResults` eşleşme sayısını, her yanıtın `articles` alanı o sayfadaki haberleri verir. Sayfa başına en fazla **100** kayıt istendi.

## Özet

**4.355 kayıt içinde 3.723 benzersiz metin** bulundu. En fazla benzersiz metin Q7 Sistemler kapsamında görüldü (806). Toplam 98 işin 92 tanesi tamamlandı.

Etiketlenen 3.723 metnin **1.425 tanesi (%38,28)** teknik eğitim konusu olarak değerlendirildi. Etiketleme tamamlandı.

## 1. Amaç ve deney tasarımı

Amaç, teknik eğitim konusu olabilecek haberleri hangi kaynak ve sorguların sağladığını ölçmek. Her UTC günü ve filtre için önce en yeni sayfa alındı. Erişilebilir sayfalar arasından seçilen sayfa farklıysa ikinci bir istek yapıldı. Yalnız seçilen sayfadaki haberler örneğe girdi.

### GitHub kaynak filtresi

Seçilen sayfalardaki 4.729 kayıttan **374 GitHub proje kaydını** çıkardık. Depo, commit, Gist, sürüm ve proje sayfalarını haber olarak saymadık. GitHub Blog yazılarını, tekil Discussions gönderilerini ve GitHub Pages üzerindeki yazı biçimli bağlantıları koruduk. Başka yayıncıların GitHub hakkında yazdığı haberler de örnekte kaldı. Filtreyi haber adresine göre uyguladık. API eşleşmeleri, ham indirme ve istek sayıları değişmedi.

### 1.1. Haberleri nasıl karşılaştırdık?

Başlığı ve açıklamayı ayrı ayrı temizledik. Unicode NFC uyguladık, görünmez ayraçları kaldırdık ve art arda gelen boşlukları tek boşluğa indirdik. Harf büyüklüğünü ve noktalama işaretlerini koruduk. Bir haberin iki kaydını aynı saymak için her iki alanın da eşleşmesini şart koştuk.

## 2. Arama kapsamı ve sayfa seçimi (`/v2/everything`)

### 2.1. Ortak sorgu parametreleri

`language=en`, `pageSize=100`, `searchIn=title,description`, `excludeDomains=pypi.org`, `sortBy=publishedAt`

Başlık ve açıklama alanlarında İngilizce arama yapıldı. Her sorgu için `from` ve `to` aynı UTC gününü kapsadı. NewsAPI aramasında pypi.org dışarıda bırakıldı.

### 2.2. Sayfa seçiminin sonuçları

Bu çalışma geçmiş haberlerin günlük aramasını kapsıyor. Manşet ve yayıncı keşfi için ayrı veri toplanmadı.

| Sonuç | İş sayısı |
| :--- | ---: |
| İlk sayfadan örnek alındı | 91 |
| Sonraki sayfalardan örnek alındı | 0 |
| Tamamlandı, örnek boş | 1 |
| Tamamlanamadı | 6 |

## 3. Anahtar kelimeyle haber toplama (`/v2/everything`)

| Deney | Arama ifadesi (`q`) | Karakter |
| :--- | :--- | ---: |
| Q1 Geliştirme | `"open source" OR "open-source" OR "developer tools" OR SDK OR "programming language" OR compiler OR debugger OR toolchain OR "package manager" OR "code editor" OR "software library" OR "unit testing"` | 199 |
| Q2 Web / Mobil | `"web development" OR frontend OR backend OR "web framework" OR "mobile development" OR "app development" OR "web components" OR API OR APIs OR "web server" OR "UI library" OR microservices` | 188 |
| Q3 Bulut / DevOps | `DevOps OR "CI/CD" OR serverless OR "container orchestration" OR "infrastructure as code" OR observability OR "distributed tracing" OR "service mesh" OR "cloud native" OR "edge computing" OR GitOps` | 196 |
| Q4 Veri mühendisliği | `database OR databases OR SQL OR NoSQL OR "query engine" OR "data pipeline" OR "stream processing" OR "data warehouse" OR "data lake" OR "vector search" OR "data engineering" OR "data processing"` | 194 |
| Q5 Yapay zekâ | `"machine learning" OR LLM OR LLMs OR "AI agents" OR "AI agent" OR inference OR "fine-tuning" OR embeddings OR "deep learning" OR MLOps OR "generative AI" OR "neural network" OR "computer vision"` | 194 |
| Q6 Güvenlik | `"application security" OR "secure coding" OR "memory safety" OR cryptography OR "API security" OR passkeys OR OAuth OR "zero trust" OR "static analysis" OR "software supply chain" OR "code signing"` | 197 |
| Q7 Sistemler | `"embedded systems" OR microcontroller OR firmware OR "operating system" OR kernel OR "device driver" OR RTOS OR "GPU programming" OR "parallel computing" OR robotics OR "digital twin"` | 183 |

## 4. Haber hacmi ve dağılımı

### 4.1. Yaklaşımların karşılaştırılması

“Haber sayıları” sütununda sırasıyla **API’nin bildirdiği / indirilen / analize giren** kayıt sayıları yer alır.

| Kapsam | Biten / planlanan iş | İstek | Haber sayıları | Benzersiz | Yayıncı | Açıklamasız | Örnek alınan gün | Benzersiz / istek |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Q1 Geliştirme | 13/14 | 17 | 956/922/680 | 663 | 286 | 2 | 13 | 39,00 |
| Q2 Web / Mobil | 14/14 | 14 | 783/783/713 | 684 | 261 | 2 | 14 | 48,86 |
| Q3 Bulut / DevOps | 14/14 | 14 | 133/133/126 | 119 | 54 | 0 | 13 | 8,50 |
| Q4 Veri mühendisliği | 14/14 | 17 | 700/685/635 | 594 | 232 | 0 | 14 | 34,94 |
| Q5 Yapay zekâ | 10/14 | 27 | 2.017/1.228/763 | 727 | 269 | 4 | 10 | 26,93 |
| Q6 Güvenlik | 13/14 | 18 | 765/706/592 | 573 | 159 | 10 | 13 | 31,83 |
| Q7 Sistemler | 14/14 | 17 | 875/872/846 | 806 | 218 | 2 | 14 | 47,41 |

### 4.2. Günlük haber sayıları

Her hücrede sırasıyla **API’nin bildirdiği / indirilen / analize giren** kayıt sayıları gösterilir.

| UTC günü | Q1 | Q2 | Q3 | Q4 | Q5 | Q6 | Q7 | Toplam |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2026-11-29 | 25/25/21 | 32/32/32 | 8/8/8 | 49/49/47 | 81/81/74 | 16/16/16 | 46/45/44 | 257/256/242 |
| 2026-11-30 | 104/100/84 | 67/67/61 | 9/9/9 | 50/50/47 | 152/100/0† | 39/38/38 | 73/73/70 | 494/437/309 |
| 2026-12-01 | 129/100/0† | 87/87/82 | 33/33/31 | 112/99/96 | 271/99/95 | 66/66/66 | 98/98/97 | 796/582/467 |
| 2026-12-02 | 82/82/64 | 76/76/66 | 17/17/17 | 74/74/65 | 198/100/91 | 33/33/32 | 65/65/65 | 545/447/400 |
| 2026-12-03 | 57/57/42 | 53/53/48 | 6/6/5 | 51/51/47 | 158/100/90 | 156/100/0† | 65/65/62 | 546/432/294 |
| 2026-12-04 | 57/57/48 | 67/67/63 | 2/2/2 | 58/58/56 | 125/100/0† | 76/76/75 | 58/58/56 | 443/418/300 |
| 2026-12-05 | 36/36/33 | 32/32/29 | 1/1/0 | 16/15/12 | 38/37/35 | 48/48/47 | 35/35/33 | 206/204/189 |
| 2026-12-06 | 46/46/40 | 18/18/15 | 3/3/3 | 18/18/18 | 52/52/47 | 46/46/46 | 34/34/33 | 217/217/202 |
| 2026-12-07 | 82/81/71 | 70/70/66 | 17/17/16 | 58/58/54 | 194/100/0† | 77/77/76 | 67/66/63 | 565/469/346 |
| 2026-12-08 | 92/92/77 | 65/65/56 | 9/9/8 | 53/53/49 | 193/99/91 | 81/79/73 | 79/78/76 | 572/475/430 |
| 2026-12-09 | 84/84/66 | 77/77/63 | 10/10/10 | 50/49/43 | 201/99/93 | 66/66/64 | 82/82/79 | 570/467/418 |
| 2026-12-10 | 60/60/52 | 61/61/58 | 10/10/10 | 52/52/48 | 171/99/93 | 31/31/29 | 69/69/68 | 454/382/358 |
| 2026-12-11 | 64/64/50 | 61/61/58 | 6/6/6 | 47/47/41 | 121/100/0† | 18/18/18 | 67/67/65 | 384/363/238 |
| 2026-12-12 | 38/38/32 | 17/17/16 | 2/2/1 | 12/12/12 | 62/62/54 | 12/12/12 | 37/37/35 | 180/180/162 |
| **Toplam** | 956/922/680 | 783/783/713 | 133/133/126 | 700/685/635 | 2.017/1.228/763 | 765/706/592 | 875/872/846 | 6.229/5.329/4.355 |

† En az bir iş tamamlanamadı. Bilinen eşleşmeler ve indirilen kayıtlar toplama dahil. Erişilemeyen sayfadan analize kayıt eklenmedi.

### 4.3. Yayıncı dağılımı

En çok kayıt sağlayan 10 yayıncı, kayıtlardaki adlarıyla sayıldı. Adı eksik olan yayıncılar için bağlantının alan adı kullanıldı.

| Yayıncı | Örnek | Benzersiz | Etiketli | Uygun |
| :--- | ---: | ---: | ---: | ---: |
| Biztoc.com | 474 | 464 | 464 | 43 |
| Amazon.com | 191 | 133 | 133 | 123 |
| Slashdot.org | 138 | 121 | 121 | 31 |
| Unity.com | 94 | 84 | 84 | 47 |
| Kernel.org | 94 | 92 | 92 | 5 |
| The Times of India | 83 | 83 | 83 | 7 |
| SiliconANGLE News | 83 | 70 | 70 | 30 |
| Google News | 74 | 72 | 72 | 14 |
| Lockergnome.com | 61 | 54 | 54 | 44 |
| Wccftech | 55 | 45 | 45 | 23 |

### 4.4. Seçilen sayfalar ve yayın saatleri

İçinde haber bulunan seçili sayfalar, sayfa numarasına göre sayıldı.

| Sayfa | 1 |
| :--- | ---: |
| İş | 91 |

| Yayın saati (UTC) | 00.00–03.59 | 04.00–07.59 | 08.00–11.59 | 12.00–15.59 | 16.00–19.59 | 20.00–23.59 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Kayıt | 512 | 347 | 638 | 1.038 | 1.096 | 724 |

## 5. Tekrar analizi

### 5.1. Deney içi tekrarlar

| Kapsam | Örnek | Benzersiz | Tekrarlanan metin | Ek kopya | Yalnız burada |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Q1 Geliştirme | 680 | 663 | 12 | 17 | 501 |
| Q2 Web / Mobil | 713 | 684 | 12 | 29 | 507 |
| Q3 Bulut / DevOps | 126 | 119 | 3 | 7 | 62 |
| Q4 Veri mühendisliği | 635 | 594 | 11 | 41 | 452 |
| Q5 Yapay zekâ | 763 | 727 | 27 | 36 | 609 |
| Q6 Güvenlik | 592 | 573 | 18 | 19 | 515 |
| Q7 Sistemler | 846 | 806 | 19 | 40 | 714 |

**632 ek kopyanın** 189 tanesi deney içinde, 443 tanesi deney kapsamları birleştirilirken ortaya çıktı.

### 5.2. Deneyler arası kesişim

| A | B | Ortak | Ortak etiketli | Ortak uygun |
| :--- | :--- | ---: | ---: | ---: |
| Q1 | Q2 | 68 | 68 | 47 |
| Q1 | Q3 | 15 | 15 | 11 |
| Q1 | Q4 | 40 | 40 | 30 |
| Q1 | Q5 | 32 | 32 | 22 |
| Q1 | Q6 | 16 | 16 | 11 |
| Q1 | Q7 | 43 | 43 | 32 |
| Q2 | Q3 | 19 | 19 | 16 |
| Q2 | Q4 | 66 | 66 | 46 |
| Q2 | Q5 | 41 | 41 | 25 |
| Q2 | Q6 | 21 | 21 | 14 |
| Q2 | Q7 | 29 | 29 | 23 |
| Q3 | Q4 | 26 | 26 | 21 |
| Q3 | Q5 | 10 | 10 | 10 |
| Q3 | Q6 | 8 | 8 | 8 |
| Q3 | Q7 | 11 | 11 | 7 |
| Q4 | Q5 | 40 | 40 | 23 |
| Q4 | Q6 | 12 | 12 | 8 |
| Q4 | Q7 | 14 | 14 | 8 |
| Q5 | Q6 | 15 | 15 | 6 |
| Q5 | Q7 | 16 | 16 | 11 |
| Q6 | Q7 | 11 | 11 | 5 |

Bir haber üç grupta görünürse üç ikili kesişime de girer.

## 6. LLM ile eğitim içeriği uygunluğu

Gemini 4 Hydrogen Medium, başlık ve açıklamadan somut bir teknik beceri, araç veya yöntem çıkarılabiliyorsa 1 verir. Konu belirsizse veya teknik bilgi yetersizse karar 0 olur. Aynı metnin bütün kopyaları aynı kararı kullanır.

### 6.1. Deney bazında uygunluk

| Kapsam | Benzersiz | Etiketli / bekleyen | Uygun / 0 kararı | Uygunluk | Yalnız burada uygun | Uygun / istek | Uygun yayıncı | En çok uygun metin sağlayan yayıncı |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Q1 Geliştirme | 663 | 663/0 | 367/296 | %55,35 | 252 | 21,59 | 189 | Lockergnome.com (30) |
| Q2 Web / Mobil | 684 | 684/0 | 387/297 | %56,58 | 259 | 27,64 | 174 | Amazon.com (50) |
| Q3 Bulut / DevOps | 119 | 119/0 | 88/31 | %73,95 | 41 | 6,29 | 34 | Amazon.com (42) |
| Q4 Veri mühendisliği | 594 | 594/0 | 244/350 | %41,08 | 145 | 14,35 | 118 | Amazon.com (38) |
| Q5 Yapay zekâ | 727 | 727/0 | 266/461 | %36,59 | 192 | 9,85 | 135 | Amazon.com (27) |
| Q6 Güvenlik | 573 | 573/0 | 164/409 | %28,62 | 127 | 9,11 | 92 | Biztoc.com (17) |
| Q7 Sistemler | 806 | 806/0 | 218/588 | %27,05 | 156 | 12,82 | 102 | Lockergnome.com (12) |

Birleşimde **1.425 uygun**, 2.298 olumsuz veya yetersiz ve 0 bekleyen metin var.

### 6.2. Uygun bulunan haber örnekleri

| Kapsam | UTC günü | Yayıncı | Haber başlığı |
| :--- | :--- | :--- | :--- |
| Q1 Geliştirme | 2026-11-30 | Ubergizmo | [Android Apps Are Back On Windows 11 26H2 Thanks To This Simple Free Tool](<https://www.ubergizmo.com/2026/11/android-apps-windows-11/>) |
| Q2 Web / Mobil | 2026-12-07 | Help Net Security | [Anthropic tests digital tripwires for AI agents escaping their sandboxes](<https://www.helpnetsecurity.com/2026/12/07/anthropic-ai-agent-sandbox-escapes-testing/>) |
| Q3 Bulut / DevOps | 2026-12-01 | Amazon.com | [Amazon Redshift extension for DuckDB brings warehouse scale to local SQL](<https://aws.amazon.com/about-aws/whats-new/2026/12/amazon-redshift-duckdb-extension/>) |
| Q4 Veri mühendisliği | 2026-12-11 | Amazon.com | [Performant, low-cost trillion-vector search on Amazon OpenSearch Service](<https://aws.amazon.com/blogs/big-data/performant-low-cost-trillion-vector-search-on-amazon-opensearch-service/>) |
| Q5 Yapay zekâ | 2026-12-01 | Seeingml.com | [Show HN: SeeingML – 38 interactive visual guides to ML, from OLS to LLMs](<https://seeingml.com/>) |
| Q6 Güvenlik | 2026-12-07 | CryptoSlate | [The race to break Bitcoin’s cryptography now has a real time leaderboard](<https://cryptoslate.com/where-im-watching-the-daily-challenge-to-break-bitcoins-signature-math/>) |
| Q7 Sistemler | 2026-12-02 | Richyen.com | [Richard Yen: PostgreSQL 19 GIN VACUUM: When the Index Outgrows the Cache](<http://richyen.com/postgres/2026/12/02/postgresql_gin_vacuum.html>) |

## 7. Bulgular ve sınırlılıklar

### 7.1. Temel bulgular

Q7 Sistemler grubunda diğer gruplarda bulunmayan **714 metin** var. Örnek genelinde 811 yayıncı adı görüldü. 20 kayıtta açıklama eksik.

En büyük kesişim Q1 Geliştirme ve Q2 Web / Mobil arasında görüldü (**68 ortak metin**). Bu kesitte en fazla uygun metni **Q2 Web / Mobil** sağladı. Etiketlenen 684 metnin 387 tanesi uygun bulundu. Yayınların en yoğun olduğu saat 14.00–14.59 UTC idi (341 kayıt).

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

İstek kaydında **124 haber isteği** ve ayrıca 7 dönem sayımı var. Toplam **131 istek**. Haber istekleri yeniden denemeleri de içerir.

| Kapsam | Planlı iş | Haber isteği | Günlük tepe¹ | 30 gün ilk sayfa | 30 gün gözlenen hız |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Q1 Geliştirme | 14 | 17 | 3 | 30 | 37 |
| Q2 Web / Mobil | 14 | 14 | 1 | 30 | 30 |
| Q3 Bulut / DevOps | 14 | 14 | 1 | 30 | 30 |
| Q4 Veri mühendisliği | 14 | 17 | 2 | 30 | 37 |
| Q5 Yapay zekâ | 14 | 27 | 3 | 30 | 58 |
| Q6 Güvenlik | 14 | 18 | 3 | 30 | 39 |
| Q7 Sistemler | 14 | 17 | 2 | 30 | 37 |
| **Toplam** | 98 | 124 | 11 | 210 | 266 |

¹ Tepe, aynı haber günü için yapılan en yüksek istek sayısıdır. İsteklerin gönderildiği takvim günündeki kota tüketimini göstermez.

İlk sayfa tahmininde her iş bir istek gerektirir. İkinci tahminde gözlenen haber isteği sayısı gün sayısına bölünüp 30 ile çarpılır. Satırlar ve toplam ayrı ayrı yukarı yuvarlanır. Dönem sayımı ve model kullanımı tahminin dışındadır.

## 9. Genel değerlendirme ve sonuç

Q7 Sistemler sorgusunda 806 benzersiz metin bulundu. Bunların 714 tanesi yalnız bu sorguda görüldü. İkinci sayfaya erişim kısıtları özellikle yüksek hacimli sorguların temsilini azaltıyor.

Yalnız **Q2 Web / Mobil** kullanılsaydı 1.425 uygun metnin 387 tanesine ulaşılacaktı. Diğer gruplar 1.038 ek uygun metin sağladı.

[Birleşik veri](../data/all_articles.csv) · [İstek günlüğü](../data/requests.jsonl)
