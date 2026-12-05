from flask import Flask, render_template_string, request
import sqlite3
import pandas as pd
import os
from datetime import datetime
app = Flask(__name__)
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "db", "ziraat.db")

RED_TICKERS = {
    "ALKLC", "ANELE", "DSTKF", "GUNDG", "IEYHO", "KTLEV", "MANAS", "ODINE",
    "PASEU", "SELEC", "TRHOL", "OZATD", "TERA", "TEHOL", "HEDEF", "HDFGS",
    "PEKGY", "BIGEN", "KARCL", "ISKPL", "GESAN", "SVGYO", "TKNKA", "VSNMD",
    "PRDGS", "INFO", "PATEK", "PSGYO", "RALYH", "QUAGR", "MIATK", "REEDR",
    "KUYAS", "EFOR", "SKYLP", "PCILT", "SEYKM", "ADESE", "DAGI", "MARTI",
    "MRGYO", "MERKO", "AVHOL", "ICUGS", "MTRYO", "EUYO", "ETYAT", "EUKYO",
}

RED_TICKER_TOOLTIPS = {
    # 1. Doğrudan SPK Suç Duyurusu ve İşlem Yasağı Gelen Hisseler
    "ALKLC": "[SPK Suç Duyurusu & İşlem Yasağı] ALKLC (Altınkılıç Gıda): Manipülatif işlem ağı kapsamında suç duyurusu yapılan hisselerden biri.",
    "ANELE": "[SPK Suç Duyurusu & İşlem Yasağı] ANELE (Anel Elektrik): 48 kişi hakkında suç duyurusu; çapraz alım-satım operasyonları.",
    "DSTKF": "[SPK Suç Duyurusu & İşlem Yasağı] DSTKF (Destek Finans Faktoring): Tera fonları ve kurum arası yüklü virman işlemleri.",
    "GUNDG": "[SPK Suç Duyurusu & İşlem Yasağı] GUNDG (Gündoğdu Gıda): Ortak işlemci ağı kapsamında 8 kişi hakkında suç duyurusu.",
    "IEYHO": "[SPK Suç Duyurusu & İşlem Yasağı] IEYHO (Işıklar Enerji Yapı Holding): Tera Yatırım ve Tera Portföy'e kendi hesabına işlem yasağı.",
    "KTLEV": "[SPK Suç Duyurusu & İşlem Yasağı] KTLEV (Katılımevim): Pusula Portföy fon yoğunluğu ve işlem yasağı kararları.",
    "MANAS": "[SPK Suç Duyurusu & İşlem Yasağı] MANAS (Manas Enerji): Tera gruplarına işlem yasağı getirilen yüksek fon paylı hisse.",
    "ODINE": "[SPK Suç Duyurusu & İşlem Yasağı] ODINE (Odine Teknoloji): Ortak işlemci ağı incelemesi ve sert taban serisi.",
    "PASEU": "[SPK Suç Duyurusu & İşlem Yasağı] PASEU (Pasifik Eurasia Lojistik): 24 kişi hakkında suç duyurusu ve likidite kuruluğu.",
    "SELEC": "[SPK Suç Duyurusu & İşlem Yasağı] SELEC (Selçuk Ecza Deposu): 37 kişi hakkında suç duyurusu; Aura ve Tera işlem yasakları.",
    "TRHOL": "[SPK Suç Duyurusu & İşlem Yasağı] TRHOL (Tera Finansal Yatırımlar Holding): 37 kişi hakkında suç duyurusu; TLY fonu ana pozisyonu.",
    "OZATD": "[SPK Suç Duyurusu & İşlem Yasağı] OZATD (Özata Denizcilik): 11 kişi hakkında suç duyurusu; tasfiye edilen fonların portföyünde.",
    # 2. Fon Yoğunluğu ve İdari Tedbir (Kayyım / Oy Hakkı Dondurma) Gören Hisseler
    "TERA": "[Fon Yoğunluğu & İdari Tedbir] TERA (Tera Yatırım): Krizin merkezindeki fonların ana grup hissesi.",
    "TEHOL": "[Fon Yoğunluğu & İdari Tedbir] TEHOL (Tera Yatırım Teknoloji Holding): Fon yoğunluğu ve faaliyet/yönetim tedbirleri.",
    "HEDEF": "[Fon Yoğunluğu & İdari Tedbir] HEDEF (Hedef Holding): İştirak bankasının TMSF devri ve Hedef Portföy fon tasfiyeleri.",
    "HDFGS": "[Fon Yoğunluğu & İdari Tedbir] HDFGS (Hedef Girişim Sermayesi): Hedef grubu fonlarının yüklü pozisyon taşıdığı tahta.",
    "PEKGY": "[Fon Yoğunluğu & İdari Tedbir] PEKGY (Peker GYO): Tera fon alımları, oy haklarının dondurulması ve çağrı muafiyeti ihtilafı.",
    "BIGEN": "[Fon Yoğunluğu & İdari Tedbir] BIGEN (Birleşim Grup Enerji): Tera Portföy fonlarında (THF ve TLY) görülen yüksek pay hareketleri.",
    "KARCL": "[Fon Yoğunluğu & İdari Tedbir] KARCL (Karsu Tekstil): TLY fonu portföy geçmişinde öne çıkan yüksek ağırlıklı pay.",
    "ISKPL": "[Fon Yoğunluğu & İdari Tedbir] ISKPL (Işık Plastik): Tasfiye edilen fonların portföyünde yoğunlaşan sanayi hissesi.",
    "GESAN": "[Fon Yoğunluğu & İdari Tedbir] GESAN (Girişim Elektrik): Fon bozumları ve teminat satışlarından doğrudan etkilenen tahta.",
    "SVGYO": "[Fon Yoğunluğu & İdari Tedbir] SVGYO (Servet GYO): Kapalı fon portföylerinde taşınan GYO hissesi.",
    "TKNKA": "[Fon Yoğunluğu & İdari Tedbir] TKNKA (Teknik Makina): Fon yoğunluğu nedeniyle likidite baskısı gören tahta.",
    # 3. Çapraz İşlemler ve Teminat Satışlarıyla (Margin Call) Etkilenen Hisseler
    "VSNMD": "[Çapraz İşlemler & Margin Call] VSNMD (Vişne Madencilik): Halka arz sonrası olağandışı yükseliş ve ardından gelen sert taban serisi.",
    "PRDGS": "[Çapraz İşlemler & Margin Call] PRDGS (Pardus Girişim Sermayesi): Pardus Portföy fonlarının tasfiye sürecinden etkilenen grup hissesi.",
    "INFO": "[Çapraz İşlemler & Margin Call] INFO (İnfo Yatırım): Hedef/Pardus eksenindeki fon hareketlerinden etkilenen aracı kurum hissesi.",
    "PATEK": "[Çapraz İşlemler & Margin Call] PATEK (Pasifik Teknoloji): Senkronize fon işlemleri ve sert volatilite yaşanan teknoloji hissesi.",
    "PSGYO": "[Çapraz İşlemler & Margin Call] PSGYO (Pasifik GYO): Grup hisselerindeki zincirleme satış baskısından etkilenen tahta.",
    "RALYH": "[Çapraz İşlemler & Margin Call] RALYH (Ral Yatırım Holding): Kredili pozisyon çözülmeleriyle sert geri çekilen hisse.",
    "QUAGR": "[Çapraz İşlemler & Margin Call] QUAGR (Qua Granite): Fon çıkışları ve teminat satışlarıyla baskılanan tahta.",
    "MIATK": "[Çapraz İşlemler & Margin Call] MIATK (Mia Teknoloji): Yüksek kredili işlem ve fon bozumlarından etkilenen teknoloji payı.",
    "REEDR": "[Çapraz İşlemler & Margin Call] REEDR (Reeder Teknoloji): Likidite daralması ve teminat satışlarıyla düşüş yaşayan hisse.",
    "KUYAS": "[Çapraz İşlemler & Margin Call] KUYAS (Kuyaş Yatırım): Spekülatif işlem ağı ve fon hareketleriyle anılan tahta.",
    "EFOR": "[Çapraz İşlemler & Margin Call] EFOR (Efor Çay): Fon portföylerindeki ani pozisyon değişimlerinden etkilenen hisse.",
    "SKYLP": "[Çapraz İşlemler & Margin Call] SKYLP (Skyalp Finansal Teknolojiler): Düşük fiili dolaşım ve fon yoğunluğu kaynaklı sert hareketler.",
    "PCILT": "[Çapraz İşlemler & Margin Call] PCILT (PC İletişim Medya): Fon çıkışları sonrası taban serisi görülen tahta.",
    "SEYKM": "[Çapraz İşlemler & Margin Call] SEYKM (Seyitler Kimya): Çapraz işlemler ve likidite kurumasıyla öne çıkan hisse.",
    "ADESE": "[Çapraz İşlemler & Margin Call] ADESE (Adese Gayrimenkul): Yüksek volatilite ve fon kaynaklı alım-satımlara konu olan pay.",
    "DAGI": "[Çapraz İşlemler & Margin Call] DAGI (Dagi Giyim): Fon portföy boşaltmalarından etkilenen tahta.",
}

