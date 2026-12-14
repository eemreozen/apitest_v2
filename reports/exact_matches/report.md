# Birebir haber karşılaştırması

2026-11-29 – 2026-12-12 UTC

## Terimler ve sayım kuralları

- **Kayıt** veri kümesindeki bir satırdır. Başlık ve açıklama temizlendikten sonra iki alan da aynıysa bu satırlar ilgili grupta tek bir **benzersiz metin** sayılır.
- **Tekrarlanan metin** birden fazla kayıtta görülen haberdir. **Ek kopya** ilk kayıttan sonraki her kayıttır. Aynı haber üç kez gelirse 3 kayıt, 1 benzersiz metin, 1 tekrarlanan metin ve 2 ek kopya olur.
- **Kesişim** iki API veya deneyde de bulunan ortak metinleri gösterir. **Birleşim** tüm gruplardaki metinleri bir araya getirir ve her metni bir kez sayar.
- **Yalnız A** ve **Yalnız B** karşılaştırılan iki gruptan sadece birinde görülen metinlerdir. **Kapsam dışı** kayıtların metni boş veya kaldırılmıştır.

## Özet

6899 kayıt içinde **5999 benzersiz haber**, 900 ek kopya ve 0 kapsam dışı kayıt var.

637 farklı haber birden çok kez görüldü. Ek kopyaların 312 tanesi aynı deney içinde, 555 tanesi aynı API’nin farklı deneylerinde, 33 tanesi farklı API’ler birleştirilirken ortaya çıktı.

Başlık ve açıklama ayrı ayrı temizlenir. Unicode NFC, görünmez boşlukların temizlenmesi, uç boşlukların kırpılması ve boşluk dizilerinin tek boşluğa indirilmesi sonrasında iki alan da birebir aynı olmalıdır. Harf büyüklüğü ve noktalama korunur. Boş veya kaldırılmış metinler dışarıda kalır. Yalnızca örneğe giren haberler karşılaştırılır. Kesişimler sağlayıcıların tüm yayın arşivlerine genellenemez.

## API bazında sonuçlar

| API | Kayıt | Benzersiz | Tekrarlanan metin | Ek kopya |
|---|---:|---:|---:|---:|
| GNews | 651 | 607 | 25 | 44 |
| Mediastack | 1519 | 1394 | 80 | 125 |
| NewsAPI | 4729 | 4031 | 503 | 698 |

## API kesişimleri

| API A | API B | Ortak haber | Yalnız A | Yalnız B | Birleşim |
|---|---|---:|---:|---:|---:|
| GNews | Mediastack | 0 | 607 | 1394 | 2001 |
| GNews | NewsAPI | 32 | 575 | 3999 | 4606 |
| Mediastack | NewsAPI | 1 | 1393 | 4030 | 5424 |

En az iki API'de 33, tüm API'lerde 0 ortak haber var.

## Deney içindeki tekrarlar

| Deney | Kayıt | Benzersiz | Tekrarlanan metin | Ek kopya |
|---|---:|---:|---:|---:|
| GNews / Q1  Geliştirme | 93 | 90 | 1 | 3 |
| GNews / Q2  Web / Mobil | 60 | 58 | 2 | 2 |
| GNews / Q3  Bulut / DevOps | 30 | 22 | 3 | 8 |
| GNews / Q4  Veri mühendisliği | 98 | 97 | 1 | 1 |
| GNews / Q5  Yapay zekâ | 134 | 124 | 5 | 10 |
| GNews / Q6  Güvenlik | 119 | 113 | 2 | 6 |
| GNews / Q7  Sistemler | 117 | 109 | 5 | 8 |
| Mediastack / All | 1316 | 1231 | 41 | 85 |
| Mediastack / Sources + News | 166 | 166 | 0 | 0 |
| Mediastack / Technology | 37 | 37 | 0 | 0 |
| NewsAPI / Q1  Geliştirme | 822 | 805 | 12 | 17 |
| NewsAPI / Q2  Web / Mobil | 783 | 754 | 12 | 29 |
| NewsAPI / Q3  Bulut / DevOps | 133 | 126 | 3 | 7 |
| NewsAPI / Q4  Veri mühendisliği | 685 | 644 | 11 | 41 |
| NewsAPI / Q5  Yapay zekâ | 828 | 792 | 27 | 36 |
| NewsAPI / Q6  Güvenlik | 606 | 587 | 18 | 19 |
| NewsAPI / Q7  Sistemler | 872 | 832 | 19 | 40 |

## Aynı API’nin deneyleri

[Sıfırlar dahil tüm çiftler](within_provider.csv)

