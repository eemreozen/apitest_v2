# GNews API — Veri Toplama Deney Raporu

**İnceleme dönemi** 29.11.2026 – 12.12.2026 (14 gün, UTC)  
**Veri kesiti** 14.12.2026 16:09:01 UTC · Etiketleme 607/607

[Mediastack API](mediastack_api.md) · [NewsAPI](news_api.md) · [Genel rapor](genel.md)

## Terimler ve sayım kuralları

- **Deney** bir sorgu veya filtre grubudur. **İş** bir UTC günü için tek bir filtrenin çalıştırılmasıdır. **İstek** API’ye yapılan her çağrıdır. Bir iş birden fazla istek gerektirebilir.
- **Eşleşme** API’nin bildirdiği sonuç sayısıdır. **Ham kayıt** indirilen sayfalardaki tüm haberleri, **örnek** seçilen sayfalarda kaynak filtresinden geçen haberleri sayar.
- **Kayıt** veri kümesindeki bir satırdır. Başlık ve açıklama temizlendikten sonra iki alan da aynıysa bu satırlar ilgili grupta tek bir **benzersiz metin** sayılır.
- **Tekrarlanan metin** birden fazla kayıtta görülen haberdir. **Ek kopya** ilk kayıttan sonraki her kayıttır. Aynı haber üç kez gelirse 3 kayıt, 1 benzersiz metin, 1 tekrarlanan metin ve 2 ek kopya olur.
- **Kesişim** iki API veya deneyde de bulunan ortak metinleri gösterir. **Birleşim** tüm gruplardaki metinleri bir araya getirir ve her metni bir kez sayar.
- **Etiketli** sütunu modelin değerlendirdiği metinleri, **bekleyen** sütunu henüz değerlendirmediklerini sayar. Model somut bir teknik eğitim konusu belirleyebildiyse **uygun (1)**, bilgi yetersizse veya içerik konu dışıysa **0** verir.
- **Yalnız burada** diğer hiçbir grupta bulunmayan metinleri gösterir. **Yalnız burada uygun** bunların eğitim için uygun bulunan kısmıdır.
- **Uygunluk** etiketlenen metinlerin yüzde kaçının uygun bulunduğunu gösterir. **Uygun / istek** uygun metin sayısının haber isteği sayısına bölümüdür.

## GNews API uç noktaları

### `GET /api/v4/search` — Anahtar kelime araması