# =============================================================================
# ÇARPAN ÖNCELİK TABLOSU
# =============================================================================
SEKTOR_KURALLARI = [
    {
        "kategori": "Finans ve Bankacılık",
        "anahtar_kelimeler": ["BANKA", "SİGORTA", "FAKTOR", "LEAS", "YATIRIM", "GAYRİMENKUL", "GMYO", "HOLDİNG", "VARLIK", "MENKUL"],
        "puanlar": {
            "PD/DD": 3, "Özsermaye Karlılığı": 3, 
            "F/K": 2, "Aktif Karlılığı": 2, 
            "FD/FAVÖK": 0, "PD/S": 0, "Net Borç/FAVÖK": 0
        }
    },
    {
        "kategori": "Yazılım ve Teknoloji",
        "anahtar_kelimeler": ["YAZILIM", "BİLGİSAYAR", "BİLİŞİM", "TEKNOLOJİ", "TELEKOM", "İLETİŞİM", "MEDYA"],
        "puanlar": {
            "PD/S": 3, "FD/FAVÖK": 2, "Özsermaye Karlılığı": 2, 
            "F/K": 1, "Aktif Karlılığı": 1, "PD/DD": 1, "Net Borç/FAVÖK": 1
        }
    },
    {
        "kategori": "Hacim Odaklı Ticaret ve Hizmet",
        "anahtar_kelimeler": ["PERAKENDE", "TİCARET", "PAZARLAMA", "HAVAYOLU", "LOJİSTİK", "TURİZM", "SPOR", "HİZMET", "ULAŞTIRMA"],
        "puanlar": {
            "FD/FAVÖK": 3, "PD/S": 2, "Özsermaye Karlılığı": 2, 
            "Aktif Karlılığı": 2, "Net Borç/FAVÖK": 2, "F/K": 1, "PD/DD": 1
        }
    },
    {
        "kategori": "VARSAYILAN (Ağır Sanayi, Enerji vb.)",
        "anahtar_kelimeler": ["VARSAYILAN"], 
        "puanlar": {
            "FD/FAVÖK": 3, "Net Borç/FAVÖK": 2, "Aktif Karlılığı": 2, "Özsermaye Karlılığı": 2, 
            "F/K": 1, "PD/DD": 1, "PD/S": 1
        }
    }
]

