"""Talep oluşturma ve planlama motoru testleri."""

from __future__ import annotations

from datetime import date, time

import pytest

from cekirdek.kurallar import engelleri_ayikla, gereken_gozcu_sayisi, oturumlar_cakisir_mi
from cekirdek.modeller import (
    DersAyari, GorevRolu, IkiAsamaliSayim, OturumTuru, Personel, PlanParametreleri, Salon,
    SorumlulukKaydi,
)
from cekirdek.planlayici import (
    PlanlamaBasarisiz, plan_uret, sinir_onizlemesi, yerlesim_desenleri,
)
from cekirdek.takvim import gunleri_listele, sinav_pencereleri
from cekirdek.talep import birimleri_olustur, yuk_ozeti


PENCERE = sinav_pencereleri(date(2026, 9, 14), date(2027, 2, 8), date(2027, 6, 25))["P1"]
SALONLAR = [Salon(i, f"D-{i:02d}", 30) for i in range(1, 5)]


def kayit(no: str, sube: str, duzey: int, ders: str) -> SorumlulukKaydi:
    return SorumlulukKaydi(no, f"Uydurma Öğrenci {no}", sube, duzey, ders)


def personel_kadrosu(dagilim: dict[str, int]) -> list[Personel]:
    kisiler, kimlik = [], 0
    for brans, adet in dagilim.items():
        for sira in range(adet):
            kimlik += 1
            kisiler.append(Personel(kimlik, f"{brans} Öğretmeni {sira + 1}", brans, "Öğretmen"))
    return kisiler


# ============================================================ birim oluşturma

def test_tek_asamali_ders_tek_oturum_uretir() -> None:
    kayitlar = [kayit("101", "9/A", 9, "MATEMATİK")]
    birimler = birimleri_olustur(kayitlar, {"MATEMATİK": DersAyari("Matematik")}, SALONLAR)
    assert len(birimler) == 1
    assert birimler[0].oturum_turleri == (OturumTuru.YAZILI,)
    assert birimler[0].slot_ihtiyaci == 1


def test_iki_asamali_ders_yazili_ve_uygulama_uretir() -> None:
    """OKY md.58/2-e — eski sürümde bu yalnız sabit yazılmış ders adı için
    çalışıyor, yabancı dil dersleri tek oturum kalıyordu."""
    kayitlar = [kayit("101", "9/A", 9, "İNGİLİZCE")]
    ayar = {"İNGİLİZCE": DersAyari("İngilizce", iki_asamali_mi=True, yabanci_dil_mi=True)}
    birimler = birimleri_olustur(kayitlar, ayar, SALONLAR)
    assert birimler[0].oturum_turleri == (OturumTuru.YAZILI, OturumTuru.UYGULAMA)
    assert birimler[0].slot_ihtiyaci == 2


def test_duzeyler_otuz_ogrenciye_kadar_birlestirilir() -> None:
    """OKY md.58/2-c: toplam otuzu aşmıyorsa tek komisyonla yapılabilir."""
    kayitlar = ([kayit(f"1{i:02d}", "9/A", 9, "MATEMATİK") for i in range(10)]
                + [kayit(f"2{i:02d}", "10/A", 10, "MATEMATİK") for i in range(10)])
    birimler = birimleri_olustur(kayitlar, {"MATEMATİK": DersAyari("Matematik")}, SALONLAR)
    assert len(birimler) == 1
    assert birimler[0].duzeyler == (9, 10)


def test_otuzu_asan_duzeyler_birlestirilmez() -> None:
    kayitlar = ([kayit(f"1{i:02d}", "9/A", 9, "MATEMATİK") for i in range(20)]
                + [kayit(f"2{i:02d}", "10/A", 10, "MATEMATİK") for i in range(20)])
    birimler = birimleri_olustur(kayitlar, {"MATEMATİK": DersAyari("Matematik")}, SALONLAR)
    assert len(birimler) == 2
    assert sorted(b.duzeyler for b in birimler) == [(9,), (10,)]


def test_ortak_ogrencisi_olan_duzeyler_birlestirilmez() -> None:
    """OKY md.58/2-c ek cümlesi: çakışan öğrenciler ayrı ayrı sınava alınır."""
    kayitlar = [kayit("101", "9/A", 9, "MATEMATİK"), kayit("101", "9/A", 10, "MATEMATİK")]
    birimler = birimleri_olustur(kayitlar, {"MATEMATİK": DersAyari("Matematik")}, SALONLAR)
    assert len(birimler) == 2


def test_brans_eslemesi_eksik_ders_plan_uretimini_durdurur() -> None:
    kayitlar = [kayit("101", "9/A", 9, "MATEMATİK")]
    with pytest.raises(ValueError, match="branş eşlemesi"):
        birimleri_olustur(kayitlar, {"MATEMATİK": DersAyari("  ")}, SALONLAR)


def test_salon_sayisi_ogrenci_sayisindan_hesaplanir() -> None:
    kayitlar = [kayit(f"{i:03d}", "9/A", 9, "MATEMATİK") for i in range(45)]
    birimler = birimleri_olustur(kayitlar, {"MATEMATİK": DersAyari("Matematik")}, SALONLAR)
    assert birimler[0].salon_sayisi == 2
    assert birimler[0].gorevli_ihtiyaci == 5  # 2 komisyon + 3 gözcü (OKY md.58/2-a, 2-b)


# ================================================================= yük özeti

def test_yuk_ozeti_iki_asamali_sayimi_uygular() -> None:
    kayitlar = [kayit("101", "9/A", 9, "İNGİLİZCE"), kayit("101", "9/A", 9, "MATEMATİK")]
    ayar = {"İNGİLİZCE": DersAyari("İngilizce", iki_asamali_mi=True),
            "MATEMATİK": DersAyari("Matematik")}
    birimler = birimleri_olustur(kayitlar, ayar, SALONLAR)
    assert yuk_ozeti(birimler, IkiAsamaliSayim.TEK, 2).azami_yuk == 2
    assert yuk_ozeti(birimler, IkiAsamaliSayim.AYRI, 2).azami_yuk == 3


