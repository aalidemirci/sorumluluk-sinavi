"""Mevzuat atıf denetçisinin Sorumluluk Sınavı'na özel ayarları.

Aynı klasördeki `mevzuat_atif.py`, `mevzuat_kutugu.py`, `mevzuat_esitle.py` ve
`mevzuat_adlari.json` yazarın mevzuat deposundan (`evrakmotoru/arac`) AYNEN
alınır, burada değiştirilmez; projeye özel her şey bu dosyadadır. Çekirdeğin
beklediği adlar (KOK, UZANTI, ATLA …) bu yüzden onun belirlediği biçimdedir.
Araç yalnız geliştirme ve CI içindir, dağıtılan pakete girmez.

Kilit testi: `testler/test_mevzuat_atiflari.py`. Kullanım: `docs/mevzuat/BENIOKU.md`.
"""

import os

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MEVZUAT = os.path.join(KOK, "docs", "mevzuat")
UZANTI = (".py", ".md", ".sql", ".iss", ".spec", ".yml", ".toml")

OKY = "ortaogretim-kurumlari-yonetmeligi.md"
ODY = "meb-olcme-ve-degerlendirme-yonetmeligi.md"
EKDERS = "meb-yonetici-ve-ogretmenlerinin-ders-ve-ek-ders-saatlerine-iliskin-karar.md"
RYY = "resmi-yazismalarda-uygulanacak-usul-ve-esaslar-hakkinda-yonetmelik.md"
TATIL = "2429-ulusal-bayram-ve-genel-tatiller-hakkinda-kanun.md"
TS7 = "7-donem-toplu-sozlesme-egitim-hizmet-kolu.md"
TS8 = "8-donem-toplu-sozlesme-egitim-hizmet-kolu.md"

# Taranmayanlar: denetçinin kendisi ve bilerek yanlış atıf taşıyan testi; git
# olmayan ortamda dizin yürüneceği için üretim çıktıları.
ATLA = {
    "araclar/mevzuat/", "testler/test_mevzuat_atiflari.py",
    ".venv", "build", "dist", "dist-kurulum", "yerel",
}

# Toplu sözleşmenin eğitim hizmet kolu bölümü. 7. ve 8. Dönemde md.4 ve md.17'nin
# metni aynıdır (test bunu denetler); dönem yazmayan atıf yürürlükteki 8. Dönemdir.
KISALTMA = {
    "Karar": EKDERS,
    "Toplu Sözleşme": TS8, "toplu sözleşme": TS8,
    "Hizmet Kolu": TS8, "hizmet kolu": TS8,
}

# Mevzuat olmayan ya da metni alınmayan "md." atıfları: yazılım lisansı ve toplu
# sözleşme tebliğinin genel hükümleri (uygulama aralığı künyede yazılıdır).
IC = ["LGPL-3.0", "Birinci Kısım"]

# Adı yazılmamış atfın o dosyada hangi mevzuat olduğu. Yalnız tek mevzuatlı ve
# metni değiştirilmeyen ya da başında adı yazan dosyalar. Depo geneline varsayılan
# VERİLMEZ: denendi, toplu sözleşme md.4 ve LGPL md.4-b "OKY md.4" sanılıp
# doğrulanmış sayılıyordu.
VARSAYILAN = [
    ("evrak/belge.py", RYY),
    ("kararlar/0010-", OKY),
    ("kararlar/0011-", RYY),
    ("veri/gocler/", OKY),
]

_NOTSUZ = "hüküm metni kanonikle aynı; kanonik nüshanın korpus notları ('>' satırları) açık depoya alınmaz"
YEREL = {
    OKY: _NOTSUZ,
    ODY: _NOTSUZ,
    TS7: "kanonikte yok; md. 4 ve md. 17, Resmî Gazete 03.09.2023/32298",
    TS8: "kanonikte yok; md. 4 ve md. 17, MEB Personel Genel Müdürlüğü metni",
}