def temizle_ve_buyut(metin):
    metin = str(metin).upper()
    degisimler = {'İ': 'I', 'Ç': 'C', 'Ş': 'S', 'Ğ': 'G', 'Ü': 'U', 'Ö': 'O', 'ı': 'I', 'i': 'I'}
    for tr, en in degisimler.items():
        metin = metin.replace(tr, en)
    return metin.strip()

def get_multiplier_importance(sector_name, col_name):
    metrics = ["F/K", "PD/DD", "FD/FAVÖK", "PD/S", "Net Borç/FAVÖK", "Aktif Karlılığı", "Özsermaye Karlılığı"]
    if col_name not in metrics:
        return None
        
    sektor_temiz = temizle_ve_buyut(sector_name)
    
    for kural in SEKTOR_KURALLARI:
        if "VARSAYILAN" in kural["anahtar_kelimeler"]:
            return kural["puanlar"].get(col_name, 1)
            
        for kelime in kural["anahtar_kelimeler"]:
            kelime_temiz = temizle_ve_buyut(kelime)
            if kelime_temiz in sektor_temiz:
                return kural["puanlar"].get(col_name, 1)
                
    return 1

def parse_tr_float(val):
    """Türkçe formatlı sayıları (1.250,45 veya %18,6) float'a çevirir. 'a.d.' ise None döner."""
    if pd.isna(val) or val is None:
        return None
    s = str(val).strip().lower()
    if s in ['', 'a.d.', 'a.d', '-', 'none', 'nan']:
        return None
    s = s.replace('%', '').replace('.', '').replace(',', '.')
    try:
        return float(s)
    except ValueError:
        return None

def calculate_sector_rankings(df):
    """Her sektörü kendi ortalamasına göre değerlendirip En İyi 3 hisseyi puanlar."""
    if df.empty or 'Sektör' not in df.columns:
        return df

    high_is_good = ["Aktif Karlılığı", "Özsermaye Karlılığı"]
    low_is_good = ["F/K", "PD/DD", "FD/FAVÖK", "PD/S", "Net Borç/FAVÖK"]
    all_metrics = high_is_good + low_is_good

    df['Sektör Sırası'] = ""

    for sector, group in df.groupby('Sektör'):
        if sector in ['ENDEKSLER', 'DİĞER', None, '']:
            continue

        stocks = group[group['Kod'] != 'SEKTÖR']
        if stocks.empty:
            continue

        # 1. Sektör Ortalamasını (veya Medyanını) Bul
        sector_row = group[group['Kod'] == 'SEKTÖR']
        benchmarks = {}

        for m in all_metrics:
            if m not in df.columns:
                continue
            val = None
            if not sector_row.empty:
                val = parse_tr_float(sector_row.iloc[0][m])
            
            # Sektör satırında veri yoksa/a.d. ise hisselerin medyanını baz al
            if val is None:
                valid_vals = [parse_tr_float(v) for v in stocks[m]]
                valid_vals = [v for v in valid_vals if v is not None]
                if m in low_is_good and m != "Net Borç/FAVÖK":
                    valid_vals = [v for v in valid_vals if v > 0]
                if valid_vals:
                    val = float(pd.Series(valid_vals).median())
            benchmarks[m] = val

        # 2. Sektördeki Her Hisseyi Puanla
        scores = {}
        for idx, row in stocks.iterrows():
            total_score = 0.0
            max_possible = 0.0

            for m in all_metrics:
                if m not in df.columns:
                    continue
                weight = get_multiplier_importance(sector, m)
                if not weight or weight == 0:
                    continue

                max_possible += weight * 10.0
                val = parse_tr_float(row[m])
                bench = benchmarks.get(m)

                if val is None:
                    continue # a.d. olanlar 0 puan alır

                pts = 0.0
                if m in high_is_good:
                    if val <= 0:
                        pts = 0.0
                    elif bench and bench > 0:
                        ratio = val / bench
                        if ratio >= 1.5: pts = 10.0
                        elif ratio >= 1.0: pts = 7.0 + (ratio - 1.0) * 6.0
                        else: pts = max(1.0, ratio * 7.0)
                    else:
                        pts = 7.0 if val > 0 else 0.0

                elif m in low_is_good:
                    if m == "Net Borç/FAVÖK":
                        if val < 0: pts = 10.0 # Net nakit pozisyonu (en iyi)
                        elif bench and bench > 0:
                            ratio = val / bench
                            if ratio <= 0.5: pts = 9.0
                            elif ratio <= 1.0: pts = 6.0 + (1.0 - ratio) * 6.0
                            elif ratio <= 2.0: pts = max(1.0, 6.0 - (ratio - 1.0) * 5.0)
                            else: pts = 0.0
                        else:
                            pts = 7.0 if val < 2.0 else 2.0
                    else:
                        if val <= 0:
                            pts = 0.0
                        elif bench and bench > 0:
                            ratio = val / bench
                            if ratio <= 0.5: pts = 10.0 # Sektör ortalamasının yarısı kadar ucuz
                            elif ratio <= 1.0: pts = 7.0 + (1.0 - ratio) * 6.0
                            elif ratio <= 2.0: pts = max(1.0, 7.0 - (ratio - 1.0) * 6.0)
                            else: pts = 0.5
                        else:
                            pts = 5.0

                total_score += pts * weight

            if max_possible > 0:
                final_score = round((total_score / max_possible) * 100, 1)
                if final_score > 0:
                    scores[idx] = final_score

        # 3. En Yüksek Puanlı İlk 3 Hisseyi İşaretle
        sorted_stocks = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        medals = ["🥇 1.", "🥈 2.", "🥉 3."]
        for rank_idx, (row_idx, sc) in enumerate(sorted_stocks[:3]):
            df.at[row_idx, 'Sektör Sırası'] = f"{medals[rank_idx]} ({sc} Puan)"

    # Sütunu 'Kod' sütununun hemen sağına taşı
    cols = df.columns.tolist()
    if 'Sektör Sırası' in cols and 'Kod' in cols:
        cols.remove('Sektör Sırası')
        kod_index = cols.index('Kod')
        cols.insert(kod_index + 1, 'Sektör Sırası')
        df = df[cols]

    return df