| Deney A | Deney B | Ortak haber |
|---|---|---:|
| NewsAPI / Q1  Geliştirme | NewsAPI / Q2  Web / Mobil | 82 |
| NewsAPI / Q2  Web / Mobil | NewsAPI / Q4  Veri mühendisliği | 74 |
| NewsAPI / Q1  Geliştirme | NewsAPI / Q4  Veri mühendisliği | 51 |
| NewsAPI / Q2  Web / Mobil | NewsAPI / Q5  Yapay zekâ | 50 |
| NewsAPI / Q1  Geliştirme | NewsAPI / Q7  Sistemler | 48 |
| NewsAPI / Q4  Veri mühendisliği | NewsAPI / Q5  Yapay zekâ | 44 |
| NewsAPI / Q1  Geliştirme | NewsAPI / Q5  Yapay zekâ | 42 |
| NewsAPI / Q2  Web / Mobil | NewsAPI / Q7  Sistemler | 32 |
| NewsAPI / Q3  Bulut / DevOps | NewsAPI / Q4  Veri mühendisliği | 27 |
| Mediastack / All | Mediastack / Sources + News | 25 |
| NewsAPI / Q2  Web / Mobil | NewsAPI / Q6  Güvenlik | 25 |
| NewsAPI / Q1  Geliştirme | NewsAPI / Q6  Güvenlik | 19 |
| NewsAPI / Q2  Web / Mobil | NewsAPI / Q3  Bulut / DevOps | 19 |
| NewsAPI / Q5  Yapay zekâ | NewsAPI / Q7  Sistemler | 17 |
| NewsAPI / Q1  Geliştirme | NewsAPI / Q3  Bulut / DevOps | 16 |
| NewsAPI / Q4  Veri mühendisliği | NewsAPI / Q7  Sistemler | 15 |
| NewsAPI / Q5  Yapay zekâ | NewsAPI / Q6  Güvenlik | 15 |
| NewsAPI / Q4  Veri mühendisliği | NewsAPI / Q6  Güvenlik | 13 |
| NewsAPI / Q3  Bulut / DevOps | NewsAPI / Q7  Sistemler | 11 |
| NewsAPI / Q6  Güvenlik | NewsAPI / Q7  Sistemler | 11 |
| NewsAPI / Q3  Bulut / DevOps | NewsAPI / Q5  Yapay zekâ | 10 |
| Mediastack / Sources + News | Mediastack / Technology | 9 |
| NewsAPI / Q3  Bulut / DevOps | NewsAPI / Q6  Güvenlik | 8 |
| Mediastack / All | Mediastack / Technology | 7 |
| GNews / Q1  Geliştirme | GNews / Q5  Yapay zekâ | 2 |
| GNews / Q2  Web / Mobil | GNews / Q3  Bulut / DevOps | 1 |
| GNews / Q2  Web / Mobil | GNews / Q4  Veri mühendisliği | 1 |
| GNews / Q2  Web / Mobil | GNews / Q5  Yapay zekâ | 1 |
| GNews / Q3  Bulut / DevOps | GNews / Q5  Yapay zekâ | 1 |

## Farklı API’lerin deneyleri

[Sıfırlar dahil tüm çiftler](across_providers.csv)

| Deney A | Deney B | Ortak haber |
|---|---|---:|
| GNews / Q6  Güvenlik | NewsAPI / Q6  Güvenlik | 11 |
| GNews / Q7  Sistemler | NewsAPI / Q7  Sistemler | 7 |
| GNews / Q4  Veri mühendisliği | NewsAPI / Q4  Veri mühendisliği | 6 |
| GNews / Q1  Geliştirme | NewsAPI / Q1  Geliştirme | 3 |
| GNews / Q2  Web / Mobil | NewsAPI / Q2  Web / Mobil | 2 |
| GNews / Q5  Yapay zekâ | NewsAPI / Q5  Yapay zekâ | 2 |
| GNews / Q3  Bulut / DevOps | NewsAPI / Q3  Bulut / DevOps | 1 |
| GNews / Q3  Bulut / DevOps | NewsAPI / Q7  Sistemler | 1 |
| GNews / Q4  Veri mühendisliği | NewsAPI / Q5  Yapay zekâ | 1 |
| Mediastack / All | NewsAPI / Q2  Web / Mobil | 1 |

Bir metin birden fazla deney çiftinde görülebilir. API toplamları kendi kapsamlarında yeniden tekilleştirilir.

[Deney matrisi](experiment_matrix.csv) · [Eşleşen kayıtlar](matched_records.csv) · [Kategori kesişimleri](category_intersections.csv)
