# CLAUDE.md — Sorumluluk Sınavı

Bu dosya projede çalışan yapay zekâ asistanı içindir. Uygulamanın **ne
yaptığı** BENIOKU.md'de, **nasıl kurulduğu** KURULUM.md'de anlatılır; burada
tekrarlanmaz. Burada yalnızca projede çalışırken uyulması gereken kurallar
vardır.

Kullanıcı seviyesindeki `~/.claude/CLAUDE.md` ile çelişki olursa **bu dosya
kazanır**; tutarsızlık görürseniz sorun.

## Değişmezler

Bunlar tartışmaya açık değildir. Bir değişiklik bunlardan birini bozuyorsa
değişiklik yanlıştır.

1. **Çevrimdışı.** Uygulama veri taşıyan hiçbir ağ isteği yapmaz ve
   internetsiz eksiksiz çalışır. Tek istisna yeni sürüm denetimidir (karar
   0015): yalnız `veri/guncelleme.py` GitHub'dan son yayımı okur, kişisel ya
   da okul verisi göndermez, kapatılabilir. Başka modüle ağ kodu, telemetri,
   hata bildirimi, bulut yedeği ya da Qt'nin ağ modülü eklenmez;
   `testler/test_ag_yalitimi.py` bunu denetler.
2. **Veri kurumda kalır.** Çalışma zamanı verisi
   `%LOCALAPPDATA%\SorumlulukSinavi\plan` altındadır, depoda değildir.
3. **Kural motoru veritabanı görmez.** `cekirdek/` katmanı `veri/`yi içe
   aktarmaz; ihtiyacı olan bilgi `DogrulamaBaglami` gibi taşıyıcılarla
   dışarıdan verilir. Bu, kuralların veritabanı olmadan test edilebilmesini
   sağlar.
4. **Mevzuat dayanağı yazılır.** Bir kural ekliyorsanız hangi maddeye
   dayandığı kodda ve testte geçer (ör. `OKY md.58/2-d`). Dayanağı olmayan
   kural eklenmez.
   Metinler `docs/mevzuat/`tadır; atfa mevzuatın adı ya da kısaltması yazılır,
   hükümden birebir alıntısı `araclar/mevzuat/mevzuat_proje.py::DAYANAKLAR`a
   eklenir. Kilit `testler/test_mevzuat_atiflari.py`; denetim
   `mevzuat_atif.py --hepsi --uyari`. O klasördeki öbür dört dosya evrakmotoru
   kopyasıdır, burada değiştirilmez. HATA istisnayla susturulmaz, atıf düzeltilir.
5. **Gerçek kişi verisi depoya girmez.** Ayrıntı aşağıda.

## Katmanlar

```
cekirdek/   saf iş kuralları — veritabanı, dosya, arayüz görmez
veri/       şema göçleri, servis katmanı (veri/hizmet/ paketi; modül katmanları
            __init__.py'de yazılı), e-Okul rapor ayrıştırma
evrak/      .docx üretimi; belge düzeni koddan gelir, şablondan değil
arayuz/     Qt (PySide6) masaüstü arayüzü: sayfalar/ her adımın ekranı,
            bilesenler.py ortak tablo/form parçaları, tema.py + palet.py görünüm
            (karar 0016). Renk yalnız palet.py'de tanımlanır.
testler/    pytest; her kural olumsuz senaryosuyla birlikte test edilir
yapim/      paketleme: windows_paketi.py + Inno Setup betiği, deb_paketi.py (Pardus)
araclar/    tek seferlik yardımcı betikler (logo üretimi gibi)
```

Bağımlılık yönü tek yönlüdür: `arayuz → veri → cekirdek`. `evrak` yalnızca
`veri` ve `cekirdek`e bakar. Ters yönde içe aktarma eklemeyin.

## Dil ve biçim

- Arayüz, belge, kod yorumu, commit mesajı ve konuşma **Türkçedir**.
- **Tanımlayıcılar da Türkçedir**: `veri_klasoru`, `hedef_klasor`,
  `oturum_gorevleri`. Yeni kodda İngilizce ad kullanmayın; mevcut düzen budur.
- Tarih `gg.aa.yyyy`, saat dilimi `Europe/Istanbul`.
- Satır uzunluğu 100 sütun civarında tutulur.
- Modül ve kamuya açık işlevler docstring alır; docstring **ne yaptığını
  değil neden öyle yapıldığını** anlatır.

## Commit mesajı

Özet satırı Türkçe, emir kipi değil bildirme kipi ("… eklendi", "… düzeltildi").
Gövdede **gerekçe** yazılır: hangi seçenek neden elendi, hangi tuzağa
düşülmemesi gerekiyor. Bu deponun geçmişi böyle yazılmıştır, sürdürün.

`Co-Authored-By` satırı **eklenmez**. (28.08.2026 öncesindeki commit'lerde
vardır; geriye dönük temizlenmedi, geçmiş yeniden yazılmadı.)

## Sürüm

Sürüm numarası tek yerde durur: `cekirdek/surum.py` içindeki `SURUM`.
`pyproject.toml`, `SorumlulukSinavi.spec`, `yapim/sorumluluk_sinavi.iss` ve
arayüz bu değeri oradan okur. Ayrıntı ve tuzaklar için KURULUM.md →
"Sürüm yükseltmek".

Yayımdaki dosya adları programın güncelleme denetiminin sözleşmesidir:
`vX.Y.Z` etiketi, `SorumlulukSinavi-Kurulum-X.Y.Z.exe` ve üç paketi kapsayan
`SHA256SUMS-X.Y.Z.txt`. Değişirse kurulu programlar yeni sürümü bulur ama
indiremez (karar 0015).