# Kullanıcının gördüğü (ekran, ileti, kılavuz) ve yazdırdığı HER atıf → hükümden
# birebir alıntı. Atfın dayandığı cümle yazılır; hüküm değişir ya da bent kayarsa
# alıntı tutmaz ve test düşer. Boşluk ve tırnak işareti karşılaştırmaya girmez.
DAYANAKLAR: dict[tuple[str, str], tuple[str, ...]] = {
    # Bent "2/D" diye yazılmaz: denetçi onu "59/A" gibi ek madde numarası sanır.
    (TATIL, "2"): ("Cuma günü akşamı sona erdiğinde müteakip Cumartesi gününün tamamı tatil "
                   "yapılır",),
    (OKY, "45/1-ç"): ("Zorunlu hâller dışında yazılı sınav süresi bir ders saatini aşamaz",),
    (OKY, "45/1-f"): (
        "şekli, sayısı ve süresi eğitim kurumu sınıf/alan zümreleri tarafından belirlenir. "
        "Okul müdürünün onayına bağlı olarak uygulanır",),
    (OKY, "49"): ("sınav sonuçlarına, sonuçların ilanını takip eden 5 işgünü içerisinde yazılı "
                  "olarak okul yönetimine itirazda bulunabilir",),
    (OKY, "58"): ("Sınav tarihleri ve görevlendirilecek öğretmenler okul müdürlüğünce belirlenir",),
    (OKY, "58/1"): (
        "yılsonu başarı puanı en az 50 olanlar, bulunduğu sınıfta başarısız oldukları en fazla "
        "3 dersten sorumlu olarak sınıflarını geçer",
        "toplam 6 dersten fazla başarısız dersi bulunanlar sınıf tekrar eder",
        "Nakil ve geçişler nedeniyle ortaya çıkan sorumlu dersler bu sayıya dâhil edilmez",),
    (OKY, "58/2"): ("Sınav tarihleri ve görevlendirilecek öğretmenler okul müdürlüğünce belirlenir",),
    (OKY, "58/2-a"): (
        "birinci dönemin (Değişik ibare:RG-15/11/2022-32014) ilk iki haftası, ikinci dönemin",
        "ilk iki haftası ile son iki haftası içerisinde iki alan öğretmeni, bulunmaması hâlinde "
        "biri alan öğretmeni olmak üzere iki öğretmen (Ek ibare:RG-8/9/2023-32303) ve bir gözcü "
        "öğretmen tarafından yapılır",),
    (OKY, "58/2-b"): (
        "öğrenci sayısının otuzu aşması ve/veya birden fazla salonda sınav yapılması hâlinde her "
        "sınav salonu için ayrıca bir gözcü öğretmen daha görevlendirilir",),
    (OKY, "58/2-c"): (
        "toplamda otuzu aşmaması hâlinde bu öğrencilerin sınavları birleştirilerek tek komisyon "
        "marifetiyle de yapılabilir. (Ek cümle:RG-8/9/2023-32303)",
        "aynı dersin sınavının çakışması durumunda öğrenciler söz konusu derslerden ayrı ayrı "
        "sınava alınır",),
    (OKY, "58/2-ç"): (
        "Bu sınavlar dersleri aksatmayacak şekilde hafta içerisinde yapılacak şekilde planlanır. "
        "Gerektiğinde cumartesi ve pazar günlerinde de yapılabilir",),
    (OKY, "58/2-d"): (
        "(Ek:RG-8/9/2023-32303) Okuldan mezun olamayan 12 nci sınıf öğrencileri ile devamsızlık "
        "tebligatı yapıldığı hâlde",
        "sınav tarihinden 5 iş günü öncesine kadar bildirmeleri hâlinde sorumluluk sınavı planına "
        "dâhil edilir",),
    (OKY, "58/2-e"): (
        "(Ek: RG-22/2/2025-32821) Türk dili ve edebiyatı ile yabancı dil derslerinden yapılacak "
        "sorumluluk sınavları yazılı ve uygulamalı olarak iki aşamada yapılır",
        "Yazılı sınav için ayrı, uygulama sınavları için ayrı komisyon kurulur. Komisyonların aynı "
        "üyelerden oluşturulması esastır",
        "sorumluluk sınavları dönemi içinde farklı günlerde de yapılabilir",),
    (OKY, "58/4"): ("sorumluluk sınavından en az 50 puan alınması hâlinde kalkar",),
    (OKY, "58/5"): ("itiraz edilmesi durumunda bu Yönetmeliğin 49 uncu madde hükümleri uygulanır",),
    (OKY, "58/6"): (
        "Sorumluluk sınavı sonunda tek dersten başarısızlığı bulunan son sınıf öğrencileri için "
        "aynı usulle takip eden hafta içinde bir sınav daha yapılır",),
    (OKY, "69/2-b"): (
        "Sorumluluk sınavlarına girenler için sınavların bitimini takip eden ilk iş günü",),
    (ODY, "5/1-g"): (
        "cevaplarını öğrencilerin oluşturduğu ve farklı bilişsel düzeyde",
        "yazılı yoklama şeklinde yapılır",),
    (ODY, "5/1-ı"): (
        "dinleme, konuşma, okuma ve yazma becerilerini ölçmek için yazılı ve uygulamalı olarak "
        "yapılır",),
    (ODY, "5/1-k"): (
        "Bir sınıfta bir günde yapılacak yazılı ve uygulamalı sınavların sayısının ikiyi geçmemesi "
        "esastır. Ancak zorunlu hâllerde bir sınav daha yapılabilir",),
    (ODY, "5/1-l"): ("zorunlu hâller dışında yazılı sınav süresi bir ders saatini aşamaz",),
    (ODY, "5/1-n"): ("BEP'te yer alan amaçlar esas alınır",),
    (EKDERS, "12/2-a"): (
        "12'den fazla sınav komisyon üyeliği ve 15'ten fazla sınav gözcülüğü görevleri",),
    (EKDERS, "12/2-b"): (
        "Bir sınavda aynı kişiye hem sınav komisyon üyeliği hem de sınav gözcülüğü",),
    (EKDERS, "12/2-c"): ("Yöneticiler, için ücret ödenmez",),
    (TS8, "4"): (
        "aynı maddenin ikinci fıkrasının (a) bendinde sınav komisyon üyeliği ve sınav gözcülüğü "
        "görevlerine yönelik öngörülen sınırlamalar uygulanmaz",),
    (TS8, "17"): (
        "sorumluluk sınavları kapsamında yapılan yabancı dil dersi sınavlarında görev alan sınav "
        "komisyonu üyelerinin yazılı ve sözlü sınav komisyon üyelikleri ayrı ayrı değerlendirilir",),
    (RYY, "6"): ("Belgeler, A4 (210x297 mm) boyutu dikkate alınarak hazırlanır",),
    (RYY, "7"): (
        "Harf büyüklüğünün Times New Roman için 12 punto, Arial için 11 punto olması esastır",
        "yazı alanında harf büyüklüğü 9 puntoya",),
    (RYY, "8"): ("sayfanın üst, sol ve sağ kenarından 1,5 cm boşluk bırakılarak düzenlenir",),
    (RYY, "10"): (
        "ilk satıra “T.C.” kısaltması, ikinci satıra bağlı olunan mülki idarenin adı büyük "
        "harflerle, üçüncü satıra ilgili birimin adı",),
}

