# Değişiklik günlüğü

Biçim [Keep a Changelog](https://keepachangelog.com/tr/1.1.0/) esaslıdır,
sürümleme [Semantic Versioning](https://semver.org/lang/tr/) uyarınca yapılır.
Tarihler `gg.aa.yyyy`.

Sürüm numarası `cekirdek/surum.py` içindedir; yeni sürüm çıkarırken önce
oradaki `SURUM` güncellenir, sonra buraya başlık açılır, sonra paket
derlenir.

> **Not.** Bu günlük geriye dönük, git geçmişinden yazıldı. Etiketlenen ilk
> sürüm `v0.4.0`'dır; öncesi etiketsiz dağıtıldı. `pyproject.toml` ilk
> commit'ten beri 0.2.0 diyordu ama o numarayla hiçbir paket dağıtılmadı;
> dağıtılan ilk paket 27.08.2026 tarihli 0.3.0'dır. Bu yüzden 0.3.0 öncesi
> tek başlık altında toplandı.

> **Dikkat — 0.4.0 iki kez derlendi.** 28.08.2026 sabahı yayımlanan 0.4.0
> paketi eski lacivert-turkuaz arayüzü taşıyordu. Aynı gün arayüz paleti ve
> logo değiştirildi ve paket **aynı numarayla** yeniden derlenip yayımlanan
> dosyaların üzerine yazıldı. Ayırt etmek için SHA-256 özetine bakın:
>
> | Derleme | Kurulum dosyası SHA-256 (ilk 16) |
> |---|---|
> | İlk (sabah, turkuaz) | `ea635b65bd539ca5` |
> | Geçerli (bordo) | `9da05566062a3853` |
>
> Aynı sorun 0.3.0'da da yaşandı: 27.08.2026 tarihli asıl 0.3.0 ile
> 28.08.2026'da yeniden derlenen 0.3.0 farklıdır. Elinizde 0.3.0 varsa
> ayırt etmeye uğraşmayın, 0.4.0 ile değiştirin.

## [Yayımlanmamış]

### Değişti
- Gözcü sayısı: sınav birden çok salonda yapılıyorsa ya da öğrenci otuzu
  aşıyorsa her salonun gözcüsüne ek olarak bütün salonlar için bir gözcü daha
  görevlendirilir (OKY md.58/2-a ve 2-b; iki salonda 3, üç salonda 4). Önceki
  sürüm salon başına bir gözcü sayıyordu. Eski taslaklar kesinleştirilmeden önce
  yeniden üretilmelidir; kesinleşmiş planların evrakı alınmaya devam eder.
  Ayrıntı: `kararlar/0017`.
- Tatil günlerinin türü seçilir: resmî tatil ya da idari izin. Cuma günü biten
  resmî tatili izleyen cumartesi, hafta sonu sınavı açık olsa da kendiliğinden
  kapanır (2429 sayılı Kanun md.2, (D) bendi). Önceki kayıtlardan açıklamasında "idari"
  geçenler idari izin, ötekiler resmî tatil sayılır; türler Kurum Ayarları'ndaki
  listede görünür. Veritabanı şeması 10'a yükselir, öncesinde yedek alınır.

### Eklendi
- Geliştirme: mevzuat metinleri `docs/mevzuat/` altına alındı; ekrandaki,
  evraktaki ve belgelerdeki her atıf bu metinlere karşı testle denetleniyor.

### Düzeltildi
- Plan ekranındaki kural denetimi tablosunda fareyle bir satırın üzerine
  gelince hata oluşuyor, açıklama ve mevzuat dayanağı görünmüyordu.
- Günlük dosyası (`uygulama.log`) sınırsız büyüyordu; artık 1 MiB'ta yenisine
  geçilir ve son üç eski dosya saklanır.
- Sürükle-bırakta engelin öğrenci, öğretmen ya da salon çakışması olduğu uyarı
  cümlesindeki sözcüklerden çıkarılıyordu; artık kuralın kendisi bildirir.
  Ekranda görünen değişmez.
- e-Okul sorumluluk raporunda sütunlar sabit konumdan okunuyor, başlıklar
  denetlenmiyordu: sütun düzeni değişmiş bir dosyada başka bir alan öğrenci adı
  diye alınabilirdi. Artık beklenen başlık yerinde değilse içe aktarma başlığın
  adını yazarak durur; başlığı yalnız boş olan sütun için önizleme uyarır.
- Numara, ad, sınıf ya da ders bilgisi eksik satırlar sessizce atlanıyordu.
  Önizleme artık kaç satırın alınmadığını ve dosyadaki sırasını yazar.
- Adı boş gelen öğrenciye önceki öğrencinin adı yazılabiliyordu; bu satır artık
  alınmaz ve bildirilir.
- Yardım ekranında dinleme ve konuşma becerilerinin dayanağı ÖDY md.5/1-ı olarak
  düzeltildi (md.5/1-ğ yazıyordu), ÖDY'nin 14.11.2026 değişikliği eklendi,
  denetim izinin tuttuğu bilgiler tam yazıldı.
- Yardım ekranında OKY'nin son değişikliği RG 03.07.2026/33299 olarak düzeltildi
  (22.02.2025/32821 yazıyordu; sorumluluk sınavı hükümleri değişmedi). OKY
  md.58/2-b ve md.58/2-d'den yapılan alıntılar hükmün metniyle birebir aynı
  oldu; adı yazılmadan anılan maddelere mevzuatın adı eklendi.
- Başvuru duyurusu son günden sonraki başvuru için "okul müdürünün onayıyla
  değerlendirilir" diyordu; OKY md.58/2-d'ye uygun olarak "plana dâhil edilir"
  yapıldı. Programın geç başvuruda istediği müdür onay numarası sürüyor.
- Uygulamalı sınavın süresini yalnız zümrenin belirlediği yazıyordu; yardım,
  kural listesi, plan ekranı ve sınav programı evrakına okul müdürünün onayı
  eklendi (OKY md.45/1-f). Program bu onayı sormaz, yalnız hatırlatır.
- Ortak öğrencisi olan düzeylerin birleştirilmemesi mevzuat hükmü gibi
  yazılmıştı; yardımda ve kural listesinde okul kararı olduğu belirtildi (OKY
  md.58/2-c yalnız o öğrencinin ayrı ayrı sınava alınmasını ister). Planlama
  değişmedi.
- KURULUM.md'deki "denemeyi ayrı bir klasörde yapmak" komutu PowerShell'de
  etkisizdi ve hata da vermiyordu; deneme gerçek veride açılırdı. Komut
  düzeltildi. BENIOKU, KURULUM ve PLAN'daki eskimiş bilgiler güncellendi.

## [0.9.0] — 24.12.2026

Projenin genel denetiminde bulunan planlama, rapor aktarımı ve salon
hatalarını gideren sürüm. Şema değişmedi; veritabanına dokunulmaz.
Kesinleşmiş planlar olduğu gibi kalır; taslağı yeniden üretince salon ve
görevli dağılımı değişebilir.

### Düzeltildi
- 0.8.5 notu ve KURULUM.md, bazı yükseltmelerde Ayarlar → Uygulamalar
  kaydının eski sürümde kaldığını söylüyordu; bu yanlıştı. Kayıt her
  yükseltmede doğru yazılıyor. Eski sürüm, kaydı okuyan geliştirme aracının
  yalıtılmış kayıt görünümünde görünüyordu; kullanıcının Denetim Masası'nda
  ve Gezgin bağlamından okunan kayıtta sürüm doğruydu. Notlar düzeltildi.
- Kapasiteleri farklı salonlarda, aynı saate konan sınavlardan biri
  öğrencisini almayan salona düşebiliyordu (ör. 25 öğrenci 20 kişilik salona)
  ve uyarı çıkmıyordu; planlayıcı yalnız salon sayısına bakıyordu. Artık o
  saatteki bütün sınavların salonlara gerçekten sığdığı denetlenir. Eski bir
  taslakta ya da sonradan küçültülen salonda aşım varsa SP-03 uyarısı çıkar.
- Aynı saatteki iki sınav aynı branştan öğretmen istediğinde ilk sınav iki
  alan öğretmenini de alıyor, plan "öğretmen bulunamadı" diye
  üretilemiyordu. Artık her sınava en az bir alan öğretmeni kalacak biçimde
  dağıtılır (OKY md.58/2-a); gerekçe "okulda" değil "aynı saatte" ikinci alan
  öğretmeni bulunmadığını yazar.
- Soyadı değişen öğretmen e-Okul raporu yeniden aktarılırken veritabanı
  hatası veriyordu. Artık kurum sicil numarasından tanınır, adı güncellenir;
  görev geçmişi ve müsaitlik kayıtları aynı kişide kalır.
- Elle eklenen kişi, ekran aksini söylediği hâlde, sonraki rapor
  aktarımında pasife alınıyordu. Rapora girene kadar aktif kalır.
- Kesinleşmiş planda alan öğretmeninin yerine başka branştan biri
  seçildiğinde girilen gerekçe yok sayılıp değişiklik reddediliyordu.
- Salon ve öğretmen silme, yerine yenisi kaydedilmiş ve bir daha açılamayan
  taslakları da "kullanılıyor" sayıyordu.
- Silindikten sonra raporla geri gelen kişi elle eklenmek istenince
  veritabanı hatası çıkıyordu; artık "zaten kayıtlı" denir.
- Bozuk, parolalı ya da aslında web sayfası olan Excel dosyasında
  "Beklenmeyen hata" yerine ne yapılacağı yazar. İçi .xlsx olan .xls dosyası
  ve Türkçe Excel'in noktalı virgüllü CSV'si okunur.
- Aynı adlı iki öğretmende ileti sicil numarası istiyordu, oysa numara olsa
  da aktarım duruyordu; ileti artık işe yarayan çözümü söyler.

### Eklendi
- Salonlar ekranında **Pasife al / Etkinleştir**: kesinleşmiş planda
  kullanılan salon silinemez, ama artık yeni planlardan çıkarılabilir.
- Öğretmen raporunun önizlemesi, adı değişecek ve pasifken yeniden
  etkinleşecek kişileri adıyla gösterir.

### Değişti
- Windows paketleri geliştiricinin bilgisayarı yerine GitHub Actions'ta
  derlenir; her paket temiz bir Windows'a kurulup, önceki sürümün üzerine
  yükseltilip açılarak denenir. Dosya adları ve kurulum biçimi aynıdır.

## [0.8.5] — 04.10.2026

Günlük gizliliğini düzelten ve kurulum günlüğü ekleyen yama sürümü. Şema
değişmedi; veritabanına dokunulmaz.

### Düzeltildi
- Öğretmen ya da salon silinemediğinde hata başlığına adı konuyor ve başlık
  günlüğe (`uygulama.log`) yazılıyordu; günlüğe öğretmen adı girebiliyordu.
  Program sorun bildiriminde bu dosyayı geliştiriciye göndermeyi önerip kişisel
  veri içermediğini söylüyor (KVKK). Başlık artık sabit; ad yalnız ekrandaki
  iletide görünür. Bir test, sayfaların hata başlığına ad konmamasını koruyor.

### Değişti
- Windows kurulumu her çalıştığında `%TEMP%` altına günlük bırakır ("Setup
  Log …"); kurulumda bir sorun olursa nedeni oradan görülür.

## [0.8.4] — 04.10.2026

Gerçek bir okul verisinin geçici kopyasında ekransız yapılan turda bulunan
kusurları gideren yama sürümü. Şema değişmedi; veritabanına dokunulmaz.

### Düzeltildi
- Hafta sonuna sürüklenen kart her zaman geri alınıyordu: hafta sonu oturumu
  gerekçe ister (SP-05, OKY md.58/2-ç) ama elle taşımada gerekçe girilecek yer
  yoktu. Artık hafta sonuna bırakılan kart için gerekçe sorulur; önerilen
  metin değiştirilebilir, vazgeçilirse taşıma yapılmaz. Geri alma gerekçeyi
  de geri alır.
- Taşınan oturum salonunu yanında götürüyordu; hedef saatte o salon doluysa
  başka salon boş olsa da taşıma geri alınıyordu. Oturum artık aynı sayıda
  boş salona geçer (salon başına bir gözcü kuralı bozulmaz) ve bildirim bunu
  söyler. Turda aynı saatte başka güne 330 taşıma denemesinden yapılabilenler
  21'den 97'ye çıktı; kalan retler gerçek öğrenci ya da öğretmen çakışması.
- Plan, bir öğrencinin yükü günde üç sınavla (ÖDY md.5/1-k) bile pencereye
  sığmadığı için üretilemediğinde ileti "günlük oturum saati ekleyin" de
  diyordu; bu sınırı oturum saati değiştirmez. İleti artık en az kaç gün
  gerektiğini yazar ve öneriyi bağlayan sınıra göre verir.

## [0.8.3] — 04.10.2026

0.8.2'nin gerçek bir makinede programın kendi güncelleme düğmeleriyle
kurulduğu denemede görülen kusurları gideren yama sürümü. Şema değişmedi;
veritabanına dokunulmaz.

### Değişti
- İndirme sürerken Hakkında sayfasındaki bekleme örtüsü inen ve toplam
  boyutu gösterir ("6,0 MB / 24,0 MB"), çubuk dolar. Önceden yalnız dönen bir
  çubuk vardı; yavaş okul ağında program takıldı sanılabiliyordu.
- Program açılırken güncelleme önbelleğindeki
  (`%LOCALAPPDATA%\SorumlulukSinavi\guncelleme`) kurulu sürümden yeni
  olmayan kurulum dosyalarını ve yarım kalmış indirmeleri siler. Kurulumdan
  sonra işe yaramayan dosya her güncellemede ~25 MB birikiyordu. Ağa çıkmaz;
  güncelleme denetimi kapalıyken de yapılır.

### Düzeltildi
- Kurulum sihirbazının lisans sayfası LICENSE'ı Markdown kaynağı olarak
  gösteriyordu (`#`, `##`, bağlantı ve vurgu işaretleri). Artık aynı metnin
  düz hâli gösterilir; lisansın sözcükleri değişmedi.
- 0.6.0'dan önceki bir sürümden yükseltilen makinelerde Başlat menüsünde iki
  kaldırma kısayolu kalıyordu: eski sihirbazın kurduğu İngilizce "Uninstall
  Sorumluluk Sınavı" ve Türkçe "Sorumluluk Sınavı uygulamasını kaldır".
  Kurulum eskisini siler.

## [0.8.2] — 04.10.2026

0.8.1'deki bir görünüm kusurunu düzelten yama sürümü. Şema değişmedi;
veritabanına dokunulmaz.

### Düzeltildi
- Plan sayfasının sağ paneli 0.8.1'de her şey sığarken de (1440×900'de
  sekiz satırlık görevli listesiyle) kaydırma çubuğu gösteriyordu; kural
  tablosunun tercih edilen boyu paneli şişiriyordu. Tablo artık kalan yeri
  doldurur, yer yoksa üç satıra iner; panel ancak o da sığmazsa kayar.

## [0.8.1] — 04.10.2026

0.8.0'ın arayüz kusurlarını düzelten sürüm. Şema değişmedi; veritabanına
dokunulmaz. 0.8.0'ın güncelleme denetiminin haber verdiği ilk sürümdür.

### Düzeltildi
- Kısa ekranda (1366×768, Full HD %150 ölçek) plan takviminde aynı saatteki
  iki sınavın kartları üst üste biniyordu; takvim artık sıkışmak yerine
  kayar. Plan sayfasının sağ paneli (seçili sınavın görevlileri, kural
  denetimi) kırpılmak yerine kayar.
- Dar ekranda tabloların son sütunları ancak yatay kaydırmayla görünüyordu
  (öğretmen listesinde görev sayısı, ders sayfasında kayıt sayısı, teslim
  çizelgesinde durum). Sabit sütunlar artık orantılı daralır; elle
  boyutlandırılan sütuna dokunulmaz.
- Toplu işlemde hata çıkınca hata gösterildikten sonra yine de başarı
  bildirimi geliyordu (ör. teslim eden ile alan aynı kişi seçilince "N evrak
  teslim alındı"). Artık işlem durur; çoklu seçimde hatadan önce kaç satırın
  işlendiği iletide yazılır. Teslimi geri alma, toplu "başvurmadı" kararı,
  öğretmen durumu ve başvuru işaretinin geri alınması da aynı biçimde.
- Güncelleme panelinin iki iletisinde teknik terim vardı ("GitHub", "SHA-256");
  sade dille yazıldı.

## [0.8.0] — 04.10.2026

Arayüz baştan yazıldı (Tkinter → Qt) ve yeni sürüm denetimi eklendi. Şema
değişmedi; veritabanına dokunulmaz. 0.7.0'dan yükseltirken güncelleme elle
yapılır; bu sürümden sonrakileri program kendisi haber verir.

### Eklendi
- **Yeni sürüm denetimi** (karar 0015). Program açılışta yayımlanan son
  sürümün numarasını sorar, yeni sürüm varsa pencerenin üstünde şerit
  gösterir. Windows'ta Hakkında sayfasından kurulum dosyası indirilir ve
  yayımlanan SHA-256 özetiyle doğrulanır; kurulumu kullanıcı başlatır.
  Pardus'ta indirme sayfasına yönlendirilir. İstek veri taşımaz; Hakkında
  sayfasından ya da `SORUMLULUK_GUNCELLEME_DENETIMI=0` ile kapatılır. Ağ kodu
  tek modüldedir, başka modülün ağa çıkmasını bir test engeller.
- **Başvuru ekranında hızlı işaretleme.** Öğrenci ad, numara ya da şubeyle
  aranır (Türkçe karakter yazmak gerekmez); şube, "yalnız 12. sınıflar",
  "yalnız işaretliler" ve "önceki yıldan kalan işaretler" süzgeçleri vardır.
  Beklemeli/devamsız kutucuğu tablonun içindedir ve tıklayınca hemen
  kaydedilir, bildirimden geri alınır. Birden çok öğrenci seçilip toplu
  işaretlenir; e-Okul'dan kopyalanan okul numaraları yapıştırılarak da
  işaretlenir (önce hangi numaranın kime denk geldiği, bulunamayanlar ve iki
  şubede geçenler gösterilir). Başvuru kararları "Kaydet ve sonrakine geç"
  ile sırayla girilir.
- Kısayollar: Ctrl+1 … Ctrl+0 adımlar, Ctrl+F arama, Ctrl+S kaydet, plan
  ekranında Ctrl+Z / Ctrl+Y, F1 yardım.

### Değişti
- **Arayüz Qt for Python (PySide6) ile yeniden yazıldı** (karar 0016):
  bütün ekranlar ve pencereler. Tablolar Türkçe alfabeye göre sıralanır ve
  Türkçe karakterden bağımsız aranır; seçim yenilemede korunur. Plan üretimi
  ve evrak üretimi arka planda yürür, pencere donmaz. Başarılı işlemler
  kendiliğinden kapanan bildirimle, uzun işler bekleme örtüsüyle gösterilir.
  Pencere boyu ve konumu hatırlanır; 1366×768 ekranlarda pencere büyütülmüş
  açılır. Yardım sayfasında arama yalnız eşleşen bölümleri gösterir.
- Qt'nin sağ tık menüsü, takvim ve standart düğmeleri Türkçedir.
- "Lisans" adımının adı "Hakkında" oldu; sürüm, güncelleme denetimi ve
  lisans bilgisi buradadır. Qt'nin LGPL-3.0 bildirimi ve lisans metinleri
  (`LICENSES/`) pakete eklendi.
- Pardus paketi Qt'nin X11 eklentisini taşır. Sistemden yalnız her
  masaüstünde kurulu olan `libgl1`, `libegl1`, `libxcb1` ve `libfontconfig1`
  istenir; derleme, paketin bunların dışında bir sistem kitaplığına
  bağlanmasına izin vermez. Paket artık temiz bir Debian 12'ye kurulup
  açılarak denenir.
- Paketler büyüdü: Windows kurulum dosyası ~25 MB (önce ~15 MB), Pardus
  paketi ~39 MB (önce ~16 MB; kurulu hâli ~135 MB). Qt'nin kullanılmayan
  çevirileri, ağ modülü ve gömülü sistem eklentileri pakete girmez.
- Windows kurulumu yükseltmede eski sürümün `_internal` klasörünü önce
  siler; artık kullanılmayan dosyalar (ör. Tcl/Tk) geride kalmaz.

### Düzeltildi
- Beklenmeyen bir hata artık ekranda gösterilir. Paketlenmiş programda
  konsol olmadığı için önceden (Tk sürümünde de) sessizce kayboluyordu.
  Günlüğe yalnız hata türü ve çağrı yığını yazılır; ileti öğrenci adı
  taşıyabileceği için yazılmaz.

## [0.7.0] — 03.10.2026

PLAN.md'deki bilinen borçların kapatılması. Şema göçü 009 (kullanılmayan bir
tablo ve görünüm kaldırılır); göç öncesi yedek kendiliğinden alınır.

### Eklendi
- Sorumluluk raporu önizlemesi, programın okumadığı sütun başlıklarını
  gösterir. Raporda nakil/geçiş kaynağını gösteren bir sütun olup olmadığı
  (SG-05) ilk gerçek aktarımda görülsün diye; yalnız başlık adı gösterilir.
- İki aşamalı derste yazılı ve uygulama komisyon üyeliklerinin görev
  sayacında ayrı sayılmasının dayanağı yazıldı: OKY md.58/2-e (ayrı
  komisyon) ve yabancı dil için 7. ve 8. Dönem Toplu Sözleşme eğitim hizmet
  kolu md.17 ("yazılı ve sözlü sınav komisyon üyelikleri ayrı ayrı
  değerlendirilir"). Hükmün "sözlü" dediği aşamanın bugünkü uygulama sınavı
  sayılması yardım metninde programın yorumu olarak belirtilir. Sayım
  değişmedi; yardım metni, görev sayacı raporunun notu ve EK-05 dayanağı
  güncellendi.

### Düzeltildi
- **Onaylı belge değişince uyarı.** Belge sürümleri hiçbir zaman "onaylı"
  işaretlenmediği için onaylı bir belgenin sonradan değiştiğini kaydeden
  değişiklik föyü hiç oluşmuyordu. Artık kesinleşmiş plandan üretilen belge
  onaylı sürüm sayılır. Kesin planda örneğin görevli değişikliğinden sonra
  evrak yeniden üretilince değişen belgeler için föy kaydedilir ve evrak
  ekranı imzalanmış eski çıktıların yerine yeni sürümün imzaya sunulmasını
  söyler.
- Belgelerin dosya özellikleri python-docx şablonundan kalıyordu (yazar
  "python-docx", oluşturma 2013, program "Microsoft Macintosh Word"). Artık
  yazar ve program uygulamanın adı ve sürümü, başlık belgenin adı, tarih
  üretim zamanıdır; kişi adı yazılmaz.
- **Uzun uygulama sınavı sonraki saatle çakışıyordu.** Planlayıcı her
  oturuma tek oturum saati ayırıyordu; süresi bir sonraki saate taşan
  uygulama sınavının (ör. 60 dakika arayla dizilmiş saatlerde 90 dakika)
  sürdüğü saate aynı öğrencinin başka sınavı, aynı görevli ya da aynı salon
  verilebiliyordu. Doğrulayıcı da yalnız başlangıç saatlerini karşılaştırdığı
  için bunu görmüyordu. Artık uygulama sürdüğü bütün saatleri tutar, çakışma
  denetimi sürelere bakar ("MATEMATİK başlarken İNGİLİZCE (09:00–10:30)
  sürüyor"), görevli değiştirme penceresi o sırada başka sınavda olanı aday
  göstermez ve takvim kartında bitiş saati yazar. Varsayılan 40 dakikalık
  sürede program eskisiyle aynı planı üretir.

### Değiştirildi
- Servis katmanı (`veri/hizmet.py`, ~2 400 satır) konu modüllerine bölündü
  (`veri/hizmet/` paketi). Davranış değişmedi.

### Kaldırıldı
- Hiç kullanılmayan `kural_karari` tablosu ve görevleri taslak planlarla
  birlikte sayan `v_gorev_sayaci` görünümü (şema göçü
  `009_olu_sema.sql`; göç öncesi yedek kendiliğinden alınır).

## [0.6.2] — 03.10.2026

### Eklendi
- Site görselleri için iki yardımcı betik: `araclar/site_ornekleri.py`
  (örnek okul, belgeler ve PDF önizlemeleri) ve
  `araclar/site_ekranlari.py` (Debian 12 kabında sanal ekrandan ekran
  görüntüleri). Yayım sonrası indirme alanı ve site adımları KURULUM.md'ye
  yazıldı.

### Düzeltildi
- Plan dışı bırakılanlar tutanağı, karar bekleyen öğrenci olmasa da
  "Karar bekliyor durumundaki öğrenciler için henüz başvuru kararı
  girilmemiştir…" cümlesini basıyordu; kesinleşmiş bir dönemin tutanağı
  olmayan bir eksikten söz ediyordu. Cümle artık yalnız karar bekleyen varsa
  ve kaç öğrenci olduğunu söyleyerek yazılır. Plan dışı kimse yoksa
  "Toplam 0 öğrenci…" cümlesi de basılmaz.

## [0.6.1] — 03.10.2026

### Düzeltildi
- Kesinleşmiş sınavın takvim kartındaki kilit işareti bir emojiydi
  (U+1F512). Tk Linux'ta renkli emoji çizemiyor, varsayılan DejaVu yazı
  tipinde de bu karakter yok; kart Pardus'un tabanı olan Debian 12'de ders
  adının yanında boş bir kareyle görünüyordu. İşaret ✓ oldu; kesin kartın
  rengi değişmedi. Arayüz ve evrak kaynaklarında emoji kalmadığını bir test
  denetler.

## [0.6.0] — 03.10.2026

03.10.2026 tarihli ayrıntılı gözden geçirmenin (mevzuat, mimari, arayüz,
evrak) sonucu. Mevzuat atıfları resmî metinlerden yeniden doğrulandı.

**Yükseltme:** veritabanı ilk açılışta şema 8'e göç eder
(`008_takvim_musaitlik_tek_ders.sql`); göçten önce yedeği kendiliğinden
alınır. Kesinleşmiş eski planlar olduğu gibi açılır. Yükseltmeden sonra
Kurum Ayarları'na o yılın tatil günlerini girin.

### Eklendi
- **Tatil ve idari izin günleri** (SP-08): Kurum Ayarları'ndan girilir. Plan
  bu günlere sınav koymaz; başvurudaki 5 iş günü (OKY md.58/2-d) ve evrak
  teslim süresi bu günleri iş günü saymaz. Eski sürüm tatil listesini hiç
  kullanmıyordu.
- **Öğretmen müsaitliği** (SP-09, OKY md.58/2-ç "dersleri aksatmayacak
  şekilde"): haftalık dolu saatler ve tarih aralıklı izin/görev. Planlayıcı
  bu saatlere görev vermez; elle verilen görev engel görünür.
- **Görevliyi elle değiştirme**: sınav kartına tıklayınca görevliler görünür;
  uygun adaylar gerekçeleriyle listelenir. Taslakta geri alınabilir;
  kesinleşmiş planda müdür onay numarası ve gerekçeyle kaydedilir ve
  görevlendirme çizelgesinde listelenir. İki aşamalı derste değişiklik eş
  oturuma da uygulanır (OKY md.58/2-e).
- **Tek ders sınavı (OKY md.58/6)**: olağan plandaki 12. sınıf öğrencilerinden
  tek dersi seçilen için takip eden haftaya ayrı plan. Gerekçe:
  [kararlar/0010](kararlar/0010-tek-ders-sinavi-kapsamda.md).
- **Kişi bazlı görev çizelgesi**: her görevlinin kendi görev dökümü ve
  tebellüğ imzası.
- Gözcü–salon eşleşmesi: hangi gözcünün hangi salonda olduğu kaydedilir ve
  evrakta yazılır; ilan çizelgesinde öğrencinin kendi salonu görünür.
- Uygulama sınavı süresi ayrı girilir (OKY md.45/1-f: zümre belirler).
- **Yedek al** düğmesi (Kurum Ayarları).
- Yardım sayfasına kısaltmalar ve dayanaklar, tek ders sınavı ve evrak biçimi
  bölümleri.

### Değiştirildi
- **Planlama motoru**: kısıt yayılımlı arama (en dar alanlı birim önce, ileri
  denetim); bütçe süreyle değil düğümle. Eski arama gerçekçi ölçekte uydurma
  okullarda on dakikada bile plan bulamıyordu; aynı girdi yavaş makinede farklı
  plan üretebiliyordu. Gerekçe:
  [kararlar/0012](kararlar/0012-planlayici-kisit-yayilimli-arama.md).
- **Günlük sınav sınırı (ÖDY md.5/1-k)**: kısa takvim korunur ama ikiyi aşan
  gün uyarı, üçü aşan gün engeldir; kişisel sınır en çok üçe yükseltilir,
  ekrandaki sınır 1–3. Eski sürüm sınırı tavansız yükseltiyor ve uyarı
  vermiyordu. Gerekçe: [kararlar/0014](kararlar/0014-gunluk-sinav-siniri.md).
- **İki aşamalı dersler**: uygulama oturumu plan ekranında tek başına başka
  güne taşınabilir (OKY md.58/2-e son cümle, RG 22.02.2025); yazılı taşınınca
  uygulama saat farkıyla gelir.
- **SP-10** yalnız yazılı oturumu denetler; uygulamalı sınavın süresini zümre
  belirler.
- **EK-05 ücret sınırı**: toplu sözleşme askısı öğretim yılına değil görev
  tarihine bağlandı (01.01.2024 – 31.12.2027); yıllık sayaç tek planı değil
  yılın bütün geçerli planlarını sayar. Dayanak iki toplu sözleşmenin eğitim
  hizmet kolu md.4'üdür: 7. Dönem (RG 03.09.2023/32298) ve 8. Dönem
  (RG 27.08.2025/32999). Gerekçe:
  [kararlar/0013](kararlar/0013-ucret-siniri-askisi-tarihe-bagli.md).
- **Evrak Resmî Yazışma Yönetmeliği biçiminde**: "T.C. / … KAYMAKAMLIĞI /
  Okul Müdürlüğü" başlığı, Times New Roman, 1,5 cm kenar, siyah-beyaz;
  imza bloğunda düzenleyenin adı ve unvanı, OLUR tarih satırı ve "Okul
  Müdürü". Gerekçe: [kararlar/0011](kararlar/0011-evrak-resmi-yazisma-bicimi.md).
- Tarihler arayüzde gg.aa.yyyy yazılır (eski YYYY-AA-GG de kabul edilir).
- Ekranlar dönemi bugüne göre seçerek açılır; evrak ekranı başlamış son dönemle.
- Başvuru işaretinin konduğu öğretim yılı tutulur; önceki yıldan kalan
  işaretler gözden geçirilmek üzere bildirilir.
- Kurulum sihirbazı Türkçe (`Turkish.isl`).
- İki aşamalı ders önerisi Almanca, Fransızca vb. yabancı dilleri de tanır.
- İş akışları yalnız belge değiştiren itmelerde koşmuyor (`paths-ignore`:
  `**.md`, `LICENSE`, `NOTICE`). Pardus paketinin yayıma eklenmesi artık
  etiket itmesine değil **yayımın açılmasına** (`release: published`) bağlı;
  süzgeç `push` olayına takılı olduğu için etiket itmesi sessizce atlanırdı.

### Düzeltildi
- Kesinleşmiş planın üstüne aynı dönem için yeni taslak kaydedilebiliyordu;
  ekran ve evrak taslağı gösteriyor, görev sayaçları iki planı birden
  sayıyordu.
- Yeni plan üretilirken aynı dönemin eski planı "önceki dönem" sayılıyor,
  görev dengesi bozuluyordu.
- Plan seçimi öğretim yılına bakmıyordu: yeni yılda Eylül ekranı geçen yılın
  planını açıyor, yeni plan geçen yılın taslağını siliyordu.
- Plan ekranında dönem değiştirilince o dönemin planı yüklenmiyordu;
  "kesinleştir" ekranda kalan başka dönemin planını kesinleştirebiliyordu.
- Kaydedilmemiş plan başka sayfaya gidip dönünce kayboluyordu.
- Başvuru ekranında seçili öğrencinin işaretleri kutulara gelmiyordu;
  "İşaretlemeyi kaydet" öbür bayrağı sessizce silebiliyor, öğrenci başvurusuz
  plana giriyordu. Durum kutusu "basvurdu/basvurmadi" kodlarını gösteriyordu.
- Öğrenciler salonlara kapasiteye bakılmadan sırayla dağıtılıyordu.
- Takvimde bir hücreye üçten fazla oturum düşünce fazlası çizilmiyordu.
- Ders/branş ekranı "yabancı dil" bayrağını iki aşamalı kutusundan
  kopyalıyordu.
- Dayanak metinleri: salon ekranındaki "en çok 30 öğrenci — OKY md.58/2-b"
  (30 okul kararıdır), SP-05 gerekçe şartı (okul uygulamasıdır), EK-03
  (OKY md.58/2-a + Karar md.12/2-b), diploma tarihi atfı (OKY md.69/2-b,
  md.43 değil), SG-05 (nakil kaynağı okunmuyor) düzeltildi.

### Kaldırıldı
- Kullanılmayan PyYAML bağımlılığı.

## [0.5.0] — 29.08.2026

Windows tarafında işleyiş değişmedi; bu sürüm uygulamayı **Pardus'a** taşır
ve testleri geliştirme makinesinden çıkarıp GitHub'a alır.

### Eklendi
- **Pardus paketi.** Pardus 23 ve üzeri için `.deb` paketi üretiliyor
  (`yapim/deb_paketi.py`). Paket bütünleşiktir: Python, kitaplıklar ve Tcl/Tk
  içindedir, kurulum internet istemez. Gerekçe:
  [kararlar/0009](kararlar/0009-pardus-paketi-pyinstaller-ile.md).
- **GitHub Actions.** Testler artık her itmede Windows (Python 3.11, 3.12) ve
  Debian 12 kabında da koşuyor; Pardus paketi orada üretilip kuruluyor ve
  açılıp açılmadığı deneniyor. Sürüm etiketi itildiğinde paket yayıma
  kendiliğinden ekleniyor.

### Değiştirildi
- `SorumlulukSinavi.spec` iki platformu birden üretiyor: Windows'a özgü sürüm
  kaynağı ve `.ico` simge koşula bağlandı, ikinci bir spec dosyası tutulmadı.

### Düzeltildi
- Arayüz testleri kararsızdı: ekran olduğu hâlde her koşuda rastgele bir test
  "Tkinter ekranı yok" diyerek atlanıyordu. Fikstür artık oturum başına tek
  bir Tk kökü kurup her teste bir `Toplevel` veriyor; atlama da yalnızca
  gerçekten ekransız ortamda yapılıyor, başka her Tk hatası testi kırıyor.

## [0.4.0] — 28.08.2026

### Değiştirildi (paket aynı numarayla yeniden yayımlandı)
- Arayüz paleti okulapp.org'un Sorumluluk Sınavı bölümüyle aynı kümeye
  (`ss`: bordo + sıcak kum) çevrildi. Renkler `arayuz/palet.py`'de tek yerde;
  önce iki ayrı sözlükte ve yirmiye yakın doğrudan yazılmış kodda dağınıktı.
- Logo da aynı paletten üretiliyor; dış kare bordo, başlık şeridi sıcak kum.

### Eklendi
- **Başvuru kapısı** (OKY md.58/2-d): okuldan mezun olamayan 12. sınıf
  öğrencileri ile devamsızlık tebligatı yapıldığı hâlde okula veya sınavlara
  katılımı sağlanamayan öğrenciler otomatik plana alınmıyor; yazılı
  başvuruları hâlinde dâhil ediliyor. Başvuru duyurusu ve plan dışı tutanağı
  belgeleri eklendi. Göç `007_basvuru_kapisi.sql`.
- Sürümü tek kaynakta tutan `cekirdek/surum.py`; `pyproject.toml`,
  `SorumlulukSinavi.spec`, Inno Setup betiği ve arayüz bu değeri okuyor.
- Üretilen `SorumlulukSinavi.exe` dosyasına Windows sürüm kaynağı gömülüyor;
  dosya özelliklerinin "Ayrıntılar" sekmesi artık dolu.
- Depoya gerçek kişi verisi girmesini engelleyen testler
  (`testler/test_gizlilik.py`): izlenen dosyaların uzantısı, kimlik ve
  telefon numarası kalıpları ve yoksayma kuralına takılan izlenen dosya
  denetleniyor.
- Proje düzeni: `CLAUDE.md`, bu günlük, `kararlar/` karar kayıtları,
  `PLAN.md`.

### Değiştirildi
- `.gitignore` biçim bazlı KVKK korumasına çevrildi: PDF, ODS/ODT, PPTX,
  RTF, arşivler, JSON dışa aktarımlar, `.env`, düzenleyici klasörleri ve
  **görseller** yoksayılıyor; izlenmesi gereken üç logo beyaz listede.
- Gerçek veriyle denemek için yoksayılan `/yerel/`, kuruma özel şablonlar
  için `/sablonlar/ozel/` ayrıldı.

### Düzeltildi
- `pyproject.toml` sürümü 0.2.0'da kalmıştı; arayüz ve kurulum betiği 0.3.0
  gösteriyordu. Önce değerler eşitlendi, sonra kaymanın kendisi ortadan
  kaldırıldı.

## [0.3.0] — 27.08.2026

Dağıtılan ilk paket.

### Eklendi
- Windows kurulum dosyası (Inno Setup 6): kullanıcı başına kurulum, yönetici
  hakkı istemez; kaldırma ve yükseltme veritabanına dokunmaz.
- Lisans sayfası; `LICENSE` ve `NOTICE` pakete giriyor.
- Evrak teslim çizelgesi: sınav sonrası komisyondan geri alınan evrak
  izleniyor.
- Komisyon bazlı görevlendirme çizelgesi ve KVKK uyumlu ilan çıktıları.
- Personel yönetimi, görev havuzu, logo ve yardım sayfası.
- Servis katmanı ve Tkinter arayüzü; uygulama çalışır hâle geldi.
- Windows paketi (PyInstaller).

### Değiştirildi
- İlan belgelerinden imzalayan kişinin adı kaldırıldı; ilan çıktıları kişi
  adı yerine "Okul Müdürlüğü" yazıyor.
- Belge seti sadeleştirildi; evraktan logo kaldırıldı, dönem adları
  aylandırıldı.
- Kapsam dışı kalıntılar söküldü.

### Düzeltildi
- Önceki sürümün veritabanıyla şema çakışması: yeni şema ayrı klasörde
  (`…\SorumlulukSinavi\plan`) duruyor, eski dosyaya dokunulmuyor.
- Branş adındaki eğik çizgi ve kaydedilen planın yeniden doğrulanması.
- İlk kurulumda alınan yedek.

## 0.3.0 öncesi — 26.08.2026

Dağıtılmadı; çekirdek katmanların kurulduğu ilk üç commit.

### Eklendi
- Taban şema, veritabanı katmanı ve e-Okul rapor ayrıştırıcıları
  (OOK01001R1 personel, OOK12001R010 sorumluluk).
- Kural katmanı: 16 kural tek dosyada, her biri olumsuz senaryosuyla test
  edildi.
- Planlama motoru: yerleştirme ve görevlendirme birlikte çözülüyor.
