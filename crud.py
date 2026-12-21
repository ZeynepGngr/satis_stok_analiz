import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional
from database import DB_PATH, get_connection


def validate_date(date_str: str) -> str:
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
        return date_str
    except ValueError:
        raise ValueError("Hatalı tarih formatı! Lütfen YYYY-MM-DD (örn: 2026-10-15) formatında girin.")


# --- KATEGORİ İŞLEMLERİ ---
def kategori_ekle(ad: str, db_path: Path = DB_PATH) -> int:
    ad = ad.strip()
    if not ad:
        raise ValueError("Kategori adı boş olamaz.")
    conn = get_connection(db_path)
    try:
        cur = conn.execute("INSERT INTO kategoriler (ad) VALUES (?)", (ad,))
        conn.commit()
        return cur.lastrowid
    except sqlite3.IntegrityError:
        raise ValueError(f"'{ad}' adında bir kategori zaten mevcut.")
    finally:
        conn.close()


def kategorileri_listele(db_path: Path = DB_PATH) -> list[dict]:
    conn = get_connection(db_path)
    rows = conn.execute("SELECT id, ad FROM kategoriler ORDER BY id").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def kategori_guncelle(kategori_id: int, yeni_ad: str, db_path: Path = DB_PATH) -> None:
    yeni_ad = yeni_ad.strip()
    if not yeni_ad:
        raise ValueError("Yeni kategori adı boş olamaz.")
    conn = get_connection(db_path)
    try:
        cur = conn.execute("UPDATE kategoriler SET ad = ? WHERE id = ?", (yeni_ad, kategori_id))
        if cur.rowcount == 0:
            raise ValueError("Belirtilen ID'ye sahip kategori bulunamadı.")
        conn.commit()
    except sqlite3.IntegrityError:
        raise ValueError(f"'{yeni_ad}' adında başka bir kategori zaten var.")
    finally:
        conn.close()


def kategori_sil(kategori_id: int, db_path: Path = DB_PATH) -> None:
    conn = get_connection(db_path)
    try:
        cur = conn.execute("DELETE FROM kategoriler WHERE id = ?", (kategori_id,))
        if cur.rowcount == 0:
            raise ValueError("Kategori bulunamadı.")
        conn.commit()
    except sqlite3.IntegrityError:
        raise ValueError("Bu kategoriye bağlı ürünler bulunduğu için silinemez.")
    finally:
        conn.close()


