# BIST Çarpan ve Kârlılık Matrisi

Ziraat Yatırım'ın günlük piyasa raporlarını (`GG-GG-AA-YY.pdf`) otomatik olarak indirip ayrıştıran, verileri SQLite veritabanında saklayan ve sektörel bazda çarpan/kârlılık analizi sunan Python otomasyonu ve Flask web arayüzüdür.

## Hızlı Başlangıç

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

python ziraat_otomasyon.py        # (ilk kurulumda) bugünün verisini çekip DB'yi oluşturur
python app.py                     # http://127.0.0.1:5000
```

Uygulama açıkken günlük veri çekme otomatik çalışır (aşağıya bakın).

## Özellikler

- **Otomatik PDF İndirme ve Ayrıştırma (`ziraat_otomasyon.py`)**:
  - Belirtilen tarihe ait `GG-<tarih>.pdf` (bulunamazsa alternatif olarak `GG_<GGAAYYYY>.pdf`) dosyasını Ziraat Yatırım'dan indirir (`data/pdfs/`).
  - `pdfplumber` ile hisse senetlerini ve sektör ortalamalarını ayrıştırır.
  - Verileri `data/db/ziraat.db` SQLite veritabanındaki `hisse_verileri` tablosuna kaydeder.
  - Verileri `csv` (noktalı virgül ayraçlı, `utf-8-sig`), `excel` (`.xlsx`) veya `md` (Markdown) formatlarında `data/output/` altına dışa aktarır.

- **Sektörel Çarpan ve Kârlılık Web Arayüzü (`app.py`)**:
  - Veritabanındaki tarihsel verileri `http://127.0.0.1:5000` adresinde sunar.
  - **Sektörel Uygunluk Isı Haritası**: Sektör kategorilerine göre (*Finans ve Bankacılık*, *Yazılım ve Teknoloji*, *Hacim Odaklı Ticaret ve Hizmet*, *Varsayılan / Ağır Sanayi, Enerji vb.*) `F/K`, `PD/DD`, `FD/FAVÖK`, `PD/S`, `Net Borç/FAVÖK`, `Aktif Karlılığı` ve `Özsermaye Karlılığı` metriklerini önem derecesine göre (0–3x ağırlık) renklendirir.
  - **Sektör İçi Sıralama (Top 3)**: Her sektörde, sektör ortalamasına (veya medyanına) göre en iyi puanı alan ilk 3 hisseyi 100 üzerinden puanlayarak öne çıkarır.
  - **Filtreleme**: Tarih, sektör ve "Sadece Sektör Liderlerini (Top 3) Göster" filtreleri sunar.

## Proje Yapısı

```text
bist_carpan/
├── app.py                  # Flask web uygulaması, sektörel puanlama ve otomatik günlük zamanlayıcı
├── ziraat_otomasyon.py     # PDF indirme, ayrıştırma, DB kaydı ve dışa aktarma CLI aracı
├── run_daily.py            # Bugünün verisini çeken günlük iş (cron için / zamanlayıcı kullanır)
├── requirements.txt        # Python bağımlılıkları
└── data/
    ├── pdfs/               # İndirilen GG-*.pdf dosyaları
    ├── db/                 # ziraat.db SQLite veritabanı
    ├── logs/               # job.log
    └── output/
        ├── csv/            # CSV çıktıları
        ├── excel/          # Excel çıktıları
        └── md/             # Markdown çıktıları
```

## Kurulum

Python 3 ortamında gerekli paketleri yükleyin:

```bash
pip install -r requirements.txt
```

## Kullanım

### 1. Veri Çekme ve Dışa Aktarma

Varsayılan olarak bugünün tarihini (`GG-AA-YY`) ve `csv` formatını kullanır:

```bash
python ziraat_otomasyon.py
```

Belirli bir tarih ve çıktı formatı (`csv`, `excel`, `md`) belirtmek için:

