from database import init_db
from crud import (
    kategori_ekle,
    kategorileri_listele,
    kategori_guncelle,
    kategori_sil,
    urun_ekle,
    urunleri_listele,
    urun_guncelle,
    urun_sil,
    stok_girisi_yap,
    satis_kaydi_olustur,
    satislari_filtrele,
)
from seed_data import generate_seed_data
from analytics import run_all_analyses
from visualization import generate_charts
from tests import run_validation_tests


def tl_to_kurus(tl_str: str) -> int:
    try:
        val = float(tl_str.replace(",", "."))
        return int(round(val * 100))
    except ValueError:
        raise ValueError("Lütfen geçerli bir sayısal tutar girin (örn: 149.90).")


def int_input(prompt: str, allow_empty: bool = False):
    val = input(prompt).strip()
    if allow_empty and val == "":
        return None
    try:
        return int(val)
    except ValueError:
        raise ValueError("Lütfen geçerli bir tamsayı girin.")


def menu_goster() -> None:
    print("\n" + "=" * 55)
    print("   AKILLI SATIŞ VE STOK ANALİZ SİSTEMİ")
    print("=" * 55)
    print("1. Kategori İşlemleri (Ekle / Listele / Güncelle / Sil)")
    print("2. Ürün İşlemleri (Ekle / Listele / Güncelle / Sil)")
    print("3. Stok Girişi Yap")
    print("4. Yeni Satış Kaydı Oluştur (Transaction)")
    print("5. Satışları Filtrele ve Listele")
    print("6. SQL + Pandas İstatistiksel Analizleri Çalıştır (CSV)")
    print("7. Matplotlib Grafikleri Oluştur (PNG)")
    print("8. Örnek Veri Seti Üret (5 Kategori, 16 Ürün, 150 Satış)")
    print("9. Doğrulama ve Uç Durum Testlerini Çalıştır")
    print("0. Çıkış")
    print("=" * 55)


def kategori_menusu() -> None:
    print("\n[Kategori İşlemleri] 1: Ekle | 2: Listele | 3: Güncelle | 4: Sil")
    secim = input("Alt seçim: ").strip()
    if secim == "1":
        ad = input("Kategori adı: ")
        kid = kategori_ekle(ad)
        print(f"Kategori eklendi (ID: {kid}).")
    elif secim == "2":
        for k in kategorileri_listele():
            print(f"ID: {k['id']} | Ad: {k['ad']}")
    elif secim == "3":
        kid = int_input("Güncellenecek Kategori ID: ")
        yeni_ad = input("Yeni kategori adı: ")
        kategori_guncelle(kid, yeni_ad)
        print("Kategori güncellendi.")
    elif secim == "4":
        kid = int_input("Silinecek Kategori ID: ")
        kategori_sil(kid)
        print("Kategori silindi.")
    else:
        print("Geçersiz alt seçim.")


def urun_menusu() -> None:
    print("\n[Ürün İşlemleri] 1: Ekle | 2: Listele | 3: Güncelle | 4: Sil")
    secim = input("Alt seçim: ").strip()
    if secim == "1":
        kid = int_input("Kategori ID: ")
        ad = input("Ürün adı: ")
        maliyet = tl_to_kurus(input("Maliyet (TL): "))
        fiyat = tl_to_kurus(input("Satış Fiyatı (TL): "))
        stok = int_input("Başlangıç Stoku: ")
        kritik = int_input("Kritik Stok Seviyesi: ")
        uid = urun_ekle(kid, ad, maliyet, fiyat, stok, kritik)
        print(f"Ürün eklendi (ID: {uid}).")
    elif secim == "2":
        for u in urunleri_listele():
            print(
                f"ID: {u['id']:2d} | {u['kategori']} | {u['ad']} | "
                f"Maliyet: {u['maliyet']/100:.2f} TL | Fiyat: {u['satis_fiyati']/100:.2f} TL | "
                f"Stok: {u['stok']} (Kritik: {u['kritik_stok']})"
            )
    elif secim == "3":
        uid = int_input("Güncellenecek Ürün ID: ")
        ad = input("Yeni ad (boş bırakılırsa değişmez): ")
        m_str = input("Yeni maliyet TL (boş bırakılırsa değişmez): ").strip()
        f_str = input("Yeni satış fiyatı TL (boş bırakılırsa değişmez): ").strip()
        k_val = int_input("Yeni kritik stok (boş bırakılırsa değişmez): ", allow_empty=True)
        urun_guncelle(
            uid,
            ad=ad if ad else None,
            maliyet_kurus=tl_to_kurus(m_str) if m_str else None,
            satis_fiyati_kurus=tl_to_kurus(f_str) if f_str else None,
            kritik_stok=k_val,
        )
        print("Ürün güncellendi.")
    elif secim == "4":
        uid = int_input("Silinecek Ürün ID: ")
        urun_sil(uid)
        print("Ürün silindi.")
    else:
        print("Geçersiz alt seçim.")


