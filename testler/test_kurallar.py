"""Kural katmanı testleri.

Her kural için en az bir *olumsuz* senaryo vardır. Kuralın yalnız tanımlı
olduğunu ya da mutlu yolda geçtiğini sınamak bir şey kanıtlamaz.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import date, time

import pytest

from cekirdek.kurallar import (
    BIRLESTIRME_UST_SINIRI, KURALLAR, Ciddiyet, DogrulamaBaglami,
    dogrula_plan, engelleri_ayikla, gereken_gozcu_sayisi, gereken_salon_sayisi, gunluk_sinav_yuku,
    sinir_askisi, ucretlendirilemeyen_gorevler,
)
from cekirdek.modeller import (
    Gorevlendirme, GorevRolu, IkiAsamaliSayim, Musaitsizlik, OturumTuru, Salon,
)
from testler.yardimci import PERSONEL, SALONLAR, baglam, gorevler, kimlikler, oturum, plan


# ------------------------------------------------------------ kural kayıtları

def test_her_kuralin_dayanagi_ve_ciddiyeti_vardir() -> None:
    for kimlik, tanim in KURALLAR.items():
        assert tanim.kimlik == kimlik
        assert tanim.dayanak.strip(), f"{kimlik} dayanaksız"
        assert tanim.aciklama.strip(), f"{kimlik} açıklamasız"
        assert isinstance(tanim.ciddiyet, Ciddiyet)


def test_kural_kimlikleri_beklenen_kumedir() -> None:
    assert set(KURALLAR) == {
        "SG-05", "SG-06",
        "SP-01", "SP-02", "SP-03", "SP-04", "SP-05", "SP-06", "SP-07", "SP-08", "SP-09",
        "SP-10", "SP-11", "SP-15",
        "EK-03", "EK-04", "EK-05",
        "TS-01", "TS-02", "TS-03",
    }


# ------------------------------------------------------------ salon hesabı

def test_salon_sayisi_gercek_kapasitelerden_hesaplanir() -> None:
    salonlar = [Salon(1, "A", 30), Salon(2, "B", 30), Salon(3, "C", 20)]
    assert gereken_salon_sayisi(25, salonlar) == 1
    assert gereken_salon_sayisi(30, salonlar) == 1
    assert gereken_salon_sayisi(31, salonlar) == 2
    assert gereken_salon_sayisi(61, salonlar) == 3


def test_salon_ust_siniri_kapasiteden_kucukse_o_uygulanir() -> None:
    """Salon 100 kişilikse bile varsayılan olarak bir salona 30'dan fazla
    öğrenci konmaz; OKY md.58/2-b her salon için ayrı gözcü ister."""
    buyuk = [Salon(1, "Konferans", 100), Salon(2, "Konferans İki", 100)]
    assert gereken_salon_sayisi(45, buyuk, salon_ust_siniri=30) == 2
    # Okul üst sınırı yükseltirse tek salon yeter.
    assert gereken_salon_sayisi(45, buyuk, salon_ust_siniri=50) == 1


def test_tek_salon_ust_siniri_kadar_ogrenci_alir() -> None:
    tek = [Salon(1, "Konferans", 100)]
    assert gereken_salon_sayisi(30, tek, salon_ust_siniri=30) == 1
    with pytest.raises(ValueError, match="salonlar yetersiz"):
        gereken_salon_sayisi(31, tek, salon_ust_siniri=30)


def test_salon_yetersizse_anlasilir_hata_verir() -> None:
    with pytest.raises(ValueError, match="salonlar yetersiz"):
        gereken_salon_sayisi(200, [Salon(1, "A", 30)])


# ------------------------------------------------------------ SP-01 pencere

def test_sp01_pencere_disina_dusen_oturum_engeldir() -> None:
    sonuc = dogrula_plan(plan([oturum("a", "MATEMATİK", ["101|9/A"], gun=30)]), baglam())
    assert "SP-01" in kimlikler(sonuc)
    assert engelleri_ayikla(sonuc)


def test_sp01_pencere_icindeki_oturum_ihlal_uretmez() -> None:
    sonuc = dogrula_plan(plan([oturum("a", "MATEMATİK", ["101|9/A"])]), baglam())
    assert "SP-01" not in kimlikler(sonuc)


# ------------------------------------------------------- SP-04 birleştirme

def test_sp04_ayni_ogrenci_iki_duzeyden_birlesik_oturuma_konamaz() -> None:
    """OKY md.58/2-c ek cümlesi: çakışan öğrenciler ayrı ayrı sınava alınır."""
    birlesik = oturum("a", "MATEMATİK", ["101|9/A", "101|10/A"], duzeyler=(9, 10))
    sonuc = dogrula_plan(plan([birlesik]), baglam())
    assert "SP-04" in kimlikler(sonuc)
    assert engelleri_ayikla(sonuc)


def test_sp04_birlestirme_otuz_ogrenciyi_asamaz() -> None:
    ogrenciler = [f"{100 + i}|9/A" for i in range(BIRLESTIRME_UST_SINIRI + 1)]
    birlesik = oturum("a", "MATEMATİK", ogrenciler, duzeyler=(9, 10), salonlar=(1, 2))
    ihlaller = [i for i in dogrula_plan(plan([birlesik]), baglam()) if i.kural_kimligi == "SP-04"]
    assert ihlaller and "birleştirme sınırı" in ihlaller[0].aciklama


def test_sp04_tek_duzeyde_otuzdan_fazla_ogrenci_sorun_degil() -> None:
    """Birleştirme sınırı yalnız düzey birleştirmede geçerlidir."""
    ogrenciler = [f"{100 + i}|9/A" for i in range(BIRLESTIRME_UST_SINIRI + 5)]
    tek = oturum("a", "MATEMATİK", ogrenciler, duzeyler=(9,), salonlar=(1, 2))
    assert "SP-04" not in kimlikler(dogrula_plan(plan([tek]), baglam()))


# ------------------------------------------------------------ SP-05 hafta sonu

def test_sp05_gerekcesiz_hafta_sonu_oturumu_engeldir() -> None:
    # 19.09.2026 cumartesi
    sonuc = dogrula_plan(plan([oturum("a", "MATEMATİK", ["101|9/A"], gun=19)]), baglam())
    assert "SP-05" in kimlikler(sonuc)


def test_sp05_gerekceli_hafta_sonu_oturumu_kabul_edilir() -> None:
    cumartesi = oturum("a", "MATEMATİK", ["101|9/A"], gun=19,
                       hafta_sonu_gerekcesi="Hafta içi pencere kapasitesi yetersiz kaldı.")
    assert "SP-05" not in kimlikler(dogrula_plan(plan([cumartesi]), baglam()))


# ---------------------------------------------------------- SP-06 iki aşamalı

def test_sp06_iki_asamali_derste_uygulama_oturumu_eksikse_engeldir() -> None:
    """OKY md.58/2-e — eski sürümde bu kural hiç çalışmıyordu."""
    yalniz_yazili = oturum("a", "TÜRK DİLİ VE EDEBİYATI", ["101|9/A"],
                           brans="Türk Dili ve Edebiyatı", birim="tde-9")
    sonuc = dogrula_plan(plan([yalniz_yazili]),
                         baglam(iki_asamali_dersler=frozenset({"TÜRK DİLİ VE EDEBİYATI"})))
    assert "SP-06" in kimlikler(sonuc)
    assert engelleri_ayikla(sonuc)


def test_sp06_yazili_ve_uygulama_birlikteyse_gecerlidir() -> None:
    ortak = dict(ders="TÜRK DİLİ VE EDEBİYATI", ogrenciler=["101|9/A"],
                 brans="Türk Dili ve Edebiyatı", birim="tde-9")
    ikisi = [oturum("a", saat=(9, 0), tur=OturumTuru.YAZILI, **ortak),
             oturum("b", saat=(10, 0), tur=OturumTuru.UYGULAMA, **ortak)]
    assert "SP-06" not in kimlikler(
        dogrula_plan(plan(ikisi), baglam(iki_asamali_dersler=frozenset({ortak["ders"]}))))


def test_sp06_komisyonlarin_farkli_olmasi_uyari_uretir() -> None:
    """Komisyonların aynı üyelerden oluşturulması esastır."""
    ortak = dict(ders="TÜRK DİLİ VE EDEBİYATI", ogrenciler=["101|9/A"],
                 brans="Türk Dili ve Edebiyatı", birim="tde-9")
    ikisi = [oturum("a", saat=(9, 0), tur=OturumTuru.YAZILI, **ortak),
             oturum("b", saat=(10, 0), tur=OturumTuru.UYGULAMA, **ortak)]
    atamalar = gorevler("a", komisyon=(5, 1), gozcu=(3,)) + gorevler("b", komisyon=(5, 2), gozcu=(4,))
    sonuc = dogrula_plan(plan(ikisi, atamalar),
                         baglam(iki_asamali_dersler=frozenset({ortak["ders"]})))
    sp06 = [i for i in sonuc if i.kural_kimligi == "SP-06"]
    assert sp06 and sp06[0].ciddiyet is Ciddiyet.UYARI


# ------------------------------------------------------------- SP-10 süre

def test_sp10_bir_ders_saatini_asan_sinav_engeldir() -> None:
    sonuc = dogrula_plan(plan([oturum("a", "MATEMATİK", ["101|9/A"], sure=60)]), baglam())
    assert "SP-10" in kimlikler(sonuc)


def test_sp10_uygulama_sinavina_uygulanmaz() -> None:
    """ÖDY md.5/1-l yalnız yazılı sınavı sınırlar; uygulamalı sınavın süresini
    zümre belirler (OKY md.45/1-f)."""
    ortak = dict(ders="İNGİLİZCE", ogrenciler=["101|9/A"], brans="İngilizce", birim="ing-9")
    ikisi = [oturum("a", saat=(9, 0), tur=OturumTuru.YAZILI, **ortak),
             oturum("b", saat=(10, 0), tur=OturumTuru.UYGULAMA, sure=80, **ortak)]
    assert "SP-10" not in kimlikler(dogrula_plan(plan(ikisi), baglam()))


# --------------------------------------------------------- SP-08 tatil günü

def test_sp08_tatil_gunundeki_oturum_engeldir() -> None:
    sonuc = dogrula_plan(plan([oturum("a", "MATEMATİK", ["101|9/A"], gun=15)]),
                         baglam(tatiller=frozenset({date(2026, 9, 15)})))
    assert "SP-08" in kimlikler(sonuc)
    assert engelleri_ayikla(sonuc)


def test_sp08_tatil_olmayan_gun_ihlal_uretmez() -> None:
    sonuc = dogrula_plan(plan([oturum("a", "MATEMATİK", ["101|9/A"], gun=14)]),
                         baglam(tatiller=frozenset({date(2026, 9, 15)})))
    assert "SP-08" not in kimlikler(sonuc)


# ------------------------------------------------- SP-09 öğretmen müsaitliği

def test_sp09_musait_olmadigi_saatte_gorev_engeldir() -> None:
    """14.09.2026 pazartesi; kişi 1 pazartesi 08:00–12:00 derste."""
    ders = Musaitsizlik(1, hafta_gunu=0, bas_saat=time(8, 0), bit_saat=time(12, 0))
    tek = oturum("a", "MATEMATİK", ["101|9/A"], gun=14, saat=(9, 0))
    sonuc = dogrula_plan(plan([tek], gorevler("a", komisyon=(1, 2), gozcu=(3,))),
                         baglam(musaitsizlikler={1: (ders,)}))
    sp09 = [i for i in sonuc if i.kural_kimligi == "SP-09"]
    assert sp09 and sp09[0].engel_mi
    assert "Uydurma Matematikçi" in sp09[0].aciklama


def test_sp09_musait_saatteki_gorev_ihlal_uretmez() -> None:
    ders = Musaitsizlik(1, hafta_gunu=0, bas_saat=time(8, 0), bit_saat=time(12, 0))
    ogleden_sonra = oturum("a", "MATEMATİK", ["101|9/A"], gun=14, saat=(13, 30))
    sali = oturum("b", "MATEMATİK", ["102|9/A"], gun=15, saat=(9, 0))
    atamalar = gorevler("a", komisyon=(1, 2), gozcu=(3,)) + gorevler("b", komisyon=(1, 2),
                                                                     gozcu=(3,))
    sonuc = dogrula_plan(plan([ogleden_sonra, sali], atamalar),
                         baglam(musaitsizlikler={1: (ders,)}))
    assert "SP-09" not in kimlikler(sonuc)


def test_sp09_tarih_araligindaki_izin_butun_gunu_kapsar() -> None:
    izin = Musaitsizlik(2, bas_tarih=date(2026, 9, 14), bit_tarih=date(2026, 9, 16))
    icinde = oturum("a", "MATEMATİK", ["101|9/A"], gun=16, saat=(14, 30))
    disinda = oturum("b", "MATEMATİK", ["102|9/A"], gun=17, saat=(9, 0))
    atamalar = gorevler("a", komisyon=(1, 2), gozcu=(3,)) + gorevler("b", komisyon=(1, 2),
                                                                     gozcu=(3,))
    sonuc = dogrula_plan(plan([icinde, disinda], atamalar),
                         baglam(musaitsizlikler={2: (izin,)}))
    sp09 = [i for i in sonuc if i.kural_kimligi == "SP-09"]
    assert len(sp09) == 1 and "16.09.2026" in sp09[0].aciklama


# -------------------------------------------------------- SP-11 günlük yük

def test_sp11_gunluk_sinir_asiminda_ogrenci_gun_ve_sinavlar_yazilir() -> None:
    ayni_gun = [
        oturum("a", "MATEMATİK", ["101|9/A"], saat=(9, 0)),
        oturum("b", "FİZİK", ["101|9/A"], saat=(10, 0), brans="Fizik"),
        oturum("c", "KİMYA", ["101|9/A"], saat=(11, 0), brans="Kimya"),
    ]
    sonuc = dogrula_plan(plan(ayni_gun),
                         baglam(ogrenci_adlari={"101|9/A": "Uydurma Öğrenci (No: 101, 9/A)"}))
    sp11 = [i for i in sonuc if i.kural_kimligi == "SP-11"]
    assert sp11
    aciklama = sp11[0].aciklama
    assert "Uydurma Öğrenci (No: 101, 9/A)" in aciklama
    assert "14.09.2026" in aciklama
    assert "MATEMATİK" in aciklama and "KİMYA" in aciklama


def test_sp11_kisisel_siniri_yukseltilen_ogrencide_ucuncu_sinav_uyaridir() -> None:
    """Sınır yükseltilse de ÖDY md.5/1-k esası (2) uyarı olarak gösterilir:
    üçüncü sınav ancak zorunlu hâlde yapılabilir."""
    ayni_gun = [
        oturum("a", "MATEMATİK", ["101|12/B"], saat=(9, 0)),
        oturum("b", "FİZİK", ["101|12/B"], saat=(10, 0), brans="Fizik"),
        oturum("c", "KİMYA", ["101|12/B"], saat=(11, 0), brans="Kimya"),
    ]
    sonuc = dogrula_plan(plan(ayni_gun), baglam(kisisel_gunluk_sinir={"101|12/B": 3}))
    sp11 = [i for i in sonuc if i.kural_kimligi == "SP-11"]
    assert len(sp11) == 1
    assert sp11[0].ciddiyet is Ciddiyet.UYARI
    assert "zorunlu hâl" in sp11[0].aciklama


def test_sp11_dorduncu_sinav_her_durumda_engeldir() -> None:
    """Zorunlu hâlde bile yalnız bir sınav eklenebilir; kişisel sınır 4'e
    çıkarılmış olsa da dördüncü sınav engeldir."""
    ayni_gun = [
        oturum("a", "MATEMATİK", ["101|12/B"], saat=(9, 0)),
        oturum("b", "FİZİK", ["101|12/B"], saat=(10, 0), brans="Fizik"),
        oturum("c", "KİMYA", ["101|12/B"], saat=(11, 0), brans="Kimya"),
        oturum("d", "TARİH", ["101|12/B"], saat=(13, 30), brans="Tarih"),
    ]
    sonuc = dogrula_plan(plan(ayni_gun), baglam(kisisel_gunluk_sinir={"101|12/B": 4}))
    sp11 = [i for i in sonuc if i.kural_kimligi == "SP-11"]
    assert sp11 and sp11[0].engel_mi
    assert "3 sınavı aşamaz" in sp11[0].aciklama


def test_sp11_secilen_daha_siki_sinir_da_gosterilir() -> None:
    """Kullanıcı günde bir sınav seçtiyse ikinci sınav uyarıdır."""
    ayni_gun = [
        oturum("a", "MATEMATİK", ["101|9/A"], saat=(9, 0)),
        oturum("b", "FİZİK", ["101|9/A"], saat=(10, 0), brans="Fizik"),
    ]
    siki = dogrula_plan(plan(ayni_gun, ogrenci_gunluk_sinav_siniri=1), baglam())
    olagan = dogrula_plan(plan(ayni_gun, ogrenci_gunluk_sinav_siniri=2), baglam())
    assert any(i.kural_kimligi == "SP-11" and "seçilen sınır 1" in i.aciklama for i in siki)
    assert "SP-11" not in kimlikler(olagan)


def test_sp11_iki_asamali_ders_tek_sinav_sayilir() -> None:
    """Varsayılan sayımda yazılı+uygulama tek sınavdır; öğrencinin o gün üç
    oturumu olsa da iki sınavı sayılır."""
    oturumlar = [
        oturum("a", "MATEMATİK", ["101|9/A"], saat=(9, 0)),
        oturum("b", "İNGİLİZCE", ["101|9/A"], saat=(10, 0), brans="İngilizce",
               birim="ing-9", tur=OturumTuru.YAZILI),
        oturum("c", "İNGİLİZCE", ["101|9/A"], saat=(11, 0), brans="İngilizce",
               birim="ing-9", tur=OturumTuru.UYGULAMA),
    ]
    tek = gunluk_sinav_yuku(oturumlar, IkiAsamaliSayim.TEK)
    ayri = gunluk_sinav_yuku(oturumlar, IkiAsamaliSayim.AYRI)
    assert list(tek.values()) == [2]
    assert list(ayri.values()) == [3]


def test_sp11_ayri_sayim_secilirse_sinir_asilir() -> None:
    oturumlar = [
        oturum("a", "MATEMATİK", ["101|9/A"], saat=(9, 0)),
        oturum("b", "İNGİLİZCE", ["101|9/A"], saat=(10, 0), brans="İngilizce", birim="ing-9"),
        oturum("c", "İNGİLİZCE", ["101|9/A"], saat=(11, 0), brans="İngilizce",
               birim="ing-9", tur=OturumTuru.UYGULAMA),
    ]
    tek_sayim = dogrula_plan(plan(oturumlar, iki_asamali_sayim=IkiAsamaliSayim.TEK), baglam())
    ayri_sayim = dogrula_plan(plan(oturumlar, iki_asamali_sayim=IkiAsamaliSayim.AYRI), baglam())
    assert "SP-11" not in kimlikler(tek_sayim)
    assert "SP-11" in kimlikler(ayri_sayim)


def test_ogrenci_ayni_saatte_iki_sinavda_olamaz() -> None:
    cakisan = [
        oturum("a", "MATEMATİK", ["101|9/A"], saat=(9, 0)),
        oturum("b", "FİZİK", ["101|9/A"], saat=(9, 0), brans="Fizik", salonlar=(2,)),
    ]
    sonuc = dogrula_plan(plan(cakisan), baglam())
    assert engelleri_ayikla(sonuc)
    assert any("aynı anda iki sınavda" in i.aciklama for i in sonuc)


# --------------------------------------------------- SP-02 / SP-03 görev

def test_sp02_tek_komisyon_uyesi_engeldir() -> None:
    tek = oturum("a", "MATEMATİK", ["101|9/A"])
    sonuc = dogrula_plan(plan([tek], gorevler("a", komisyon=(1,), gozcu=(3,))), baglam())
    assert "SP-02" in kimlikler(sonuc)


def test_sp02_alan_ogretmeni_yoksa_engeldir() -> None:
    tek = oturum("a", "MATEMATİK", ["101|9/A"])
    sonuc = dogrula_plan(plan([tek], gorevler("a", komisyon=(3, 4), gozcu=(5,))), baglam())
    assert any("alanından öğretmen yok" in i.aciklama for i in sonuc)


def test_sp02_tek_alan_ogretmeninde_gerekce_zorunludur() -> None:
    tek = oturum("a", "MATEMATİK", ["101|9/A"])
    gerekcesiz = dogrula_plan(plan([tek], gorevler("a", komisyon=(1, 3), gozcu=(4,))), baglam())
    assert any("gerekçe alanına" in i.aciklama for i in gerekcesiz)
    gerekceli = dogrula_plan(
        plan([tek], gorevler("a", komisyon=(1, 3), gozcu=(4,),
                             gerekce="Okulda ikinci Matematik öğretmeni yok.")), baglam())
    assert not any("gerekçe alanına" in i.aciklama for i in gerekceli)


@pytest.mark.parametrize("ogrenci, salon, gozcu", [
    (1, 1, 1), (30, 1, 1),   # OKY md.58/2-a: bir gözcü öğretmen
    (31, 1, 2),              # 2-b: otuz aşıldı, tek salon
    (20, 2, 3),              # 2-b: "ve/veya birden fazla salonda"
    (31, 2, 3), (61, 3, 4),
])
def test_gozcu_sayisi_hukmun_sozune_gore_hesaplanir(ogrenci, salon, gozcu) -> None:
    """OKY md.58/2-b "ayrıca … daha": salon gözcüleri 2-a'daki gözcüye eklenir."""
    assert gereken_gozcu_sayisi(ogrenci, salon) == gozcu