def test_pencere_onerisi_cogunluga_gore_secilir() -> None:
    """Bir hafta = 5 iş günü × 2 sınav = 10; iki hafta = 20."""
    ozet = yuk_ozeti([], IkiAsamaliSayim.TEK, 2)
    ozet = type(ozet)({f"o{i}": 10 for i in range(100)}, 2)
    assert ozet.onerilen_gun_sayisi(6) == 5
    ozet = type(ozet)({f"o{i}": 20 for i in range(100)}, 2)
    assert ozet.onerilen_gun_sayisi(6) == 10


def test_asiri_yuklu_azinlik_pencereyi_belirlemez() -> None:
    """%99'u 5 dersli, üç öğrenci 26-31 dersli olan gerçek dağılım."""
    yukler = {f"o{i}": 5 for i in range(337)}
    yukler.update({"agir1": 31, "agir2": 26, "agir3": 12})
    ozet = yuk_ozeti([], IkiAsamaliSayim.TEK, 2)
    ozet = type(ozet)(yukler, 2)
    assert ozet.cogunluk_yuku == 5
    assert ozet.azami_yuk == 31
    # Çoğunluk bir haftaya sığar ama 31 dersli öğrenci günde en çok 3 sınavla
    # (ÖDY md.5/1-k) en az 11 gün ister; öneri bu tabanın altına inemez.
    assert ozet.asgari_gun_sayisi(6) == 11
    assert ozet.onerilen_gun_sayisi(6) == 11


def test_kisisel_sinir_yalniz_sigmayan_ogrenci_icin_yukseltilir() -> None:
    ozet = yuk_ozeti([], IkiAsamaliSayim.TEK, 2)
    ozet = type(ozet)({"normal": 5, "agir": 25}, 2)
    sinirlar = ozet.kisisel_sinirlar(10, slot_sayisi=6)
    assert "normal" not in sinirlar          # 5 sınav / 10 gün → sınır 2 yeterli
    assert sinirlar["agir"] == 3             # 25 / 10 = 2,5 → en düşük 3


def test_gunluk_uc_sinavi_asan_sinir_reddedilir() -> None:
    """ÖDY md.5/1-k: zorunlu hâlde bile günde üçü aşamaz. Eski sürüm 31
    dersli öğrencinin sınırını 10 günlük planda 4'e çıkarıyordu."""
    ozet = yuk_ozeti([], IkiAsamaliSayim.TEK, 2)
    ozet = type(ozet)({"agir": 31}, 2)
    with pytest.raises(ValueError, match="ÖDY md.5/1-k"):
        ozet.kisisel_sinirlar(10, slot_sayisi=6, etiketler={"agir": "Uydurma Öğrenci"})
    try:
        ozet.kisisel_sinirlar(10, slot_sayisi=6, etiketler={"agir": "Uydurma Öğrenci"})
    except ValueError as hata:
        assert "Uydurma Öğrenci: 31 sınav" in str(hata)
        # Tavan yönetmelikten geliyor: en az gün söylenir, oturum saati önerilmez
        # (gerçek veride 31 sınavlı öğrenciye "oturum saati ekleyin" deniyordu).
        assert "en az 11 gün" in str(hata)
        assert "Hafta sonunu açın" in str(hata) and "oturum saati ekleyin" not in str(hata)


def test_gunluk_slot_sayisini_asan_sinir_reddedilir() -> None:
    """Olumsuz senaryo: bağlayan sınır slot sayısıysa oturum saati eklemek önerilir."""
    ozet = yuk_ozeti([], IkiAsamaliSayim.TEK, 2)
    ozet = type(ozet)({"agir": 9}, 2)
    with pytest.raises(ValueError, match="oturum saati var") as hata:
        ozet.kisisel_sinirlar(3, slot_sayisi=2)   # 9/3 → günde 3, ama 2 slot var
    assert "Günlük oturum saati ekleyin" in str(hata.value)
    assert "en az 5 gün" in str(hata.value)       # günde en çok 2 sınavla 9 sınav


def test_sinir_onizlemesi_uygulanamayan_secenegi_isaretler() -> None:
    ozet = yuk_ozeti([], IkiAsamaliSayim.TEK, 2)
    ozet = type(ozet)({"agir": 31}, 2)
    onizleme = {o.gun_sayisi: o for o in sinir_onizlemesi(ozet, [5, 10, 14], 6)}
    assert not onizleme[5].uygulanabilir_mi      # günde 7 sınav
    assert not onizleme[10].uygulanabilir_mi     # günde 4 sınav: tavan 3
    assert "TAVANI AŞILIR" in onizleme[10].ozet()
    assert onizleme[14].uygulanabilir_mi
    assert onizleme[14].en_yuksek_sinir == 3


# =============================================================== plan üretme

@pytest.fixture()
def kucuk_senaryo():
    kayitlar = []
    for sira in range(12):
        kayitlar.append(kayit(f"{100 + sira}", "9/A", 9, "MATEMATİK"))
        kayitlar.append(kayit(f"{100 + sira}", "9/A", 9, "FİZİK"))
    for sira in range(6):
        kayitlar.append(kayit(f"{200 + sira}", "10/B", 10, "İNGİLİZCE"))
    ayarlar = {
        "MATEMATİK": DersAyari("Matematik"),
        "FİZİK": DersAyari("Fizik"),
        "İNGİLİZCE": DersAyari("İngilizce", iki_asamali_mi=True, yabanci_dil_mi=True),
    }
    personel = personel_kadrosu({"Matematik": 3, "Fizik": 3, "İngilizce": 3, "Tarih": 3})
    return kayitlar, ayarlar, personel


