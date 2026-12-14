# Trend Gap Finder

UTC dönemi 2026-11-29 – 2026-12-12. Çalışma sayısı 3.

## Terimler ve sayım kuralları

- **Deney** bir sorgu veya filtre grubudur. **İş** bir UTC günü için tek bir filtrenin çalıştırılmasıdır. **İstek** API’ye yapılan her çağrıdır. Bir iş birden fazla istek gerektirebilir.
- **Eşleşme** API’nin bildirdiği sonuç sayısıdır. **Ham kayıt** indirilen sayfalardaki tüm haberleri, **örnek** seçilen sayfalarda kaynak filtresinden geçen haberleri sayar.
- **Kayıt** veri kümesindeki bir satırdır. Başlık ve açıklama temizlendikten sonra iki alan da aynıysa bu satırlar ilgili grupta tek bir **benzersiz metin** sayılır.
- **Tekrarlanan metin** birden fazla kayıtta görülen haberdir. **Ek kopya** ilk kayıttan sonraki her kayıttır. Aynı haber üç kez gelirse 3 kayıt, 1 benzersiz metin, 1 tekrarlanan metin ve 2 ek kopya olur.
- **Kesişim** iki API veya deneyde de bulunan ortak metinleri gösterir. **Birleşim** tüm gruplardaki metinleri bir araya getirir ve her metni bir kez sayar.
- **Etiketli** sütunu modelin değerlendirdiği metinleri, **bekleyen** sütunu henüz değerlendirmediklerini sayar. Model somut bir teknik eğitim konusu belirleyebildiyse **uygun (1)**, bilgi yetersizse veya içerik konu dışıysa **0** verir.

## Örnekleme

Günlük rastgele sayfa örneklemesi. Her bağımsız filtre ve UTC günü için önce en yeni sayfa, ardından gerekirse seçilen tek sayfa alınır. Haberler yakın saatlerde kümelenebilir. Saatler eşit temsil edilmez ve haberler bağımsız seçilmez. Mediastack ve NewsAPI sayfaları 100, GNews sayfaları 10 kayıt alır. Son sayfa eksik olabilir. Hesap sınırları ve değişen toplamlar karşılaştırmayı etkiler. Seçilen sayfalardaki 374 GitHub proje kaydı analizden çıkarıldı. API’nin bildirdiği eşleşmeler, indirme ve istek sayıları filtre öncesine aittir.

## Sonuçlar

| Kapsam | Eşleşme | Ham kayıt | Örnek | Benzersiz | Ek kopya | Etiketli | Uygun | Bekleyen etiket | İstek |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| gnews | 2767 | 1131 | 651 | 607 | 44 | 607 | 93 | 0 | 147 |
| mediastack | 7677 | 2719 | 1519 | 1394 | 125 | 1394 | 8 | 0 | 68 |
| newsapi | — | 5329 | 4355 | 3723 | 632 | 3723 | 1425 | 0 | 124 |
| Birleşik | — | 9179 | 6525 | 5691 | 834 | 5691 | 1523 | 0 | 339 |

Eşleşmeler filtreler ve çalışmalar arasında tekrar içerebilir. Eksik iş varsa toplam eşleşme bilinmiyor (—). Ham sayı doğrulanarak arşivlenen tüm sayfaları içerir. Metin sayıları seçilen sayfalardaki boş ve kaldırılmış kayıtları dışarıda bırakır. Başlık ve açıklama, Unicode ve boşluk temizliğinden sonra birebir karşılaştırılır. Etiketsiz ve çelişkili kararlar negatif sayılmaz.

## Kesişimler

| Kapsam A | Kapsam B | Ortak metin | Ortak etiketli | Ortak uygun |
|---|---|---:|---:|---:|
| gnews | mediastack | 0 | 0 | 0 |
| gnews | newsapi | 32 | 32 | 3 |
| mediastack | newsapi | 1 | 1 | 0 |

## Dağılımlar

**İlk 10 yayıncı**

Biztoc.com (474) · Amazon.com (191) · americanbankingnews (145) · Slashdot.org (138) · Berita Satu (137) · Unity.com (94) · Kernel.org (94) · SiliconANGLE News (88) · The Times of India (83) · dailymail (81)

**Haber kategorileri**

general (1283) · sports (73) · entertainment (28) · technology (53) · business (43) · health (18) · science (14) · politics (7)

**Günlük örnek sayıları**

2026-11-29 (392) · 2026-11-30 (495) · 2026-12-01 (637) · 2026-12-02 (563) · 2026-12-03 (459) · 2026-12-04 (470) · 2026-12-05 (329) · 2026-12-06 (351) · 2026-12-07 (508) · 2026-12-08 (586) · 2026-12-09 (537) · 2026-12-10 (527) · 2026-12-11 (401) · 2026-12-12 (270)

**Yayın saati (UTC)**

23 (206) · 22 (224) · 21 (258) · 20 (241) · 19 (349) · 18 (457) · 15 (389) · 13 (248) · 16 (463) · 14 (419) · 11 (269) · 04 (112) · 17 (480) · 09 (338) · 10 (281) · 00 (324) · 12 (295) · 06 (140) · 08 (336) · 01 (144) · 07 (148) · 05 (120) · 03 (134) · 02 (150)

**Seçilen sayfa ve iş sayısı**

1 (170) · 3 (9) · 2 (27) · 4 (9) · 5 (5) · 7 (2) · 6 (2) · 8 (1) · 10 (2) · 9 (1) · 12 (1) · 13 (1)

**İş durumları**

done (246) · restricted (6)

**Günlükteki tüm dönem sayımı istekleri**

mediastack (4) · gnews (7) · newsapi (7)

## İşler ve maliyet

İstekler yeniden denemeleri içerir. Dönem sayımları ayrı tutulur. 30 günlük tahminler tamamlanan dönemdeki günlük ortalamaya dayanır. Tam indirme senaryosu bilinen erişim sınırlarını kullanır.

Günlük filtre, durum, seçilen sayfa ve istekler için [günlük tablo](tables/daily_counts.csv), deney bazında karşılaştırma için [özet](tables/experiment_comparison.csv).

[Deney ve API kesişimleri](../exact_matches/report.md)

![category_distribution](figures/category_distribution.png)

![category_shares_mediastack](figures/category_shares_mediastack.png)

![daily_categories_mediastack](figures/daily_categories_mediastack.png)

![daily_matches](figures/daily_matches.png)

![daily_sampled](figures/daily_sampled.png)

![downloaded](figures/downloaded.png)

![educational](figures/educational.png)

![full_30d](figures/full_30d.png)

![hours](figures/hours.png)

![labelled](figures/labelled.png)

![matches](figures/matches.png)

![overlap](figures/overlap.png)

![publishers](figures/publishers.png)

![requests](figures/requests.png)

![sample_30d](figures/sample_30d.png)

![sampled](figures/sampled.png)

![selected_pages](figures/selected_pages.png)

![unique](figures/unique.png)