## okulapp.org yayını (ortak yayın alanı)

Bu projenin sitedeki alanı, yan klon `../okulapp.org` içinde
`src/data/ss-release.json` (indirme kartı) ile `/sorumluluk-sinavi/**`
sayfalarıdır; o sayfalar projenin tek tanıtımıdır ve kaynağı bu depodaki
BENIOKU.md, KURULUM.md ve CHANGELOG.md'dir. Sürüm yükseltince
`ss-release.json` ve sitedeki proje kartının `badge` alanı da güncellenir;
yoksa site eski paketi göstermeye devam eder.

Siteye dokunmadan önce `../okulapp.org/CLAUDE.md` → **"Ortak çalışma
düzeni"** okunur ve uygulanır. Özet: sitede yalnız kendi alanına yaz ·
işe `git fetch` + güncel `origin/main` ile başla, eski tabandan açılmış
dal güncellenmeden merge edilmez · production yalnız `main` push'uyla
değişir (Cloudflare "Version command" = `npx wrangler versions upload`;
`deploy` yapılmaz).

## KVKK

Öğrenci, veli ve personel verisi depoya, GitHub'a, hata bildirimine ya da
herhangi bir dış hizmete **girmez**. Test ve örnek verisi uydurmadır; bu
depodaki alışkanlık "Uydurma Anadolu Lisesi", "Uydurma Matematikçi" gibi
açıkça sahte adlardır — gerçekçi görünen ad üretmeyin.

Siteye giden örnekler (ekran görüntüsü, örnek evrak) ise şablon dilinde
yazılır, "Uydurma" ön eki kullanılmaz (kullanıcı kararı, 03.10.2026): okul
"Örnek Anadolu Lisesi", imza yerleri ve öğrenciler "Adı SOYADI" /
"Adı Soyadı", öğretmenler "Matematik Öğretmeni 1" gibi görev adıyla.
Üreticileri `araclar/site_ornekleri.py` ve `araclar/site_ekranlari.py`.

`.gitignore` biçim bazlı çalışır: veri taşıyabilecek bütün uzantılar
(tablolar, belgeler, PDF, arşivler, JSON, **görseller**) baştan yoksayılır,
izlenmesi gereken birkaç dosya tek tek beyaz listeye alınır. Gerçek veriyle
denemek gerekiyorsa yoksayılan `/yerel/` klasörünü kullanın.

`.gitignore` tek başına yetmez: git izlenen dosyayı yoksaymaz, yani bir kez
`git add -f` ile giren dosya sonsuza dek push edilir. `testler/test_gizlilik.py`
bu yüzden izlenen dosyaların kendisini denetler. Beyaz listeyi genişletirken o
testteki listeleri de güncelleyin.

## Karar kayıtları

Mimari kararlar `kararlar/` altında numaralı dosyalarda tutulur. Bir
değişmezi ya da katman kuralını değiştiren bir iş yapıyorsanız önce oradaki
ilgili kaydı okuyun; kararı değiştiriyorsanız yeni kayıt yazın, eskisini
silmeyin — durumunu "değiştirildi" yapıp yeni kaydı gösterin.

## Komutlar

Ortam: Windows 11, PowerShell 5.1 (`&&` ve ternary yok), sanal ortam `.venv`.

```bash
.venv/Scripts/python -m pytest
```

```bash
.venv/Scripts/python -m PyInstaller SorumlulukSinavi.spec --noconfirm
```

```bash
iscc yapim/sorumluluk_sinavi.iss
```

Kurulum dosyası Inno Setup 6 ister (`winget install JRSoftware.InnoSetup`);
`iscc` PATH'te olmayabilir, `%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe`
altındadır. Yayımlanan Windows paketlerini GitHub Actions üretir
(`windows-paketi.yml`, `yapim/windows_paketi.py`); komutlar yerel deneme içindir.

Pardus paketi bu makinede üretilmez: `debian:12` kabında derlenir (yordam
KURULUM.md → "Pardus paketini üretmek"), GitHub Actions da aynı kabı kullanır.
Ubuntu koşucusunda derlemeyin — glibc geriye uyumlu değildir.

Testler GitHub Actions'ta da koşar (`.github/workflows/testler.yml`): Windows
3.11/3.12 ve Debian 12. Linux ayağı yalnız orada denendiği için `arayuz/` ya
da paketleme tarafında değişiklik yapınca iş akışının sonucuna bakın.

Arayüz testleri pytest-qt ile ekransız (`QT_QPA_PLATFORM=offscreen`) koşar;
`testler/conftest.py` bunu ve açılış güncelleme denetiminin kapalı olmasını
ayarlar, testler ağa çıkmaz. Qt sürümü `pyproject.toml`'da tam sabittir;
yükseltirken NOTICE ve yardım metnindeki sürüm de değişir
(`testler/test_lisans.py`, LGPL-3.0 koşulu).

Türkçe karakterli commit mesajlarını PowerShell'den geçirirken `git commit -F`
kullanın.

## Çalışma alışkanlığı

- Test yazmadan kural eklemeyin; her kuralın olumsuz senaryosu da test edilir.
- Paketi yeniden derlemeden önce testleri çalıştırın.
- Şema değişikliği göç dosyasıyla yapılır (`veri/gocler/NNN_*.sql`); mevcut
  göç dosyaları **değiştirilmez**, yenisi eklenir.
- Kullanıcının kurumunda çalışan bir uygulamadır: geriye dönük uyumluluk ve
  veritabanına dokunmama, hız ve zarafetten önce gelir.