def _uret(kucuk_senaryo, **param):
    kayitlar, ayarlar, personel = kucuk_senaryo
    birimler = birimleri_olustur(kayitlar, ayarlar, SALONLAR)
    varsayilan = dict(pencere_kodu="P1", ogrenci_gunluk_sinav_siniri=2)
    varsayilan.update(param)
    parametreler = PlanParametreleri(**varsayilan)
    gunler = gunleri_listele(PENCERE[0], PENCERE[1], parametreler.hafta_sonu_kullan)
    return plan_uret(birimler, parametreler, gunler, personel, SALONLAR, PENCERE,
                     ogretim_yili="2026-2027")


def test_uretilen_plan_kural_ihlali_icermez(kucuk_senaryo) -> None:
    sonuc = _uret(kucuk_senaryo)
    assert engelleri_ayikla(sonuc.ihlaller) == []
    assert len(sonuc.plan.oturumlar) == 4        # matematik, fizik, ingilizce×2


def test_plan_belirlenimlidir(kucuk_senaryo) -> None:
    """Aynı girdi aynı programı üretmelidir."""
    birinci, ikinci = _uret(kucuk_senaryo), _uret(kucuk_senaryo)

    def imza(sonuc):
        return ([(o.anahtar, o.tarih, o.saat, o.salon_kimlikleri)
                 for o in sonuc.plan.oturumlar],
                sorted((g.oturum_anahtari, g.personel_kimligi, g.rol.value)
                       for g in sonuc.plan.gorevlendirmeler))

    assert imza(birinci) == imza(ikinci)


def test_iki_asamali_ders_ayni_gun_ardisik_saatte_planlanir(kucuk_senaryo) -> None:
    sonuc = _uret(kucuk_senaryo)
    ingilizce = sorted((o for o in sonuc.plan.oturumlar if o.ders_adi == "İNGİLİZCE"),
                       key=lambda o: o.saat)
    assert len(ingilizce) == 2
    assert ingilizce[0].tarih == ingilizce[1].tarih
    assert ingilizce[0].oturum_turu is OturumTuru.YAZILI
    assert ingilizce[1].oturum_turu is OturumTuru.UYGULAMA


def test_iki_asamali_dersin_komisyonu_ayni_kalir(kucuk_senaryo) -> None:
    """OKY md.58/2-e: komisyonların aynı üyelerden oluşturulması esastır."""
    sonuc = _uret(kucuk_senaryo)
    komisyonlar = [
        frozenset(g.personel_kimligi for g in sonuc.plan.oturum_gorevleri(o.anahtar)
                  if g.rol is GorevRolu.KOMISYON_UYESI)
        for o in sonuc.plan.oturumlar if o.ders_adi == "İNGİLİZCE"
    ]
    assert len(set(komisyonlar)) == 1


def test_her_oturumda_iki_komisyon_uyesi_ve_gereken_gozcu(kucuk_senaryo) -> None:
    sonuc = _uret(kucuk_senaryo)
    for oturum in sonuc.plan.oturumlar:
        gorevler = sonuc.plan.oturum_gorevleri(oturum.anahtar)
        komisyon = [g for g in gorevler if g.rol is GorevRolu.KOMISYON_UYESI]
        gozcu = [g for g in gorevler if g.rol is GorevRolu.GOZCU]
        assert len(komisyon) == 2
        assert len(gozcu) == gereken_gozcu_sayisi(oturum.ogrenci_sayisi, oturum.salon_sayisi)
        assert len({g.personel_kimligi for g in gorevler}) == len(gorevler)


def test_paralel_oturum_mumkundur() -> None:
    """Ders programı kısıtı olmadığı için aynı saatte birden fazla sınav
    yapılabilir; eski motor buna hiç izin vermiyordu."""
    kayitlar = [kayit(f"{100 + i}", "9/A", 9, ders)
                for i, ders in enumerate(["MATEMATİK", "FİZİK", "KİMYA", "TARİH"])]
    ayarlar = {d: DersAyari(b) for d, b in
               (("MATEMATİK", "Matematik"), ("FİZİK", "Fizik"),
                ("KİMYA", "Kimya"), ("TARİH", "Tarih"))}
    personel = personel_kadrosu({"Matematik": 2, "Fizik": 2, "Kimya": 2, "Tarih": 2,
                                 "Coğrafya": 4})
    parametreler = PlanParametreleri(pencere_kodu="P1", hedef_gun_sayisi=1)
    gunler = gunleri_listele(PENCERE[0], PENCERE[1], False)
    sonuc = plan_uret(birimleri_olustur(kayitlar, ayarlar, SALONLAR), parametreler,
                      gunler, personel, SALONLAR, PENCERE, ogretim_yili="2026-2027")
    assert sonuc.kullanilan_gun_sayisi == 1
    assert engelleri_ayikla(sonuc.ihlaller) == []


def test_hafta_sonu_ancak_gerektiginde_kullanilir(kucuk_senaryo) -> None:
    """OKY md.58/2-ç: hafta içinde planlanır, gerektiğinde hafta sonu."""
    sonuc = _uret(kucuk_senaryo, hafta_sonu_kullan=True)
    assert all(o.tarih.weekday() < 5 for o in sonuc.plan.oturumlar)


def test_gorev_yuku_kisiler_arasinda_dengelenir(kucuk_senaryo) -> None:
    sonuc = _uret(kucuk_senaryo)
    sayac: dict[int, int] = {}
    for gorev in sonuc.plan.gorevlendirmeler:
        sayac[gorev.personel_kimligi] = sayac.get(gorev.personel_kimligi, 0) + 1
    assert max(sayac.values()) - min(sayac.values()) <= 2


def test_salon_yoksa_anlasilir_hata(kucuk_senaryo) -> None:
    kayitlar, ayarlar, personel = kucuk_senaryo
    birimler = birimleri_olustur(kayitlar, ayarlar, SALONLAR)
    gunler = gunleri_listele(PENCERE[0], PENCERE[1], False)
    with pytest.raises(PlanlamaBasarisiz, match="sınav salonu tanımlanmalıdır"):
        plan_uret(birimler, PlanParametreleri(pencere_kodu="P1"), gunler,
                  personel, [], PENCERE)


