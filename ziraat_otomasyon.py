import argparse
import requests
import pdfplumber
import pandas as pd
import sqlite3
import os
import sys
import re
from datetime import datetime

BASE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
PDF_DIR = os.path.join(BASE_DIR, "pdfs")
DB_DIR = os.path.join(BASE_DIR, "db")
OUT_DIR_BASE = os.path.join(BASE_DIR, "output")
DB_PATH = os.path.join(DB_DIR, "ziraat.db")

def setup_directories():
    for directory in [PDF_DIR, DB_DIR, os.path.join(OUT_DIR_BASE, "csv"), 
                      os.path.join(OUT_DIR_BASE, "excel"), os.path.join(OUT_DIR_BASE, "md")]:
        os.makedirs(directory, exist_ok=True)

def _format_alt_date(date_str):
    for fmt in ("%d-%m-%y", "%d-%m-%Y"):
        try:
            return datetime.strptime(date_str, fmt).strftime("%d%m%Y")
        except ValueError:
            continue
    return date_str.replace("-", "")

def _try_download_pdf(file_name):
    pdf_path = os.path.join(PDF_DIR, file_name)
    url = f"https://www.ziraatyatirim.com.tr/documents/category/{file_name}"
    print(f"[*] PDF İndiriliyor: {url}")
    headers = {"User-Agent": "Mozilla/5.0"}

    try:
        response = requests.get(url, headers=headers, stream=True)
        if response.status_code == 200:
            with open(pdf_path, 'wb') as file:
                for chunk in response.iter_content(chunk_size=8192):
                    file.write(chunk)
            print(f"[+] Başarılı! PDF kaydedildi: {pdf_path}")
            return pdf_path
        else:
            print(f"[-] Hata: İndirme başarısız. HTTP: {response.status_code}")
    except Exception as e:
        print(f"[-] Bağlantı hatası: {e}")
    return None

def download_pdf_if_not_exists(date_str):
    primary_name = f"GG-{date_str}.pdf"
    alt_name = f"GG_{_format_alt_date(date_str)}.pdf"

    for file_name in (primary_name, alt_name):
        pdf_path = os.path.join(PDF_DIR, file_name)
        if os.path.exists(pdf_path):
            print(f"[*] PDF zaten mevcut: {pdf_path}")
            return pdf_path

    pdf_path = _try_download_pdf(primary_name)
    if pdf_path is not None:
        return pdf_path
    else:
        return _try_download_pdf(alt_name)

