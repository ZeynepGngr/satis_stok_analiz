from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd
from analytics import OUTPUT_DIR, run_all_analyses
from database import DB_PATH


def generate_charts(db_path: Path = DB_PATH) -> list[Path]:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    data = run_all_analyses(db_path=db_path, export_csv=True)
    saved_files = []

    # 1. Günlük Ciro Çizgi Grafiği
    df_gunluk = data["gunluk"].copy()
    if not df_gunluk.empty:
        df_gunluk["tarih_dt"] = pd.to_datetime(df_gunluk["tarih"])
        fig, ax = plt.subplots(figsize=(11, 5))
        ax.plot(df_gunluk["tarih_dt"], df_gunluk["ciro_tl"], color="#1f77b4", linewidth=1.8, marker="o", markersize=3)
        ax.set_title("Günlük Satış Cirosu Trendi (Satış Olmayan Günler Dahil)", fontsize=13, fontweight="bold")
        ax.set_xlabel("Tarih (YYYY-AA-GG)", fontsize=11)
        ax.set_ylabel("Günlük Ciro (TL)", fontsize=11)
        ax.xaxis.set_major_locator(mdates.WeekdayLocator(interval=2))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m-%d"))
        plt.xticks(rotation=30)
        ax.grid(True, linestyle="--", alpha=0.5)
        plt.tight_layout()
        p1 = OUTPUT_DIR / "gunluk_ciro_cizgi.png"
        plt.savefig(p1, dpi=150)
        plt.close(fig)
        saved_files.append(p1)

    # 2. Kategori Bazında Ciro Sütun Grafiği
    df_kat = data["kategori"]
    if not df_kat.empty:
        fig, ax = plt.subplots(figsize=(9, 5))
        bars = ax.bar(df_kat["kategori"], df_kat["ciro_tl"], color="#2ca02c", width=0.55)
        ax.set_title("Kategori Bazında Toplam Ciro Dağılımı", fontsize=13, fontweight="bold")
        ax.set_xlabel("Ürün Kategorisi", fontsize=11)
        ax.set_ylabel("Toplam Ciro (TL)", fontsize=11)
        plt.xticks(rotation=20, ha="right")
        ax.grid(axis="y", linestyle="--", alpha=0.5)

        for bar in bars:
            h = bar.get_height()
            ax.annotate(
                f"{h:,.0f} TL",
                xy=(bar.get_x() + bar.get_width() / 2, h),
                xytext=(0, 4),
                textcoords="offset points",
                ha="center",
                fontsize=9,
            )

        plt.tight_layout()
        p2 = OUTPUT_DIR / "kategori_ciro_sutun.png"
        plt.savefig(p2, dpi=150)
        plt.close(fig)
        saved_files.append(p2)

    # 3. En Çok Satılan 5 Ürün Grafiği (Yatay Sütun)
    df_top5 = data["top5"].iloc[::-1]
    if not df_top5.empty:
        fig, ax = plt.subplots(figsize=(9, 5))
        bars = ax.barh(df_top5["urun_adi"], df_top5["toplam_adet"], color="#ff7f0e", height=0.55)
        ax.set_title("En Çok Satılan İlk 5 Ürün (Satış Adedi Bazında)", fontsize=13, fontweight="bold")
        ax.set_xlabel("Toplam Satış Adedi (Adet)", fontsize=11)
        ax.set_ylabel("Ürün Adı", fontsize=11)
        ax.grid(axis="x", linestyle="--", alpha=0.5)

        for bar in bars:
            w = bar.get_width()
            ax.annotate(
                f"{int(w)} adet",
                xy=(w, bar.get_y() + bar.get_height() / 2),
                xytext=(5, 0),
                textcoords="offset points",
                va="center",
                fontsize=9,
            )

        plt.tight_layout()
        p3 = OUTPUT_DIR / "en_cok_satan_urunler.png"
        plt.savefig(p3, dpi=150)
        plt.close(fig)
        saved_files.append(p3)

    return saved_files


if __name__ == "__main__":
    dosyalar = generate_charts()
    for f in dosyalar:
        print(f"Grafik kaydedildi: {f}")