def test_alan_ogretmeni_yoksa_teshis_uretir() -> None:
    kayitlar = [kayit("101", "9/A", 9, "MATEMATİK")]
    ayarlar = {"MATEMATİK": DersAyari("Matematik")}
    personel = personel_kadrosu({"Tarih": 5})   # hiç matematikçi yok
    birimler = birimleri_olustur(kayitlar, ayarlar, SALONLAR)
    gunler = gunleri_listele(PENCERE[0], PENCERE[1], False)
    with pytest.raises(PlanlamaBasarisiz) as hata:
        plan_uret(birimler, PlanParametreleri(pencere_kodu="P1"), gunler,
                  personel, SALONLAR, PENCERE)
    assert "Matematik branşında görev alabilecek öğretmen yok" in str(hata.value)


def test_gorev_alabilecek_personel_yoksa_anlasilir_hata(kucuk_senaryo) -> None:
    kayitlar, ayarlar, _ = kucuk_senaryo
    birimler = birimleri_olustur(kayitlar, ayarlar, SALONLAR)
    gunler = gunleri_listele(PENCERE[0], PENCERE[1], False)
    yalniz_mudur = [Personel(1, "Uydurma Müdür", "Matematik", "Müdür"),
                    Personel(2, "Uydurma Rehber", "Rehberlik", "Öğretmen")]
    with pytest.raises(PlanlamaBasarisiz, match="Görev alabilecek personel yok"):
        plan_uret(birimler, PlanParametreleri(pencere_kodu="P1"), gunler,
                  yalniz_mudur, SALONLAR, PENCERE)


def test_salon_yetersizliginde_teshis_salon_sayisini_soyler() -> None:
    kayitlar = [kayit(f"{i:03d}", "9/A", 9, "MATEMATİK") for i in range(90)]
    ayarlar = {"MATEMATİK": DersAyari("Matematik")}
    tek_salon = [Salon(1, "D-01", 30)]
    with pytest.raises(ValueError, match="salonlar yetersiz"):
        birimleri_olustur(kayitlar, ayarlar, tek_salon)


def test_musait_olmayan_ogretmene_gorev_verilmez() -> None:
    """OKY md.58/2-ç: dersleri aksatmayacak şekilde. Tek matematikçi pazartesi
    bütün gün derste; matematik sınavı pazartesiye konmaz."""
    from cekirdek.modeller import Musaitsizlik
    kayitlar = [kayit("101", "9/A", 9, "MATEMATİK")]
    ayarlar = {"MATEMATİK": DersAyari("Matematik")}
    personel = personel_kadrosu({"Matematik": 1, "Tarih": 3})
    pazartesi = Musaitsizlik(1, hafta_gunu=0)
    gunler = gunleri_listele(PENCERE[0], PENCERE[1], False)
    sonuc = plan_uret(birimleri_olustur(kayitlar, ayarlar, SALONLAR),
                      PlanParametreleri(pencere_kodu="P1"), gunler, personel, SALONLAR,
                      PENCERE, ogretim_yili="2026-2027", musaitsizlikler={1: (pazartesi,)})
    assert all(o.tarih.weekday() != 0 for o in sonuc.plan.oturumlar)
    assert engelleri_ayikla(sonuc.ihlaller) == []


def test_musaitlik_her_saati_kapatirsa_teshis_uretir() -> None:
    from cekirdek.modeller import Musaitsizlik
    kayitlar = [kayit("101", "9/A", 9, "MATEMATİK")]
    ayarlar = {"MATEMATİK": DersAyari("Matematik")}
    personel = personel_kadrosu({"Matematik": 1, "Tarih": 3})
    hep_dolu = tuple(Musaitsizlik(1, hafta_gunu=g) for g in range(7))
    gunler = gunleri_listele(PENCERE[0], PENCERE[1], False)
    with pytest.raises(PlanlamaBasarisiz, match="müsait olduğu oturum-slot sayısı 0"):
        plan_uret(birimleri_olustur(kayitlar, ayarlar, SALONLAR),
                  PlanParametreleri(pencere_kodu="P1"), gunler, personel, SALONLAR, PENCERE,
                  musaitsizlikler={1: hep_dolu})


def test_gozculer_salonlara_eslenir() -> None:
    """OKY md.58/2-b: her salon için bir gözcü; hangi gözcünün hangi salonda
    olduğu kayda geçer. OKY md.58/2-a'daki gözcü bütün salonlar içindir, salonsuz yazılır."""
    kayitlar = [kayit(f"{i:03d}", "9/A", 9, "MATEMATİK") for i in range(45)]
    ayarlar = {"MATEMATİK": DersAyari("Matematik")}
    personel = personel_kadrosu({"Matematik": 2, "Tarih": 3})
    gunler = gunleri_listele(PENCERE[0], PENCERE[1], False)
    sonuc = plan_uret(birimleri_olustur(kayitlar, ayarlar, SALONLAR),
                      PlanParametreleri(pencere_kodu="P1"), gunler, personel, SALONLAR,
                      PENCERE, ogretim_yili="2026-2027")
    oturum = sonuc.plan.oturumlar[0]
    gozcu_salonlari = [g.salon_kimligi for g in sonuc.plan.oturum_gorevleri(oturum.anahtar)
                       if g.rol is GorevRolu.GOZCU]
    assert gozcu_salonlari == [*oturum.salon_kimlikleri, None]


def test_gozcu_yetmeyince_eksik_gozculu_plan_uretilmez() -> None:
    """İki salona iki gözcü yeterdi; üçüncüsü bulunamıyorsa plan sessizce eksik çıkmaz."""
    kayitlar = [kayit(f"{i:03d}", "9/A", 9, "MATEMATİK") for i in range(45)]
    birimler = birimleri_olustur(kayitlar, {"MATEMATİK": DersAyari("Matematik")}, SALONLAR)
    with pytest.raises(PlanlamaBasarisiz):
        plan_uret(birimler, PlanParametreleri(pencere_kodu="P1"),
                  gunleri_listele(PENCERE[0], PENCERE[1], False),
                  personel_kadrosu({"Matematik": 2, "Tarih": 2}), SALONLAR,
                  PENCERE, ogretim_yili="2026-2027")