@pytest.mark.parametrize("gozcu, engel_var", [
    ((3,), True), ((3, 4), True), ((3, 4, 5), False), ((3, 4, 5, 6), True)])
def test_sp03_iki_salonda_uc_gozcu_ister(gozcu, engel_var) -> None:
    """İki gözcü eski sürümün sayısıdır; artık eksiktir (OKY md.58/2-a, 2-b)."""
    iki_salon = oturum("a", "MATEMATİK", [f"{100 + i}|9/A" for i in range(40)], salonlar=(1, 2))
    sonuc = dogrula_plan(plan([iki_salon], gorevler("a", komisyon=(1, 2), gozcu=gozcu)), baglam())
    sp03 = [i for i in sonuc if i.kural_kimligi == "SP-03" and i.engel_mi]
    assert bool(sp03) is engel_var
    assert all("3 gözcü gerekir" in i.aciklama and "yeniden üretin" in i.aciklama for i in sp03)


def test_mudure_ve_rehber_ogretmene_gorev_verilemez() -> None:
    tek = oturum("a", "MATEMATİK", ["101|9/A"])
    sonuc = dogrula_plan(plan([tek], gorevler("a", komisyon=(1, 7), gozcu=(8,))), baglam())
    assert any("Müdüre sınav görevi verilemez" in i.aciklama for i in sonuc)
    assert any("Rehber öğretmene sınav görevi verilemez" in i.aciklama for i in sonuc)


