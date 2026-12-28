# NileDelta

Nil Deltası'nda Kentsel Büyüme ve Tarım Alanlarının Zamansal Değişiminin CBS ile Analizi (1985–2022)

[Canlı Uygulama](https://amlrizk03.github.io/nile-delta-land-change-analysis/)

![NileDelta Genel Bakış ekranında 2022 arazi örtüsü, sınıf dağılımı ve zamansal değişim grafikleri](docs/screenshots/overview.png)

## Proje Hakkında

Nil Deltası’nda yerleşimler ve tarım alanları iç içedir. NileDelta, 1985–2022 arasında kentsel büyümenin hangi tarım alanlarıyla örtüştüğünü uzaktan algılama verileri ve coğrafi bilgi sistemleri (CBS) yöntemleriyle inceler. Sonuçları etkileşimli harita ve grafiklerle sunar.

## Veri Seti ve Çalışma Alanı

| Özellik | Değer |
|---|---|
| Veri seti | GLC_FCS30D, sürüm 2 |
| Uydu kaynağı | Landsat |
| Mekânsal çözünürlük | 30 metre |
| Dosya formatı | GeoTIFF |
| Analiz yılları | 1985, 1995, 2005, 2015, 2022 |
| Çalışma alanı | Nil Deltası, Mısır |
| Analiz dönemi | 1985–2022 (37 yıl) |
| Kaynak koordinat sistemi | WGS 84 (EPSG:4326), coğrafi koordinatlar |
| Analiz projeksiyonu | WGS 84 tabanlı Lambert Azimutal Eş Alan (LAEA), merkez 31° K, 31° D |
| Ortak geçerli analiz alanı | 27.752,50 km² (30.836.111 piksel) |

Önceden sınıflandırılmış GLC_FCS30D haritaları, Bennett’in (2026) küresel delta veri setinden alınan [Nil Deltası sınırı](nile_delta.geojson) içinde karşılaştırılır.

## Yöntem

1. **Mozaik ve kırpma.** Üç karodaki yıl bantları en yakın komşu yöntemiyle ortak eş alan ızgarasına hizalanır, birleştirilir ve delta sınırına göre kırpılır.
2. **Gruplama ve maskeleme.** Pikseller tarım, yapılaşma, su, doğal bitki örtüsü, çıplak arazi ve diğer sınıflarına ayrılır. Yalnızca beş yılda da geçerli pikseller kullanılır.
3. **Piksel tabanlı değişim.** Sınıflandırma sonrası karşılaştırmada (*Post-Classification Comparison*) aynı konumdaki sınıflar eşleştirilir. Alan hesabında piksel sayısı 900 m² (30 × 30 m) ile çarpılır.
4. **Geçiş matrisi (*Transition Matrix*).** Satırlar 1985, sütunlar 2022 sınıflarını gösterir. Her geçiş km² ve başlangıç sınıfının yüzdesi olarak raporlanır.
5. **Mekânsal yoğunluk.** Tarımdan yapılaşmaya dönüşen alan 5 × 5 km’lik karelerde hesaplanır. Sınırı kesen piksellerin alanı, kesişim oranına göre hücrelere dağıtılır.

## Temel Bulgular

| Yıl | Tarım Alanı (km²) | Yapılaşmış Alan (km²) |
|---|---:|---:|
| 1985 | 19.351,09 | 1.496,55 |
| 1995 | 19.887,60 | 1.729,79 |
| 2005 | 19.203,32 | 3.914,90 |
| 2015 | 19.453,77 | 4.340,96 |
| 2022 | 19.570,88 | 4.345,24 |

1985–2022 arasında yapılaşmış alan **%190,35 arttı**. 1985’te tarım olarak sınıflandırılan **1.966,37 km²** alan, 2022’de yapılaşmış olarak sınıflandırıldı.

Yapılaşmaya dönüşen alan, toplam **2.106,69 km²** tarım kaybının bir parçasıdır. Diğer sınıflardan tarıma geçen **2.326,48 km²** alan bu kaybı aştı. Böylece tarım alanı **net 219,79 km² (%1,14) arttı**.

[Yıllık alanlar](outputs/statistics/land_cover_statistics.csv) · [Dönemsel değişimler](outputs/statistics/change_statistics.csv) · [Geçiş matrisi](outputs/statistics/transition_1985_2022_km2.csv)

## Uygulama Özellikleri

- [İl Bazlı Analiz](docs/methodology/governorate-analysis.md) ile 14 ilin çalışma alanında kalan kesimlerinde arazi değişimi, baskı haritaları, karşılaştırma ve CSV sıralamaları
- [Kentsel Baskı Analizi](docs/methodology/agricultural-vulnerability.md) ile 1995, 2005, 2015 ve 2022 tarım alanlarında göreli maruziyet, tarihsel doğrulama ve CSV çıktısı
- Yıl, sınıf ve saydamlık kontrolleriyle etkileşimli arazi örtüsü haritaları
- İki yılın aynı ölçekte kaydırmalı karşılaştırması
- Zamansal değişim, tarımsal kazanım ve kayıp grafikleri
- km² ve satır yüzdesiyle geçiş matrisi
- Dönüşüm yoğunluğu haritası ve ilk 10 hücrenin sıralaması
- İstatistiklerin CSV formatında indirilmesi

## Uygulama Görselleri

<details>
<summary>Yıl Karşılaştırması, Mekânsal Analiz, Kentsel Baskı Analizi ve İl Bazlı Analiz ekranlarını göster</summary>

### Yıl Karşılaştırması

![1985 ve 2022 arazi örtüsü haritalarının kaydırmalı karşılaştırması](docs/screenshots/comparison.png)

### Mekânsal Analiz

![Tarımdan yapılaşmaya dönüşen alanların hücre bazında dağılımı ve sıralaması](docs/screenshots/spatial-analysis.png)

### Kentsel Baskı Analizi

![2022 kentsel baskı haritası ve seçilen örnek noktanın puanına katkılar](docs/screenshots/pressure.png)

### İl Bazlı Analiz

![Dakahlia örneğinde çalışma alanı kapsamı ve 2022 tarım alanı oranları](docs/screenshots/governorates.png)

</details>

## Kullanılan Teknolojiler

| Teknoloji | Kullanım amacı |
|---|---|
| Python | Veri hazırlama ve analiz |
| Requests | Zenodo’dan seçili dosyaların HTTP Range ile indirilmesi |
| Rasterio | GeoTIFF işlemleri ve koordinat dönüşümleri |
| SciPy | Öklid uzaklığı, dairesel komşuluklar ve sıra korelasyonu |
| NumPy | Piksel karşılaştırmaları ve alan hesapları |
| Pandas | İstatistik tabloları ve CSV çıktıları |
| Matplotlib ve Pillow | Haritalar, grafikler ve ön izlemeler |
| Streamlit | Yerel web uygulaması ve önbellekleme |
| HTML, CSS ve JavaScript | Arayüz, etkileşimli haritalar ve grafikler |

## Kurulum ve Çalıştırma

### İlk kurulum

Windows CMD’de Git, 64 bit Python 3.12 ve internet bağlantısı gerekir. Sürümü `python --version` ile kontrol edin.

```bat
git clone https://github.com/amlrizk03/nile-delta-land-change-analysis.git
cd nile-delta-land-change-analysis
python -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
```

Büyük rasterlar depoya dahil değildir. `download.py`, Zenodo arşivlerinin tamamını indirmeden gerekli altı GeoTIFF dosyasını `data/raw/` altına kaydeder.

```bat
python download.py
python preprocess.py
python analysis.py
```

İşlenmiş rasterlar `data/processed/`, istatistikler `outputs/statistics/`, değişim haritaları `outputs/change_maps/` altında oluşur. Statik görselleri üretmek isteğe bağlıdır.

```bat
python previews.py
python visualize.py
```

Kentsel baskı önizlemeleri depoda hazırdır. Ham ve işlenmiş rasterlardan yeniden üretmek için sırasıyla çalıştırın.

```bat
python vulnerability.py
python pressure.py
python backtest.py
python governorates.py
python export_web.py
```

Uygulamayı başlatın.

```bat
python -m streamlit run app.py
```

Tarayıcıda [yerel uygulamayı](http://localhost:8501) veya terminalde gösterilen adresi açın. Sunucuyu durdurmak için `Ctrl+C` kullanın.

### Sonraki başlatmalar

Veriler değişmediyse proje klasöründe CMD açıp yalnızca şu komutları çalıştırın.

```bat
.venv\Scripts\activate.bat
python -m streamlit run app.py
```

## Veri Doğruluğu ve Sınırlamalar

Değişim sonuçları ortak geçerli alanı kapsar. Kentsel baskı analizi her referans yılının kendi tarım maskesini kullanır. Uydu tabanlı sınıflandırma belirsizlikleri özellikle 1995–2005 dönemindeki yüksek yapılaşma artışını etkileyebilir. Yapılaşma göstergesi olan geçirimsiz yüzeyler yolları da kapsar. Raster hizalaması ve alan hesapları teknik olarak kontrol edilmiştir. Sınıflar bağımsız saha verileriyle doğrulanmamıştır.

## Kaynaklar

- Liu, L., Zhang, X. ve Li, Z. (2025). [GLC_FCS30D: the first global 30-m land-cover dynamic monitoring product with fine classification system from 1985 to 2022](https://zenodo.org/records/15063683) (v2). Zenodo. [DOI: 10.5281/zenodo.15063683](https://doi.org/10.5281/zenodo.15063683).
- Zhang, X., Zhao, T., Xu, H., Liu, W., Wang, J., Chen, X. ve Liu, L. (2024). [GLC_FCS30D: the first global 30 m land-cover dynamics monitoring product with a fine classification system for the period from 1985 to 2022 generated using dense-time-series Landsat imagery and the continuous change-detection method](https://essd.copernicus.org/articles/16/1353/2024/). *Earth System Science Data, 16*, 1353–1381. [DOI: 10.5194/essd-16-1353-2024](https://doi.org/10.5194/essd-16-1353-2024).
- Bennett, J. (2026). [Bennett et al., 2026](https://zenodo.org/records/18371394) (v1). Zenodo. [DOI: 10.5281/zenodo.18371394](https://doi.org/10.5281/zenodo.18371394).
- [GeoNames](https://www.geonames.org/). [Mısır yer adları ve şehir koordinatları](https://download.geonames.org/export/dump/EG.zip). CC BY 4.0.
