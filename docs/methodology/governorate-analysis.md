# İl bazlı arazi analizi

İstatistikler, illerin yalnızca Nil Deltası çalışma alanı içerisinde kalan bölümlerini kapsamaktadır.
[geoBoundaries gbOpen Mısır ADM1](../../data/boundaries/README.md) verisi 2017 sınırlarını temsil eder
(EGY-ADM1-46179711, 2 Kasım 2026 derlemesi, © OpenStreetMap katkıcıları, Wambacher).
Kaynak ve kırpılmış sınır veritabanı [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1.0/) kapsamındadır.
Tüm yıllarda aynı sınırlar kullanılır. Sonuçlar geçmiş idari değişimleri göstermez.

## Alan hesabı

EPSG:4326 geometrileri projenin 31° K, 31° D merkezli Lambert azimutal eş alan projeksiyonuna
dönüştürülür. Yalnız geçersiz geometriler onarılır. Çalışma alanıyla pozitif alanlı kesişimi
olan 14 il alınır. Çok parçalı alanlar ve 1 km² altındaki parçalar korunur.
Kapsam, kesişimin kaynak il alanına oranıdır. Tarayıcı yolları aynı geometriden 0,1 m hassasiyetle üretilir.

Piksel merkezi tek bir il koduna atanır. Ortak kenardaki eşitliklerde ISO sırasıyla yazılan son kod geçerlidir.
27.752,9081 km² çalışma alanında ölçülebilir çakışma yoktur. 49,0669 km² sınır dışında kalır.
30 m ızgarada bu boşluğa 54.558 merkez düşer (49,1022 km²). Vektör alanı ile piksel sayımının
farkı kenarların örneklenmesinden kaynaklanır. Bu pikseller CSV dosyalarında ayrı GAP satırındadır.
Harita ve sıralamalar GAP içermez. Bölge toplamı için GAP dahil tüm alanlar toplanır.

- Beş yılın ortak geçerli piksellerinde sınıf sayıları 0,0009 km² ile çarpılır. Payda ildeki geçerli alandır.
- On tarih çiftinin her birinde başlangıç ve bitiş sınıfları birlikte sayılır.
  Tarımdan çıkan tüm pikseller kayıp, tarıma geçenler kazanımdır. Net değişim kazanım eksi kayıptır.
  Dönüşüm yalnız tarımdan yapılaşmaya geçen alandır. Oranı başlangıç tarım alanına göre hesaplanır.
  Net büyüme yüzdesi ilgili başlangıç sınıfına, yıllık hızlar geçen yıl sayısına bölünerek bulunur.
- Baskıda yalnız referans yılının geçerli tarım skorları kullanılır. 4 ve 5. sınıfların toplamı uygun tarım alanına bölünür.
  Ortalama ve medyan piksel skorlarından hesaplanır. Skor gelecekteki dönüşüm olasılığı değildir.
- Bölgesel oranlar il yüzdelerinin ortalaması yerine toplam pay ve toplam paydadan hesaplanır.
  Sıfır payda boş değer üretir. Sıralamalar azalan düzendedir. Küçük örneklerin etkisini sınırlamak için
  10 km² altındaki kesişimler ve yüzdelik sıralamalarda 10 km² altındaki tarım paydaları sıra almadan gösterilir.
  Kapsamı %10 altındaki iller işaretlenir. Bu eşikler sunum tercihidir ve ham sonuçları değiştirmez.

## Yeniden üretim

İşlenmiş beş raster ve `pressure.py` çıktıları hazırsa proje kökünde çalıştırın.

```sh
python governorates.py
python export_web.py --dashboard-only
python -m unittest -v
node --test test_governorates.cjs
```

CSV dosyaları ve parça denetimi `outputs/governorates/` altındadır. Hızlı dışa aktarım mevcut
`docs/index.html` içindeki bölgesel veriyi korur. Bölgesel veriler de değiştiyse tam dışa aktarım için
`python export_web.py` kullanın. Her iki uygulama da il sayfası açıldığında aynı JSON dosyasını yükler.
