import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "satis_stok.db"


def get_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: Path = DB_PATH) -> None:
    conn = get_connection(db_path)
    cursor = conn.cursor()

    cursor.executescript(
        """
        CREATE TABLE IF NOT EXISTS kategoriler (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ad TEXT NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS urunler (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kategori_id INTEGER NOT NULL,
            ad TEXT NOT NULL,
            maliyet INTEGER NOT NULL CHECK (maliyet >= 0),
            satis_fiyati INTEGER NOT NULL CHECK (satis_fiyati >= 0),
            stok INTEGER NOT NULL DEFAULT 0 CHECK (stok >= 0),
            kritik_stok INTEGER NOT NULL DEFAULT 5 CHECK (kritik_stok >= 0),
            FOREIGN KEY (kategori_id) REFERENCES kategoriler(id) ON DELETE RESTRICT
        );

        CREATE TABLE IF NOT EXISTS satislar (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            urun_id INTEGER NOT NULL,
            tarih TEXT NOT NULL,
            adet INTEGER NOT NULL CHECK (adet > 0),
            birim_fiyat INTEGER NOT NULL CHECK (birim_fiyat >= 0),
            birim_maliyet INTEGER NOT NULL CHECK (birim_maliyet >= 0),
            FOREIGN KEY (urun_id) REFERENCES urunler(id) ON DELETE RESTRICT
        );

        CREATE TABLE IF NOT EXISTS stok_hareketleri (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            urun_id INTEGER NOT NULL,
            tarih TEXT NOT NULL,
            miktar INTEGER NOT NULL,
            hareket_turu TEXT NOT NULL CHECK (hareket_turu IN ('GIRIS', 'CIKIS', 'SATIS')),
            satis_id INTEGER,
            FOREIGN KEY (urun_id) REFERENCES urunler(id) ON DELETE RESTRICT,
            FOREIGN KEY (satis_id) REFERENCES satislar(id) ON DELETE RESTRICT
        );
        """
    )
    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print("Veritabanı ve tablolar başarıyla oluşturuldu.")