# Programın uyguladığı, mevzuattan gelen sayılar: (modül, sabit, değer, mevzuat, atıf,
# rakamı taşıyan birebir alıntı). Alıntı kaynak kodda sabitin yanında da “…” içinde durur.
KURAL_SAYILARI: list[tuple[str, str, int, str, str, str]] = [
    ("cekirdek.kurallar", "BIRLESTIRME_UST_SINIRI", 30, OKY, "58/2-c",
     "öğrenci sayısının toplamda otuzu aşmaması hâlinde"),
    ("cekirdek.kurallar", "KOMISYON_UYE_SAYISI", 2, OKY, "58/2-a",
     "iki alan öğretmeni, bulunmaması hâlinde biri alan öğretmeni olmak üzere iki öğretmen"),
    ("cekirdek.kurallar", "GUNLUK_SINAV_ESASI", 2, ODY, "5/1-k",
     "sayısının ikiyi geçmemesi esastır"),
    ("cekirdek.kurallar", "GUNLUK_SINAV_TAVANI", 3, ODY, "5/1-k",
     "ikiyi geçmemesi esastır. Ancak zorunlu hâllerde bir sınav daha yapılabilir"),
    ("cekirdek.kurallar", "YILLIK_KOMISYON_SINIRI", 12, EKDERS, "12/2-a",
     "Bir öğretim yılında bir kişiye 12'den fazla sınav komisyon üyeliği"),
    ("cekirdek.kurallar", "EK_GOZCU_OGRENCI_ESIGI", 30, OKY, "58/2-b",
     "öğrenci sayısının otuzu aşması"),
    ("cekirdek.kurallar", "YILLIK_GOZCU_SINIRI", 15, EKDERS, "12/2-a",
     "15'ten fazla sınav gözcülüğü görevleri"),
    ("cekirdek.takvim", "PENCERE_GUN_SAYISI", 14, OKY, "58/2-a",
     "ilk iki haftası ile son iki haftası içerisinde"),
    ("veri.hizmet.basvuru", "BASVURU_IS_GUNU", 5, OKY, "58/2-d",
     "sınav tarihinden 5 iş günü öncesine kadar bildirmeleri hâlinde"),
]