# --- ÜRÜN İŞLEMLERİ ---
def urun_ekle(
    kategori_id: int,
    ad: str,
    maliyet_kurus: int,
    satis_fiyati_kurus: int,
    stok: int = 0,
    kritik_stok: int = 5,
    db_path: Path = DB_PATH,
) -> int:
    ad = ad.strip()
    if not ad:
        raise ValueError("Ürün adı boş olamaz.")
    if maliyet_kurus < 0 or satis_fiyati_kurus < 0:
        raise ValueError("Maliyet ve satış fiyatı negatif olamaz.")
    if stok < 0 or kritik_stok < 0:
        raise ValueError("Stok ve kritik stok miktarı negatif olamaz.")

    conn = get_connection(db_path)
    try:
        kat = conn.execute("SELECT id FROM kategoriler WHERE id = ?", (kategori_id,)).fetchone()
        if not kat:
            raise ValueError("Geçersiz kategori ID'si.")

        cur = conn.execute(
            """
            INSERT INTO urunler (kategori_id, ad, maliyet, satis_fiyati, stok, kritik_stok)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (kategori_id, ad, maliyet_kurus, satis_fiyati_kurus, stok, kritik_stok),
        )
        urun_id = cur.lastrowid

        if stok > 0:
            bugun = datetime.now().strftime("%Y-%m-%d")
            conn.execute(
                """
                INSERT INTO stok_hareketleri (urun_id, tarih, miktar, hareket_turu, satis_id)
                VALUES (?, ?, ?, 'GIRIS', NULL)
                """,
                (urun_id, bugun, stok),
            )
        conn.commit()
        return urun_id
    finally:
        conn.close()


def urunleri_listele(db_path: Path = DB_PATH) -> list[dict]:
    conn = get_connection(db_path)
    rows = conn.execute(
        """
        SELECT u.id, k.ad AS kategori, u.ad, u.maliyet, u.satis_fiyati, u.stok, u.kritik_stok
        FROM urunler u
        JOIN kategoriler k ON u.kategori_id = k.id
        ORDER BY u.id
        """
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def urun_guncelle(
    urun_id: int,
    ad: Optional[str] = None,
    maliyet_kurus: Optional[int] = None,
    satis_fiyati_kurus: Optional[int] = None,
    kritik_stok: Optional[int] = None,
    db_path: Path = DB_PATH,
) -> None:
    conn = get_connection(db_path)
    try:
        mevcut = conn.execute("SELECT * FROM urunler WHERE id = ?", (urun_id,)).fetchone()
        if not mevcut:
            raise ValueError("Ürün bulunamadı.")

        yeni_ad = ad.strip() if ad and ad.strip() else mevcut["ad"]
        yeni_maliyet = mevcut["maliyet"] if maliyet_kurus is None else maliyet_kurus
        yeni_fiyat = mevcut["satis_fiyati"] if satis_fiyati_kurus is None else satis_fiyati_kurus
        yeni_kritik = mevcut["kritik_stok"] if kritik_stok is None else kritik_stok

        if yeni_maliyet < 0 or yeni_fiyat < 0 or yeni_kritik < 0:
            raise ValueError("Fiyat, maliyet veya kritik stok negatif olamaz.")

        conn.execute(
            """
            UPDATE urunler
            SET ad = ?, maliyet = ?, satis_fiyati = ?, kritik_stok = ?
            WHERE id = ?
            """,
            (yeni_ad, yeni_maliyet, yeni_fiyat, yeni_kritik, urun_id),
        )
        conn.commit()
    finally:
        conn.close()


def urun_sil(urun_id: int, db_path: Path = DB_PATH) -> None:
    conn = get_connection(db_path)
    try:
        urun = conn.execute("SELECT id FROM urunler WHERE id = ?", (urun_id,)).fetchone()
        if not urun:
            raise ValueError("Silinecek ürün bulunamadı.")

        satis_var_mi = conn.execute(
            "SELECT COUNT(*) AS cnt FROM satislar WHERE urun_id = ?", (urun_id,)
        ).fetchone()["cnt"]
        if satis_var_mi > 0:
            raise ValueError("Bu ürüne ait satış geçmişi bulunduğu için silme işlemi engellendi.")

        conn.execute("DELETE FROM stok_hareketleri WHERE urun_id = ?", (urun_id,))
        conn.execute("DELETE FROM urunler WHERE id = ?", (urun_id,))
        conn.commit()
    finally:
        conn.close()


# --- STOK VE SATIŞ İŞLEMLERİ ---
def stok_girisi_yap(urun_id: int, miktar: int, tarih: str, db_path: Path = DB_PATH) -> None:
    if miktar <= 0:
        raise ValueError("Stok giriş miktarı sıfırdan büyük olmalıdır.")
    tarih = validate_date(tarih)

    conn = get_connection(db_path)
    try:
        conn.execute("BEGIN TRANSACTION;")
        urun = conn.execute("SELECT id FROM urunler WHERE id = ?", (urun_id,)).fetchone()
        if not urun:
            raise ValueError("Geçersiz ürün ID'si.")

        conn.execute("UPDATE urunler SET stok = stok + ? WHERE id = ?", (miktar, urun_id))
        conn.execute(
            """
            INSERT INTO stok_hareketleri (urun_id, tarih, miktar, hareket_turu, satis_id)
            VALUES (?, ?, ?, 'GIRIS', NULL)
            """,
            (urun_id, tarih, miktar),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def satis_kaydi_olustur(urun_id: int, adet: int, tarih: str, db_path: Path = DB_PATH) -> int:
    if adet <= 0:
        raise ValueError("Satış adedi pozitif bir tamsayı olmalıdır.")
    tarih = validate_date(tarih)

    conn = get_connection(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE TRANSACTION;")
        urun = conn.execute(
            "SELECT id, maliyet, satis_fiyati, stok FROM urunler WHERE id = ?", (urun_id,)
        ).fetchone()

        if not urun:
            raise ValueError("Geçersiz ürün ID'si: Ürün bulunamadı.")

        if urun["stok"] < adet:
            raise ValueError(
                f"Yetersiz stok! Mevcut stok: {urun['stok']}, talep edilen: {adet}. İşlem iptal edildi."
            )

        # 1. Satış anındaki fiyat ve maliyet değerleriyle satış kaydı oluştur
        cur = conn.execute(
            """
            INSERT INTO satislar (urun_id, tarih, adet, birim_fiyat, birim_maliyet)
            VALUES (?, ?, ?, ?, ?)
            """,
            (urun_id, tarih, adet, urun["satis_fiyati"], urun["maliyet"]),
        )
        satis_id = cur.lastrowid

        # 2. Stok azalt
        conn.execute("UPDATE urunler SET stok = stok - ? WHERE id = ?", (adet, urun_id))

        # 3. Stok hareketi kaydı oluştur
        conn.execute(
            """
            INSERT INTO stok_hareketleri (urun_id, tarih, miktar, hareket_turu, satis_id)
            VALUES (?, ?, ?, 'SATIS', ?)
            """,
            (urun_id, tarih, -adet, satis_id),
        )

        conn.commit()
        return satis_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def satislari_filtrele(
    baslangic_tarihi: Optional[str] = None,
    bitis_tarihi: Optional[str] = None,
    urun_id: Optional[int] = None,
    kategori_id: Optional[int] = None,
    db_path: Path = DB_PATH,
) -> list[dict]:
    if baslangic_tarihi:
        validate_date(baslangic_tarihi)
    if bitis_tarihi:
        validate_date(bitis_tarihi)

    query = """
        SELECT s.id, s.tarih, k.ad AS kategori, u.ad AS urun,
               s.adet, s.birim_fiyat, s.birim_maliyet,
               (s.adet * s.birim_fiyat) AS toplam_tutar
        FROM satislar s
        JOIN urunler u ON s.urun_id = u.id
        JOIN kategoriler k ON u.kategori_id = k.id
        WHERE 1=1
    """
    params = []

    if baslangic_tarihi:
        query += " AND s.tarih >= ?"
        params.append(baslangic_tarihi)
    if bitis_tarihi:
        query += " AND s.tarih <= ?"
        params.append(bitis_tarihi)
    if urun_id is not None:
        query += " AND s.urun_id = ?"
        params.append(urun_id)
    if kategori_id is not None:
        query += " AND u.kategori_id = ?"
        params.append(kategori_id)

    query += " ORDER BY s.tarih ASC, s.id ASC"

    conn = get_connection(db_path)
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]