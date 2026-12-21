from pathlib import Path
import pandas as pd
import numpy as np
from database import DB_PATH, get_connection

OUTPUT_DIR = Path(__file__).parent / "output"


def run_all_analyses(db_path: Path = DB_PATH, export_csv: bool = True) -> dict:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    conn = get_connection(db_path)

    # 1. Kategori Bazında Satış Adedi, Toplam Ciro, Brüt Kâr ve Marj
    q_kategori = """
        SELECT
            k.ad AS kategori,
            COALESCE(SUM(s.adet), 0) AS toplam_adet,
            COALESCE(SUM(s.adet * s.birim_fiyat), 0) AS ciro_kurus,
            COALESCE(SUM(s.adet * (s.birim_fiyat - s.birim_maliyet)), 0) AS brut_kar_kurus
        FROM kategoriler k
        LEFT JOIN urunler u ON u.kategori_id = k.id
        LEFT JOIN satislar s ON s.urun_id = u.id
        GROUP BY k.id, k.ad
        ORDER BY ciro_kurus DESC
    """
    df_kategori = pd.read_sql_query(q_kategori, conn)
    df_kategori["ciro_tl"] = df_kategori["ciro_kurus"] / 100.0
    df_kategori["brut_kar_tl"] = df_kategori["brut_kar_kurus"] / 100.0
    df_kategori["brut_kar_marji_yuzde"] = np.where(
        df_kategori["ciro_kurus"] > 0,
        (df_kategori["brut_kar_kurus"] / df_kategori["ciro_kurus"]) * 100.0,
        np.nan,
    ).round(2)

    # 2. En Çok Satılan 5 Ürün (Adet Bazında)
    q_top5 = """
        SELECT
            u.id AS urun_id,
            u.ad AS urun_adi,
            k.ad AS kategori,
            SUM(s.adet) AS toplam_adet,
            SUM(s.adet * s.birim_fiyat) / 100.0 AS ciro_tl,
            SUM(s.adet * (s.birim_fiyat - s.birim_maliyet)) / 100.0 AS brut_kar_tl
        FROM satislar s
        JOIN urunler u ON s.urun_id = u.id
        JOIN kategoriler k ON u.kategori_id = k.id
        GROUP BY u.id, u.ad, k.ad
        ORDER BY toplam_adet DESC, ciro_tl DESC
        LIMIT 5
    """
    df_top5 = pd.read_sql_query(q_top5, conn)

    # 3. Günlük Ciro (Satış olmayan günler 0 TL olarak dahil edilir)
    q_gunluk = """
        SELECT
            tarih,
            SUM(adet * birim_fiyat) / 100.0 AS ciro_tl,
            SUM(adet * (birim_fiyat - birim_maliyet)) / 100.0 AS brut_kar_tl
        FROM satislar
        GROUP BY tarih
        ORDER BY tarih ASC
    """
    df_gunluk_ham = pd.read_sql_query(q_gunluk, conn)

    if not df_gunluk_ham.empty:
        tum_gunler = pd.date_range(
            start=df_gunluk_ham["tarih"].min(),
            end=df_gunluk_ham["tarih"].max(),
            freq="D",
        )
        df_takvim = pd.DataFrame({"tarih": tum_gunler.strftime("%Y-%m-%d")})
        df_gunluk = df_takvim.merge(df_gunluk_ham, on="tarih", how="left").fillna(0.0)
    else:
        df_gunluk = pd.DataFrame(columns=["tarih", "ciro_tl", "brut_kar_tl"])

    # Günlük Ciro İstatistikleri (Örneklem Standart Sapması: ddof=1)
    if not df_gunluk.empty:
        gunluk_istatistikler = {
            "gun_sayisi": int(len(df_gunluk)),
            "ortalama_gunluk_ciro_tl": round(float(df_gunluk["ciro_tl"].mean()), 2),
            "medyan_gunluk_ciro_tl": round(float(df_gunluk["ciro_tl"].median()), 2),
            "std_sapma_ddof1_tl": round(float(df_gunluk["ciro_tl"].std(ddof=1)), 2),
            "std_yontemi": "Örneklem standart sapması (n - 1 paydalı, Pandas ddof=1)",
            "min_gunluk_ciro_tl": round(float(df_gunluk["ciro_tl"].min()), 2),
            "max_gunluk_ciro_tl": round(float(df_gunluk["ciro_tl"].max()), 2),
        }
    else:
        gunluk_istatistikler = {}

    # 4. Aylık Ciro ve Aylık Değişim Yüzdesi
    q_aylik = """
        SELECT
            SUBSTR(tarih, 1, 7) AS ay,
            SUM(adet) AS toplam_adet,
            SUM(adet * birim_fiyat) / 100.0 AS ciro_tl,
            SUM(adet * (birim_fiyat - birim_maliyet)) / 100.0 AS brut_kar_tl
        FROM satislar
        GROUP BY SUBSTR(tarih, 1, 7)
        ORDER BY ay ASC
    """
    df_aylik = pd.read_sql_query(q_aylik, conn)
    onceki_ciro = df_aylik["ciro_tl"].shift(1)
    df_aylik["degisim_yuzdesi"] = np.where(
        (onceki_ciro.isna()) | (onceki_ciro == 0),
        np.nan,
        ((df_aylik["ciro_tl"] - onceki_ciro) / onceki_ciro) * 100.0,
    ).round(2)

    # 5. Kritik Stok Seviyesindeki Ürünler (stok <= kritik_stok) ve Toplam Stok Maliyet Değeri
    q_kritik = """
        SELECT
            u.id AS urun_id,
            k.ad AS kategori,
            u.ad AS urun_adi,
            u.stok,
            u.kritik_stok,
            (u.maliyet / 100.0) AS birim_maliyet_tl,
            (u.stok * u.maliyet) / 100.0 AS stok_maliyet_degeri_tl
        FROM urunler u
        JOIN kategoriler k ON u.kategori_id = k.id
        WHERE u.stok <= u.kritik_stok
        ORDER BY u.stok ASC
    """
    df_kritik = pd.read_sql_query(q_kritik, conn)

    q_toplam_stok_maliyet = """
        SELECT COALESCE(SUM(stok * maliyet), 0) / 100.0 AS toplam_stok_maliyet_tl
        FROM urunler
    """
    toplam_stok_maliyeti_tl = float(
        conn.execute(q_toplam_stok_maliyet).fetchone()["toplam_stok_maliyet_tl"]
    )

    conn.close()

    if export_csv:
        df_kategori.to_csv(OUTPUT_DIR / "kategori_analizi.csv", index=False, encoding="utf-8-sig")
        df_top5.to_csv(OUTPUT_DIR / "en_cok_satan_5_urun.csv", index=False, encoding="utf-8-sig")
        df_gunluk.to_csv(OUTPUT_DIR / "gunluk_ciro.csv", index=False, encoding="utf-8-sig")
        df_aylik.to_csv(OUTPUT_DIR / "aylik_ciro.csv", index=False, encoding="utf-8-sig")
        df_kritik.to_csv(OUTPUT_DIR / "kritik_stok_urunler.csv", index=False, encoding="utf-8-sig")
        pd.DataFrame([gunluk_istatistikler]).to_csv(
            OUTPUT_DIR / "gunluk_ciro_ozet_istatistikler.csv", index=False, encoding="utf-8-sig"
        )

    return {
        "kategori": df_kategori,
        "top5": df_top5,
        "gunluk": df_gunluk,
        "gunluk_istatistikler": gunluk_istatistikler,
        "aylik": df_aylik,
        "kritik_stok": df_kritik,
        "toplam_stok_maliyeti_tl": toplam_stok_maliyeti_tl,
    }


if __name__ == "__main__":
    sonuclar = run_all_analyses()
    print("Analizler tamamlandı ve CSV dosyaları 'output/' klasörüne kaydedildi.")