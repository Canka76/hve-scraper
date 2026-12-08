# hve-scraper

Hackviser Enterprise platformundaki eğitimleri Markdown dosyasına çeviren küçük bir araç. NotebookLM, Obsidian veya herhangi bir not uygulamasına yüklemek için uygundur.

## Ne işe yarar?

Her sayfayı tek tek okumak yerine, eğitim içeriğini `.md` dosyası olarak indirirsin. İngilizce ve Türkçe sürümler ayrı klasörlere kaydedilir. Sınav (assessment) bölümleri atlanır, sadece ders içeriği alınır.

Not: Araç sadece **senin hesabının eriştiği** içerikleri indirir. Kendi oturum çerezini kullanır, herhangi bir kilit kırmaz.

## Gereksinimler

- Python 3.10 veya üstü — https://python.org/downloads ("Add Python to PATH" kutusunu işaretle)
- Hackviser Enterprise hesabı

## Kurulum

```
git clone https://github.com/Canka76/hve-scraper.git
cd hve-scraper
pip install requests cryptography
```

İstersen `hve-scraper` klasörünü PATH'e ekle; böylece her dizinden `hve` yazıp çalıştırabilirsin:
Sistem Ayarları → Gelişmiş Sistem Ayarları → Ortam Değişkenleri → Path → **klonladığın klasörün tam yolu**

PATH'e eklemek istemezsen klasörün içinden `python hve_to_md.py ...` şeklinde de çalışır.

## Kullanım

Tek bir eğitimi indir:

```
hve https://atolye.sibervatan.org/trainings/cryptology-fundamentals/sections/1
```

Hesabındaki **bütün** eğitimleri indir:

```
hve --all
```

PATH'e eklemediysen aynı komutlar şöyle:

```
python hve_to_md.py https://atolye.sibervatan.org/trainings/cryptology-fundamentals/sections/1
python hve_to_md.py --all
```

`hve.bat` dosyasına çift tıklayarak da çalıştırabilirsin; URL'yi o zaman sana sorar.

## Seçenekler

| Seçenek | Ne yapar |
|---|---|
| `<URL>` | Eğitimin herhangi bir sayfasının adresi. Adresten eğitim kimliği (`/trainings/<kimlik>`) otomatik çıkarılır. |
| `--all` | URL sorma; hesabının katalogundaki tüm eğitimleri sırayla indirir. Sonunda kaç tanesinin indiğini, hata alanları listeler. |
| (hiçbiri) | URL'yi çalışırken sorar. |

Her çalıştırmada kayıt klasörü de sorulur. Enter'a basarsan `hve-scraper/downloads` kullanılır, istersen başka bir klasörün yolunu yazabilirsin.

## Çıktı

```
downloads/
├── _EN/   →  Cryptology Fundamentals.md
└── _TR/   →  Kriptoloji Temelleri.md
```

Bir dilde içerik yoksa diğer dil yedek olarak kullanılır ve ekranda uyarı gösterilir.

## Çerez (cookie) nasıl alınır?

İlk çalıştırmada ya da çerezin süresi dolduğunda araç senden ister:

1. Tarayıcıda platforma giriş yap
2. F12 → **Network** sekmesi
3. Sayfayı yenile
4. `atolye.sibervatan.org` adresine giden herhangi bir isteğe tıkla
5. **Request Headers** altındaki `Cookie:` satırına tıkla
6. Sağ taraftaki değerin tamamını seç ve kopyala

Kopyaladığın şey şuna benzer görünmeli — noktalı virgülle ayrılmış `anahtar=değer` çiftleri:

```
isim1=deger1; isim2=deger2; isim3=deger3; ...
```

Sadece bu değeri yapıştır; `Cookie:` prefix'ini **yazma**.

Çerez, script'in yanındaki `hve_cookies.txt` dosyasına **düz metin** olarak kaydedilir ve sonraki çalıştırmalarda tekrar sorulmaz.

## Güvenlik

- `hve_cookies.txt` hesabına giriş yapmış oturumun ta kendisidir. Kimseyle paylaşma, ekran görüntüsüne alma, depoya commit etme.
- `.gitignore` bu dosyayı ve `downloads/` klasörünü zaten hariç tutar.
- Ortak kullanılan bir bilgisayarda işin bitince `hve_cookies.txt` dosyasını sil.
- Çerezi yanlışlıkla paylaştıysan platformdan çıkış yap (oturumu kapatmak çerezi geçersiz kılar).
- İndirdiğin içerik platforma aittir; kendi çalışman için kullan, dağıtma.
