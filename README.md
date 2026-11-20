# hve-scraper

Hackviser Enterprise platformundaki eğitimleri Markdown dosyasına çeviren küçük bir araç. NotebookLM veya başka bir not uygulamasına yüklemek için idealdir.

## Amaç

Platforma girip her sayfayı tek tek okumak yerine, eğitim içeriğini tek bir `.md` dosyası olarak indirip istediğin yerde okuyabilirsin. İngilizce ve Türkçe sürümler ayrı klasörlere otomatik kaydedilir.

## Kurulum

**Gereksinimler:**
- Python 3.12+ (installer: https://python.org/downloads — "Add Python to PATH" kutusunu işaretle)
- Bir Hackviser Enterprise hesabı (içeriklere erişmek için kendi oturum çerezin gerekli)

**Bağımlılıkları yükle:**
```
pip install requests cryptography
```

**`hve-scraper` klasörünü PATH'e ekle** (bir kere yapman yeterli):  
Sistem Ayarları → Gelişmiş Sistem Ayarları → Ortam Değişkenleri → Path → `C:\...\hve-scraper`

## Kullanım

Herhangi bir terminalden:

```
hve https://atolye.sibervatan.org/trainings/cryptology-fundamentals/sections/1
```

Ya da `hve.bat` dosyasına çift tıkla — URL'yi ister.

Çıktı:
```
downloads/
├── _EN/   →  Cryptology Fundamentals.md
└── _TR/   →  Kriptoloji Temelleri.md
```

## Çerez (Cookie) nasıl alınır?

İlk çalıştırmada ya da çerez süresi dolduğunda araç senden isteyecek. Şu adımları takip et:

1. Tarayıcıda platforma giriş yap
2. F12 → Network sekmesini aç
3. Sayfayı yenile
4. `atolye.sibervatan.org`'a giden herhangi bir isteğe tıkla
5. **Request Headers** altındaki `Cookie:` satırını kopyalayıp yapıştır

Çerez `hve_cookies.txt` dosyasına kaydedilir — bir sonraki çalıştırmada tekrar sorulmaz.

## Notlar

- Çerez **kişiseldir**, depoya commit edilmez (`.gitignore` ile hariç tutulmuş).
- İndirilen dosyalar `downloads/` klasörüne kaydedilir, o da depoya gitmez.
- Exam bölümleri otomatik olarak atlanır, sadece içerik bölümleri alınır.