app.jinja_env.globals.update(get_importance=get_multiplier_importance)

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="tr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>BIST Kantitatif Analiz</title>
    <style>
        :root {
            --bg-dark: #0a0a0a; --bg-panel: #141414; --neon-green: #39ff14;
            --text-main: #e0e0e0; --border-color: #2a2a2a;
            
            --imp-3-bg: rgba(57, 255, 20, 0.12); --imp-3-color: #39ff14;
            --imp-2-bg: rgba(0, 210, 255, 0.12); --imp-2-color: #00d2ff;
            --imp-1-bg: rgba(255, 170, 0, 0.08); --imp-1-color: #ffaa00;
            --imp-0-bg: rgba(255, 255, 255, 0.02); --imp-0-color: #555555;
        }
        body { font-family: 'Consolas', monospace; background: var(--bg-dark); color: var(--text-main); padding: 20px; margin: 0; }
        .container { max-width: 1750px; margin: auto; }
        .header { border-left: 4px solid var(--neon-green); padding-left: 15px; margin-bottom: 20px; }
        h2 { margin: 0; color: #fff; font-weight: normal; }
        
        .info-panel { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 12px; margin-bottom: 15px; }
        .info-card { background: var(--bg-panel); border: 1px solid var(--border-color); padding: 12px; border-radius: 4px; font-size: 12px; color: #bbb; }
        .info-card strong { color: #fff; display: block; margin-bottom: 5px; font-size: 13px;}
        
        .legend { background: var(--bg-panel); border: 1px solid var(--border-color); padding: 15px; margin-bottom: 20px; border-radius: 4px; }
        .legend-title { font-size: 13px; font-weight: bold; color: #fff; margin-bottom: 12px; padding-bottom: 8px; border-bottom: 1px solid var(--border-color); }
        .legend-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 15px; }
        .legend-item { display: flex; align-items: flex-start; gap: 12px; font-size: 12px; color: #aaa; }
        .legend-badge { display: inline-flex; align-items: center; justify-content: center; padding: 4px 8px; border-radius: 4px; font-weight: bold; font-size: 11px; white-space: nowrap; border: 1px solid; min-width: 80px; }
        .legend-item strong { color: #ddd; }
        
        .badge-3 { background: var(--imp-3-bg); color: var(--imp-3-color); border-color: var(--imp-3-color); }
        .badge-2 { background: var(--imp-2-bg); color: var(--imp-2-color); border-color: var(--imp-2-color); }
        .badge-1 { background: var(--imp-1-bg); color: var(--imp-1-color); border-color: var(--imp-1-color); }
        .badge-0 { background: var(--imp-0-bg); color: var(--imp-0-color); border-color: var(--border-color); text-decoration: line-through; }

        .filters { display: flex; gap: 15px; background: var(--bg-panel); padding: 15px; border: 1px solid var(--border-color); margin-bottom: 20px; align-items: center; flex-wrap: wrap;}
        .filter-group { display: flex; flex-direction: column; gap: 5px; }
        label { font-size: 12px; color: #888; text-transform: uppercase; }
        select { padding: 8px 12px; background: #000; color: var(--neon-green); border: 1px solid var(--border-color); outline: none; cursor: pointer; }
        
        .table-wrapper { overflow-x: auto; background: var(--bg-panel); border: 1px solid var(--border-color); max-height: 75vh; }
        table { width: 100%; border-collapse: collapse; font-size: 12px; white-space: nowrap; }
        th, td { padding: 9px 12px; border-bottom: 1px solid var(--border-color); border-right: 1px solid var(--border-color); text-align: right;}
        td.txt { text-align: left; }
        th { background: #000; color: #fff; text-align: center; position: sticky; top: 0; z-index: 10; border-bottom: 2px solid var(--border-color);}
        tr:hover { background: #1a1a1a; }
        .sector-row { background: rgba(255, 255, 255, 0.05); color: #fff; font-weight: bold; border-top: 2px solid var(--neon-green);}
        
        .imp-3 { background: var(--imp-3-bg); color: var(--imp-3-color); font-weight: bold; border-right: 1px solid rgba(57, 255, 20, 0.3);}
        .imp-2 { background: var(--imp-2-bg); color: var(--imp-2-color); font-weight: bold; border-right: 1px solid rgba(0, 210, 255, 0.3);}
        .imp-1 { background: var(--imp-1-bg); color: var(--imp-1-color); }
        .imp-0 { background: var(--imp-0-bg); color: var(--imp-0-color); text-decoration: line-through; opacity: 0.4;}
        
        /* Top 3 Rozet Tasarımı */
        .rank-cell { font-weight: bold; text-align: center !important; }
        .rank-1 { background: rgba(255, 215, 0, 0.15); color: #ffd700; border: 1px solid rgba(255, 215, 0, 0.4); }
        .rank-2 { background: rgba(192, 192, 192, 0.15); color: #e0e0e0; border: 1px solid rgba(192, 192, 192, 0.4); }
        .rank-3 { background: rgba(205, 127, 50, 0.15); color: #cd7f32; border: 1px solid rgba(205, 127, 50, 0.4); }
        .ticker-red { color: #ff4d4d; font-weight: bold; background: rgba(255, 77, 77, 0.12); }
        .ticker-red[data-tooltip]:not([data-tooltip=""]) { cursor: help; text-decoration: underline dotted rgba(255, 77, 77, 0.6); }
        #ticker-tooltip {
            display: none; position: fixed; z-index: 9999; max-width: 360px;
            background: #141414; color: #f0f0f0; border: 1px solid #ff4d4d;
            border-radius: 6px; padding: 10px 12px; font-size: 12px; line-height: 1.45;
            box-shadow: 0 6px 20px rgba(0, 0, 0, 0.75); pointer-events: none;
        }
        .filters input[type=text] { padding: 8px 12px; background: #000; color: var(--neon-green); border: 1px solid var(--border-color); outline: none; min-width: 200px; font-family: inherit; }
        .filters input[type=text]::placeholder { color: #555; }
        .btn { padding: 8px 14px; background: #000; color: var(--neon-green); border: 1px solid var(--neon-green); border-radius: 4px; cursor: pointer; font-family: inherit; font-size: 12px; }
        .btn:hover { background: rgba(57, 255, 20, 0.12); }
        .filter-actions { margin-left: auto; align-self: flex-end; display: flex; gap: 8px; }
        .row-count { font-size: 11px; color: #888; margin: -10px 0 10px; }

        #col-panel { display: none; position: fixed; z-index: 9000; top: 70px; right: 20px; width: 320px; max-height: 80vh; overflow-y: auto;
            background: var(--bg-panel); border: 1px solid var(--neon-green); border-radius: 6px; padding: 12px; box-shadow: 0 10px 30px rgba(0,0,0,0.8); }
        #col-panel.open { display: block; }
        #col-panel .panel-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; color: #fff; font-weight: bold; font-size: 13px; }
        #col-panel .panel-actions { display: flex; gap: 6px; margin-bottom: 10px; flex-wrap: wrap; }
        #col-list { list-style: none; margin: 0; padding: 0; }
        #col-list li { display: flex; align-items: center; gap: 8px; padding: 7px 8px; border: 1px solid var(--border-color); border-radius: 4px; margin-bottom: 5px; background: #0d0d0d; font-size: 12px; }
        #col-list li.dragging { opacity: 0.4; }
        #col-list li.drag-over { border-color: var(--neon-green); }
        #col-list .handle { cursor: grab; color: #777; user-select: none; }
        #col-list label { flex: 1; text-transform: none; color: #ddd; font-size: 12px; cursor: pointer; }
        #col-list .mv { background: none; border: 1px solid var(--border-color); color: #aaa; border-radius: 3px; cursor: pointer; padding: 2px 7px; }
        #col-list .mv:hover { color: var(--neon-green); border-color: var(--neon-green); }

        @media (max-width: 900px) {
            .info-panel, .legend { display: none; }
        }
        @media (max-width: 768px) {
            body { padding: 10px; }
            h2 { font-size: 16px; }
            .header { margin-bottom: 12px; }
            .filters { gap: 10px; padding: 10px; }
            .filter-group { flex: 1 1 100%; }
            select, .filters input[type=text] { width: 100%; box-sizing: border-box; min-height: 40px; font-size: 14px; }
            .filter-actions { margin-left: 0; width: 100%; }
            .filter-actions .btn { flex: 1; min-height: 40px; }
            table { font-size: 11px; }
            th, td { padding: 7px 8px; }
            .table-wrapper { max-height: 70vh; -webkit-overflow-scrolling: touch; }
            #col-panel { top: auto; bottom: 0; right: 0; left: 0; width: auto; max-height: 75vh; border-radius: 12px 12px 0 0; }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h2>BIST SEKTÖREL ÇARPAN VE KARLILIK MATRİSİ</h2>
        </div>
        
        <div class="info-panel">
            <div class="info-card"><strong>🥇 Sektör Sırası (Skor)</strong>Sektörün1. ve 2. öncelikli çarpanlarını baz alarak, sektör ortalamasından daha ucuz ve daha karlı olan <strong>En İyi 3</strong> hisseyi 100 üzerinden puanlar.</div>
            <div class="info-card"><strong>FD / FAVÖK</strong>Operasyonel gücü borçtan arındırarak gösterir. Sanayi, enerji ve imalatta ana değerleme kriteridir.</div>
            <div class="info-card"><strong>PD / DD & ROE</strong>Banka, Sigorta, GYO ve Holdingler için ana göstergedir. Yüksek ROE (Özsermaye Karlılığı), PD/DD'yi destekler.</div>
            <div class="info-card"><strong>Aktif Karlılığı (ROA)</strong>Borçlar dahil tüm varlıkların kârlılığını ölçer. Kârlılığın aşırı kaldıraçtan (borçtan) gelip gelmediğini teyit eder.</div>
            <div class="info-card"><strong>PD / S & F/K</strong>PD/S perakende/yazılım gibi ciro odaklı işlerde; F/K ise istikrarlı net kar üreten sektörlerde anlamlıdır.</div>
        </div>

        <div class="legend">
            <div class="legend-title">Sektörel Uygunluk Isı Haritası</div>
            <div class="legend-grid">
                <div class="legend-item"><span class="legend-badge badge-3">1. ÖNCELİK</span><span><strong>Ana Gösterge (3x Ağırlık):</strong> İlgili sektörde bakılması gereken en temel metriktir.</span></div>
                <div class="legend-item"><span class="legend-badge badge-2">2. ÖNCELİK</span><span><strong>Destekleyici (2x Ağırlık):</strong> Kararı onaylamak için teyit amaçlı kullanılır.</span></div>
                <div class="legend-item"><span class="legend-badge badge-1">3. ÖNCELİK</span><span><strong>Zayıf (1x Ağırlık):</strong> Muhasebesel veya döngüsel etkiler nedeniyle yanıltıcı olabilir.</span></div>
                <div class="legend-item"><span class="legend-badge badge-0">GEÇERSİZ</span><span><strong>Anlamsız (0 Puan):</strong> Sektörün bilanço yapısına uygun değildir, puanlamaya katılmaz.</span></div>
            </div>
        </div>
        
        <form class="filters" method="GET" action="/">
            <div class="filter-group">
                <label>Tarih Seçimi</label>
                <select name="date" onchange="this.form.submit()">
                    {% for d in dates %}
                    <option value="{{ d }}" {% if d == selected_date %}selected{% endif %}>{{ d }}</option>
                    {% endfor %}
                </select>
            </div>
            <div class="filter-group">
                <label>Sektör (Filtreleme)</label>
                <select name="sector" onchange="this.form.submit()">
                    <option value="Tümü">TÜM SEKTÖRLER</option>
                    {% for s in sectors %}
                    <option value="{{ s }}" {% if s == selected_sector %}selected{% endif %}>{{ s }}</option>
                    {% endfor %}
                </select>
            </div>
            <div class="filter-group">
                <label>Hızlı Filtre</label>
                <select name="only_top" onchange="this.form.submit()">
                    <option value="0" {% if only_top == '0' %}selected{% endif %}>Tüm Hisseleri Göster</option>
                    <option value="1" {% if only_top == '1' %}selected{% endif %}>🏆 Sadece Sektör Liderlerini (Top 3) Göster</option>
                </select>
            </div>
            <div class="filter-group">
                <label>Hisse Kodu (Kod) Filtresi</label>
                <input type="text" id="kod-filter" placeholder="örn: THYAO, AKBNK" autocomplete="off">
            </div>
            <div class="filter-actions">
                <button type="button" class="btn" id="col-btn">⚙ Sütunlar</button>
            </div>
        </form>
        <div class="row-count" id="row-count"></div>
        <div class="table-wrapper">
            {% if rows %}
            <table>
                <thead><tr>{% for col in columns %}<th>{{ col }}</th>{% endfor %}</tr></thead>
                <tbody>
                    {% for row in rows %}
                    {% set row_sector = row[1] %}
                    <tr class="{% if row[3] == 'SEKTÖR' %}sector-row{% endif %}">
                        {% for i in range(row|length) %}
                            {% set col_name = columns[i] %}
                            {% set cell_val = row[i] if row[i] is not none else '' %}
                            
                            {% if col_name == 'Sektör Sırası' %}
                                {% if '1.' in cell_val %}
                                    <td class="rank-cell rank-1">{{ cell_val }}</td>
                                {% elif '2.' in cell_val %}
                                    <td class="rank-cell rank-2">{{ cell_val }}</td>
                                {% elif '3.' in cell_val %}
                                    <td class="rank-cell rank-3">{{ cell_val }}</td>
                                {% else %}
                                    <td></td>
                                {% endif %}
                            {% elif col_name == 'Kod' and cell_val in red_tickers %}
                                <td class="ticker-red" data-tooltip="{{ red_ticker_tooltips.get(cell_val, '') }}">{{ cell_val }}</td>
                            {% else %}
                                {% set imp_level = get_importance(row_sector, col_name) %}
                                {% if imp_level is not none %}
                                    <td class="imp-{{ imp_level }}">{{ cell_val }}</td>
                                {% else %}
                                    <td>{{ cell_val }}</td>
                                {% endif %}
                            {% endif %}
                        {% endfor %}
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
            {% else %}
            <div style="padding: 20px; color: red;">Veri bulunamadı.</div>
            {% endif %}
        </div>
    </div>
    <div id="ticker-tooltip"></div>
    <div id="col-panel">
        <div class="panel-head"><span>Sütunları Düzenle</span><button type="button" class="btn" id="col-close">✕</button></div>
        <div class="panel-actions">
            <button type="button" class="btn" id="col-show-all">Hepsini Göster</button>
            <button type="button" class="btn" id="col-reset">Sıfırla</button>
        </div>
        <ul id="col-list"></ul>
    </div>
    <script>
        (function() {
            const table = document.querySelector('.table-wrapper table');
            if (!table) return;
            const STORAGE_KEY = 'bist_cols_v1';
            const LEFT_COLS = ['Tarih', 'Sektör', 'Adı', 'Kod', 'Günlük Değ. %'];
            const headRow = table.tHead.rows[0];
            const defaultOrder = Array.from(headRow.cells).map(th => th.textContent.trim());
            const bodyRows = Array.from(table.tBodies[0].rows);

            // Her hücreye sütun adını işle (yeniden sıralama bunun üzerinden yapılır)
            [headRow].concat(bodyRows).forEach(tr => {
                Array.from(tr.cells).forEach((c, i) => {
                    c.dataset.col = defaultOrder[i];
                    if (tr !== headRow && LEFT_COLS.includes(defaultOrder[i])) c.classList.add('txt');
                });
            });

            function loadState() {
                let s = {};
                try { s = JSON.parse(localStorage.getItem(STORAGE_KEY)) || {}; } catch (e) {}
                let order = (s.order || []).filter(n => defaultOrder.includes(n));
                defaultOrder.forEach(n => { if (!order.includes(n)) order.push(n); });
                const hidden = (s.hidden || []).filter(n => defaultOrder.includes(n));
                return { order, hidden };
            }
            let state = loadState();
            function saveState() { localStorage.setItem(STORAGE_KEY, JSON.stringify(state)); }

            function applyState() {
                [headRow].concat(bodyRows).forEach(tr => {
                    const map = {};
                    Array.from(tr.cells).forEach(c => { map[c.dataset.col] = c; });
                    state.order.forEach(n => {
                        const c = map[n];
                        c.style.display = state.hidden.includes(n) ? 'none' : '';
                        tr.appendChild(c);
                    });
                });
            }

            // ---- Sütun paneli ----
            const panel = document.getElementById('col-panel');
            const list = document.getElementById('col-list');
            function renderList() {
                list.innerHTML = '';
                state.order.forEach((name, idx) => {
                    const li = document.createElement('li');
                    li.draggable = true;
                    li.dataset.name = name;
                    li.innerHTML = '<span class="handle">☰</span>' +
                        '<input type="checkbox" id="cc-' + idx + '"' + (state.hidden.includes(name) ? '' : ' checked') + '>' +
                        '<label for="cc-' + idx + '"></label>' +
                        '<button type="button" class="mv up">▲</button><button type="button" class="mv down">▼</button>';
                    li.querySelector('label').textContent = name;
                    li.querySelector('input').addEventListener('change', e => {
                        if (e.target.checked) state.hidden = state.hidden.filter(n => n !== name);
                        else if (!state.hidden.includes(name)) state.hidden.push(name);
                        saveState(); applyState();
                    });
                    li.querySelector('.up').addEventListener('click', () => move(name, -1));
                    li.querySelector('.down').addEventListener('click', () => move(name, 1));
                    li.addEventListener('dragstart', e => { li.classList.add('dragging'); e.dataTransfer.setData('text/plain', name); });
                    li.addEventListener('dragend', () => li.classList.remove('dragging'));
                    li.addEventListener('dragover', e => { e.preventDefault(); li.classList.add('drag-over'); });
                    li.addEventListener('dragleave', () => li.classList.remove('drag-over'));
                    li.addEventListener('drop', e => {
                        e.preventDefault(); li.classList.remove('drag-over');
                        const from = e.dataTransfer.getData('text/plain');
                        if (!from || from === name) return;
                        state.order.splice(state.order.indexOf(from), 1);
                        state.order.splice(state.order.indexOf(name), 0, from);
                        saveState(); applyState(); renderList();
                    });
                    list.appendChild(li);
                });
            }
            function move(name, dir) {
                const i = state.order.indexOf(name), j = i + dir;
                if (j < 0 || j >= state.order.length) return;
                state.order.splice(i, 1);
                state.order.splice(j, 0, name);
                saveState(); applyState(); renderList();
            }
            document.getElementById('col-btn').addEventListener('click', () => { panel.classList.toggle('open'); renderList(); });
            document.getElementById('col-close').addEventListener('click', () => panel.classList.remove('open'));
            document.getElementById('col-show-all').addEventListener('click', () => { state.hidden = []; saveState(); applyState(); renderList(); });
            document.getElementById('col-reset').addEventListener('click', () => {
                state = { order: defaultOrder.slice(), hidden: [] };
                saveState(); applyState(); renderList();
            });

            // ---- Kod filtresi ----
            const kodInput = document.getElementById('kod-filter');
            const counter = document.getElementById('row-count');
            function applyKodFilter() {
                const terms = kodInput.value.toUpperCase().split(/[\\s,;]+/).filter(Boolean);
                const cellText = (tr, col) => {
                    const c = tr.querySelector('[data-col="' + col + '"]');
                    return c ? c.textContent.trim().toUpperCase() : '';
                };
                // Eşleşen hisselerin ait olduğu sektörler
                const matchedSectors = new Set();
                if (terms.length) {
                    bodyRows.forEach(tr => {
                        const kod = cellText(tr, 'Kod');
                        if (kod !== 'SEKTÖR' && terms.some(t => kod.includes(t))) matchedSectors.add(cellText(tr, 'Sektör'));
                    });
                }
                let shown = 0;
                bodyRows.forEach(tr => {
                    const kod = cellText(tr, 'Kod');
                    const isSector = kod === 'SEKTÖR';
                    let visible = true;
                    if (terms.length) {
                        visible = isSector ? matchedSectors.has(cellText(tr, 'Sektör'))
                                           : terms.some(t => kod.includes(t));
                    }
                    tr.style.display = visible ? '' : 'none';
                    if (visible && !isSector) shown++;
                });
                counter.textContent = terms.length ? shown + ' hisse listeleniyor' : '';
            }
            kodInput.addEventListener('input', applyKodFilter);
            kodInput.addEventListener('keydown', e => { if (e.key === 'Enter') e.preventDefault(); });

            applyState();
            applyKodFilter();
        })();
    </script>
    <script>
        (function() {
            const tooltip = document.getElementById('ticker-tooltip');
            document.addEventListener('mouseover', function(e) {
                const cell = e.target.closest('td[data-tooltip]');
                if (cell && cell.dataset.tooltip) {
                    tooltip.textContent = cell.dataset.tooltip;
                    tooltip.style.display = 'block';
                }
            });
            document.addEventListener('mousemove', function(e) {
                if (tooltip.style.display === 'block') {
                    const pad = 14;
                    let left = e.clientX + pad;
                    let top = e.clientY + pad;
                    if (left + tooltip.offsetWidth > window.innerWidth - 10) {
                        left = e.clientX - tooltip.offsetWidth - pad;
                    }
                    if (top + tooltip.offsetHeight > window.innerHeight - 10) {
                        top = e.clientY - tooltip.offsetHeight - pad;
                    }
                    tooltip.style.left = left + 'px';
                    tooltip.style.top = top + 'px';
                }
            });
            document.addEventListener('mouseout', function(e) {
                const cell = e.target.closest('td[data-tooltip]');
                if (cell) {
                    tooltip.style.display = 'none';
                }
            });
        })();
    </script>
</body>
</html>
"""

def _parse_date(s):
    for fmt in ("%d-%m-%y", "%d-%m-%Y"):
        try:
            return datetime.strptime(str(s), fmt)
        except ValueError:
            continue
    return datetime.min

@app.route("/")
def index():
    if not os.path.exists(DB_PATH):
        return "<h3>Hata: Veritabanı bulunamadı.</h3>"
        
    conn = sqlite3.connect(DB_PATH)
    try:
        raw_dates = pd.read_sql_query("SELECT DISTINCT Tarih FROM hisse_verileri", conn)['Tarih'].tolist()
    except Exception:
        conn.close()
        return "<h3>Hata: Henüz veri yok.</h3>"

    # Tarihleri gerçek tarihe göre sırala (en yeni en başta) -> varsayılan en son tarih
    dates = sorted(raw_dates, key=_parse_date, reverse=True)
    
    selected_date = request.args.get('date')
    if selected_date not in dates:
        selected_date = dates[0] if dates else None
    selected_sector = request.args.get('sector', 'Tümü')
    only_top = request.args.get('only_top', '0')
    
    if not selected_date:
        conn.close()
        return render_template_string(HTML_TEMPLATE, dates=[], sectors=[], rows=[], columns=[])

    sectors = sorted(pd.read_sql_query(
        "SELECT DISTINCT Sektör FROM hisse_verileri WHERE Tarih = ? AND Sektör != 'ENDEKSLER'",
        conn, params=(selected_date,))['Sektör'].tolist())

    query = "SELECT * FROM hisse_verileri WHERE Tarih = ?"
    params = [selected_date]
    if selected_sector != 'Tümü': 
        query += " AND Sektör = ?"
        params.append(selected_sector)
        
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()

    # Sektör içi puanlamayı ve İlk 3 sıralamasını hesapla
    df = calculate_sector_rankings(df)

    # Eğer kullanıcı "Sadece Sektör Liderlerini Göster" seçtiyse filtrele
    if only_top == '1' and 'Sektör Sırası' in df.columns:
        df = df[(df['Sektör Sırası'] != "") | (df['Kod'] == 'SEKTÖR')]

    return render_template_string(
        HTML_TEMPLATE, 
        dates=dates, 
        sectors=sectors, 
        selected_date=selected_date, 
        selected_sector=selected_sector,
        only_top=only_top,
        columns=df.columns.tolist(), 
        rows=df.values.tolist(),
        red_tickers=RED_TICKERS,
        red_ticker_tooltips=RED_TICKER_TOOLTIPS
    )

# =============================================================================
# OTOMATİK GÜNLÜK VERİ ÇEKME (cron gerekmez)
# Ortam değişkenleri: AUTO_SCHEDULER=0 (kapat), SCHEDULE_AFTER=18:30 (TR saati),
#                     SCHEDULE_RETRY_MIN=30 (başarısız denemeler arası dakika)
# =============================================================================
def _scheduler_loop():
    import threading
    import time
    import run_daily

    after_h, after_m = [int(x) for x in os.environ.get("SCHEDULE_AFTER", "18:30").split(":")]
    retry_sec = int(os.environ.get("SCHEDULE_RETRY_MIN", "30")) * 60
    lock_path = os.path.join(os.path.dirname(DB_PATH), "scheduler.lock")
    last_attempt = 0.0

    while True:
        try:
            now = datetime.now(run_daily.TZ)
            date_str = now.strftime("%d-%m-%y")
            due = now.weekday() < 5 and (now.hour, now.minute) >= (after_h, after_m)
            if due and time.time() - last_attempt >= retry_sec and not run_daily.has_data(date_str):
                last_attempt = time.time()
                try:
                    import fcntl  # birden fazla worker varsa yalnızca biri çalıştırır
                    lock = open(lock_path, "w")
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except ImportError:
                    lock = None
                except OSError:
                    lock = None
                    time.sleep(60)
                    continue
                try:
                    if not run_daily.has_data(date_str):
                        run_daily.main()
                finally:
                    if lock:
                        lock.close()
        except Exception as e:
            print(f"[scheduler] hata: {e}")
        time.sleep(300)


def start_scheduler():
    import threading
    if os.environ.get("AUTO_SCHEDULER", "1") == "0":
        return
    # Flask debug reloader ana sürecinde iki kez başlamasın
    if os.environ.get("FLASK_DEBUG") == "1" and os.environ.get("WERKZEUG_RUN_MAIN") != "true":
        return
    threading.Thread(target=_scheduler_loop, daemon=True, name="daily-scheduler").start()


start_scheduler()

if __name__ == "__main__":
    # Üretimde: gunicorn app:app (README'ye bakın)
    app.run(host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", 5000)))