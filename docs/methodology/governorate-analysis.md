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
İller arasında ölçülebilir bir alan çakışması veya çift sayılan piksel yoktur.

| Ölçüm | Piksel sayısı | Alan (km²) |
| --- | ---: | ---: |
| Çalışma poligonu (eş alan) | — | 27.752,9081 |
| Merkezi poligon içinde kalan 30 m pikseller | 30.836.756 | 27.753,0804 |
| Beş yılda da geçerli pikseller | 30.836.111 | 27.752,4999 |

Sınır piksellerinin tamamı merkezlerine göre sayıldığı için ızgara alanı geometrik alandan
0,1723 km² büyüktür. Ortak geçerlilik maskesi 645 pikseli (0,5805 km²) çıkarır.
Böylece tarihsel analiz alanı poligondan 0,4082 km² küçüktür.

İl sınırlarının kapsamadığı bölüm (GAP) geometrik olarak 49,0669 km²’dir.
Piksel merkezi kuralıyla burada 54.558 piksel (49,1022 km²) sayılır.
0,0353 km² fark kenarların ızgarada temsilinden kaynaklanır. Bu piksellerin tümü
beş yılda da geçerlidir. GAP, yukarıdaki 645 pikselden ayrıdır.
CSV dosyalarında GAP ayrı satırda gösterilir. Harita ve sıralamalar GAP içermez. Bölge toplamı için GAP dahil tüm alanlar toplanır.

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