def test_ek03_ayni_kisi_bir_oturumda_iki_rol_alamaz() -> None:
    tek = oturum("a", "MATEMATİK", ["101|9/A"])
    cifte = gorevler("a", komisyon=(1, 2), gozcu=()) + [
        Gorevlendirme("a", 1, GorevRolu.GOZCU)]
    sonuc = dogrula_plan(plan([tek], cifte), baglam())
    assert "EK-03" in kimlikler(sonuc)


def test_ogretmen_ayni_saatte_iki_oturumda_gorevli_olamaz() -> None:
    paralel = [
        oturum("a", "MATEMATİK", ["101|9/A"], saat=(9, 0), salonlar=(1,)),
        oturum("b", "FİZİK", ["201|9/B"], saat=(9, 0), brans="Fizik", salonlar=(2,)),
    ]
    atamalar = gorevler("a", komisyon=(1, 2), gozcu=(3,)) + gorevler("b", komisyon=(3, 4), gozcu=(5,))
    sonuc = dogrula_plan(plan(paralel, atamalar), baglam())
    assert any("aynı anda iki sınavda görevli" in i.aciklama for i in sonuc)


def test_paralel_oturumlar_farkli_gorevlilerle_gecerlidir() -> None:
    """Ders programı kısıtı kalkınca aynı saatte birden fazla sınav yapılabilir."""
    paralel = [
        oturum("a", "MATEMATİK", ["101|9/A"], saat=(9, 0), salonlar=(1,)),
        oturum("b", "KİMYA", ["201|9/B"], saat=(9, 0), brans="Kimya", salonlar=(2,)),
    ]
    atamalar = (gorevler("a", komisyon=(1, 2), gozcu=(3,))
                + gorevler("b", komisyon=(4, 6), gozcu=(5,),
                           gerekce="Okulda ikinci Kimya öğretmeni yok."))
    assert not engelleri_ayikla(dogrula_plan(plan(paralel, atamalar), baglam(), SALONLAR))


