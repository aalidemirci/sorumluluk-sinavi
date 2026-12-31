# Sorumluluk Sınavı

Ortaöğretim kurumlarında sorumluluk sınavı planlaması ve görevlendirmesi için
çevrimdışı çalışan masaüstü uygulaması.

Uygulama öğrenci, veli ve personel verisini **hiçbir yere göndermez** ve
internet olmadan eksiksiz çalışır. e-Okul, MEBBİS, DYS veya başka bir resmî
sisteme bağlanmaz, kullanıcı adı ya da şifre istemez. Yalnız sizin dışa
aktardığınız dosyaları okur; ürettiği planın e-Okul'a girişi kullanıcı
tarafından elle yapılır. İnternete çıkan tek isteği yeni sürüm denetimidir;
veri taşımaz ve kapatılabilir (bkz. [Güncelleme](#güncelleme)).

Windows ve Pardus için ayrı paketler yayımlanır (`.exe` ve `.deb`); ikisinde
de Python kurulu olması gerekmez. Kurulum yordamı KURULUM.md'dedir.

## Ne yapar

1. e-Okul **OOK01001R1** personel raporunu içe aktarır; branş havuzu bu
   rapordan kurulur.
2. e-Okul **OOK12001R010** sorumluluk raporunu içe aktarır.
3. Beklemeli ve devamsız öğrencilerin başvurularını toplar; başvurusu olmayanı
   plandan çıkarır (OKY md.58/2-d). Öğrenci listede ad ya da numarayla
   aranıp tek tıkla, satırlar seçilip toplu olarak ya da e-Okul'dan
   kopyalanan okul numaralarıyla işaretlenir; her işaret hemen kaydedilir ve
   geri alınabilir.
4. Dersleri branşlara eşler; iki aşamalı dersleri işaretler.
5. Sınav planını üretir: oturumları günlere ve saatlere yerleştirir,
   komisyon ve gözcüleri görevlendirir. Tatil günlerine sınav koymaz,
   öğretmenin dersi, izni ya da başka görevi olan saatlere görev vermez.
6. Planı sürükle-bırakla ve görevli değişikliğiyle düzenletir, çakışmaları
   gösterir, müdür onayıyla kesinleştirir. Kesinleşmiş planda görevli ancak
   müdür onay numarasıyla değişir.
7. Tek dersten başarısız kalan son sınıf öğrencisinin takip eden haftadaki
   sınavını planlar (OKY md.58/6).
8. Sınav evrakını .docx olarak üretir ve sınav sonrası komisyondan geri
   alınan evrakı izler.

## Ne yapmaz

Sınav sonrası işlemler kapsam dışıdır: sonuç ve puan girişi (tek ders sınavı
dâhil), itiraz, telafi, diploma tarihi ve disiplin işlemleri **e-Okul'da**
yürütülür. Ek ders ücreti hesaplanmaz; uygulama yalnız Karar md.12/2-a'daki
12 komisyon / 15 gözcülük sınırı için görev sayacı tutar, tutar hesabı MYS'de
yapılır.

## Üretilen evrak

Belgeler şablon dosyasından değil koddan üretilir; sayfa düzeni tek yerde
tanımlıdır ve şablon ile kod birbirinden kopmaz. Dokuz belge vardır (ikisi başvuru kapısına aittir):

| Belge | İçerik |
|---|---|
| Sınav programı (öğrenci nüshası) | Tarih, saat, ders, süre, salon |
| Sınav programı (görevli nüshası) | + komisyon ve gözcüler (gözcünün salonuyla) |
| Görevlendirme çizelgesi | Komisyon bazlı: ders(ler), öğrenci sayısı, tarih, saat, salon, komisyon üyeleri, salonlarıyla gözcüler + tebliğ-tebellüğ sayfası; kesin planda müdür onayıyla yapılan görevli değişiklikleri |
| Kişi bazlı görev çizelgesi | Her görevlinin kendi görevleri (tarih, saat, sınav, görev, salon) ve tebellüğ imzası |
| Öğretmen görev sayacı | Üç dönemin dökümü, komisyon/gözcülük sayıları, ücret sınırı durumu |
| **İLAN:** sınav takvimi | Web sayfasında yayımlanmak üzere; kişisel veri içermez |
| **İLAN:** öğrenci çizelgesi | Hangi öğrencinin hangi derslerden, hangi salonda sınava gireceği; ad maskeli |
| **İLAN:** başvuru duyurusu | Beklemeli/devamsız öğrencinin başvuru zorunluluğu ve son gün; kişi adı içermez |
| Plan dışı bırakılanlar tutanağı | Başvurusu bulunmadığı için plana alınmayanlar; okul içi kayıt, ilan edilmez |

Komisyon tutanağı, yoklama/salon listesi, kâğıt sarf tutanağı ve evrak teslim
tutanağı bu setten çıkarılmıştır. İlk üçü e-Okul'dan alınır; teslim takibi ise
ekrandaki çizelgeden yürütülür, ayrıca belge üretmeye gerek yoktur.

Evrak Resmî Yazışmalarda Uygulanacak Usul ve Esaslar Hakkında Yönetmelik'e
göre düzenlenir: A4, Times New Roman 12 punto (tablolarda 9–10), 1,5 cm kenar,
"T.C. / … KAYMAKAMLIĞI / Okul Müdürlüğü" başlığı; renk kullanılmaz.
Gerekçe: [kararlar/0011](https://github.com/aalidemirci/sorumluluk-sinavi/blob/main/kararlar/0011-evrak-resmi-yazisma-bicimi.md).

Belgelerde program logosu yer almaz: evrak okulun evrakıdır, yazılımın tanıtımı
değildir. İmza bloğu "Düzenleyen" (ad ve unvan kurum ayarlarından) ile müdürün
"OLUR"undan (tarih satırı, ad, "Okul Müdürü") oluşur.

Görev sayacı raporu kesinleşmemiş plandan da üretilir; görev yükünü onaydan
önce görmek gerekir. Taslak dönem varsa belgeye uyarı düşülür.

Her belgenin altında dayanağı yazılıdır. Belgeler EBYS/DYS kayıt numarası ve
güvenli elektronik imza ibaresi üretmez; okulun kendi kayıtlarından hazırlanmış
çıktılardır.

Sürüm takibi belge *içeriğinin* özetine bağlıdır: aynı içerik yeniden
üretilirse yeni sürüm açılmaz, plan değişip belge farklılaşırsa sürüm numarası
artar ve hangi çıktının hangi içerikten geldiği izlenebilir.

## İlan çizelgeleri ve KVKK

Okul web sayfasında yayımlanmak üzere iki çıktı üretilir.

**Sınav takvimi** hiçbir kişisel veri içermez: ne öğrenci, ne görevli öğretmen,
ne de imzalayan müdürün adı geçer. Yalnız hangi dersin sınavının ne zaman ve
nerede yapılacağı yazar. Her iki ilan belgesi de kişi adı yerine "Okul
Müdürlüğü" makam satırıyla çıkarılır.

**Öğrenci sınav çizelgesi** öğrencinin kendi satırını bulabilmesi için okul
numarasını gösterir; ad ve soyadı hiçbir seçenekte açık yazılmaz. Gösterim
biçimi evrak ekranından seçilir:

| Seçenek | Görünüm |
|---|---|
| Okul numarası + maskeli ad *(varsayılan)* | `12820 — A**** A** D******` |
| Yalnız okul numarası | `12820` |
| Yalnız maskeli ad | `A**** A** D******` |

Maskeleme her sözcüğün ilk harfini bırakıp kalanını yıldızlar. İlk harf Türkçe
büyütmeden geçer.

Her iki belgede 6698 sayılı Kanuna atıf yapan bir not bulunur ve plan müdür
onayıyla kesinleşmeden üretilirse belge üzerinde TASLAK uyarısı yazar.

## Evrak teslim takibi

Sınav sonrası komisyondan geri alınması beklenen evrak — sınav kâğıtları,
komisyon tutanağı ve yoklama listesi — oturum başına izlenir. Teslim süresi
sınav tarihini izleyen ilk iş günüdür; süresinde gelmeyen evrak çizelgede
kırmızı görünür. Evrakı teslim eden komisyon üyesi ile teslim alan görevlinin
aynı kişi olması engellenir (TS-03).

## Öğretmen listesi

Liste e-Okul OOK01001R1 raporundan kurulur. Rapora henüz yansımamış bir kişiyi
**elle ekleyebilir**, ayrılan ya da görev alamayacak bir kişiyi **pasife
alabilirsiniz**. Pasif personel yeni görevlendirmeye girmez; geçmiş görevleri
ve sayaçları olduğu gibi kalır.

Görevi bulunan kişi listeden silinemez — silinirse üretilmiş evrak ile
veritabanı çelişir. Böyle bir kişi pasife alınır. Salonlar için de aynısı
geçerlidir: planda kullanılan salon silinmez, pasife alınınca yeni planlara
girmez.

Rapor yeniden aktarılınca soyadı değişen öğretmen kurum sicil numarasından
tanınır, geçmişi korunur. Elle eklenen kişi rapora girene kadar aktif kalır;
elle pasife alınan kişi raporda duruyorsa yeniden etkinleşir. Önizleme, adı
değişecek ve yeniden etkinleşecek kişileri gösterir.

## Görev dengesi ve üç dönem

Bir öğretim yılında üç sınav dönemi vardır: **Eylül** (birinci dönemin ilk iki
haftası), **Şubat** (ikinci dönemin ilk iki haftası) ve **Haziran** (ikinci
dönemin son iki haftası). Görev sayaçları
dönemler arasında taşınır: ikinci dönem planlanırken birinci dönemde çok görev
almış öğretmen geri plana düşer. Bir dönem yeniden planlanırken o dönemin eski
planı sayılmaz. Görev sayacı raporu her dönemin dökümünü ayrı sütunda
gösterir; her dönemden yalnız geçerli plan (kesinleşmiş, yoksa son taslak)
sayılır.

Dengeleme branş arzının izin verdiği ölçüde çalışır. Bir branşta az öğretmen
varken o branşın çok sınavı olursa yük kaçınılmaz olarak birikir; rapor bunu
görünür kılar ve İlçe MEM'den öğretmen istenmesi gerekip gerekmediğini gösterir.

## Planlama motoru

Yerleştirme ve görevlendirme tek problem olarak çözülür: bir oturumun nereye
konabileceği, o saatte komisyonun kurulup kurulamayacağına bağlıdır. Bu sayede
aynı saatte birden fazla sınav yapılabilir ve program az sayıda güne sığar.

Plan üretmeden önce şunlar sorulur:

- **Hafta sonu kullanılsın mı?** Kullanılabilir seçilse bile hafta içi
  tükenmeden hafta sonuna geçilmez (OKY md.58/2-ç).
- **Öğrenci günlük sınav sınırı** (varsayılan 2, en çok 3 — ÖDY md.5/1-k).
- **Yazılı + uygulama tek mi ayrı mı sayılsın?** Tek sayılırsa iki aşamalı
  dersin iki oturumu öğrencinin günlük sayacına bir sınav olarak girer.
- **Uygulama sınavının süresi** (zümre kararı ve müdür onayı; OKY md.45/1-f).
- **Oturum saatleri:** sınavların gün içinde başlayabileceği saatler.

Gün sayısı otomatik seçilir: öğrencilerin çoğunluğunun sığdığı en kısa program
denenir (bir hafta → iki hafta → gereken kadar). Bu pencereye sığmayan tek tük
öğrencinin günlük sınırı, gereken **en düşük** değere, **en çok üçe** çıkarılır;
ikiyi aşan her gün uyarı olarak listelenir (ikiyi geçmemesi esastır). Üç de
yetmiyorsa program daha uzun takvime geçer. Gerekçe:
[kararlar/0014](https://github.com/aalidemirci/sorumluluk-sinavi/blob/main/kararlar/0014-gunluk-sinav-siniri.md). "Yükü çözümle" düğmesi
her seçeneğin sonucunu plan üretilmeden önce gösterir.

Arama, yerleştirilecek yeri en az kalan sınavı önce yerleştirir ve her
adımda o günün kalan yerlerini günceller; bütçesi adım sayısıyla tutulduğu
için aynı girdi her bilgisayarda aynı programı üretir
([kararlar/0012](https://github.com/aalidemirci/sorumluluk-sinavi/blob/main/kararlar/0012-planlayici-kisit-yayilimli-arama.md)).

Plan üretilemezse hangi kısıtın bağladığı yazılır: salon sayısı, görevli
kapasitesi, branş arzı, öğretmen müsaitliği, bir öğrencinin günlük sınav
tavanı ya da iki aşamalı derste uygulamaya günün saatlerinin yetmemesi.

İki aşamalı derste yazılı ile uygulama aynı günün ardışık saatlerine konur:
uygulama, yazılı bittikten sonraki ilk oturum saatinde başlar. Uygulama
oturumu plan ekranında tek başına başka güne taşınabilir — OKY md.58/2-e
"farklı günlerde de yapılabilir" der.

Uygulamanın süresi bir sonraki oturum saatine taşıyorsa (ör. 60 dakika arayla
dizilmiş saatlerde 90 dakikalık uygulama) o saat de bu sınava ayrılır:
öğrencisi, görevlileri ve salonu uygulama bitene kadar başka sınava verilmez.
Çakışma denetimi başlangıç saatine değil sürelere bakar; takvimde böyle bir
uygulamanın kartında bitiş saati yazar.

## Uygulanan kurallar

20 kural tek dosyada (`cekirdek/kurallar.py`) tanımlanır ve tek yerde
uygulanır. Motorun ürettiği plan da elle düzenlenen plan da aynı doğrulayıcıdan
geçer.

| Kural | Dayanak |
|---|---|
| SP-01 sınav penceresi | OKY md.58/2-a |
| SP-02 komisyon ve gözcü | OKY md.58/2-a |
| SP-03 gözcü sayısı (tek salonda 1, çok salonda salon sayısı + 1); salon kapasitesi (uyarı) | OKY md.58/2-a, 2-b |
| SP-04 düzey birleştirme (30 sınırı) | OKY md.58/2-c + okul kararı |
| SP-05 hafta sonu ve müdür onayı | OKY md.58/2-ç + okul uygulaması |
| SP-06 iki aşamalı dersler | OKY md.58/2-e |
| SP-07 beklemeli/devamsız öğrencinin başvurusu | OKY md.58/2-d |
| SP-08 tatil günü; cuma biten resmî tatilde izleyen cumartesi | 2429 sayılı Kanun md.2; idari izin kararları |
| SP-09 öğretmenin müsait olmadığı saat | OKY md.58/2-ç + okul kaydı |
| SP-10 yazılı sınav süresi | ÖDY md.5/1-l; OKY md.45/1-ç |
| SP-11 günlük sınav sayısı (2 esas, 3 tavan) | ÖDY md.5/1-k |
| SP-15 Şubat/Haziran için güncel liste | Okul uygulaması |
| EK-03 aynı sınavda çifte rol yok | OKY md.58/2-a; Karar md.12/2-b |
| EK-04 yönetici görevi ücretsizdir | Karar md.12/2-c |
| EK-05 yıllık görev sayacı | Karar md.12/2-a; OKY md.58/2-e; 7. ve 8. Dönem Toplu Sözleşme (md.4, md.17) |
| SG-05, SG-06 sorumluluk kaynağı | OKY md.58/1 |
| TS-01…03 evrak teslim takibi | Okul uygulaması |

Bazı kurallar mevzuat değil **okul kararıdır** ve kod içinde böyle
etiketlenmiştir: bir salona en çok 30 öğrenci konması, ortak öğrencisi olan
düzeylerin birleştirilmemesi, gözcünün sınav branşından farklı seçilmesi, müdür
ve rehber öğretmene sınav görevi verilmemesi, hafta sonu oturumuna gerekçe
yazılması.

## Veri ve gizlilik

Veritabanı Windows'ta `%LOCALAPPDATA%\SorumlulukSinavi\plan`, Pardus/Linux'ta
`~/.local/share/sorumluluk-sinavi/plan` altındadır. T.C. kimlik numarası okunmaz ve
saklanmaz. Denetim izi tablo adını, kayıt kimliğini, işlem türünü, zamanını ve
kısa bir ayrıntıyı (ör. müdür onay numarası, branş adı) tutar; öğrenci adı veya
numarası yazılmaz. Günlük dosyası kişisel veri içermez.
Müsaitlik ve görevli değişikliği açıklamalarına sağlık bilgisi yazılmaz;
ekranlar bunu hatırlatır.

Kurum Ayarları'ndaki **Yedek al** düğmesi veritabanının tam yedeğini (WAL
dâhil) seçilen klasöre alır. Veritabanını e-posta, kişisel bulut veya herkese
açık depoya koymayın.

## Güncelleme

Program açılışta yayımlanan son sürümün numarasını sorar; yeni sürüm varsa
pencerenin üstünde bir şerit çıkar. İstek yalnız sürüm bilgisini alır,
öğrenci, personel ya da okul verisi göndermez. İnternet yoksa sessizce geçer.

Windows'ta **Hakkında** sayfasındaki **Doğrula ve indir** kurulum dosyasını
indirir ve yayımlanan SHA-256 özetiyle karşılaştırır; özet tutmayan dosya
kullanılmaz. Kurulumu kullanıcı başlatır, program kendiliğinden kurmaz;
indirilen dosya, kurulan sürüm açılırken silinir. Pardus'ta yeni paket
indirme sayfasından alınır.

Denetim Hakkında sayfasından kapatılabilir; kurum genelinde kapatmak için
`SORUMLULUK_GUNCELLEME_DENETIMI=0` ortam değişkeni kullanılır. Gerekçe:
[kararlar/0015](https://github.com/aalidemirci/sorumluluk-sinavi/blob/main/kararlar/0015-guncelleme-denetimi.md).

## Bilinmesi gerekenler

- **Toplu sözleşme askısı:** Karar md.12/2-a'daki 12/15 sınırları, Eğitim,
  Öğretim ve Bilim Hizmet Kolu md.4 gereği **01.01.2024 – 31.12.2027**
  tarihleri arasındaki sınav görevlerinde uygulanmaz: 7. Dönem Toplu Sözleşme
  (RG 03.09.2023/32298) 2024–2025'i, 8. Dönem (RG 27.08.2025/32999)
  2026–2027'yi kapsar. Askı takvim yılına
  bağlıdır, öğretim yılına değil: aralık `cekirdek/kurallar.py` içindeki
  `SINIR_ASKILARI` sabitindedir ve 9. Dönem toplu sözleşmesi yayımlanınca
  güncellenmelidir ([kararlar/0013](https://github.com/aalidemirci/sorumluluk-sinavi/blob/main/kararlar/0013-ucret-siniri-askisi-tarihe-bagli.md)).
- **İki aşamalı derste görev sayımı:** yazılı ve uygulama için ayrı komisyon
  kurulduğundan (OKY md.58/2-e) iki üyelik görev sayacında ayrı sayılır.
  Yabancı dil için toplu sözleşme de "yazılı ve sözlü sınav komisyon
  üyelikleri ayrı ayrı değerlendirilir" der (7. ve 8. Dönem, eğitim hizmet
  kolu md.17). Yürürlükteki yönetmelikte ikinci aşamanın adı "uygulama"dır ve
  dinleme ile konuşma becerilerini de ölçer (ÖDY md.5/1-ı); hükmün bu aşamaya
  uygulanması programın yorumudur. Türk dili ve edebiyatı için toplu
  sözleşmede böyle bir hüküm yoktur.
- **Tatil günleri** koda gömülü değildir; her öğretim yılı Kurum Ayarları'ndan
  türüyle (resmî tatil ya da idari izin) girilir.
- e-Okul rapor biçimi değişirse sorumluluk raporu ayrıştırıcısı güncellenmelidir.
  Beklenen başlık yerinde değilse içe aktarma başlığın adını yazarak durur;
  başlığı boş sütun ve bilgisi eksik olduğu için alınmayan satırlar önizlemede
  uyarı olarak gösterilir.
- Personel raporunda aynı adlı iki öğretmen varsa, kurum sicil numaraları farklı
  olsa da içe aktarma durur: evrakta ve listelerde yalnız ad görünür. Rapor
  dosyasında birinin adına branşını ekleyin, ör. "Adı Soyadı (Kimya)".

## Yardım sayfası

Uygulamanın son adımı yardım sayfasıdır: sorumluluk sınavlarına ilişkin mevzuat
hükümleri (dayanak maddeleriyle), adım adım kullanım, planlama motorunun çalışma
mantığı ve e-Okul raporlarının doğru biçimde nasıl indirileceği burada yazılıdır.

## e-Okul raporlarını indirme

Rapor tarayıcıda bir görüntüleyicide açılır. Biçimlendirilmiş Excel çıktısı
birleşik hücreler ve tekrarlanan başlıklar içerdiği için okunamaz. Doğru yol:

1. Raporu **HTML5 görüntüleyici** ile açın.
2. Dışa aktarma menüsünden **Excel** biçimini seçin.
3. **SADECE VERİ** seçeneğini işaretleyin.
4. İnen dosyayı açıp kaydetmeden programa yükleyin.

Bu uyarı ilgili içe aktarma ekranlarının üstünde de yazılıdır. Dosyanın sütun
düzeni beklenenden farklıysa program hangi başlığı bulamadığını söyleyerek durur;
önizlemede uyarı çıkarsa onaylamadan önce dosyaya bakın.

## Logo

Logo `araclar/logo_uret.py` betiğiyle koddan üretilir ve `varliklar/` altına
yazılır. Uygulama penceresinde, kenar çubuğunda ve Windows uygulama simgesinde
görünür; evrakta yer almaz. Renk ya da biçim değişirse betik yeniden
çalıştırılır; depoda elle güncellenen bir ikili dosya yoktur.

```bash
python araclar/logo_uret.py
```

## Lisans

Sorumluluk Sınavı, [PolyForm Noncommercial License 1.0.0](LICENSE) ile
yayımlanır. Eğitim kurumları, kamu kurumları, kâr amacı gütmeyen kuruluşlar ve
bireyler programı ticari olmayan amaçlarla kullanabilir. Bağlayıcı koşullar
`LICENSE`, telif bildirimi `NOTICE` dosyasındadır. Aynı bilgiler uygulamanın
Hakkında sayfasında da yer alır.

Arayüz [Qt for Python](https://www.qt.io/qt-for-python) (PySide6) ile
çalışır. Qt, GNU LGPL sürüm 3 koşullarıyla kullanılır; kitaplıklar
değiştirilmeden ayrı dosyalar olarak dağıtılır. Lisans metinleri `LICENSES/`
klasöründe, kaynak kodu adresleri `NOTICE` dosyasındadır.

Geliştirici: Ahmet Ali DEMİRCİ — aalidemirci@gmail.com

## Geliştirme

```bash
python -m venv .venv
.venv/Scripts/pip install -e .[test]
.venv/Scripts/python -m pytest
.venv/Scripts/python sorumluluk_sinavi.py
```

Arayüz Qt for Python (PySide6) ile yazılmıştır
([kararlar/0016](https://github.com/aalidemirci/sorumluluk-sinavi/blob/main/kararlar/0016-arayuz-qt.md)); her adımın ekranı
`arayuz/sayfalar/` altında ayrı bir modüldür. Arayüz testleri pytest-qt ile
ekransız koşar, pencere açmaz.

Kurulum ve paketleme KURULUM.md'de anlatılır.

Testler GitHub Actions'ta da koşar: her itmede Windows (Python 3.11 ve 3.12)
ve Pardus 23'ün tabanı olan Debian 12 kabı denenir, Pardus paketi de orada
üretilip kurularak açılıp açılmadığına bakılır.

### Proje belgeleri

| Dosya | İçerik |
|---|---|
| `CLAUDE.md` | Projede çalışırken uyulacak kurallar, değişmezler, katman düzeni |
| `CHANGELOG.md` | Sürüm sürüm değişiklik günlüğü |
| `PLAN.md` | Açık işler, takvime bağlı zorunluluklar, kapsam dışı konular |
| `kararlar/` | Mimari karar kayıtları: neyin neden öyle olduğu |
