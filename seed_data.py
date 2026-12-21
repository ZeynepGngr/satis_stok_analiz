import random
from datetime import datetime, timedelta
from pathlib import Path
from database import DB_PATH, init_db
from crud import kategori_ekle, urun_ekle, stok_girisi_yap, satis_kaydi_olustur


def generate_seed_data(db_path: Path = DB_PATH, seed: int = 42) -> None:
    if db_path.exists():
        db_path.unlink()

    init_db(db_path)
    rng = random.Random(seed)

    # 1. En az 4 Kategori
    kategoriler = [
        "Bilgisayar ve Bileşenler",
        "Çevre Birimleri",
        "Ağ ve Depolama",
        "Ofis Elektroniği",
        "Akıllı Aksesuarlar",
    ]
    kat_ids = {ad: kategori_ekle(ad, db_path) for ad in kategoriler}

    # 2. En az 15 Ürün (fiyatlar kuruş cinsinden)
    urun_listesi = [
        ("Bilgisayar ve Bileşenler", "Mekanik Klavye RGB", 85000, 145000, 80, 15),
        ("Bilgisayar ve Bileşenler", "16GB DDR4 RAM", 92000, 139000, 90, 20),
        ("Bilgisayar ve Bileşenler", "1TB NVMe M.2 SSD", 140000, 219000, 75, 15),
        ("Bilgisayar ve Bileşenler", "650W 80+ Güç Kaynağı", 110000, 175000, 60, 10),
        ("Çevre Birimleri", "Kablosuz Optik Mouse", 28000, 54900, 120, 25),
        ("Çevre Birimleri", "27 İnç IPS Monitör", 390000, 569000, 45, 10),
        ("Çevre Birimleri", "Gürültü Önleyici Kulaklık", 65000, 119000, 85, 15),
        ("Çevre Birimleri", "1080p Full HD Webcam", 42000, 79900, 70, 12),
        ("Ağ ve Depolama", "Wi-Fi 6 Dual Band Router", 78000, 134900, 65, 12),
        ("Ağ ve Depolama", "2TB Taşınabilir Disk", 155000, 239000, 60, 10),
        ("Ağ ve Depolama", "128GB USB 3.2 Bellek", 14000, 29900, 150, 30),
        ("Ofis Elektroniği", "Termal Etiket Yazıcı", 125000, 199000, 50, 10),
        ("Ofis Elektroniği", "Barkod Okuyucu Lazer", 48000, 89000, 65, 12),
        ("Ofis Elektroniği", "Ergonomik Laptop Standı", 24000, 49900, 95, 20),
        ("Akıllı Aksesuarlar", "Type-C 7-in-1 Çoklayıcı", 36000, 69900, 100, 20),
        ("Akıllı Aksesuarlar", "20000mAh Hızlı Powerbank", 52000, 94900, 90, 18),
    ]

    urun_ids = []
    for kat_ad, ad, maliyet, fiyat, stok, kritik in urun_listesi:
        uid = urun_ekle(kat_ids[kat_ad], ad, maliyet, fiyat, stok, kritik, db_path)
        urun_ids.append(uid)

    # 3. Birbirini izleyen 3 aya yayılan 150 satış kaydı (2026-09-01 -> 2026-11-30)
    baslangic = datetime(2026, 9, 1)
    gun_sayisi = 91  # Eylül (30) + Ekim (31) + Kasım (30)

    # Kronolojik tutarlılık için önce 150 tarih üretip sıralayalım
    satis_tarihleri = sorted(
        [(baslangic + timedelta(days=rng.randint(0, gun_sayisi - 1))).strftime("%Y-%m-%d") for _ in range(150)]
    )

    # Bazı ürünlerin stoklarını bilerek kritik seviyenin altına düşürmek için ağırlıklı seçim
    agirliklar = [3, 2, 2, 1, 4, 2, 3, 2, 2, 1, 4, 1, 2, 3, 3, 3]

    # Ara stok girişi (Ekim ortasında birkaç ürüne takviye)
    stok_girisi_yap(urun_ids[0], 25, "2026-10-15", db_path)
    stok_girisi_yap(urun_ids[4], 30, "2026-10-18", db_path)

    for tarih in satis_tarihleri:
        secilen_urun = rng.choices(urun_ids, weights=agirliklar, k=1)[0]
        adet = rng.randint(1, 5)
        try:
            satis_kaydi_olustur(secilen_urun, adet, tarih, db_path)
        except ValueError:
            # Stok yetersiz kalırsa stoku olan başka bir üründen satış gerçekleştir
            for alternatif_id in urun_ids:
                try:
                    satis_kaydi_olustur(alternatif_id, 1, tarih, db_path)
                    break
                except ValueError:
                    continue

    print("Örnek veri seti oluşturuldu: 5 kategori, 16 ürün, 150 satış kaydı.")


if __name__ == "__main__":
    generate_seed_data()