def test_ayni_salon_ayni_saatte_iki_sinava_ayrilamaz() -> None:
    paralel = [
        oturum("a", "MATEMATİK", ["101|9/A"], saat=(9, 0), salonlar=(1,)),
        oturum("b", "KİMYA", ["201|9/B"], saat=(9, 0), brans="Kimya", salonlar=(1,)),
    ]
    sonuc = dogrula_plan(plan(paralel), baglam(), SALONLAR)
    assert any("A-101 salonu" in i.aciklama for i in sonuc)


# ------------------------------------------- uzun oturum: süre aralığı çakışması
#
# Uygulamalı sınavın süresini zümre belirler (OKY md.45/1-f); 90 dakikalık
# uygulama 09:00'da başlarsa 10:00 sınavı o bitmeden başlar. Eski doğrulayıcı
# yalnız başlangıç saatlerini karşılaştırdığı için bunu görmüyordu.

def _uygulama(sure: int, salonlar: tuple[int, ...] = (1,)):
    return oturum("u", "İNGİLİZCE", ["101|9/A"], saat=(9, 0), brans="İngilizce",
                  tur=OturumTuru.UYGULAMA, sure=sure, salonlar=salonlar)


def test_ogrenci_uzun_uygulama_surerken_baska_sinava_giremez() -> None:
    sonraki = oturum("m", "MATEMATİK", ["101|9/A"], saat=(10, 0), salonlar=(2,))
    sonuc = dogrula_plan(plan([_uygulama(90), sonraki]), baglam())
    cakisma = [i for i in sonuc if i.kural_kimligi == "SP-11" and "sürüyor" in i.aciklama]
    assert len(cakisma) == 1 and cakisma[0].engel_mi
    assert ("10:00 saatinde aynı anda iki sınavda: MATEMATİK başlarken "
            "İNGİLİZCE (09:00–10:30) sürüyor") in cakisma[0].aciklama


