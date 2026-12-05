"""SQLite DB'den GitHub Pages için statik site üretir (site/ klasörü).

Çıktı:
  site/index.html            -> arayüz (web/index.template.html + app.py'deki CSS/açıklama blokları)
  site/config.js             -> web/config.js kopyası (Worker adresi)
  site/data/index.json       -> tarih listesi, en güncel tarih, kırmızı hisseler, tooltip'ler, son durum
  site/data/<GG-AA-YY>.json  -> o güne ait satırlar (sektör sıralaması ve çarpan önemleri hesaplanmış)

Kullanım:  python build_static.py [--requested GG-AA-YY]
"""
import argparse
import json
import os
import shutil
import sqlite3
import sys
from datetime import datetime, timedelta, timezone

os.environ["AUTO_SCHEDULER"] = "0"  # app.py içe aktarılırken zamanlayıcı başlamasın

import pandas as pd  # noqa: E402
import app as webapp  # noqa: E402

try:
    from zoneinfo import ZoneInfo
    TZ = ZoneInfo("Europe/Istanbul")
except Exception:
    TZ = timezone(timedelta(hours=3))

HERE = os.path.dirname(os.path.abspath(__file__))
SITE_DIR = os.path.join(HERE, "site")
DATA_DIR = os.path.join(SITE_DIR, "data")
WEB_DIR = os.path.join(HERE, "web")


def write_json(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"), default=str)


def build_html():
    """Arayüzün CSS'ini ve bilgi/lejant bloklarını app.py şablonundan alır (tekrarı önler)."""
    tpl = webapp.HTML_TEMPLATE
    s = tpl.index("<style>") + len("<style>")
    e = tpl.index("</style>")
    style = tpl[s:e]
    i = tpl.index('<div class="info-panel">')
    j = tpl.index('<form class="filters"')
    info = tpl[i:j]

    with open(os.path.join(WEB_DIR, "index.template.html"), encoding="utf-8") as f:
        html = f.read()
    html = html.replace("/*__STYLE__*/", style).replace("<!--__INFO__-->", info)
    with open(os.path.join(SITE_DIR, "index.html"), "w", encoding="utf-8") as f:
        f.write(html)
    shutil.copy(os.path.join(WEB_DIR, "config.js"), os.path.join(SITE_DIR, "config.js"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--requested", default="", help="Son istenen tarih (GG-AA-YY); boşsa bugün")
    args = ap.parse_args()

    now = datetime.now(TZ)
    requested = (args.requested or "").strip().replace(".", "-") or now.strftime("%d-%m-%y")

    shutil.rmtree(SITE_DIR, ignore_errors=True)
    os.makedirs(DATA_DIR, exist_ok=True)

    dates = []
    if os.path.exists(webapp.DB_PATH):
        conn = sqlite3.connect(webapp.DB_PATH)
        try:
            raw = pd.read_sql_query("SELECT DISTINCT Tarih FROM hisse_verileri", conn)["Tarih"].tolist()
            dates = sorted(raw, key=webapp._parse_date, reverse=True)
            for d in dates:
                df = pd.read_sql_query("SELECT * FROM hisse_verileri WHERE Tarih = ?", conn, params=(d,))
                df = webapp.calculate_sector_rankings(df)
                columns = df.columns.tolist()
                importance = {}
                for sector in df["Sektör"].dropna().unique():
                    levels = {}
                    for col in columns:
                        lvl = webapp.get_multiplier_importance(sector, col)
                        if lvl is not None:
                            levels[col] = lvl
                    importance[sector] = levels
                rows = df.astype(object).where(df.notna(), None).values.tolist()
                write_json(os.path.join(DATA_DIR, f"{d}.json"),
                           {"date": d, "columns": columns, "rows": rows, "importance": importance})
        except Exception as ex:  # tablo yoksa vb.
            print(f"[-] DB okunamadı: {ex}")
            dates = []
        finally:
            conn.close()

    parsed = {webapp._parse_date(d) for d in dates}
    ok = webapp._parse_date(requested) in parsed
    message = (f"{requested} verisi mevcut." if ok else
               f"{requested} için veri alınamadı (rapor henüz yayınlanmamış olabilir).")

    meta = {
        "built_at": now.isoformat(timespec="seconds"),
        "dates": dates,
        "latest": dates[0] if dates else None,
        "red_tickers": sorted(webapp.RED_TICKERS),
        "tooltips": webapp.RED_TICKER_TOOLTIPS,
        "status": {"requested": requested, "ok": ok, "message": message},
    }
    write_json(os.path.join(DATA_DIR, "index.json"), meta)
    build_html()
    print(f"[+] site/ hazır. Tarih sayısı: {len(dates)}, en güncel: {meta['latest']}, durum: {message}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
