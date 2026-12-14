# Trend Gap Finder — Yeni sohbette uygulanacak geliştirme planı

Bu metni yeni ajana görev olarak ver. Önceki sohbeti bilmesine gerek yok.

## 1. Görev ve çalışma alanı

Mevcut Python projesini incele ve haber toplama, etiketleme ve analiz altyapısını aşağıdaki kararlarla yeniden yaz. Amaç, farklı kaynaklardan teknoloji haberleri toplamak ve eğitim konusu olabilecek yeni eğilimleri araştırmak. BERTrend entegrasyonu sonraki aşama. Etiketler analiz amacıyla kullanılacak. Etikete göre haber eleme.

- Windows çalışma dizini `C:\Users\emreo\Desktop\apitest`. Yeni uygulamayı buradaki **`apitest_v2`** klasöründe geliştir. Klasör zaten var. Eski kodları, raporları, ham verileri ve anahtarları değiştirme. Eski haberleri ve etiketleri yeni deneye aktarma.
- Projedeki AGENTS.md ve Graphify talimatlarını uygula. Graf mevcutsa kaynakları okumadan önce `graphify query` kullan. Kod değişikliklerinden sonra proje kökünde `graphify update .` çalıştır.
- Eski CLI, `labeling.py`, `analysis.py`, sağlayıcıların toplama ve analiz betikleri, etiketleme talimatları ve raporları davranış referansıdır. Eski Mediastack `test_*.py` dosyalarının bazıları gerçek veri toplar. Bunları test olarak çalıştırma.
- V2 içindeki `request_calculator.py`, `keywords.json`, `mediastack_sources.json` ve `data/counts/` korunacak. Mevcut hesaplayıcıyı yeni uygulamaya bağla. Aynı işi yapan ikinci hesaplayıcı oluşturma.
- Kodları ve çevrimdışı testleri tamamla. Gerçek haber toplama ve LLM etiketleme işlemini kullanıcı başlatacak. Geliştirme sırasında API kotası harcama.

## 2. Kesinleşmiş deneyler

Günleri UTC üzerinden ve başlangıç/bitiş dahil hesapla. Varsayılan dil İngilizce, süre 14 gün, son gün UTC bugün eksi iki gün. Özel aralık da seçilebilsin. Devam ederken ilk çalışmanın tarihlerini koru.