def test_biten_ya_da_uc_uca_gelen_sinav_cakismaz() -> None:
    """Olumsuz senaryo: 40 dakikalık uygulama 09:40'ta, 60 dakikalık 10:00'da biter."""
    sonraki = oturum("m", "MATEMATİK", ["101|9/A"], saat=(10, 0), salonlar=(2,))
    for sure in (40, 60):
        sonuc = dogrula_plan(plan([_uygulama(sure), sonraki]), baglam())
        assert not any("aynı anda" in i.aciklama for i in sonuc), sure


def test_gorevli_uzun_uygulama_surerken_baska_sinavda_gorev_alamaz() -> None:
    sonraki = oturum("m", "MATEMATİK", ["201|9/B"], saat=(10, 0), salonlar=(2,))
    atamalar = gorevler("u", komisyon=(4, 5), gozcu=(3,)) + gorevler("m", komisyon=(1, 2),
                                                                     gozcu=(3,))
    sonuc = dogrula_plan(plan([_uygulama(90), sonraki], atamalar), baglam())
    assert any(i.kural_kimligi == "SP-02" and i.engel_mi and i.aciklama.startswith(
        "Uydurma Fizikçi — 14.09.2026 10:00 saatinde aynı anda iki sınavda görevli: "
        "MATEMATİK başlarken İNGİLİZCE (09:00–10:30) sürüyor") for i in sonuc)
    kisa = dogrula_plan(plan([_uygulama(40), sonraki], atamalar), baglam())
    assert not any("aynı anda iki sınavda görevli" in i.aciklama for i in kisa)