def test_uygulama_suresi_ayri_verilir() -> None:
    kayitlar = [kayit("101", "9/A", 9, "İNGİLİZCE")]
    ayarlar = {"İNGİLİZCE": DersAyari("İngilizce", iki_asamali_mi=True)}
    personel = personel_kadrosu({"İngilizce": 2, "Tarih": 2})
    gunler = gunleri_listele(PENCERE[0], PENCERE[1], False)
    sonuc = plan_uret(birimleri_olustur(kayitlar, ayarlar, SALONLAR),
                      PlanParametreleri(pencere_kodu="P1", uygulama_suresi_dakika=55),
                      gunler, personel, SALONLAR, PENCERE, ogretim_yili="2026-2027")
    sureler = {o.oturum_turu: o.sure_dakika for o in sonuc.plan.oturumlar}
    assert sureler == {OturumTuru.YAZILI: 40, OturumTuru.UYGULAMA: 55}
    assert engelleri_ayikla(sonuc.ihlaller) == []


# ------------------------------------------------------ uzun uygulama sınavı
#
# Uygulamalı sınavın süresini zümre belirler (OKY md.45/1-f). Eski planlayıcı
# her oturuma tek slot ayırıyordu: 90 dakikalık uygulama sonraki slota taşar,
# oraya konan sınavla öğrenci, görevli ya da salon çakışırdı.

UC_SLOT = (time(9, 0), time(10, 0), time(11, 0))


def _iki_asamali_birim():
    kayitlar = [kayit("101", "9/A", 9, "İNGİLİZCE")]
    ayar = {"İNGİLİZCE": DersAyari("İngilizce", iki_asamali_mi=True, yabanci_dil_mi=True)}
    return birimleri_olustur(kayitlar, ayar, SALONLAR)[0]


def test_uzun_uygulama_sonraki_slotlari_da_tutar() -> None:
    """Varsayılan saatler 08:00, 09:00, 10:00, 11:00, 13:30, 14:30."""
    desenler = yerlesim_desenleri(
        _iki_asamali_birim(), PlanParametreleri(pencere_kodu="P1", uygulama_suresi_dakika=90))
    assert desenler[0] == ((0, 1), (0, 1, 2))      # uygulama 09:00–10:30, 10:00'ı da tutar
    assert desenler[3] == ((3, 4), (3, 4, 5))      # 11:00 yazılısından sonra 13:30
    assert desenler[4] == ((4, 5), (4, 5))         # 14:30 günün son saati
    assert desenler[5] is None                     # uygulamaya saat kalmaz


def test_kisa_uygulama_eskisi_gibi_tek_slot_tutar() -> None:
    """Olumsuz senaryo: süre bir sonraki saate taşmıyorsa desen değişmez."""
    desenler = yerlesim_desenleri(_iki_asamali_birim(), PlanParametreleri(pencere_kodu="P1"))
    assert desenler[:5] == [((s, s + 1), (s, s + 1)) for s in range(5)]
    assert desenler[5] is None


def _tek_gunluk(kayitlar, ayarlar, personel, uygulama_suresi, **ek):
    parametreler = PlanParametreleri(pencere_kodu="P1", hedef_gun_sayisi=1,
                                     slot_saatleri=UC_SLOT,
                                     uygulama_suresi_dakika=uygulama_suresi)
    gunler = gunleri_listele(PENCERE[0], PENCERE[1], False)
    return plan_uret(birimleri_olustur(kayitlar, ayarlar, SALONLAR), parametreler, gunler,
                     personel, SALONLAR, PENCERE, ogretim_yili="2026-2027", **ek)


IKI_DERS = {"İNGİLİZCE": DersAyari("İngilizce", iki_asamali_mi=True, yabanci_dil_mi=True),
            "MATEMATİK": DersAyari("Matematik")}


def test_uzun_uygulama_surerken_ogrencinin_sinavi_baslamaz() -> None:
    """Eski planlayıcı yazılıyı 09:00'a, uygulamayı 10:00'a, matematiği 11:00'e
    koyuyordu; öğrenci 11:30'a kadar uygulamadaydı."""
    kayitlar = [kayit("101", "9/A", 9, "İNGİLİZCE"), kayit("101", "9/A", 9, "MATEMATİK")]
    personel = personel_kadrosu({"İngilizce": 2, "Matematik": 2, "Tarih": 2})
    sonuc = _tek_gunluk(kayitlar, IKI_DERS, personel, 90)
    assert engelleri_ayikla(sonuc.ihlaller) == []
    oturumlar = sonuc.plan.oturumlar
    assert {o.oturum_turu: o.sure_dakika for o in oturumlar if o.ders_adi == "İNGİLİZCE"} == {
        OturumTuru.YAZILI: 40, OturumTuru.UYGULAMA: 90}
    assert not any(oturumlar_cakisir_mi(a, b)
                   for i, a in enumerate(oturumlar) for b in oturumlar[i + 1:])


def test_kisa_uygulamada_ogrencinin_sinavi_sonraki_saatte_baslar() -> None:
    """Olumsuz senaryo: 40 dakikalık uygulama 10:40'ta biter, 11:00 boş kalmaz."""
    kayitlar = [kayit("101", "9/A", 9, "İNGİLİZCE"), kayit("101", "9/A", 9, "MATEMATİK")]
    personel = personel_kadrosu({"İngilizce": 2, "Matematik": 2, "Tarih": 2})
    sonuc = _tek_gunluk(kayitlar, IKI_DERS, personel, 40)
    assert engelleri_ayikla(sonuc.ihlaller) == []
    saatler = {(o.ders_adi, o.oturum_turu): o.saat for o in sonuc.plan.oturumlar}
    assert saatler == {("İNGİLİZCE", OturumTuru.YAZILI): time(9, 0),
                       ("İNGİLİZCE", OturumTuru.UYGULAMA): time(10, 0),
                       ("MATEMATİK", OturumTuru.YAZILI): time(11, 0)}


