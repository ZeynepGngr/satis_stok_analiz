from pathlib import Path
from database import init_db, get_connection
from crud import (
    kategori_ekle,
    urun_ekle,
    urun_guncelle,
    urun_sil,
    satis_kaydi_olustur,
    satislari_filtrele,
)

TEST_DB = Path(__file__).parent / "test_dogrulama.db"


def run_validation_tests() -> None:
    if TEST_DB.exists():
        TEST_DB.unlink()

    init_db(TEST_DB)
    kat_id = kategori_ekle("Test Kategorisi", TEST_DB)
    urun_id = urun_ekle(kat_id, "Test Ürünü", maliyet_kurus=10000, satis_fiyati_kurus=20000, stok=5, db_path=TEST_DB)

    # 1. Yetersiz Stok Testi (Transaction Rollback)
    try:
        satis_kaydi_olustur(urun_id, adet=10, tarih="2026-10-01", db_path=TEST_DB)
        assert False, "Yetersiz stok hatası fırlatılmalıydı!"
    except ValueError:
        conn = get_connection(TEST_DB)
        stok = conn.execute("SELECT stok FROM urunler WHERE id = ?", (urun_id,)).fetchone()["stok"]
        satis_sayisi = conn.execute("SELECT COUNT(*) AS c FROM satislar").fetchone()["c"]
        conn.close()
        assert stok == 5 and satis_sayisi == 0, "Rollback başarısız oldu!"
        print("[OK] 1. Yetersiz stok senaryosu: İşlem engellendi, stok ve satışlar korundu.")

    # 2. Negatif Adet Testi
    try:
        satis_kaydi_olustur(urun_id, adet=-3, tarih="2026-10-01", db_path=TEST_DB)
        assert False, "Negatif adet engellenmeliydi!"
    except ValueError:
        print("[OK] 2. Negatif adet senaryosu: Hatalı giriş engellendi.")

    # 3. Geçersiz Ürün Testi
    try:
        satis_kaydi_olustur(9999, adet=1, tarih="2026-10-01", db_path=TEST_DB)
        assert False, "Geçersiz ürün engellenmeliydi!"
    except ValueError:
        print("[OK] 3. Geçersiz ürün senaryosu: Olmayan ürün ID'si reddedildi.")

    # 4. Geçmiş Satış Fiyatının Korunması Testi
    satis_id = satis_kaydi_olustur(urun_id, adet=2, tarih="2026-10-05", db_path=TEST_DB)
    urun_guncelle(urun_id, satis_fiyati_kurus=35000, db_path=TEST_DB)  # Yeni fiyat 350 TL oldu

    conn = get_connection(TEST_DB)
    kayitli_fiyat = conn.execute("SELECT birim_fiyat FROM satislar WHERE id = ?", (satis_id,)).fetchone()["birim_fiyat"]
    conn.close()
    assert kayitli_fiyat == 20000, "Geçmiş satış fiyatı değişmiş!"
    print("[OK] 4. Geçmiş satış fiyatının korunması: Ürün zamlanmasına rağmen eski satış 200.00 TL kaldı.")

    # 5. Satış Geçmişi Olan Ürünün Silinmesinin Engellenmesi
    try:
        urun_sil(urun_id, db_path=TEST_DB)
        assert False, "Satış geçmişi olan ürün silinememeliydi!"
    except ValueError:
        print("[OK] 5. Satış geçmişi olan ürünün silinmesi engellendi.")

    # 6. Boş Tarih Aralığı Testi
    bos_sonuc = satislari_filtrele("2025-01-01", "2025-01-31", db_path=TEST_DB)
    assert len(bos_sonuc) == 0, "Boş tarih aralığı boş liste dönmeliydi!"
    print("[OK] 6. Boş tarih aralığı sorgusu: Güvenli şekilde boş sonuç döndü.")

    TEST_DB.unlink()
    print("\nTüm doğrulama testleri başarıyla geçti!")


if __name__ == "__main__":
    run_validation_tests()