def test_salon_uzun_uygulama_surerken_baska_sinava_ayrilamaz() -> None:
    sonraki = oturum("m", "MATEMATİK", ["201|9/B"], saat=(10, 0), salonlar=(1,))
    sonuc = dogrula_plan(plan([_uygulama(90), sonraki]), baglam(), SALONLAR)
    assert any(i.kural_kimligi == "SP-03" and i.engel_mi and i.aciklama.startswith(
        "A-101 salonu 14.09.2026 10:00 saatinde iki sınava birden ayrılmış: MATEMATİK "
        "başlarken İNGİLİZCE (09:00–10:30) sürüyor") for i in sonuc)
    kisa = dogrula_plan(plan([_uygulama(40), sonraki]), baglam(), SALONLAR)
    assert not any("A-101 salonu" in i.aciklama for i in kisa)


# ------------------------------------------------------------- EK-05 sayaç

K, G = GorevRolu.KOMISYON_UYESI, GorevRolu.GOZCU


def test_ek05_toplu_sozlesme_askisi_takvim_yilina_baglidir() -> None:
    """8. Dönem Toplu Sözleşme md.4: 01.01.2026 – 31.12.2027. Eski sürüm askıyı
    öğretim yılına bağladığı için Eylül 2027 görevlerini sınırlı sayıyordu."""
    assert sinir_askisi(date(2027, 9, 20)) is not None
    assert "8. Dönem" in sinir_askisi(date(2026, 1, 1)).dayanak
    # 7. Dönem: RG 03.09.2023/32298, hizmet kolu md.4; 01.01.2024 – 31.12.2025.
    yedinci = sinir_askisi(date(2025, 9, 15))
    assert yedinci is not None and "32298" in yedinci.dayanak and "Hizmet Kolu md.4" in yedinci.dayanak
    assert sinir_askisi(date(2023, 12, 31)) is None
    assert sinir_askisi(date(2028, 1, 1)) is None