def test_uzun_uygulamanin_gorevlisi_ve_salonu_sonraki_sinava_verilmez() -> None:
    """Matematikçiler 10:40'a kadar derste: matematik ancak 11:00'de başlar,
    o sırada başka öğrencinin uygulaması sürüyor. Gözcülüğü az olan İngilizce
    öğretmeni ve ilk salon boş sayılsaydı matematiğe onlar verilirdi."""
    from cekirdek.modeller import Musaitsizlik
    kayitlar = [kayit("101", "9/A", 9, "İNGİLİZCE"), kayit("201", "9/B", 9, "MATEMATİK")]
    personel = personel_kadrosu({"İngilizce": 2, "Matematik": 2, "Tarih": 1, "Kimya": 1})
    derste = {k: (Musaitsizlik(k, bas_saat=time(9, 0), bit_saat=time(10, 40)),) for k in (3, 4)}
    sonuc = _tek_gunluk(kayitlar, IKI_DERS, personel, 90, musaitsizlikler=derste)
    assert engelleri_ayikla(sonuc.ihlaller) == []
    uygulama = next(o for o in sonuc.plan.oturumlar if o.oturum_turu is OturumTuru.UYGULAMA)
    matematik = next(o for o in sonuc.plan.oturumlar if o.ders_adi == "MATEMATİK")
    assert (uygulama.saat, matematik.saat) == (time(10, 0), time(11, 0))   # senaryo önkoşulu

    def gorevliler(oturum):
        return {g.personel_kimligi for g in sonuc.plan.oturum_gorevleri(oturum.anahtar)}

    assert not gorevliler(uygulama) & gorevliler(matematik)
    assert not set(uygulama.salon_kimlikleri) & set(matematik.salon_kimlikleri)


def test_uygulamaya_saat_kalmayan_gun_teshis_edilir() -> None:
    kayitlar = [kayit("101", "9/A", 9, "İNGİLİZCE")]
    personel = personel_kadrosu({"İngilizce": 2, "Tarih": 2})
    parametreler = PlanParametreleri(pencere_kodu="P1", slot_saatleri=(time(9, 0),))
    gunler = gunleri_listele(PENCERE[0], PENCERE[1], False)
    with pytest.raises(PlanlamaBasarisiz, match="art arda"):
        plan_uret(birimleri_olustur(kayitlar, IKI_DERS, SALONLAR), parametreler, gunler,
                  personel, SALONLAR, PENCERE)


def test_gunluk_sinir_ucu_asamaz() -> None:
    with pytest.raises(ValueError, match="ÖDY md.5/1-k"):
        PlanParametreleri(pencere_kodu="P1", ogrenci_gunluk_sinav_siniri=4).dogrula()


def _buyuk_okul(tohum: int):
    """Uydurma ama gerçekçi ölçekte okul: ~850 kayıt, ~270 öğrenci, 15 ders.

    Eski arama bu ölçekte 10 dakikalık bütçeyle bile plan bulamıyordu.
    """
    import random
    rastgele = random.Random(tohum)
    dersler = {"MATEMATİK": ("Matematik", False, 30), "FİZİK": ("Fizik", False, 18),
               "KİMYA": ("Kimya", False, 16), "BİYOLOJİ": ("Biyoloji", False, 12),
               "TARİH": ("Tarih", False, 8), "COĞRAFYA": ("Coğrafya", False, 7),
               "TÜRK DİLİ VE EDEBİYATI": ("Türk Dili ve Edebiyatı", True, 14),
               "İNGİLİZCE": ("İngilizce", True, 12), "ALMANCA": ("Almanca", True, 6),
               "FELSEFE": ("Felsefe", False, 5)}
    adlar, agirlik = list(dersler), [d[2] for d in dersler.values()]
    kayitlar, no = [], 1000
    for sinif in (10, 11, 12):
        for sube in "ABCDEFGH":
            for _ in range(rastgele.randint(8, 14)):
                no += 1
                adet = rastgele.choices([1, 2, 3, 4, 5, 6, 9, 12, 15],
                                        [30, 25, 18, 9, 6, 4, 3, 3, 2])[0]
                secilen: set[tuple[int, str]] = set()
                while len(secilen) < min(adet, (sinif - 9) * len(adlar)):
                    secilen.add((rastgele.randint(9, sinif - 1),
                                 rastgele.choices(adlar, agirlik)[0]))
                kayitlar += [kayit(str(no), f"{sinif}/{sube}", d, ders) for d, ders in secilen]
    ayarlar = {ders: DersAyari(b, iki_asamali_mi=iki) for ders, (b, iki, _) in dersler.items()}
    personel = personel_kadrosu({"Matematik": 9, "Fizik": 5, "Kimya": 4, "Biyoloji": 4,
                                 "Tarih": 4, "Coğrafya": 4, "Türk Dili ve Edebiyatı": 8,
                                 "İngilizce": 7, "Almanca": 2, "Felsefe": 3, "Müzik": 2})
    salonlar = [Salon(i, f"S-{i}", 30) for i in range(1, 11)]
    return kayitlar, ayarlar, personel, salonlar


@pytest.mark.parametrize("tohum", [11, 15])
def test_gercekci_olcekte_plan_uretilir(tohum) -> None:
    """Eski arama bu iki okulda da plan üretemiyordu. 15'te pencerenin son
    gün sayısı geniş bütçe ister; dar bütçede plan hafta sonuna taşıyordu."""
    kayitlar, ayarlar, personel, salonlar = _buyuk_okul(tohum)
    birimler = birimleri_olustur(kayitlar, ayarlar, salonlar)
    gunler = gunleri_listele(PENCERE[0], PENCERE[1], False)
    sonuc = plan_uret(birimler, PlanParametreleri(pencere_kodu="P1"), gunler, personel,
                      salonlar, PENCERE, ogretim_yili="2026-2027")
    assert engelleri_ayikla(sonuc.ihlaller) == []
    assert sonuc.kullanilan_gun_sayisi <= 10