def main() -> None:
    init_db()
    while True:
        menu_goster()
        secim = input("Seçiminiz: ").strip()
        try:
            if secim == "1":
                kategori_menusu()
            elif secim == "2":
                urun_menusu()
            elif secim == "3":
                uid = int_input("Ürün ID: ")
                miktar = int_input("Giriş miktarı: ")
                tarih = input("Tarih (YYYY-MM-DD): ").strip()
                stok_girisi_yap(uid, miktar, tarih)
                print("Stok girişi başarıyla kaydedildi.")
            elif secim == "4":
                uid = int_input("Ürün ID: ")
                adet = int_input("Satış adedi: ")
                tarih = input("Tarih (YYYY-MM-DD): ").strip()
                sid = satis_kaydi_olustur(uid, adet, tarih)
                print(f"Satış tamamlandı (Satış ID: {sid}). Stok güncellendi.")
            elif secim == "5":
                bas = input("Başlangıç tarihi (YYYY-MM-DD, boş=tümü): ").strip() or None
                bit = input("Bitiş tarihi (YYYY-MM-DD, boş=tümü): ").strip() or None
                uid = int_input("Ürün ID (boş=tümü): ", allow_empty=True)
                kid = int_input("Kategori ID (boş=tümü): ", allow_empty=True)
                kayitlar = satislari_filtrele(bas, bit, uid, kid)
                if not kayitlar:
                    print("Filtreye uygun satış kaydı bulunamadı.")
                else:
                    for s in kayitlar:
                        print(
                            f"#{s['id']} | {s['tarih']} | {s['kategori']} - {s['urun']} | "
                            f"{s['adet']} adet x {s['birim_fiyat']/100:.2f} TL = {s['toplam_tutar']/100:.2f} TL"
                        )
            elif secim == "6":
                res = run_all_analyses(export_csv=True)
                print("\n--- KATEGORİ BAZINDA ANALİZ ---")
                print(res["kategori"][["kategori", "toplam_adet", "ciro_tl", "brut_kar_tl", "brut_kar_marji_yuzde"]].to_string(index=False))
                print("\n--- EN ÇOK SATAN 5 ÜRÜN ---")
                print(res["top5"].to_string(index=False))
                print("\n--- AYLIK CİRO VE DEĞİŞİM ---")
                print(res["aylik"].to_string(index=False))
                print("\n--- GÜNLÜK CİRO ÖZET İSTATİSTİKLERİ ---")
                for k, v in res["gunluk_istatistikler"].items():
                    print(f"  {k}: {v}")
                print("\n--- KRİTİK STOK SEVİYESİNDEKİ ÜRÜNLER ---")
                print(res["kritik_stok"].to_string(index=False))
                print(f"\nToplam Mevcut Stok Maliyet Değeri: {res['toplam_stok_maliyeti_tl']:,.2f} TL")
                print("Tüm raporlar 'output/' klasörüne CSV olarak kaydedildi.")
            elif secim == "7":
                dosyalar = generate_charts()
                print("Grafikler PNG formatında oluşturuldu:")
                for d in dosyalar:
                    print(f"  -> {d}")
            elif secim == "8":
                generate_seed_data()
            elif secim == "9":
                run_validation_tests()
            elif secim == "0":
                print("Programdan çıkılıyor...")
                break
            else:
                print("Lütfen menüdeki geçerli rakamlardan birini seçin.")
        except Exception as e:
            print(f"\n[HATA] {e}")


if __name__ == "__main__":
    main()