def test_ek05_askidaki_gorevler_sinira_takilmaz() -> None:
    eylul_2027 = [(K, date(2027, 9, 13 + i % 5)) for i in range(20)]
    assert ucretlendirilemeyen_gorevler(eylul_2027) == {K: 0, G: 0}


def test_ek05_aski_disinda_sinir_asimi_sayilir() -> None:
    subat_2028 = [(K, date(2028, 2, 7 + i % 5)) for i in range(13)] + [
        (G, date(2028, 2, 7)) for _ in range(16)]
    assert ucretlendirilemeyen_gorevler(subat_2028) == {K: 1, G: 1}
    sinirda = [(K, date(2028, 2, 7)) for _ in range(12)] + [(G, date(2028, 2, 7))] * 15
    assert ucretlendirilemeyen_gorevler(sinirda) == {K: 0, G: 0}


def test_ek05_askidaki_gorevler_yillik_sayaca_girer() -> None:
    """2027-2028: Eylül'deki 10 görev askıda ama yıl içi sayaca girer; Şubat
    2028'deki 3 görevin 1'i 12'yi aşar."""
    gorevler_ = [(K, date(2027, 9, 14))] * 10 + [(K, date(2028, 2, 8))] * 3
    assert ucretlendirilemeyen_gorevler(gorevler_) == {K: 1, G: 0}


def _subat_2028_oturumlari(adet: int):
    return [replace(oturum(f"o{i}", "MATEMATİK", [f"{100 + i}|9/A"], saat=(9, 0)),
                    tarih=date(2028, 2, 7 + i % 5)) for i in range(adet)]


def test_ek05_sinir_asiminda_uyari_uretilir() -> None:
    oturumlar = _subat_2028_oturumlari(13)
    atamalar = [Gorevlendirme(o.anahtar, 1, K) for o in oturumlar]
    sonuc = dogrula_plan(plan(oturumlar, atamalar),
                         baglam(ogretim_yili="2027-2028",
                                pencere=(date(2028, 2, 7), date(2028, 2, 20))))
    ek05 = [i for i in sonuc if i.kural_kimligi == "EK-05"]
    assert ek05 and "13 komisyon üyeliği" in ek05[0].aciklama
    assert ek05[0].ciddiyet is Ciddiyet.UYARI