def test_buyuk_planda_da_belirlenimlidir() -> None:
    """Bütçe düğümle tutulduğu için sonuç makinenin hızına bağlı değildir."""
    kayitlar, ayarlar, personel, salonlar = _buyuk_okul(11)
    birimler = birimleri_olustur(kayitlar, ayarlar, salonlar)
    gunler = gunleri_listele(PENCERE[0], PENCERE[1], False)

    def imza():
        sonuc = plan_uret(birimler, PlanParametreleri(pencere_kodu="P1"), gunler, personel,
                          salonlar, PENCERE, ogretim_yili="2026-2027")
        return [(o.anahtar, o.tarih, o.saat) for o in sonuc.plan.oturumlar]

    assert imza() == imza()


def test_birlesik_ders_iki_alandan_komisyon_kurar() -> None:
    """Görsel Sanatlar/Müzik dersinde mümkünse her iki alandan bir üye."""
    kayitlar = [kayit("101", "9/A", 9, "GÖRSEL SANATLAR/MÜZİK")]
    ayarlar = {"GÖRSEL SANATLAR/MÜZİK": DersAyari("Görsel Sanatlar",
                                                  esdeger_branslar=("Müzik",))}
    personel = personel_kadrosu({"Görsel Sanatlar": 2, "Müzik": 2, "Tarih": 2})
    birimler = birimleri_olustur(kayitlar, ayarlar, SALONLAR)
    gunler = gunleri_listele(PENCERE[0], PENCERE[1], False)
    sonuc = plan_uret(birimler, PlanParametreleri(pencere_kodu="P1"), gunler,
                      personel, SALONLAR, PENCERE, ogretim_yili="2026-2027")
    oturum = sonuc.plan.oturumlar[0]
    kimlikler = {g.personel_kimligi for g in sonuc.plan.oturum_gorevleri(oturum.anahtar)
                 if g.rol is GorevRolu.KOMISYON_UYESI}
    branslar = {p.brans for p in personel if p.kimlik in kimlikler}
    assert branslar == {"Görsel Sanatlar", "Müzik"}
    assert engelleri_ayikla(sonuc.ihlaller) == []


# ================================================ salon kapasitesi ve alan öğretmeni

def _cok_ogrencili(adetler: dict[str, int], duzey: int = 9) -> list[SorumlulukKaydi]:
    """Ders başına ayrı öğrenciler: öğrenci çakışması sınavları ayırmaz."""
    kayitlar = []
    for sira, (ders, adet) in enumerate(adetler.items(), 1):
        kayitlar += [kayit(f"{sira}{i:03d}", f"{duzey}/A", duzey, ders) for i in range(adet)]
    return kayitlar


def _tek_saatlik(uygulama_suresi: int = 40, saatler=(time(9, 0),)) -> PlanParametreleri:
    return PlanParametreleri(pencere_kodu="P1", hedef_gun_sayisi=1, slot_saatleri=saatler,
                             uygulama_suresi_dakika=uygulama_suresi)


def _dar_uret(kayitlar, ayarlar, salonlar, personel, parametreler, gun_sayisi: int = 1):
    gunler = gunleri_listele(*PENCERE, False)[:gun_sayisi]
    return plan_uret(birimleri_olustur(kayitlar, ayarlar, salonlar), parametreler, gunler,
                     personel, salonlar, PENCERE)


def _asanlar(sonuc, salonlar) -> list[str]:
    kapasite = {s.kimlik: min(s.kapasite, 30) for s in salonlar}
    return [o.ders_adi for o in sonuc.plan.oturumlar
            if sum(kapasite[k] for k in o.salon_kimlikleri) < o.ogrenci_sayisi]


IKI_AYRI_DERS = {"MATEMATİK": DersAyari("Matematik"), "FİZİK": DersAyari("Fizik")}


def test_ayni_saatteki_sinavlar_kucuk_salona_tasmaz() -> None:
    """25'er öğrencili iki sınav 30 ve 20 kişilik iki salona aynı saatte sığmaz.

    Eski sürüm yalnız salon sayısına bakıp ikisini aynı saate koyuyor, birini
    20 kişilik salona yazıyordu ve hiçbir uyarı çıkmıyordu.
    """
    salonlar = [Salon(1, "Büyük", 30), Salon(2, "Küçük", 20)]
    personel = personel_kadrosu({"Matematik": 3, "Fizik": 3, "Tarih": 4})
    kayitlar = _cok_ogrencili({"MATEMATİK": 25, "FİZİK": 25})
    with pytest.raises(PlanlamaBasarisiz):
        _dar_uret(kayitlar, IKI_AYRI_DERS, salonlar, personel, _tek_saatlik())
    sonuc = _dar_uret(kayitlar, IKI_AYRI_DERS, salonlar, personel,
                  _tek_saatlik(saatler=(time(9, 0), time(10, 0))))
    assert _asanlar(sonuc, salonlar) == []
    assert len({o.saat for o in sonuc.plan.oturumlar}) == 2


def test_kapasite_yetiyorsa_sinavlar_ayni_saatte_kalir() -> None:
    """Olumsuz senaryo: 25 ve 18 öğrenci aynı salonlara sığar; saat boşa harcanmaz."""
    salonlar = [Salon(1, "Küçük", 20), Salon(2, "Büyük", 30)]
    personel = personel_kadrosu({"Matematik": 3, "Fizik": 3, "Tarih": 4})
    sonuc = _dar_uret(_cok_ogrencili({"MATEMATİK": 18, "FİZİK": 25}), IKI_AYRI_DERS, salonlar,
                  personel, _tek_saatlik())
    assert {o.ders_adi: o.salon_kimlikleri for o in sonuc.plan.oturumlar} == {
        "MATEMATİK": (1,), "FİZİK": (2,)}