```bash
python ziraat_otomasyon.py -d 12-11-26 -f excel
```

Parametreler:
- `-d`, `--date`: Rapor tarihi (ör. `12-11-26` veya `12.11.26`). Belirtilmezse günün tarihi kullanılır.
- `-f`, `--format`: Çıktı formatı (`csv`, `excel`, `md`). Varsayılan: `csv`.

### 2. Web Arayüzünü Başlatma

Veritabanında (`data/db/ziraat.db`) veri oluşturduktan sonra Flask sunucusunu başlatın:

```bash
python app.py
```

Ardından tarayıcınızdan `http://127.0.0.1:5000` adresine gidin.

Arayüz özellikleri:
- Mobil uyumlu (responsive) tasarım; varsayılan olarak **en son tarih** açılır.
- **Hisse Kodu filtresi**: birden fazla kodu virgül/boşlukla yazabilirsiniz (ör. `THYAO, AKBNK`).
- **⚙ Sütunlar** paneli: sütunları göster/gizle, sürükle-bırak veya ▲▼ ile yeniden sırala. Tercihler tarayıcıda (`localStorage`) saklanır.

## Yayına Alma (Hosting)

### Web uygulaması
```bash
pip install -r requirements.txt
gunicorn -w 2 -b 0.0.0.0:8000 app:app
```
Önüne Nginx/Apache reverse proxy koyup domain'inizi yönlendirin (HTTPS için Let's Encrypt önerilir).

### Günlük veri çekme (otomatik)
Uygulama çalıştığı sürece (`python app.py` veya `gunicorn app:app`) **arka planda kendi zamanlayıcısını başlatır; cron kurmanız gerekmez.** Hafta içi 18:30'dan (TR saati) sonra bugünün verisi DB'de yoksa [run_daily.py](run_daily.py) mantığıyla PDF'i indirip ekler; başarısız olursa 30 dakikada bir tekrar dener. Uygulama o saatten sonra açılırsa eksik veriyi hemen tamamlar. Birden fazla gunicorn worker'ı varsa dosya kilidi sayesinde yalnızca biri çalışır.

Ayarlar (ortam değişkenleri): `AUTO_SCHEDULER=0` (kapat), `SCHEDULE_AFTER=18:30`, `SCHEDULE_RETRY_MIN=30`. Log: `data/logs/job.log`.

> Not: Hosting'iniz uygulamayı boştayken uyutuyorsa (ör. ücretsiz planlar) arka plan işi çalışmaz; bu durumda aşağıdaki cron/Task yöntemini kullanın.

### Alternatif: harici zamanlanmış iş
[run_daily.py](run_daily.py) bugünün PDF'ini indirip veritabanına ekler (hafta sonu atlar, veri varsa tekrar indirmez, Türkiye saatini kullanır, log: `data/logs/job.log`). PDF geç yayınlanabileceği için hafta içi akşam birkaç kez çalıştırmak güvenlidir:

```cron
# crontab -e  (sunucu saati UTC ise 15:30/16:30/17:30 UTC = 18:30/19:30/20:30 TR)
30 15,16,17 * * 1-5 cd /path/to/bist_carpan && /path/to/venv/bin/python run_daily.py
```

Cron kullanamıyorsanız (ör. PythonAnywhere "Tasks", cPanel "Cron Jobs", Render/Railway "Cron Job") aynı komutu `python run_daily.py` olarak tanımlayın.

## GitHub Pages + Telegram Mini App (sunucusuz, ücretsiz)

Mimari:

```text
Telegram Mini App (GitHub Pages: site/)
   │  "Ziraat'ten Güncelle" (gün seç)
   ▼
Cloudflare Worker  ── Telegram initData + kullanıcı ID doğrular ──▶ GitHub Actions (workflow_dispatch)
                                                                      │ ziraat_otomasyon.py → data/db/ziraat.db (repoya commit)
                                                                      │ build_static.py → site/ → Pages'e deploy
   ◀──────────── arayüz birkaç saniyede bir data/index.json'u yoklar, yeni derleme gelince en güncel günü gösterir
```