def test_ek05_askidaki_tarihlerde_plan_uyari_uretmez() -> None:
    oturumlar = [oturum(f"o{i}", "MATEMATİK", [f"{100 + i}|9/A"], gun=14 + i % 10, saat=(9, 0))
                 for i in range(13)]
    atamalar = [Gorevlendirme(o.anahtar, 1, K) for o in oturumlar]
    sonuc = dogrula_plan(plan(oturumlar, atamalar), baglam(ogretim_yili="2026-2027"))
    assert "EK-05" not in kimlikler(sonuc)


def test_ek05_onceki_donem_gorevleri_hesaba_katilir() -> None:
    """Yıllık sınır tek plana değil yıla bakar: Şubat'ta 11 görev almış kişi
    Haziran planındaki 2 görevle 12'yi aşar."""
    haziran = [replace(oturum(f"h{i}", "MATEMATİK", [f"{100 + i}|9/A"], saat=(9, 0)),
                       tarih=date(2028, 6, 12 + i)) for i in range(2)]
    atamalar = [Gorevlendirme(o.anahtar, 1, K) for o in haziran]
    onceki = tuple((1, K, date(2028, 2, 8)) for _ in range(11))
    pencere = (date(2028, 6, 12), date(2028, 6, 25))
    yalniz_plan = dogrula_plan(plan(haziran, atamalar), baglam(pencere=pencere))
    yil_boyu = dogrula_plan(plan(haziran, atamalar),
                            baglam(pencere=pencere, onceki_gorevler=onceki))
    assert "EK-05" not in kimlikler(yalniz_plan)
    assert "EK-05" in kimlikler(yil_boyu)


# --------------------------------------------------------------- sıralama

def test_ihlaller_once_engel_sonra_uyari_siralanir() -> None:
    karisik = [
        oturum("a", "MATEMATİK", ["101|9/A"], gun=19),   # SP-05 engel
        oturum("b", "FİZİK", ["101|9/A"], gun=30, brans="Fizik"),  # SP-01 engel
    ]
    sonuc = dogrula_plan(plan(karisik), baglam())
    ciddiyetler = [i.ciddiyet for i in sonuc]
    assert ciddiyetler == sorted(ciddiyetler, key=lambda c: {"ENGEL": 0, "UYARI": 1, "BILGI": 2}[c.value])


def test_kurallar_bos_planda_ihlal_uretmez() -> None:
    assert dogrula_plan(plan([]), baglam()) == []


def test_her_kural_ya_denetlenir_ya_bilgidir() -> None:
    """Kayıtlı ama hiçbir şey yapmayan kural bırakılmaz.

    Bir kural ya doğrulayıcıda ihlal üretir, ya servis katmanında uygulanır,
    ya da açıkça BİLGİ düzeyindedir (programın verdiği kararı belgeler).
    Bu üçünden birine girmeyen kural, yapılmayan bir denetimi yapılıyor gibi
    gösterir; eski sürümde 41 kuralın çoğu böyleydi.
    """
    import ast
    import pathlib

    kaynak = pathlib.Path("cekirdek/kurallar.py").read_text(encoding="utf-8")
    ureten = {
        dugum.args[0].value
        for dugum in ast.walk(ast.parse(kaynak))
        if isinstance(dugum, ast.Call)
        and getattr(dugum.func, "id", "") == "ihlal"
        and dugum.args and isinstance(dugum.args[0], ast.Constant)
    }
    # Servis katmanı bir pakettir (veri/hizmet/); kuralı uygulayan modül hangisi
    # olursa olsun bulunur.
    servis = "".join(yol.read_text(encoding="utf-8")
                     for yol in sorted(pathlib.Path("veri/hizmet").glob("*.py")))
    uygulanan = {k for k in KURALLAR if k in servis}
    bilgi = {k for k, t in KURALLAR.items() if t.ciddiyet is Ciddiyet.BILGI}

    acikta = sorted(set(KURALLAR) - ureten - uygulanan - bilgi)
    assert not acikta, f"Bu kurallar hiçbir şey denetlemiyor: {acikta}"


def test_engel_turu_aciklama_metnine_degil_ihlal_konusuna_bakar() -> None:
    """İleti metni değişse de sürükle-bırak engel gruplaması kırılmaz."""
    from cekirdek.kurallar import ihlal
    from cekirdek.modeller import IhlalKonusu
    from veri.hizmet.duzenleme import _engel_turu

    assert _engel_turu(ihlal("SP-02", "k", "Serbest metin", konu=IhlalKonusu.OGRETMEN)) == "ogretmen"
    assert _engel_turu(ihlal("SP-03", "s", "Serbest metin", konu=IhlalKonusu.SALON)) == "salon"
    assert _engel_turu(ihlal("SP-11", "o", "Serbest metin", konu=IhlalKonusu.OGRENCI)) == "ogrenci"
    assert _engel_turu(ihlal("SP-01", "d", "Serbest metin")) == "diger"
