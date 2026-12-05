"""Günlük zamanlanmış iş: ziraat_otomasyon.py'yi bugünün tarihi için çalıştırır.

Cron / systemd timer / hosting panelindeki "Scheduled Task" ile tetiklenir.
İdempotenttir: bugünün verisi DB'de varsa tekrar indirmez. Veri henüz yayınlanmadıysa
(ör. PDF geç çıktıysa) 1 koduyla çıkar, böylece cron'u günde birkaç kez çalıştırabilirsiniz.
"""
import os
import sqlite3
import subprocess
import sys
from datetime import datetime, timedelta, timezone

try:
    from zoneinfo import ZoneInfo
    TZ = ZoneInfo("Europe/Istanbul")
except Exception:  # tzdata yoksa sabit UTC+3
    TZ = timezone(timedelta(hours=3))

HERE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(HERE, "data", "db", "ziraat.db")
LOG_DIR = os.path.join(HERE, "data", "logs")


def log(msg):
    os.makedirs(LOG_DIR, exist_ok=True)
    line = f"{datetime.now(TZ).strftime('%Y-%m-%d %H:%M:%S')} {msg}"
    print(line)
    with open(os.path.join(LOG_DIR, "job.log"), "a", encoding="utf-8") as f:
        f.write(line + "\n")


def has_data(date_str):
    if not os.path.exists(DB_PATH):
        return False
    conn = sqlite3.connect(DB_PATH)
    try:
        return conn.execute("SELECT COUNT(*) FROM hisse_verileri WHERE Tarih = ?", (date_str,)).fetchone()[0] > 0
    except sqlite3.Error:
        return False
    finally:
        conn.close()


def main():
    today = datetime.now(TZ)
    if today.weekday() >= 5:
        log("Hafta sonu, borsa kapalı; atlanıyor.")
        return 0

    date_str = today.strftime("%d-%m-%y")
    log(f"İş başladı: {date_str}")
    result = subprocess.run(
        [sys.executable, os.path.join(HERE, "ziraat_otomasyon.py"), "-d", date_str, "-f", "csv"],
        cwd=HERE, capture_output=True, text=True,
    )
    for line in (result.stdout + result.stderr).splitlines():
        log("  " + line)

    if has_data(date_str):
        log("Başarılı: veri DB'de.")
        return 0
    log("Veri alınamadı (PDF henüz yayınlanmamış olabilir). Sonraki çalıştırmada tekrar denenecek.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