def test_farkli_sayida_salon_isteyen_sinavlar_yan_yana_sigdirilir() -> None:
    """31 öğrenci (iki salon) ile 16 öğrenci 30, 20 ve 10 kişilik salonlara sığar;
    16 kişilik sınav en büyük salonu alırsa sığmazdı."""
    salonlar = [Salon(1, "A", 30), Salon(2, "B", 20), Salon(3, "C", 10)]
    personel = personel_kadrosu({"Matematik": 3, "Fizik": 3, "Tarih": 4})
    sonuc = _dar_uret(_cok_ogrencili({"MATEMATİK": 31, "FİZİK": 16}), IKI_AYRI_DERS, salonlar,
                  personel, _tek_saatlik())
    assert _asanlar(sonuc, salonlar) == []


def test_uzun_uygulama_sinavi_buyuk_salonu_tutarken_kapasite_gozetilir() -> None:
    """90 dakikalık uygulama (OKY md.45/1-f) sonraki saatte de salonunu tutar."""
    salonlar = [Salon(1, "Büyük", 30), Salon(2, "Küçük", 20)]
    personel = personel_kadrosu({"İngilizce": 3, "Fizik": 3, "Tarih": 6})
    ayar = {"İNGİLİZCE": DersAyari("İngilizce", iki_asamali_mi=True),
            "FİZİK": DersAyari("Fizik")}
    sonuc = _dar_uret(_cok_ogrencili({"İNGİLİZCE": 25, "FİZİK": 25}), ayar, salonlar, personel,
                  _tek_saatlik(90, tuple(time(s, 0) for s in (8, 9, 10, 11))))
    assert _asanlar(sonuc, salonlar) == []
    assert engelleri_ayikla(sonuc.ihlaller) == []


def _alan_uyeleri(sonuc, personel, ders: str) -> list[int]:
    brans = {p.kimlik: p.brans for p in personel}
    oturum = next(o for o in sonuc.plan.oturumlar if o.ders_adi == ders)
    return [g.personel_kimligi for g in sonuc.plan.oturum_gorevleri(oturum.anahtar)
            if g.rol is GorevRolu.KOMISYON_UYESI
            and brans[g.personel_kimligi] in oturum.alan_branslari]


def test_ayni_saatteki_iki_sinav_alan_ogretmenini_paylasir() -> None:
    """OKY md.58/2-a: her sınava en az bir alan öğretmeni.

    Eski sürümde ilk sınav iki matematik öğretmenini de alıyor, ikincisi
    "öğretmen bulunamadı" diye bütün planı düşürüyordu.
    """
    ayar = {"MATEMATİK": DersAyari("Matematik"), "SEÇMELİ MATEMATİK": DersAyari("Matematik")}
    personel = personel_kadrosu({"Matematik": 2, "Tarih": 4})
    sonuc = _dar_uret(_cok_ogrencili({"MATEMATİK": 10, "SEÇMELİ MATEMATİK": 10}), ayar, SALONLAR,
                  personel, _tek_saatlik())
    birinci, ikinci = (_alan_uyeleri(sonuc, personel, d) for d in ayar)
    assert len(birinci) == len(ikinci) == 1 and birinci != ikinci
    assert engelleri_ayikla(sonuc.ihlaller) == []
    gerekceler = {g.gerekce for g in sonuc.plan.gorevlendirmeler if g.gerekce}
    assert gerekceler and all(g.startswith("Aynı saatte") for g in gerekceler)


def test_gozcu_baska_sinavin_tek_alan_ogretmeni_olamaz() -> None:
    """Görev yükü en az olan kişi, aynı saatteki sınavın tek alan öğretmeni olabilir."""
    personel = personel_kadrosu({"Fizik": 1, "Matematik": 2, "Tarih": 3})
    fizikci = personel[0].kimlik
    sonuc = _dar_uret(_cok_ogrencili({"MATEMATİK": 10, "FİZİK": 10}), IKI_AYRI_DERS, SALONLAR, personel,
                  _tek_saatlik())
    assert _alan_uyeleri(sonuc, personel, "FİZİK") == [fizikci]
    assert engelleri_ayikla(sonuc.ihlaller) == []


def test_okulda_tek_alan_ogretmeni_varsa_gerekce_bunu_soyler() -> None:
    """Olumsuz senaryo: okulda ikinci alan öğretmeni yokken gerekçe saatten söz etmez."""
    personel = personel_kadrosu({"Fizik": 1, "Tarih": 3})
    sonuc = _dar_uret(_cok_ogrencili({"FİZİK": 10}), IKI_AYRI_DERS, SALONLAR, personel, _tek_saatlik())
    assert {g.gerekce.split(" alan")[0] for g in sonuc.plan.gorevlendirmeler if g.gerekce} == {
        "Okulda ikinci Fizik"}


def test_birlesik_ders_ile_kendi_dersi_ayni_ogretmene_guvenmez() -> None:
    """Tek müzik öğretmeni, birleşik ders ile Müzik sınavına aynı anda yetmez."""
    ayar = {"GÖRSEL SANATLAR/MÜZİK": DersAyari("Görsel Sanatlar", esdeger_branslar=("Müzik",)),
            "MÜZİK": DersAyari("Müzik")}
    kayitlar = _cok_ogrencili({"GÖRSEL SANATLAR/MÜZİK": 5, "MÜZİK": 5})
    with pytest.raises(PlanlamaBasarisiz, match="verilen kısıtlarla"):
        _dar_uret(kayitlar, ayar, SALONLAR, personel_kadrosu({"Müzik": 1, "Tarih": 6}),
              _tek_saatlik())
    personel = personel_kadrosu({"Müzik": 1, "Görsel Sanatlar": 1, "Tarih": 6})
    sonuc = _dar_uret(kayitlar, ayar, SALONLAR, personel, _tek_saatlik())
    assert engelleri_ayikla(sonuc.ihlaller) == []
