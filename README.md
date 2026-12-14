# Trend Gap Finder V2

## Çalışmanın amacı

Yazılım ve mühendislik alanlarında eğitim içeriğine dönüştürülebilecek konuları bulmak için Mediastack, GNews ve NewsAPI’yi karşılaştırdık. Hangi API’nin daha çok uygun haber sağladığını ve diğer kaynakların hangi ek konuları yakaladığını inceledik.

**29 Kasım–12 Aralık 2026** arasındaki 14 UTC günü boyunca İngilizce haberleri örnekledik. Gemini 4 Hydrogen Medium her haberin başlığını ve açıklamasını değerlendirdi. Somut bir teknik beceri, araç veya yöntem hakkında eğitim hazırlamaya yetecek bilgi içeren haberleri uygun kabul ettik.

## Rapordaki terimler

- **Kayıt** bir haberin veri kümesindeki her görünümüdür. Temizlenmiş başlığı ve açıklaması aynı olan kayıtlar tek bir **benzersiz metin** sayılır.
- **Ek kopya** aynı metnin ilk kaydından sonraki her kayıttır. Bir haber üç kez görünürse 1 tekrarlanan metin ve 2 ek kopya vardır.
- **Kesişim** iki grupta da yer alan haberleri, **birleşim** tüm gruplardaki farklı haberleri gösterir.
- **Uygun haber** modelin teknik bir eğitim konusu belirleyebildiği haberdir. **Uygunluk** bu haberlerin etiketlenen haberler içindeki yüzdesidir.

## Python kodlarını hangi sırayla çalıştırdık?

Dosya bağlantıları kaynak kodu açar. Komutları deponun kök dizininde çalıştırın. `python -m` ile çalıştırırken klasör ve modül adlarını noktayla ayırın.

| Sıra | Python dosyası | Komut | Neden kullandık? |
| ---: | --- | --- | --- |
| 1 | [`api/request_calculator.py`](api/request_calculator.py) | `python -m api.request_calculator` | Haberleri çekmeden önce her API için kaç isteğe ihtiyaç duyacağımızı tahmin ettik. |
| 2 | [`main.py`](main.py) | `python main.py` | Tüm API’leri seçerek her gün ve filtre için rastgele bir sayfadan haber topladık. |
| 3 | [`main.py`](main.py) | `python main.py --retry-failed <run_id>` | NewsAPI’de başarısız olan işleri, tamamlanan sayfaları yeniden indirmeden tekrar denedik. |
| 4 | [`core/storage.py`](core/storage.py) | `python -m core.storage` | Seçilen haberleri ortak alanlarla [tek bir CSV dosyasında](data/all_articles.csv) birleştirdik. |
| 5 | [`reporting/exact_matches.py`](reporting/exact_matches.py) | `python -m reporting.exact_matches` | Başlık ve açıklamaları temizleyip karşılaştırarak hangi haberlerin birden fazla sorguda veya API’de yer aldığını belirledik. |
| 6 | [`labeling/label_agy.py`](labeling/label_agy.py) | `python -m labeling.label_agy` | Gemini’ye haberleri 20’şerli gruplar halinde değerlendirttik ve her 100 haberde yeni bir sohbet başlattık. |
| 7 | [`reporting/analysis.py`](reporting/analysis.py) | `python -m reporting.analysis --details` | Kaydedilen etiketleri haberlerle eşleştirerek API sonuçlarını, ayrıntılı tabloları ve grafikleri ürettik. |
| 8 | [`reporting/markdown_reports.py`](reporting/markdown_reports.py) | `python -m reporting.markdown_reports` | Üç API raporunu ve genel karşılaştırmayı aynı verilerden oluşturduk. |

## API sonuçları

| API | Çekilen haber | LLM’nin uygun bulduğu haber |
| --- | ---: | ---: |
| Mediastack | 1.394 | 8 |
| GNews | 607 | 93 |
| NewsAPI | 3.723 | 1.425 |
| **Toplam** | **5.691** | **1.523** |

Aynı haber birden fazla API’de varsa toplamda bir kez sayıldı. **Etiketleme tamamlandı.** Haberlerin %26,76’sı eğitim içeriğine uygun bulundu. GNews ve Mediastack, NewsAPI’de bulunmayan 98 uygun haber sağladı.

### GitHub bağlantılarını nasıl filtreledik?