def parse_pdf_to_df(pdf_path):
    print(f"[*] PDF taranıyor, alt sektörler ve hisseler eşleştiriliyor...")
    data = []
    current_sector = "ENDEKSLER"
    
    # 1. Hisseleri yakalayan Regex (Örn: Akbank AKBNK 0,1% 70,80 ...)
    stock_pattern = re.compile(r"^(.+?)\s+([A-Z0-9]{4,6})\s+([-+]?\d+(?:[.,]\d+)?%)\s+(\d{1,3}(?:[.,]\d{3})*(?:[.,]\d+)?)\s+(.*)$")
    
    # 2. Gerçek Sektör Ortalaması satırlarını yakalayan Regex (Örn: Büyük Bankalar 2.205.477 59.948 ...)
    sector_pattern = re.compile(r"^([A-ZÇĞİÖŞÜa-zçğıöşü&\s\-,\.]+)\s+(\d{1,3}(?:[.,]\d{3})*(?:[.,]\d+)?\s+.*)$")

    try:
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                if not text: continue
                    
                for line in text.split('\n'):
                    clean_line = line.replace('✓', '').replace('↑', '').replace('↓', '').strip()
                    clean_line = re.sub(r'\s+', ' ', clean_line)
                    
                    # Hisse kontrolü
                    stock_match = stock_pattern.match(clean_line)
                    if stock_match:
                        company = stock_match.group(1).strip()
                        ticker = stock_match.group(2).strip()
                        change = stock_match.group(3).strip()
                        price = stock_match.group(4).strip()
                        rest = stock_match.group(5).strip().split()
                        
                        if len(rest) > 0 and rest[-1] == ticker:
                            rest.pop()
                            
                        data.append([current_sector, company, ticker, change, price] + rest)
                        continue
                    
                    # Gerçek (Ortalama verisi barındıran) Sektör kontrolü
                    sector_match = sector_pattern.match(clean_line)
                    if sector_match:
                        sec_name = sector_match.group(1).strip().upper()
                        sec_data = sector_match.group(2).strip().split()
                        
                        # Eğer yanında yeterli sayıda veri varsa, bu bir gerçek sektör başlığıdır
                        if len(sec_data) >= 8 and "ÖZKAYNAK" not in sec_name and "PİYASA" not in sec_name:
                            current_sector = sec_name
                            # Sektör ortalamasını da tabloya ekle
                            data.append([current_sector, f"{current_sector} (SEKTÖR ORTALAMASI)", "SEKTÖR", "", ""] + sec_data)

        if not data: return None

        headers = [
            "Sektör", "Adı", "Kod", "Günlük Değ. %", "Kapanış Fiyatı TL",
            "Özkaynaklar Mn TL", "Ödenmiş Sermaye Mn TL", "Toplam Aktifler Mn TL", "Piyasa Değeri (PD) Mn TL",
            "Halka Açıklık Oranı", "Halka Açık PD Mn TL", "İşlem Hacmi Mn TL", "Net Borç Mn TL",
            "Firma Değeri (FD) Mn TL", "Net Kar (2025)", "Net Kar (S.Dört Çey.)", "Aktif Karlılığı",
            "Özsermaye Karlılığı", "F/K", "PD/DD", "FD/FAVÖK", "PD/S", "Net Borç/FAVÖK"
        ]
        
        max_cols = max(len(row) for row in data)
        columns = headers
        if max_cols > len(columns): columns += [f"Ek_Sütun_{i}" for i in range(max_cols - len(columns))]
        elif max_cols < len(columns): columns = columns[:max_cols]
            
        for i in range(len(data)):
            if len(data[i]) < max_cols: data[i].extend([''] * (max_cols - len(data[i])))
                
        df = pd.DataFrame(data, columns=columns)
        df.replace('', pd.NA, inplace=True)
        return df
    except Exception as e:
        print(f"[-] Hata: {e}")
        return None

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("-d", "--date", help="Örn: 12-11-26")
    parser.add_argument("-f", "--format", choices=['csv', 'excel', 'md'], default='csv')
    args = parser.parse_args()
    
    setup_directories()
    date_str = args.date.replace('.', '-') if args.date else datetime.now().strftime("%d-%m-%y")
    
    conn = sqlite3.connect(DB_PATH)
    table_exists = pd.read_sql_query("SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='hisse_verileri'", conn).iloc[0, 0] > 0
    data_exists = pd.read_sql_query(f"SELECT COUNT(*) FROM hisse_verileri WHERE Tarih = '{date_str}'", conn).iloc[0, 0] > 0 if table_exists else False

    if not data_exists:
        pdf_path = download_pdf_if_not_exists(date_str)
        if pdf_path is None:
            print("[-] PDF indirilemedi, işlem sonlandırılıyor.")
            conn.close()
            return
        df = parse_pdf_to_df(pdf_path)
        if df is not None:
            df.insert(0, 'Tarih', date_str)
            df.to_sql('hisse_verileri', conn, if_exists='append', index=False)
            print("[+] Veriler DB'ye eklendi.")

    df_export = pd.read_sql_query(f"SELECT * FROM hisse_verileri WHERE Tarih = '{date_str}'", conn)
    conn.close()

    out_dir = os.path.join(OUT_DIR_BASE, args.format)
    out_path = os.path.join(out_dir, f"GG-{date_str}.{args.format}")
    if args.format == 'csv': df_export.to_csv(out_path, index=False, encoding='utf-8-sig', sep=';')
    elif args.format == 'excel': df_export.to_excel(out_path, index=False)
    else: open(out_path, 'w', encoding='utf-8').write(df_export.to_markdown(index=False))
    print(f"[+] Çıktı hazır: {out_path}")

if __name__ == "__main__":
    main()