[GNews](https://docs.gnews.io/endpoints/search-endpoint) için istek adresi `https://gnews.io/api/v4/search`. İlk yanıttaki `totalArticles` eşleşme sayısını, her yanıtın `articles` alanı o sayfadaki haberleri verir. Sayfa başına en fazla **10** kayıt istendi.

## Özet

**651 kayıt içinde 607 benzersiz metin** bulundu. En fazla benzersiz metin Q5 Yapay zekâ kapsamında görüldü (124). Toplam 98 işin 98 tanesi tamamlandı.

Etiketlenen 607 metnin **93 tanesi (%15,32)** teknik eğitim konusu olarak değerlendirildi. Etiketleme tamamlandı.

## 1. Amaç ve deney tasarımı

Amaç, teknik eğitim konusu olabilecek haberleri hangi kaynak ve sorguların sağladığını ölçmek. Her UTC günü ve filtre için önce en yeni sayfa alındı. Erişilebilir sayfalar arasından seçilen sayfa farklıysa ikinci bir istek yapıldı. Yalnız seçilen sayfadaki haberler örneğe girdi.

### 1.1. Haberleri nasıl karşılaştırdık?

Başlığı ve açıklamayı ayrı ayrı temizledik. Unicode NFC uyguladık, görünmez ayraçları kaldırdık ve art arda gelen boşlukları tek boşluğa indirdik. Harf büyüklüğünü ve noktalama işaretlerini koruduk. Bir haberin iki kaydını aynı saymak için her iki alanın da eşleşmesini şart koştuk.

## 2. Arama kapsamı ve sayfa seçimi (`/api/v4/search`)

### 2.1. Ortak sorgu parametreleri

`lang=en`, `max=10`, `in=title,description`, `nullable=description,content,image`, `sortby=publishedAt`

Başlık ve açıklama alanlarında İngilizce arama yapıldı. Her sorgu için `from` ve `to` aynı UTC gününü kapsadı. Ülke filtresi kullanılmadı.

### 2.2. Sayfa seçiminin sonuçları

Bu çalışma geçmiş haberlerin günlük aramasını kapsıyor. Manşet ve yayıncı keşfi için ayrı veri toplanmadı.

| Sonuç | İş sayısı |
| :--- | ---: |
| İlk sayfadan örnek alındı | 46 |
| Sonraki sayfalardan örnek alındı | 48 |
| Tamamlandı, örnek boş | 4 |
| Tamamlanamadı | 0 |

## 3. Anahtar kelimeyle haber toplama (`/api/v4/search`)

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
| Q1 Geliştirme | 14/14 | 19 | 146/143/93 | 90 | 46 | 0 | 14 | 4,74 |
| Q2 Web / Mobil | 14/14 | 23 | 160/150/60 | 58 | 38 | 1 | 14 | 2,52 |
| Q3 Bulut / DevOps | 14/14 | 14 | 30/30/30 | 22 | 19 | 0 | 10 | 1,57 |
| Q4 Veri mühendisliği | 14/14 | 18 | 206/138/98 | 97 | 72 | 0 | 14 | 5,39 |
| Q5 Yapay zekâ | 14/14 | 27 | 1.199/264/134 | 124 | 78 | 0 | 14 | 4,59 |
| Q6 Güvenlik | 14/14 | 22 | 583/199/119 | 113 | 67 | 3 | 14 | 5,14 |
| Q7 Sistemler | 14/14 | 24 | 443/207/117 | 109 | 65 | 0 | 14 | 4,54 |

### 4.2. Günlük haber sayıları

Her hücrede sırasıyla **API’nin bildirdiği / indirilen / analize giren** kayıt sayıları gösterilir.

| UTC günü | Q1 | Q2 | Q3 | Q4 | Q5 | Q6 | Q7 | Toplam |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2026-11-29 | 8/8/8 | 4/4/4 | 0/0/0 | 5/5/5 | 22/20/10 | 5/5/5 | 16/16/6 | 60/58/38 |
| 2026-11-30 | 12/10/10 | 20/20/10 | 2/2/2 | 10/10/10 | 91/20/10 | 25/20/10 | 41/20/10 | 201/102/62 |
| 2026-12-01 | 21/20/10 | 19/19/9 | 7/7/7 | 32/10/10 | 134/20/10 | 41/10/10 | 58/10/10 | 312/96/66 |
| 2026-12-02 | 17/17/7 | 22/12/2 | 7/7/7 | 21/11/1 | 120/20/10 | 16/16/6 | 57/20/10 | 260/103/43 |
| 2026-12-03 | 13/13/3 | 6/6/6 | 2/2/2 | 8/8/8 | 110/20/10 | 139/20/10 | 35/20/10 | 313/89/49 |
| 2026-12-04 | 9/9/9 | 13/13/3 | 2/2/2 | 23/10/10 | 70/20/10 | 47/10/10 | 23/10/10 | 187/74/54 |
| 2026-12-05 | 12/12/2 | 13/13/3 | 0/0/0 | 5/5/5 | 28/18/8 | 45/15/5 | 4/4/4 | 107/67/27 |
| 2026-12-06 | 7/7/7 | 1/1/1 | 4/4/4 | 4/4/4 | 19/10/10 | 38/18/8 | 9/9/9 | 82/53/43 |
| 2026-12-07 | 11/11/1 | 12/12/2 | 3/3/3 | 14/10/10 | 101/20/10 | 77/20/10 | 59/20/10 | 277/96/46 |
| 2026-12-08 | 7/7/7 | 13/13/3 | 0/0/0 | 11/11/1 | 122/20/10 | 56/20/10 | 30/10/10 | 239/81/41 |
| 2026-12-09 | 7/7/7 | 9/9/9 | 1/1/1 | 9/9/9 | 157/20/10 | 50/20/10 | 35/20/10 | 268/86/56 |
| 2026-12-10 | 10/10/10 | 11/11/1 | 1/1/1 | 22/10/10 | 131/20/10 | 20/10/10 | 37/17/7 | 232/79/49 |
| 2026-12-11 | 8/8/8 | 12/12/2 | 1/1/1 | 27/20/10 | 58/20/10 | 19/10/10 | 28/20/10 | 153/91/51 |
| 2026-12-12 | 4/4/4 | 5/5/5 | 0/0/0 | 15/15/5 | 36/16/6 | 5/5/5 | 11/11/1 | 76/56/26 |
| **Toplam** | 146/143/93 | 160/150/60 | 30/30/30 | 206/138/98 | 1.199/264/134 | 583/199/119 | 443/207/117 | 2.767/1.131/651 |

### 4.3. Yayıncı dağılımı

En çok kayıt sağlayan 10 yayıncı, kayıtlardaki adlarıyla sayıldı. Adı eksik olan yayıncılar için bağlantının alan adı kullanıldı.

| Yayıncı | Örnek | Benzersiz | Etiketli | Uygun |
| :--- | ---: | ---: | ---: | ---: |
| The Economic Times | 41 | 39 | 39 | 6 |
| The Manila Times | 33 | 32 | 32 | 6 |
| XDA Developers | 22 | 22 | 22 | 5 |
| NewsBytes | 16 | 16 | 16 | 2 |
| Times of India | 15 | 15 | 15 | 2 |
| TechBullion | 13 | 12 | 12 | 6 |
| PR Newswire UK | 12 | 12 | 12 | 0 |
| Seeking Alpha | 12 | 12 | 12 | 0 |
| The Tribune | 11 | 11 | 11 | 0 |
| Livemint | 10 | 10 | 10 | 3 |

### 4.4. Seçilen sayfalar ve yayın saatleri

İçinde haber bulunan seçili sayfalar, sayfa numarasına göre sayıldı.

| Sayfa | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 12 | 13 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| İş | 46 | 23 | 7 | 6 | 4 | 1 | 1 | 1 | 1 | 2 | 1 | 1 |

| Yayın saati (UTC) | 00.00–03.59 | 04.00–07.59 | 08.00–11.59 | 12.00–15.59 | 16.00–19.59 | 20.00–23.59 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Kayıt | 114 | 89 | 137 | 143 | 112 | 56 |

## 5. Tekrar analizi

### 5.1. Deney içi tekrarlar

| Kapsam | Örnek | Benzersiz | Tekrarlanan metin | Ek kopya | Yalnız burada |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Q1 Geliştirme | 93 | 90 | 1 | 3 | 88 |
| Q2 Web / Mobil | 60 | 58 | 2 | 2 | 55 |
| Q3 Bulut / DevOps | 30 | 22 | 3 | 8 | 20 |
| Q4 Veri mühendisliği | 98 | 97 | 1 | 1 | 96 |
| Q5 Yapay zekâ | 134 | 124 | 5 | 10 | 120 |
| Q6 Güvenlik | 119 | 113 | 2 | 6 | 113 |
| Q7 Sistemler | 117 | 109 | 5 | 8 | 109 |

**44 ek kopyanın** 38 tanesi deney içinde, 6 tanesi deney kapsamları birleştirilirken ortaya çıktı.

### 5.2. Deneyler arası kesişim

| A | B | Ortak | Ortak etiketli | Ortak uygun |
| :--- | :--- | ---: | ---: | ---: |
| Q1 | Q2 | 0 | 0 | 0 |
| Q1 | Q3 | 0 | 0 | 0 |
| Q1 | Q4 | 0 | 0 | 0 |
| Q1 | Q5 | 2 | 2 | 0 |
| Q1 | Q6 | 0 | 0 | 0 |
| Q1 | Q7 | 0 | 0 | 0 |
| Q2 | Q3 | 1 | 1 | 1 |
| Q2 | Q4 | 1 | 1 | 0 |
| Q2 | Q5 | 1 | 1 | 0 |
| Q2 | Q6 | 0 | 0 | 0 |
| Q2 | Q7 | 0 | 0 | 0 |
| Q3 | Q4 | 0 | 0 | 0 |
| Q3 | Q5 | 1 | 1 | 1 |
| Q3 | Q6 | 0 | 0 | 0 |
| Q3 | Q7 | 0 | 0 | 0 |
| Q4 | Q5 | 0 | 0 | 0 |
| Q4 | Q6 | 0 | 0 | 0 |
| Q4 | Q7 | 0 | 0 | 0 |
| Q5 | Q6 | 0 | 0 | 0 |
| Q5 | Q7 | 0 | 0 | 0 |
| Q6 | Q7 | 0 | 0 | 0 |

Bir haber üç grupta görünürse üç ikili kesişime de girer.

## 6. LLM ile eğitim içeriği uygunluğu

Gemini 4 Hydrogen Medium, başlık ve açıklamadan somut bir teknik beceri, araç veya yöntem çıkarılabiliyorsa 1 verir. Konu belirsizse veya teknik bilgi yetersizse karar 0 olur. Aynı metnin bütün kopyaları aynı kararı kullanır.

### 6.1. Deney bazında uygunluk

| Kapsam | Benzersiz | Etiketli / bekleyen | Uygun / 0 kararı | Uygunluk | Yalnız burada uygun | Uygun / istek | Uygun yayıncı | En çok uygun metin sağlayan yayıncı |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Q1 Geliştirme | 90 | 90/0 | 24/66 | %26,67 | 24 | 1,26 | 17 | XDA Developers (4) |
| Q2 Web / Mobil | 58 | 58/0 | 9/49 | %15,52 | 8 | 0,39 | 6 | TechBullion (3) |
| Q3 Bulut / DevOps | 22 | 22/0 | 5/17 | %22,73 | 3 | 0,36 | 4 | TechBullion (2) |
| Q4 Veri mühendisliği | 97 | 97/0 | 9/88 | %9,28 | 9 | 0,50 | 8 | NewsBytes (2) |
| Q5 Yapay zekâ | 124 | 124/0 | 19/105 | %15,32 | 18 | 0,70 | 15 | Devdiscourse (2) |
| Q6 Güvenlik | 113 | 113/0 | 21/92 | %18,58 | 21 | 0,95 | 18 | The Economic Times (3) |
| Q7 Sistemler | 109 | 109/0 | 8/101 | %7,34 | 8 | 0,33 | 6 | Interesting Engineering (2) |

Birleşimde **93 uygun**, 514 olumsuz veya yetersiz ve 0 bekleyen metin var.

### 6.2. Uygun bulunan haber örnekleri

| Kapsam | UTC günü | Yayıncı | Haber başlığı |
| :--- | :--- | :--- | :--- |
| Q1 Geliştirme | 2026-12-08 | TechBullion | [Spirit AI Releases Spirit v1.8, an Open-Source Model for Robot Learning](<https://techbullion.com/spirit-ai-releases-spirit-v1-8-an-open-source-model-for-robot-learning/>) |
| Q2 Web / Mobil | 2026-11-30 | TechBullion | [The Best Speech-to-Text APIs for Live Captioning and Accessibility in 2027](<https://techbullion.com/the-best-speech-to-text-apis-for-live-captioning-and-accessibility-in-2027/>) |
| Q3 Bulut / DevOps | 2026-12-01 | TechBullion | [Modernizing Automotive Software Systems with Cloud-Native Solutions](<https://techbullion.com/modernizing-automotive-software-systems-with-cloud-native-solutions/>) |
| Q4 Veri mühendisliği | 2026-11-29 | India Today | [India's DIGIT platform has SQL injection bug: Government databases at risk](<https://www.indiatoday.in/technology/news/story/indias-digit-platform-has-sql-injection-bug-government-databases-at-risk-3049526-2026-11-29>) |
| Q5 Yapay zekâ | 2026-12-04 | Natural News | [Weight AI Model Ergo, Entering Coding and Agent Market – NaturalNews.com](<https://www.naturalnews.com/2026-12-04-amazon-releases-ai-model-ergo-coding-agent.html>) |
| Q6 Güvenlik | 2026-12-01 | Decrypt | [Anthropic Found a Way to Break Cryptography. Here’s Why Nobody’s Panicking](<https://decrypt.co/384360/anthropic-break-cryptography-why-nobody-panicking>) |
| Q7 Sistemler | 2026-11-29 | Interesting Engineering | [How physical AI gave machines eyes, touch, and common sense in 2026](<https://interestingengineering.com/ai-robotics/physical-ai-gave-machines-eyes-touch>) |

## 7. Bulgular ve sınırlılıklar

### 7.1. Temel bulgular

Q5 Yapay zekâ grubunda diğer gruplarda bulunmayan **120 metin** var. Örnek genelinde 192 yayıncı adı görüldü. 4 kayıtta açıklama eksik.

En büyük kesişim Q1 Geliştirme ve Q5 Yapay zekâ arasında görüldü (**2 ortak metin**). Bu kesitte en fazla uygun metni **Q1 Geliştirme** sağladı. Etiketlenen 90 metnin 24 tanesi uygun bulundu. Yayınların en yoğun olduğu saat 10.00–10.59 UTC idi (47 kayıt).

### 7.2. Sınırlılıklar

Rastgele sayfa seçimi günün bütün saatlerine eşit ağırlık vermez. Aynı sayfadaki haberler yakın saatlerde yayımlanmış olabilir. Aynı olayı farklı başlık veya açıklamayla aktaran metinler ayrı sayılır.

## 8. API istek maliyeti ve 30 günlük tahmin

İstek kaydında **147 haber isteği** ve ayrıca 7 dönem sayımı var. Toplam **154 istek**. Haber istekleri yeniden denemeleri de içerir.

| Kapsam | Planlı iş | Haber isteği | Günlük tepe¹ | 30 gün ilk sayfa | 30 gün gözlenen hız |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Q1 Geliştirme | 14 | 19 | 2 | 30 | 41 |
| Q2 Web / Mobil | 14 | 23 | 2 | 30 | 50 |
| Q3 Bulut / DevOps | 14 | 14 | 1 | 30 | 30 |
| Q4 Veri mühendisliği | 14 | 18 | 2 | 30 | 39 |
| Q5 Yapay zekâ | 14 | 27 | 2 | 30 | 58 |
| Q6 Güvenlik | 14 | 22 | 2 | 30 | 48 |
| Q7 Sistemler | 14 | 24 | 3 | 30 | 52 |
| **Toplam** | 98 | 147 | 13 | 210 | 315 |

¹ Tepe, aynı haber günü için yapılan en yüksek istek sayısıdır. İsteklerin gönderildiği takvim günündeki kota tüketimini göstermez.

İlk sayfa tahmininde her iş bir istek gerektirir. İkinci tahminde gözlenen haber isteği sayısı gün sayısına bölünüp 30 ile çarpılır. Satırlar ve toplam ayrı ayrı yukarı yuvarlanır. Dönem sayımı ve model kullanımı tahminin dışındadır.

## 9. Genel değerlendirme ve sonuç

Q5 Yapay zekâ sorgusunda 124 benzersiz metin bulundu. Bunların 120 tanesi yalnız bu sorguda görüldü. Küçük sayfa boyutu, yüksek hacimli sorgularda günlük sonuçların daha küçük bir bölümünü örneğe taşıyor.

Yalnız **Q1 Geliştirme** kullanılsaydı 93 uygun metnin 24 tanesine ulaşılacaktı. Diğer gruplar 69 ek uygun metin sağladı.

[Birleşik veri](../data/all_articles.csv) · [İstek günlüğü](../data/requests.jsonl)