| Sağlayıcı ve endpoint | Deneyler | En yeniden en eskiye sıralama | Sayfa boyutu ve konum | Toplam alanı |
|---|---|---|---|---|
| [Mediastack News](https://docs.apilayer.com/mediastack/docs/api-features) | All, Technology, Sources + News | `sort=published_desc` | `limit=100`, `offset=(p-1)*100` | `pagination.total` |
| [GNews Search](https://docs.gnews.io/endpoints/search-endpoint) | Yalnız Q1–Q7 | `sortby=publishedAt` | Free için `max=10`, `page=p` | `totalArticles` |
| [NewsAPI Everything](https://newsapi.org/docs/endpoints/everything) | Yalnız Q1–Q7 | `sortBy=publishedAt` | `pageSize=100`, `page=p` | `totalResults` |

Parametrelerin büyük ve küçük harflerini koru. Haber toplarken sıralamayı her istekte açıkça gönder. Mevcut hesaplayıcıdaki çalışan HTTPS adreslerini ve kimlik doğrulama yöntemlerini esas al.

- **Mediastack** için `languages=en`, `date=YYYY-MM-DD`. All kategorisiz, Technology yalnız `categories=technology` olacak. Sources + News kategorisiz çalışacak. Mevcut 28 yayıncı kodunu dosyadaki sırayla 20 ve 8 olarak grupla. Grupları bağımsız örnekle, sonuçları tek deney altında grup kimliğiyle sakla. Varsayılan çalıştırmada yeniden kaynak keşfi yapma. General ve Exclude ekleme.
- **GNews** için `lang=en`, `in=title,description`, `nullable=description,content,image`, `from` ve `to` ile tam UTC gününü kullan. Sorgu en çok 200 karakter. [GNews Free](https://gnews.io/pricing) için 12 saat gecikmeyi ve 30 günlük hareketli pencereyi kontrol et. [Sayfalama tek sorguda 1.000 haberde durur](https://docs.gnews.io/json-response).
- **NewsAPI** için `language=en`, `searchIn=title,description`, `excludeDomains=pypi.org` ve tam günlük `from` / `to` kullan. Sorgu en çok 500 karakter. [Developer planında](https://newsapi.org/pricing) 24 saat gecikme ve son bir ay erişimi var. Sayfa boyutu ile hesabın erişebildiği toplam sonuç sayısını ayrı değerlendir.
- Her iki arama API’si aynı `keywords.json` dosyasındaki yedi sorguyu değiştirmeden kullanacak. Sırasıyla geliştirme, web/mobil, cloud/DevOps, veri mühendisliği, yapay zekâ, güvenlik ve sistemler. Q1–Q7 ayrı ayrı seçilebilsin. GNews ve NewsAPI için manşet, kaynak, kategori veya özel alan adı deneyi ekleme.
- [Mediastack belgeleri](https://mediastack.com/pricing) geçmiş haberleri ücretli plan özelliği olarak gösteriyor. Mevcut hesapla dönem sayımı çalıştı. Başka bir hesabın geçmiş günlere veya tüm sayfalara erişebildiğini varsayma. Yanıtın istenen günle eşleştiğini denetle.

## 3. Günlük rastgele sayfa seçimi

Örnekleme birimi **sağlayıcı × UTC günü × bağımsız filtre**. Aynı deneyde tüm 14 gün için tek sayfa seçme. Her gün ve filtre için aşağıdaki adımları uygula.

1. Planı, sabit filtreleri ve rastgelelik tohumunu diske kaydet. Tekrar üretilebilirlik için her işin kendi rastgelelik değerini çalışma tohumu ve iş kimliğinin SHA-256 özetinden türet. İş sırası veya programı kapatıp açmak seçimi değiştirmesin.
2. En yeni haberleri içeren ilk sayfayı **maksimum sayfa boyutuyla** iste. İlk yanıtı doğrulayıp ham olarak kaydet. Bu yanıt hem günlük toplamı hem de olası örnek sayfayı sağlar. Her gün ayrıca `limit=1` sayımı yapma.
3. Toplam sıfırsa geçerli boş sonuç olarak tamamla. Aksi halde erişilebilir sayı, bildirilen toplam ile bilinen hesap veya endpoint sınırının küçüğüdür. Sayfa sayısı `ceil(erişilebilir_sayı / sayfa_boyutu)`. Erişim sınırı bilinmiyorsa o durumu kaydet. Sağlayıcının reddettiği bir sayfayı başarılı sayma.
4. İlk ve son sayfa dahil tüm erişilebilir sayfalardan eşit olasılıkla tek sayfa seç. Seçimi ikinci çağrıdan **önce** kalıcı kaydet. İlk sayfa seçildiyse aynı yanıtı kullan. Diğer durumda yalnız seçilen sayfayı getir. Aradaki sayfaları çağırma.
5. Yalnız seçilen sayfayı deney JSON’una, ortak CSV’ye, etiketlemeye ve analize aktar. Seçilmeyen ilk sayfa ham arşivde kalır. Son sayfa eksik dolu olabilir. Başka bir sayfayla tamamlama.
6. Tarih, sıralama, yanıt şeması, toplam ve sayfa tutarlılığını kontrol et. Beklenmeyen boş sayfa, değişen toplam, erişim kısıtı veya yanlış tarih varsa ilgili işi inceleme için ayrı işaretle. Sessizce ilk sayfaya dönme, yeniden kura çekme veya farklı tarihten veri alma.

**Örnek** — Mediastack All için 537 haber varsa 6 sayfa bulunur. Kura 4 ise ilk istekten sonra yalnız `offset=300&limit=100` gönderilir. Kura 1 ise tek istek yeterlidir. Kura 6 ise 37 kayıt örnekleme girer.

Bu yöntem günlük haberleri zaman sırasına göre sayfalara ayırır ve sayfalardan birini seçer. Aynı sayfadaki haberler yakın saatlerde kümelenebilir. Raporda yöntemi “günlük rastgele sayfa örneklemesi” olarak adlandır. Saatlere eşit dağılım veya tek tek bağımsız haber seçimi iddia etme. Yayın saati dağılımını ayrıca göster.

## 4. Kota hesabı ve kesintiden sonra devam

Mevcut [sayım özeti](data/counts/2026-11-29_2026-12-12/summary.csv) 29 Kasım–12 Aralık 2026 UTC için 18 bağımsız filtrenin tamamını içeriyor. Bunlar dönem sayımlarıdır. Günlük haber toplama henüz yapılmadı.

| Sağlayıcı | Filtre | Eşleşme toplamı | Tahmini istek | Dönem toplamından hesaplanan istek aralığı |
|---|---:|---:|---:|---:|
| Mediastack | 4 | 7.677 | 67 | 56–71 |
| GNews | 7 | 2.767 | 140 | 98–183 |
| NewsAPI | 7 | 6.226 | 105 | 98–150 |
| **Toplam** | **18** | **16.670** | **312** | **252–404** |

Yaklaşık değerler önceki 13 günün dağılımı ve yeni dönem toplamlarından çıkarıldı. Yeni tarihlere sabitleme. Toplam eşleşmeler filtreler arası tekrar içerebilir. İstek aralıkları başarılı istekleri, mevcut yayıncı listesini, sabit sonuçları ve sayfalara erişimi varsayar. Dönem sayımları, yeniden denemeler ve kaynak keşfi bu bütçenin dışındadır.

- Hesaplayıcıda önce çevrimdışı önizleme sun. Seçili aralık ve filtreler için kaydedilmiş sayımları kullan. Kullanıcı isterse eksikleri her filtre için tek dönem isteğiyle say. Bilinçli yenileme ayrı seçenek olsun. İstek sayısını gönderimden önce göster. Mevcut sayım kimliklerini geçersiz kılma. Mediastack sayımında eksik `sort` belgelenmiş varsayılan `published_desc` ile eşdeğer.
- Bir filtre için D gün, T toplam eşleşme, L sayfa boyutu ise günlük rastgele çekim için alt sınır D, üst sınır `D + min(D, T // (L + 1))`. Kesin maliyet günlük toplamlar ve seçilen sayfalar öğrenildikçe belirlenir. Toplam bilinmiyorsa D–2D göster. Bir dönem sayımı günlük toplamları vermez.
- CLI, sağlayıcı bazında bu çalıştırmada harcanabilecek en yüksek istek sayısını kullanıcıdan alabilsin. Denenen her HTTP çağrısını say. Yerel sayaç sağlayıcının gerçek kalan kotası olarak sunulmasın.
- Tek bir çalışma kimliği altında tarih, parametreler, kaynak listesi, sorgu sürümü, tohum ve sayfa boyutunu sabitle. Her isteği sağlayıcı, endpoint, filtre, tarih, sayfa ve boyutuyla tanımla. Anahtarı kimliğe katma. Rastgele sayfa seçimi ile HTTP isteğinin kimliklerini ayrı tut.
- Ham yanıtı geçici dosyaya yazıp atomik olarak taşı. Sonra ilerlemeyi güncelle. Yeniden açılışta dosya ve durumu uzlaştır. İlk sayfadan sonra kapanırsa aynı ilk sayfayı tekrar çekmeden seçilen sayfadan devam et. Geçerli ve tamamlanmış hiçbir sayfayı tekrar çağırma.
- Kota, HTTP 429, yetkilendirme veya ağ hatasında sağlayıcıyı güvenli şekilde durdur. Sonucu boş kabul etme. Diğer sağlayıcılar devam edebilsin. Uygulama tekrar açıldığında güncel anahtarı oku. Başarılı, bekleyen, erişimi kısıtlı ve hatalı işleri ayır. Yalnız eksik işleri sürdür.

## 5. Sade kod yapısı ve kullanıcı arayüzü

Python 3.10+, SOLID, kısa fonksiyonlar, anlamlı İngilizce isimler, tip ipuçları ve gerektiğinde Türkçe açıklamalar kullan. Sağlayıcı başına yaklaşık 200–300 satırı hedefle. Sayıyı tutturmak için okunabilirliği bozma. HTTP istemcisi, saat ve dosya yolları testlerde değiştirilebilsin. İşlevleri doğrudan import et. Gereksiz sınıf hiyerarşisi, ayrı yönetici katmanları veya veritabanı ekleme.

| Dosya | Görev |
|---|---|
| `main.py` | Etkileşimli CLI ve çalışma akışı |
| `mediastack_api.py`, `gnews_api.py`, `newsapi_api.py` | Aynı sade arayüzle filtreleri kurma, istek gönderme ve sağlayıcıya özel doğrulama |
| `request_calculator.py` | Mevcut dönem sayımı, bütçe hesabı ve ortak sayfa seçim fonksiyonları |
| `normalizer.py` | Ortak haber modeli ve metin kimliği |
| `storage.py` | Atomik kayıt, ham yanıtlar, ilerleme ve yeniden üretilebilir dışa aktarma |
| `analysis.py` | Çevrimdışı CLI analizi, karşılaştırmalar, CSV, istatistik JSON’ları ve grafikler |
| `label.py` | Kullanıcının seçtiği tek JSON dosyası için etkileşimli etiketleme |

`python main.py` ile menüyü aç. Girdilerden sonra terminali temizle. Emoji kullanma. Her alt menüde `b` geri, `q` programdan çıkış olsun.

- Ana menüde 1 Mediastack, 2 GNews, 3 NewsAPI, 4 Medium, 5 SerpAPI, 6 genel analiz. Medium ve SerpAPI için yalnızca boş fonksiyonlar bırak.
- Sağlayıcı menüsünde 1 veri çek, 2 analizi göster, 3 istek hesapla, 4 yarım kalan çalışmaya devam et, 5 ayrıntılı analizleri oluştur.
- Kullanıcı deneyleri tek tek veya birlikte seçebilsin. Başlamadan önce dönem, filtreler, örnekleme, tahmini istek ve yerel bütçeyi gösterip onay al.
- V2 için tek `.env` ve örnek `.env.example` kullan. Değişkenler `MEDIASTACK_API_KEY`, `GNEWS_API_KEY`, `NEWSAPI_API_KEY`. Eski anahtarları kopyalama veya gösterme. Hata mesajları ve kayıtlar anahtar içermesin. Eski sağlayıcı klasörlerindeki anahtarlara bağımlılığı kaldır. README’ye yeni konumu yaz.

## 6. Veri, etiketleme ve analiz

- Mevcut `data/counts/` ayrı kalsın. Çalışma planları `data/runs/<run_id>/`, ham yanıtlar `data/raw/<run_id>/<provider>/<filter>/<date>/`, normalize deney dosyaları `data/<provider>/<experiment>.json`, etiketler `data/labels/<provider>.json`, genel tablo `data/all_articles.csv` olsun. İstek günlüğünü `data/requests.jsonl` olarak tut. Farklı çalışmaları kimlikleriyle ayır. Dışa aktarımları tekrar çalıştırmak ek kopya üretmesin.
- Ortak modelde çalışma, sağlayıcı, endpoint, deney, sorgu, yayıncı grubu, gün, istek, kayıt ve metin kimlikleri, seçilen sayfa, ham dosya referansı, başlık, açıklama, içerik, bağlantı, görsel, yazar, UTC yayın zamanı, dil, ülke, kategori ve yayıncı bilgileri olsun. Eksik alanlar `null`. Sorgu kategorisi ile haberin kendi kategorisini ayır.
- Her seçili haber oluşumu için CSV’de bir satır tut. Aynı metin Q1 ve Q2’de varsa iki deneyde de ayrı ayrı bir, birleşik kapsamda bir kez say. Mevcut `labeling.py` içindeki başlık ve açıklama tabanlı SHA-256 algoritmasını koru. Boş ve kaldırılmış içerikleri etiketlemeye verme.
- `label.py` başında `INPUT_FILE = "data/gnews/q1_development.json"` gibi tek satırla giriş dosyasını seçtir. `python label.py` yalnız seçilen dosyayı işlesin. Otomatik dosya seçimi veya model çağrısı yapma. Eski talimat ve sınıflandırma kriterlerini `label_prompt.md` içinde koru. Varsayılan 20 kayıtta yalnız kısa kimlik, başlık ve açıklama göster. Yapıştırılan JSON yanıtında kimlikleri ve 0/1 etiketlerini doğrula. Her partiyi kaydet. Etiketlenen metni sağlayıcı içinde tekrar sorma. Eksik etiketi negatif sayma.
- Eski 25 CSV ve 17 grafiği incele. Yeni deneylere uygulanabilen ayrıntılı analizlerin tamamını yeniden üret. Kaldırılan deneylere sahte veri veya boş karşılaştırma ekleme. Çıktıları `reports/<provider>/` altında düzenle. Etiketler eksikken de çevrimdışı analiz çalışsın.
- Eşleşme, ham indirilen, örneğe giren, kapsam içerisindeki benzersiz kayıt, tekrar, kesişim, yayıncı, kategori, gün/saat, seçilen sayfa, etiket durumu ve fiilî istek maliyetini göster. Mediastack için kaldırılmış uygunluk oranını ve kapsama yüzdesini geri getirme. Farklı sayfa boyutlarını ve örnekleme sınırlamalarını raporda belirt.

## 7. Teslim ve kabul kontrolleri

1. Hesaplayıcı ve sağlayıcılar aynı filtre tanımlarını kullansın. Kayıtlı dönem için `python request_calculator.py --days 14 --end 2026-12-12 --offline` sonucu 18 tamamlanan filtre, 0 ağ çağrısı ve yukarıdaki istek sınırlarını vermeli.
2. Sahte HTTP yanıtlarıyla üç sıralama parametresini, sayfa ve offset hesabını, sıfır kayıt, tam sayfa, eksik son sayfa, 1.000 sonuç sınırı, erişim reddi ve yanlış UTC günü durumlarını test et.
3. İlk sayfa sonrası kapanma, HTTP 429 ve anahtar değişimi senaryolarında tekrar istek atılmadığını, aynı kuranın korunduğunu ve seçilmeyen ilk sayfanın analiz dışında kaldığını doğrula.
4. Ortak modele dönüşümü, Q1/Q2 kesişimini, etiketlemeye devam etmeyi, eksik etiketleri, CSV ve grafiklerin tekrar üretimini test et. Yeni testleri yalnız `apitest_v2/tests/` altında çalıştır.
5. `README.md`, `requirements.txt`, `.gitignore` ve `.env.example` hazırla. README’de kurulumu, CLI’ı, örnekleme yöntemini, kota hesabını, dosya yollarını ve raporların nasıl üretileceğini anlat. Son yanıtta çalıştırılan testleri, uygulanmayan özellikleri ve canlı kotanın kullanılmadığını açıkla.