- Arayüz her açılışta **en güncel günün** verisiyle başlar.
- Her hafta içi 18:30, 19:30, 20:30'da (TR) workflow kendiliğinden çalışır (günlük cron). Veri geldiyse DB'ye yazar ve siteyi yeniler.
- Arayüzden tetiklenince iş bittiğinde sayfa otomatik yenilenir ve en güncel gün gösterilir (1-3 dk).
- Güncelleme butonu yalnızca Telegram içinde ve izinli kullanıcı ID'si ile çalışır; başkaları siteyi görüntüleyebilir ama tetikleyemez.
- `python app.py` (yerel Flask) aynen çalışmaya devam eder.

### Kurulum adımları

**1. GitHub reposu**
```bash
cd bist_carpan
git init -b main && git add . && git commit -m "ilk sürüm"
# GitHub'da boş bir PUBLIC repo açın (ücretsiz Pages için gerekli), sonra:
git remote add origin https://github.com/KULLANICI/REPO_ADI.git
git push -u origin main
```
`data/db/ziraat.db` repoda olmalı (`.gitignore` yalnızca PDF/çıktı/log'ları dışarıda bırakır).

**2. Pages kaynağı**: Repo → Settings → Pages → *Build and deployment* → Source: **GitHub Actions**.

**3. Actions izni**: Repo → Settings → Actions → General → *Workflow permissions* → **Read and write permissions**.

**4. İlk deploy**: Actions sekmesi → *update-and-deploy* → *Run workflow* (tarih boş bırakılabilir; ilerlemek için bir gün yazın, ör. `05-12-25`). İş bitince site `https://KULLANICI.github.io/REPO_ADI/` adresinde açılır.
> Ziraat sitesi GitHub'ın sunucu IP'lerini engellerse "veri alınamadı" mesajı görürsünüz; bu durumda Actions loglarına bakın. Çalışmazsa DB'yi yerelde `python ziraat_otomasyon.py -d GG-AA-YY` ile üretip commit'leyebilirsiniz.

**5. GitHub token (Worker için)**: GitHub → Settings → Developer settings → *Fine-grained personal access tokens* → yeni token → *Only select repositories* (bu repo) → Repository permissions: **Actions: Read and write**. Token'ı kopyalayın.

**6. Telegram botu**: Telegram'da `@BotFather` → `/newbot` → bot token'ını alın. Kendi Telegram kullanıcı ID'nizi `@userinfobot`'tan öğrenin.

**7. Cloudflare Worker**
```bash
cd worker
# wrangler.toml içindeki ALLOWED_ORIGIN, ALLOWED_USER_IDS, GH_REPO değerlerini düzenleyin
npx wrangler login
npx wrangler secret put BOT_TOKEN    # BotFather token'ı
npx wrangler secret put GH_TOKEN     # 5. adımdaki token
npx wrangler deploy                  # çıktıdaki https://bist-trigger.<hesap>.workers.dev adresini kopyalayın
```

**8. Worker adresini arayüze verin**: [web/config.js](web/config.js) içindeki `WORKER_URL` değerini yazıp commit + push edin (push, siteyi otomatik yeniden yayınlar).

**9. Telegram Mini App**: `@BotFather` → `/newapp` (veya `/mybots` → bot → *Bot Settings* → *Menu Button*) → URL olarak `https://KULLANICI.github.io/REPO_ADI/` adresini girin. Botu açıp menü düğmesinden uygulamayı başlatın.

### Yerelde statik siteyi denemek
```bash
python build_static.py
cd site && python -m http.server 8080    # http://localhost:8080
```
(Telegram dışında güncelle butonu pasif görünür; görüntüleme, filtre ve sütun paneli çalışır.)
