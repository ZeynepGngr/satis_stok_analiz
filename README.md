# Akıllı Satış ve Stok Analiz Sistemi

SQLite, Pandas ve Matplotlib kullanan, terminal menülü bir satış/stok yönetimi ve analiz uygulaması. Kategori ve ürün yönetimi, transaction'lı satış kaydı, stok takibi, istatistiksel analizler (CSV) ve grafik (PNG) çıktıları sunar.

## Özellikler

- **CRUD:** Kategori ve ürün ekleme, listeleme, güncelleme, silme
- **Transaction'lı satış:** Yetersiz stokta işlem geri alınır (rollback), stok ve satış tutarlı kalır
- **Para birimi:** Tüm tutarlar kuruş (integer) olarak tutulur, kayan nokta hatası olmaz
- **Tarihsel fiyat koruma:** Satış anındaki fiyat ve maliyet kayda yazılır, sonraki zamlar eski satışı etkilemez
- **Analizler:** Kategori bazlı ciro/kâr, en çok satan ürünler, aylık ciro değişimi, günlük ciro istatistikleri, kritik stok listesi
- **Grafikler:** Günlük ciro çizgi grafiği, kategori ciro sütun grafiği, en çok satan ürünler grafiği
- **Uç durum testleri:** Yetersiz stok, negatif adet, geçersiz ürün, silme kısıtı, boş tarih aralığı

## Proje Yapısı

```
satis_stok_analiz/
├── database.py        # SQLite bağlantısı, foreign key ayarı, tablo kurulumu
├── crud.py            # Kategori, ürün, stok girişi ve transaction'lı satış işlemleri
├── seed_data.py       # 5 kategori, 16 ürün, 3 aya yayılan 150 sentetik satış
├── analytics.py       # SQL + Pandas analizleri ve CSV dışa aktarımı
├── visualization.py   # Matplotlib ile 3 PNG grafik
├── tests.py           # Uç durum (edge-case) doğrulama testleri
├── main.py            # Terminal menü arayüzü
├── requirements.txt
└── output/            # Örnek CSV ve PNG çıktıları
```

## Kurulum

Python 3.10+ önerilir.

```bash
git clone https://github.com/<kullanici-adi>/<repo-adi>.git
cd <repo-adi>

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Kullanım

```bash
python main.py
```

İlk çalıştırmada menüden **8** ile örnek veri setini üretin, ardından **6** (analizler) ve **7** (grafikler) seçeneklerini çalıştırın. Çıktılar `output/` klasörüne yazılır.

| Seçim | İşlem |
|------|-------|
| 1 | Kategori işlemleri |
| 2 | Ürün işlemleri |
| 3 | Stok girişi |
| 4 | Yeni satış kaydı (transaction) |
| 5 | Satışları filtrele ve listele |
| 6 | Analizleri çalıştır (CSV) |
| 7 | Grafikleri oluştur (PNG) |
| 8 | Örnek veri seti üret |
| 9 | Doğrulama testlerini çalıştır |

Testleri doğrudan çalıştırmak için:

```bash
python -c "from tests import run_validation_tests; run_validation_tests()"
```

## Veritabanı Şeması

- `kategoriler` (id, ad)
- `urunler` (id, kategori_id, ad, maliyet, satis_fiyati, stok, kritik_stok)
- `satislar` (id, urun_id, tarih, adet, birim_fiyat, birim_maliyet)
- `stok_hareketleri` (id, urun_id, tarih, miktar, hareket_turu, satis_id)

Foreign key'ler `ON DELETE RESTRICT` ile korunur; satış geçmişi olan ürün silinemez.

## Örnek Çıktılar

![Günlük ciro](output/gunluk_ciro_cizgi.png)
![Kategori ciro](output/kategori_ciro_sutun.png)
![En çok satan ürünler](output/en_cok_satan_urunler.png)

> Not: `satis_stok.db` dosyası `.gitignore` içindedir; menüden 8. seçenekle (sabit seed ile) yeniden üretilir.