Haberin kendi adresini kontrol ettik. Depo, commit, kod dosyası, Gist, sürüm ve proje tanıtım sayfalarını dışarıda bıraktık. GitHub Blog yazılarını, tekil Discussions gönderilerini ve GitHub Pages üzerinde tarih, blog veya yazı yolu taşıyan içerikleri koruduk. Diğer yayıncıların GitHub hakkında yazdığı haberler bu filtreden etkilenmedi.

NewsAPI örneğinden 374 kayıt çıktı. Bunlar 308 farklı metne karşılık geliyordu. Model bu metinlerin 286’sını eğitim için uygun bulmuştu. Ham API yanıtları ve istek geçmişi korundu. [Kaynak filtresi](core/normalizer.py) dışa aktarma ve analiz sırasında uygulanır.

## Rastgele seçilen 10 uygun haber

Örnekleri 1.523 uygun haber arasından rastgele seçtik. Bağlantılar haberlerin özgün başlıklarını ve kaynaklarını gösterir.

| Tarih (UTC) | Yayıncı | Haber |
| --- | --- | --- |
| 07.12.2026 | Nature.com | [Will vibe-coded software help your research?](<https://www.nature.com/articles/d41586-026-03814-5>) |
| 02.12.2026 | Stormatics.tech | [semab tariq: A Routine OS Patch Quietly Broke Our Production Backups](<https://stormatics.tech/blogs/os-patch-pgbackrest-version-mismatch>) |
| 05.12.2026 | Open-electronics.org | [Computer vision for the Tomy Omnibot with Raspberry Pi 5](<https://www.open-electronics.org/computer-vision-for-the-tomy-omnibot-with-raspberry-pi-5/>) |
| 03.12.2026 | BleepingComputer | [Critical 21-year-old Linux flaw lets hackers bypass firewall rules](<https://www.bleepingcomputer.com/news/security/critical-21-year-old-linux-flaw-lets-hackers-bypass-firewall-rules/>) |
| 06.12.2026 | XDA Developers | [A Raspberry Pi Pico is a better first microcontroller than an ESP32, and the reasons have nothing to do with price](<https://www.xda-developers.com/raspberry-pi-pico-better-first-microcontroller-than-esp32-nothing-price/>) |
| 08.12.2026 | Lockergnome.com | [This $20 Kindle Paperwhite From 2012 Took a Firmware Time-Hop to Run KOReader and a Root Linux Shell](<https://lockergnome.com/kindle-paperwhite-firmware-downgrade-koreader-linux/>) |
| 05.12.2026 | Techpowerup.com | [Intel Confirms Hyper-Threading Flaw Across Multiple CPU Generations, No Fix Planned](<https://www.techpowerup.com/355512/intel-confirms-hyper-threading-flaw-across-multiple-cpu-generations-no-fix-planned>) |
| 06.12.2026 | Slashdot.org | [Windows is getting the open-source Nvidia GPU driver that unlocks huge performance gains and locked features in Linux](<https://slashdot.org/firehose.pl?op=view&id=186981763>) |
| 03.12.2026 | Biztoc.com | [Bots vs. Agents: Why You Should Care](<https://biztoc.com/x/0f869bd591658339>) |
| 07.12.2026 | Blendernation.com | [OctoRig Studio: an open-source UniRig + Blender toolkit for body and facial character animation](<https://www.blendernation.com/2026/12/07/octorig-studio-an-open-source-unirig-blender-toolkit-for-body-and-facial-character-animation/>) |

## Ayrıntılı analizler

- [Genel karşılaştırma](reports/genel.md) üç API’nin haber hacmini, eğitim içeriği verimini ve istek maliyetini karşılaştırır.
- [Mediastack raporu](reports/mediastack_api.md) kategori ve yayıncı filtrelerinin sonuçlarını gösterir.
- [GNews raporu](reports/gnew_api.md) yedi teknik sorgunun hangi konuları ve yayıncıları yakaladığını gösterir.
- [NewsAPI raporu](reports/news_api.md) sorgu sonuçlarını ve ikinci sayfaya erişilemeyen altı işin etkisini açıklar.
- [Haber kesişimleri](reports/exact_matches/report.md) deneyler ve API’ler arasındaki ortak haber sayılarını verir.
- [Tablolar ve grafikler](reports/general/report.md) günlük dağılımları, yayın saatlerini ve etiket sonuçlarını gösterir.

## Proje dizinleri

| Konum | İçerik |
| --- | --- |
| [main.py](main.py) | Haber toplama menüsü ve başarısız işleri yeniden başlatma komutu |
| [api/](api/) | [`api/mediastack_api.py`](api/mediastack_api.py), [`api/gnews_api.py`](api/gnews_api.py), [`api/newsapi_api.py`](api/newsapi_api.py), [`api/collection.py`](api/collection.py), [`api/request_calculator.py`](api/request_calculator.py) |
| [labeling/](labeling/) | [`labeling/label_agy.py`](labeling/label_agy.py), [`labeling/label.py`](labeling/label.py), [`labeling/label_prompt.md`](labeling/label_prompt.md) |
| [core/](core/) | [`core/normalizer.py`](core/normalizer.py), [`core/storage.py`](core/storage.py), [`core/terminal_ui.py`](core/terminal_ui.py) |
| [reporting/](reporting/) | [`reporting/exact_matches.py`](reporting/exact_matches.py), [`reporting/analysis.py`](reporting/analysis.py), [`reporting/markdown_reports.py`](reporting/markdown_reports.py), [`reporting/terms.py`](reporting/terms.py) |
| [data/](data/) | Ham haberler, birleştirilmiş veri, çalışma kayıtları ve etiketler |
| [reports/](reports/) | Analiz sonuçları, tablolar ve grafikler |
| [tests/](tests/) | Çevrimdışı testler |

## Önerilen ortak mimari

V2’de haberleri topladık, metinleri karşılaştırdık ve her haberin eğitim içeriğine uygunluğunu değerlendirdik. Aşağıdaki şema bir sonraki aşamayı gösterir.

Önerilen yapıda BERTrend ile konu keşfi ve teknoloji takibi aynı veriyi paralel inceler. Eğitim potansiyeli, konu adayları ortaya çıktıktan sonra değerlendirilir.

```mermaid
flowchart TD
    A["Veri toplama"] --> B["Ön işleme"]
    B --> C["Konu keşfi · BERTrend"]
    B --> D["Teknoloji takibi"]
    C --> E["Sinyalleri birleştirme"]
    D --> E
    E --> F["Eğitim değerlendirmesi · LLM"]
    F --> G["Türkçe eğitim açığı analizi"]
    G --> H["Öncelikli eğitim önerileri"]

    classDef data fill:#E5F3FF,stroke:#4886B4,color:#123F65
    classDef analysis fill:#F1ECFF,stroke:#8264BD,color:#432B72
    classDef result fill:#E2F6EF,stroke:#33866C,color:#154D3C
    class A,B data
    class C,D,E analysis
    class F,G,H result
```

| Bileşen | Görevi |
|:--|:--|
| **Veri toplama** | Farklı API’lerden gelen ham kayıtları yayıncı, tarih ve sorgu bilgisiyle saklar. |
| **Ön işleme** | Metinleri ortak biçime getirir, kopyaları ayıklar ve bağımsız yayıncıların izini korur. |
| **Konu keşfi · BERTrend** | Benzer haberleri gruplar ve zamanla görünürlüğü artan yeni konuları arar. |
| **Teknoloji takibi** | Bilinen teknolojilerin farklı adlarını eşleştirir ve günlük haberler içindeki paylarını izler. |
| **Sinyalleri birleştirme** | İki analizdeki ortak adayları birleştirir, yalnızca birinde görülenleri de korur. |
| **Eğitim değerlendirmesi · LLM** | Örnek haberlerden hangi teknik becerinin kimlere öğretilebileceğini değerlendirir. |
| **Türkçe eğitim açığı analizi** | Türkiye’deki talep göstergelerini Türkçe ve İngilizce eğitim kaynaklarıyla karşılaştırır. |
| **Öncelikli eğitim önerileri** | Konuları trendin gücüne ve eğitim açığına göre sıralar, her önerinin gerekçesini gösterir. |

### Önerilen proje sınıfları

`Application`, komut satırından ve Streamlit arayüzünden gelen istekleri aynı sınıflarla çalıştırır. Kutuların içindeki açıklamalar her sınıfın görevini, oklar ise hangi sınıfları kullandığını gösterir.

[![Trend Gap Finder sınıf şeması. Application veri hazırlama, trend analizi ve eğitim fırsatlarını yönetir.](docs/SINIF_YAPISI.svg)](docs/SINIF_YAPISI.svg)

<details>
<summary>Sınıf ilişkilerini Mermaid ile görüntüle</summary>

```mermaid
classDiagram
    direction TB
    CLI --> Application
    Streamlit --> Application
    Application ..> ConfigManager
    Application ..> LogManager
    Application ..> DatabaseManager
    Application --> APIManager
    Application --> PreprocessingManager
    Application --> TrendManager
    Application --> OpportunityManager
    APIManager --> QuotaManager
    APIManager --> BaseProvider
    BaseProvider <|-- NewsAPIProvider
    BaseProvider <|-- GNewsProvider
    BaseProvider <|-- MediastackProvider
    BaseProvider <|-- MediumProvider
    PreprocessingManager --> DuplicateDetector
    TrendManager --> BERTrendEngine
    TrendManager --> EntityTrendEngine
    EntityTrendEngine --> TechnologyRegistry
    TrendManager --> SignalFusion
    OpportunityManager --> LLMManager
    OpportunityManager --> ValidationManager
    OpportunityManager --> OpportunityScorer
    OpportunityManager --> CurriculumGenerator
```

</details>

<details>
<summary>Kurulum, API ayarları, örnekleme yöntemi ve testler</summary>

## Kurulum

Python 3.10 veya üzeriyle PowerShell'de depo klasörünü açın.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

Anahtarlar yalnızca **apitest_v2/.env** dosyasından okunur. Dosya yoksa `Copy-Item .env.example .env` ile oluşturun. Kullanacağınız sağlayıcı için `MEDIASTACK_API_KEY`, `GNEWS_API_KEY` veya `NEWSAPI_API_KEY` değerini girin. Her yeni çalıştırmada ve devam işleminde anahtarlar yeniden okunur. Çevrimdışı analiz ve kayıtlı sayımlar için anahtar gerekmez.

## Haber toplama

`python main.py` tek bir seçim ister. **Seçimi Enter ile gönderdiğinizde toplama başlar ve API kotası kullanılabilir.** Çalışma bitince sonuç ekranda kalır ve program kapanır.

| Girdi | Çalışacak API |
|---|---|
| `1` | Mediastack |
| `2` | GNews |
| `3` | NewsAPI |
| `1,3` | Mediastack ve NewsAPI |
| `t` | Tüm sağlayıcılar sırayla |
| `q` | İstek göndermeden çıkış |

Her sağlayıcının ayrı bir çalışma kimliği vardır. Terminalde aynı satırda tamamlanma yüzdesi, biten ve toplam iş sayısı, denenen istek, UTC günü, filtre ve sayfa görünür. Bir iş tek bir gün ve bağımsız filtreyi temsil eder. Durdurulan veya inceleme bekleyen işler başarılı sayılmaz.

Toplama ayarlarını [main.py](main.py) başından değiştirebilirsiniz.

- `DAYS = 14` ve `END_DATE = None` varsayılan olarak UTC bugünden iki gün önce biten 14 günü seçer. Sabit bir dönem için örneğin `END_DATE = "2026-12-12"` yazın. İlk ve son gün dahildir.
- `FILTERS = {}` tüm deneyleri seçer. `{"gnews": [1, 5], "mediastack": [3]}` GNews için Q1 ve Q5'i, Mediastack için iki Sources + News grubunu seçer. Belirtilmeyen sağlayıcılarda tüm filtreler geçerlidir.
- `REQUEST_BUDGETS = {"gnews": 90}` bu oturumda GNews için en fazla 90 HTTP denemesine izin verir. Sınır verilmezse planlanan her iş için en fazla iki istek ayrılır.
- `ACCOUNT_LIMITS = {"newsapi": 100}` mevcut hesapta ikinci sayfa altı kez `HTTP 426 maximumResultsReached` ile reddedildiği için kullanılır. Bu sınır sorgu başına sonuç sayısıdır. Başka bir plana geçerseniz bu ayarı güncelleyin. Sınır bilinmiyorsa `{}` kullanın. Tek sayfaya erişim varsa 100'den fazla eşleşen haberin yalnızca en yeni 100'ü örneklenebilir.
- `NEW_RUN = False` aynı dönemde aynı deneylerin tamamlanmış sayfalarını yeniden istemez. Bitiş tarihi otomatikse aynı gün sayısı ve filtrelerle yarım kalmış bir çalışmanın ilk tarihleri korunur. Aynı dönem için yeni bir örnek istiyorsanız `NEW_RUN = True` yapın. Bu ayar açıkken her başlatma yeni istekler oluşturabilir. Kesinti sonrası devam için tekrar `False` yapın.

## Deneyler ve günlük rastgele sayfa örneklemesi

- [Mediastack News](https://docs.apilayer.com/mediastack/docs/api-features) için All, Technology ve Sources + News vardır. `mediastack_sources.json` sırasındaki 28 yayıncı 20 ve 8 olarak iki bağımsız filtreye ayrılır. Kaynak keşfi yapılmaz. İki grup aynı deney dosyasına grup kimliğiyle yazılır. Sayfa boyutu 100, sıralama `sort=published_desc`. [Geçmiş erişimi](https://mediastack.com/pricing) hesaba bağlıdır.
- [GNews Search](https://docs.gnews.io/endpoints/search-endpoint) ve [NewsAPI Everything](https://newsapi.org/docs/endpoints/everything) aynı `keywords.json` içindeki Q1–Q7 sorgularını başlık ve açıklamada arar. Konular sırayla geliştirme, web/mobil, bulut/DevOps, veri mühendisliği, yapay zekâ, güvenlik ve sistemlerdir.
- [GNews Free](https://gnews.io/pricing) için 30 günlük pencere ve 12 saat gecikme denetlenir. Sayfa boyutu 10, sıralama `sortby=publishedAt`, [sayfalama sınırı](https://docs.gnews.io/json-response) 1.000 sonuçtur.
- [NewsAPI Developer](https://newsapi.org/pricing) için bir takvim ayı ve 24 saat gecikme denetlenir. Sayfa boyutu 100, sıralama `sortBy=publishedAt`. PyPI dışlanır. Hesabın sayfalama sınırı ayrı bir girdidir. Bilinmeyen sınır planda `null` kalır.

Her sağlayıcı, UTC günü ve bağımsız filtre ayrı bir iştir. İlk istek tam boyutlu ilk sayfayı alır. Bildirilen toplam ve bilinen erişim sınırlarının en küçüğü sayfa boyutuna bölünerek yukarı yuvarlanır. Sıfır sonuçta iş biter. Diğer durumlarda ilk ve son dahil her sayfanın seçilme olasılığı eşittir. Çalışma tohumu ve iş kimliğinden SHA-256 ile türetilen kura diske yazılır. İlk sayfa seçilirse tekrar istenmez. Başka bir sayfa seçilirse yalnız o sayfa istenir.

Örneğin 537 Mediastack haberinde altı sayfa vardır. Dördüncü sayfa seçilirse ikinci istek `offset=300` kullanır. Altıncı sayfa 37 haberle kalır. Yalnızca seçilen sayfa örneğe girer. Haberler yakın saatlerde kümelenebilir. Saatler eşit temsil edilmez ve haberler bağımsız seçilmez.

## Bağımsız istek hesabı

[`api/request_calculator.py`](api/request_calculator.py) dosyasının en üstündeki ayarları düzenleyin ve `python -m api.request_calculator` çalıştırın. Menü veya ek onay yoktur. **Varsayılan ayarlar her çalıştırmada 18 dönem sayımı isteği gönderebilir.** Bu işlem günlük haber örneklemesini başlatmaz.

| Ayar | Etkisi |
|---|---|
| `PROVIDERS = ["gnews"]` | Yalnızca GNews'i sayar. Varsayılan üç sağlayıcıdır. |
| `DAYS`, `END_DATE`, `FILTERS` | Toplamadakiyle aynı biçimdedir. Hesaplama ayarları bağımsızdır. |
| `MAX_REQUESTS = 3` | Sağlayıcı başına en fazla üç sayım isteği yapar. `None` tüm seçili filtrelere izin verir. |
| `REFRESH = True` | Kayıtlı sonuçları da yeniler. `False` yalnız eksik sayımları ister. |
| `OFFLINE = True` | Yalnızca kayıtlı sayımları gösterir ve ağ çağrısı yapmaz. |

Örneğin `PROVIDERS = ["gnews"]` ve `FILTERS = {"gnews": [1, 5]}` ile Q1 ve Q5 için en fazla iki sayım isteği gönderilir. Hesaplanan toplama aralığı ve sayımda harcanan gerçek istek sayısı ayrı gösterilir. Özet `data/counts/<başlangıç>_<bitiş>/summary.csv` altında saklanır.

Kayıtlı örneği çevrimdışı kontrol etmek için aşağıdaki komutu kullanın.

```powershell
python -m api.request_calculator --days 14 --end 2026-12-12 --offline
```

29 Kasım–12 Aralık 2026 için kayıtlı 18 filtre 16.670 eşleşme ve sıfır yeni sayım çağrısıyla 252–404 toplama isteği verir. Sağlayıcı bazında aralıklar 56–71, 98–183 ve 98–150'dir. Bu sonuçlar o döneme özgüdür. Eşleşmeler filtreler arasında tekrarlanabilir.

D gün, T dönem eşleşmesi ve L sayfa boyutuyla her filtre için alt sınır D, üst sınır `D + min(D, T // (L + 1))` olur. T bilinmiyorsa aralık D–2D'dir. Günlük dağılım ve kura gerçek maliyeti belirler. Sayım, ağ hataları ve tekrar denemeler bu tahminin dışındadır.

## Kesintiden sonra devam

Yalnızca başarısız işleri tekrar denemek için `python main.py --retry-failed <run_id>` çalıştırın. Çalışma kimliğini `data/runs/` altındaki klasör adından alın. Komut `review`, `restricted` ve `paused` işlerini bir kez dener. Tamamlanan işlere yeni istek göndermez. Önceden seçilen sayfa korunur. Henüz kura yapılmamış bir işte planda bilinmeyen hesap sınırı sonradan belirlenmişse `effective_limit` alanına kaydedilir.

NewsAPI'de `maximumResultsReached` sorgunun sonuç sınırını gösterir. Aynı erişim düzeyiyle yeniden denemek de kota harcayabilir. İkinci sayfa reddedildiğinde ilk sayfa otomatik olarak örneğe alınmaz.

Doğrulama hatası veren yanıtlar `data/runs/<run_id>/review/` altında saklanır. Yeniden denemede önce arşiv kontrol edilir. NewsAPI bir veya iki kayıt eksik döndürdüğünde sayfa boş değilse ve diğer tüm doğrulamalar geçerse gerçek kayıt sayısı kullanılır. Fark, durum dosyasında ve günlük raporda `shortfall` sütununda gösterilir. Eksik haberler başka sayfadan tamamlanmaz.

Her HTTP denemesi gönderim öncesinde günlüğe yazılır. Yerel sayaç sağlayıcının kalan kotasını göstermez. `paused` durumunda bütçeyi, anahtarı veya bağlantıyı kontrol edip `python main.py` üzerinden aynı API'yi tekrar seçin. `pending` işler bekler, `done` işler tamamlanmıştır. `restricted` erişim kısıtını, `review` yanıt veya dosya tutarsızlığını gösterir. Bu iki durumda `state.json` içindeki nedeni inceleyin. Program bunları otomatik tekrarlamaz ve başka sayfayla değiştirmez. Arşivlenmiş geçerli bir sayfa durum kaydından önce kesinti olsa da yeniden kullanılır.

## Otomatik etiketleme

`apitest_v2` klasöründe aşağıdaki komutu bir kez çalıştırın.

```powershell
python -X utf8 -m labeling.label_agy
```

Oturum açılmış bir Antigravity CLI gerekir. `agy models` listesinde `gemini-4-hydrogen-medium` bulunmalıdır. Python [agy akış modunu](https://antigravity.google/docs/cli/headless/) kullanır. Her turda Gemini'ye sınıflandırma ölçütleri, kısa kimlikler ve temizlenmiş başlıklarla açıklamalar gönderilir. Bu işlem model kotası kullanır. Kod, [`labeling/label_prompt.md`](labeling/label_prompt.md) dosyasının 4. bölümündeki ölçütleri okur.

Bir Python komutu varsayılan olarak **3 bağımsız agy süreci** başlatır. Ayrı pencereler açmanıza gerek yoktur. `python -m labeling.label_agy --workers 2` iki süreç kullanır. Kalıcı ayar için [`labeling/label_agy.py`](labeling/label_agy.py) başındaki `WORKERS` değerini değiştirebilirsiniz. Bu süreçler aynı agy hesabını kullanır.

Python her sürece sıradaki en fazla 100 benzersiz haberi verir (`SESSION_LIMIT`). Her sohbet 20'lik gruplar (`BATCH_SIZE`) işler. İşini erken bitiren süreç yeni bir sohbetle sıradaki 100 habere geçer. Terminalde `T2:S5(40/100)` ikinci sürecin beşinci sohbette 100 haberden 40'ını kaydettiğini gösterir. Sohbet numarası her çalıştırmada yeniden başlar. Genel ilerleme kayıtlı tüm kararları içerir.

Her doğrulanmış grup tek yazıcı üzerinden `data/labels/combined.json` dosyasına kaydedilir. Hatalı JSON veya eksik kimliklerde aynı grup en fazla üç kez denenir. Kota, bağlantı veya zaman aşımı hatalarında işlem durur. Ctrl+C ile de durdurabilirsiniz. Aynı komutu tekrar çalıştırdığınızda kaydedilen kararlar atlanır. İkinci bir etiketleme komutu aynı dosyaya yazamaz. `python -X utf8 -m labeling.label_agy --status` Gemini'ye istek göndermeden güncel sayıları verir.

## Elle etiketleme

Gemini için [`labeling/label_prompt.md`](labeling/label_prompt.md) dosyasındaki talimatı her yeni sohbette aynen verin. Program `data/all_articles.csv` dosyasını doğrudan okur. CSV'yi sohbete yüklemeniz gerekmez. Python model çağırmaz.

```powershell
python -X utf8 -u -m labeling.label
```

[`labeling/label.py`](labeling/label.py) başındaki `BATCH_SIZE = 20` bir yanıtta gösterilen haber sayısını, `SESSION_LIMIT = 100` bir çalıştırmada kaydedilebilecek yeni karar sayısını sınırlar. Sohbeti program algılayamaz. Her sohbette yalnızca bir kez çalıştırın ve eşzamanlı oturum açmayın. `SESSION_LIMIT_REACHED` çıktısından sonra yeni sohbet açın. `COMPLETE` bekleyen haber kalmadığını bildirir. `python -X utf8 -m labeling.label --status` dosya yazmadan ilerlemeyi gösterir.

Her grupta kısa kimlik, başlık ve açıklama gösterilir. `LABELS>` istemine tek satırda örneğin `{"a14d58ef204c":1,"b95f05cb382d":0}` biçiminde, ekrandaki tüm kimlikleri birer kez içeren yanıt gönderin. Yalnızca 0 ve 1 tamsayıları geçerlidir. Her geçerli grup hemen kaydedilir. `q` ile çıkabilir veya kesintiden sonra aynı komutla devam edebilirsiniz. Tamamlanmamış grup tekrar gösterilir.

## Dosyalar ve raporlar

`python -m reporting.markdown_reports` komutu [genel raporu](reports/genel.md), [Mediastack](reports/mediastack_api.md), [GNews](reports/gnew_api.md) ve [NewsAPI](reports/news_api.md) raporlarını aynı veri kesitinden yeniler. Etiketleme sürerken de çalıştırabilirsiniz. Yalnızca bu dört Markdown dosyasına yazar. Etiketleme bittikten sonra nihai sayılar için aynı komutu çalıştırın.

| Yol | İçerik |
|---|---|
| `data/counts/<başlangıç>_<bitiş>/` | Dönem sayımları ve özet CSV |
| `data/runs/<run_id>/` | Değişmez plan ve ilerleme durumu |
| `data/raw/<run_id>/<provider>/<filter>/<date>/` | Doğrulanmış sayfaların ham JSON yanıtları |
| `data/requests.jsonl` | Sayım ve toplama denemeleri |
| `data/<provider>/<experiment>.json` | Seçilen haberler, çalışma ve ham dosya referansları |
| `data/all_articles.csv` | Seçili her haber oluşumu için bir satır |
| `data/labels/combined.json` | Temizlenmiş başlık ve açıklamanın ortak kimliğiyle kaydedilen kararlar |
| `data/labels/<provider>.json` | Varsa eski sağlayıcı kararları |
| `reports/<provider>/`, `reports/general/` | report.md, statistics.json, tables/ ve figures/ |

```powershell
python -m core.storage
python -m reporting.analysis --provider gnews
python -m reporting.analysis --provider mediastack --details
python -m reporting.analysis --details
```

[`core/storage.py`](core/storage.py) tüm çalışmaların seçilmiş sayfalarından deney dosyalarını ve ortak CSV'yi tekrar oluşturur. Raporları tek çalışmaya ayırmak için `--run-id` ile kayıtlı çalışma kimliğini ekleyin. Varsayılan kapsam tüm V2 çalışmalarıdır. Henüz çalışma yoksa sahte rapor üretilmez.

Bir metin Q1 ve Q2'de ayrı sayılır. Birleşik benzersiz sayıda tek kez yer alır. Metin kimliği kırpılmış başlık ve açıklamanın sıralı JSON gösteriminin SHA-256 özetidir. Kayıt kimliği oluşuma özgüdür. Etiketlenmemiş veya çelişkili kararlar negatif sayılmaz. Ham indirme sayısı arşivdeki ilk sayfayı da içerir. Yayıncı, kategori, tekrar, saat ve etiket analizleri seçili örneği kullanır. Kaldırılmış deneyler ve keşif karşılaştırmaları üretilmez.

## Birebir haber karşılaştırması

`python -m reporting.exact_matches` ortak `data/all_articles.csv` dosyasını tek seferde okur. API isteği göndermez, etiket gerekmez. [`reporting/exact_matches.py`](reporting/exact_matches.py) dosyasının başındaki `INPUT_FILE` ve `OUTPUT_DIR` yollarını değiştirebilirsiniz. `python -m reporting.analysis --details` da tüm çalışmalar seçildiğinde aynı karşılaştırmayı arşivdeki seçilmiş sayfalardan üretir.

Başlık ve açıklama ayrı alanlardır. Her birinde baştaki ve sondaki boşluklar kırpılır, satır sonları, sekmeler ve art arda gelen boşluklar tek boşluğa indirilir. U+FEFF ve U+200B kaldırılır ve Unicode NFC uygulanır. Harf büyüklüğü ve noktalama korunur. Bir alan eksikse boş metin kabul edilir. İki alan da boşsa veya kaldırılmış içerik işareti varsa kayıt karşılaştırma dışında kalır. URL, kaynak, tarih ve etiket eşitlik koşulu değildir. Aynı olayı farklı cümlelerle anlatan haberler ayrı sayılır.

Ortak etiketleme ve analiz, aynı temizlenmiş başlık ve açıklamanın SHA-256 özetini (`match_id`) kullanır. Böylece bir karar tüm API ve deneylerdeki kopyalara uygulanır. Özgün `text_id` korunur. Ortak karar önceliklidir. Etiketleme başlatıldığında eski V2 sağlayıcı dosyalarındaki tutarlı kararlar ortak dosyaya aktarılır. Çelişen metinler yeniden sorulur. Çelişen kararlar etiketsiz sayılır.

Sonuçlar `reports/exact_matches/` altında saklanır.

| Dosya | İçerik |
|---|---|
| `report.md`, `summary.json` | Türkçe özet ve tüm sayımlar |
| `experiment_summary.csv` | Her deney içindeki benzersiz haberler, tekrar eden metinler ve ek kopyalar |
| `within_provider.csv` | Aynı API’nin deneyleri arasındaki tüm çiftler |
| `across_providers.csv` | Farklı API’lere ait deneyler arasındaki tüm çiftler |
| `provider_summary.csv`, `provider_intersections.csv` | API başına toplamlar ve iki API'nin ortak, yalnızca birinde bulunan ve birleşik haber sayıları |
| `provider_matrix.csv`, `experiment_matrix.csv` | Köşegende benzersiz sayılar, diğer hücrelerde kesişimler |
| `category_summary.csv`, `category_intersections.csv`, `category_matrix.csv` | Haberin kendi kategorisi doluysa kategori bazında sayımlar |
| `membership.csv` | Her benzersiz metni tam olarak bir API grubuna atayan sayımlar |
| `matched_records.csv` | Tekrarlanan metinlerin özgün ve temizlenmiş alanları, kimlikleri ve bağlantıları |

Örneğin bir haber GNews Q1'de üç, GNews Q2'de bir ve NewsAPI Q1'de bir defa geçerse GNews Q1'de iki ek kopya vardır. GNews Q1 ve Q2 arasındaki kesişime bir, GNews ve NewsAPI arasındaki kesişime de bir eklenir. Aynı API’de farklı deneylerde bulunmak API toplamını artırmaz. Birden fazla çalışma varsa aynı sağlayıcı ve deney birlikte değerlendirilir. Eşleşme dosyasındaki `run_id` ile kaynak çalışmaya dönülebilir.

## Çevrimdışı testler

```powershell
python -X utf8 -m unittest discover -s tests -v
```

Yalnızca V2 testleri sahte HTTP yanıtları ve geçici dizinler kullanır. Eski proje kökünde genel test keşfi çalıştırmayın. Bazı eski betikler canlı haber toplar. BERTrend entegrasyonu sonraki aşamadır.

</details>
