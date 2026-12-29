"""Servis katmanı ve uçtan uca akış testleri."""

from __future__ import annotations

from pathlib import Path

import pytest

from cekirdek.kurallar import engelleri_ayikla
from cekirdek.modeller import IkiAsamaliSayim, PlanParametreleri
from veri import hizmet
from veri.hizmet import HizmetHatasi
from veri.veritabani import Veritabani
from testler.yardimci import ORNEK_PERSONEL, personel_satirlari, sorumluluk_csv_yaz


AYARLAR = {
    "okul_adi": "Uydurma Anadolu Lisesi",
    "mudur_adi": "Uydurma Müdür",
    "il": "UYDURMA İL",
    "ilce": "UYDURMA İLÇE",
    "ogretim_yili": "2026-2027",
    "birinci_donem_baslangic": "2026-09-14",
    "ikinci_donem_baslangic": "2027-02-08",
    "ikinci_donem_bitis": "2027-06-25",
}


@pytest.fixture()
def vt(tmp_path: Path) -> Veritabani:
    veritabani = Veritabani(tmp_path / "sorumluluk.db")
    veritabani.gocleri_uygula()
    return veritabani


def _personel_xlsx(tmp_path: Path, kisiler=None) -> Path:
    from openpyxl import Workbook
    tmp_path = Path(tmp_path)
    tmp_path.mkdir(parents=True, exist_ok=True)
    kitap = Workbook()
    for satir in personel_satirlari(kisiler or ORNEK_PERSONEL):
        kitap.active.append(satir)
    hedef = tmp_path / "personel.xlsx"
    kitap.save(hedef)
    return hedef


def _sorumluluk_csv(tmp_path: Path) -> Path:
    return sorumluluk_csv_yaz(tmp_path / "sorumluluk.csv", {
        "9/A": [
            ("101", "Uydurma Öğrenci Bir", [(9, "MATEMATİK"), (9, "FİZİK")]),
            ("102", "Uydurma Öğrenci İki", [(9, "MATEMATİK"), (9, "İNGİLİZCE")]),
        ],
        "10/B": [
            ("201", "Uydurma Öğrenci Üç", [(10, "MATEMATİK"), (9, "FİZİK")]),
        ],
    })


def _kur(vt: Veritabani, tmp_path: Path) -> None:
    """Kurum ayarları, salonlar, personel ve sorumluluk kayıtlarını hazırlar."""
    hizmet.ayarlari_kaydet(vt, AYARLAR)
    hizmet.salon_ekle(vt, "D-01", 30)
    hizmet.salon_ekle(vt, "D-02", 30)
    hizmet.personel_onayla(vt, hizmet.personel_onizle(vt, _personel_xlsx(tmp_path)).aktarim_id)
    hizmet.sorumluluk_onayla(vt, hizmet.sorumluluk_onizle(vt, _sorumluluk_csv(tmp_path)).aktarim_id)
    branslar = {ad: kimlik for kimlik, ad, _ in
                [(k, a, s) for k, a, s in hizmet.brans_havuzu_listele(vt)]}
    assert "Matematik" in branslar
    for ders_id, ad, *_ in hizmet.dersleri_listele(vt):
        brans = {"MATEMATİK": "Matematik", "FİZİK": "Fizik",
                 "İNGİLİZCE": "İngilizce"}[ad]
        if brans not in branslar:
            hizmet.brans_havuzu_ekle(vt, brans)
        hizmet.ders_brans_esle(vt, ders_id, brans, "Zümre kararı")
        if ad == "İNGİLİZCE":
            hizmet.ders_ozellik_guncelle(vt, ders_id, iki_asamali_mi=True,
                                         yabanci_dil_mi=True)


# ============================================================ kurum ayarları

def test_eksik_ayar_reddedilir(vt: Veritabani) -> None:
    with pytest.raises(HizmetHatasi, match="doldurulmalıdır"):
        hizmet.ayarlari_kaydet(vt, {"okul_adi": "Uydurma"})


def test_donem_tarihleri_kronolojik_olmalidir(vt: Veritabani) -> None:
    bozuk = dict(AYARLAR, ikinci_donem_baslangic="2026-09-01")
    with pytest.raises(HizmetHatasi, match="kronolojik"):
        hizmet.ayarlari_kaydet(vt, bozuk)


def test_pencereler_donem_tarihlerinden_hesaplanir(vt: Veritabani) -> None:
    hizmet.ayarlari_kaydet(vt, AYARLAR)
    pencereler = hizmet.pencereleri_getir(vt)
    assert set(pencereler) == {"P1", "P2", "P3"}
    assert pencereler["P1"][0].isoformat() == "2026-09-14"
    assert (pencereler["P1"][1] - pencereler["P1"][0]).days == 13


def test_ayar_yokken_pencere_istenirse_anlasilir_hata(vt: Veritabani) -> None:
    with pytest.raises(HizmetHatasi, match="dönem tarihleri"):
        hizmet.pencereleri_getir(vt)


# ==================================================================== salon

def test_ayni_adli_salon_yinelenmez(vt: Veritabani) -> None:
    hizmet.salon_ekle(vt, "D-01", 30)
    hizmet.salon_ekle(vt, "d-01", 25)      # Türkçe küçültmeyle aynı salon
    salonlar = hizmet.salonlari_getir(vt)
    assert len(salonlar) == 1
    assert salonlar[0].kapasite == 25


def test_gecersiz_kapasite_reddedilir(vt: Veritabani) -> None:
    with pytest.raises(HizmetHatasi, match="sıfırdan büyük"):
        hizmet.salon_ekle(vt, "D-01", 0)


# =============================================================== içe aktarma

def test_personel_onizlemesi_ana_tabloyu_degistirmez(vt: Veritabani, tmp_path: Path) -> None:
    ozet = hizmet.personel_onizle(vt, _personel_xlsx(tmp_path))
    assert ozet.eklenen == len(ORNEK_PERSONEL)
    assert hizmet.personelleri_getir(vt) == []      # onay verilmeden yazılmaz


def test_personel_onayi_brans_havuzunu_besler(vt: Veritabani, tmp_path: Path) -> None:
    ozet = hizmet.personel_onizle(vt, _personel_xlsx(tmp_path))
    hizmet.personel_onayla(vt, ozet.aktarim_id)
    assert len(hizmet.personelleri_getir(vt)) == len(ORNEK_PERSONEL)
    branslar = {ad for _, ad, kaynak in hizmet.brans_havuzu_listele(vt)
                if kaynak == "personel_raporu"}
    assert {"Matematik", "Fizik", "Rehberlik"} <= branslar


def test_ayni_personel_raporu_iki_kez_onaylanamaz(vt: Veritabani, tmp_path: Path) -> None:
    """Yinelenme denetimi dosya özetine bakar; aynı DOSYA iki kez alınamaz.

    Dosya her üretimde yeniden yazılmaz: openpyxl .xlsx içine oluşturma zaman
    damgası gömdüğü için aynı içerik farklı özet verir. e-Okul'dan yeniden
    indirilen rapor da yeni bir dosyadır ve alınabilmelidir; denetim yalnız
    birebir aynı dosyayı engeller.
    """
    dosya = _personel_xlsx(tmp_path)
    ozet = hizmet.personel_onizle(vt, dosya)
    hizmet.personel_onayla(vt, ozet.aktarim_id)
    with pytest.raises(HizmetHatasi, match="daha önce onaylanmıştır"):
        hizmet.personel_onizle(vt, dosya)
    with pytest.raises(HizmetHatasi, match="zaten onaylanmıştır"):
        hizmet.personel_onayla(vt, ozet.aktarim_id)


def test_yeniden_indirilen_rapor_alinabilir(vt: Veritabani, tmp_path: Path) -> None:
    """Aynı içerikli ama yeniden indirilmiş rapor engellenmemelidir."""
    import time
    hizmet.personel_onayla(vt, hizmet.personel_onizle(vt, _personel_xlsx(tmp_path)).aktarim_id)
    time.sleep(1.1)                       # .xlsx zaman damgası değişsin
    yeniden = _personel_xlsx(tmp_path / "yeniden")
    ozet = hizmet.personel_onizle(vt, yeniden)
    assert ozet.degismedi == len(ORNEK_PERSONEL)      # içerik aynı, fark yok


def test_rapordan_dusen_personel_pasife_alinir(vt: Veritabani, tmp_path: Path) -> None:
    hizmet.personel_onayla(vt, hizmet.personel_onizle(vt, _personel_xlsx(tmp_path)).aktarim_id)
    eksik = [k for k in ORNEK_PERSONEL if k[0] != "Uydurma Fizikçi"]
    ikinci = _personel_xlsx(tmp_path / "ikinci", eksik)
    ozet = hizmet.personel_onayla(vt, hizmet.personel_onizle(vt, ikinci).aktarim_id)
    assert ozet.cikan == 1
    adlar = {p.ad for p in hizmet.personelleri_getir(vt)}
    assert "Uydurma Fizikçi" not in adlar


def test_sorumluluk_onayi_ogrenci_ve_ders_olusturur(vt: Veritabani, tmp_path: Path) -> None:
    ozet = hizmet.sorumluluk_onizle(vt, _sorumluluk_csv(tmp_path))
    assert ozet.eklenen == 6
    assert hizmet.sorumluluk_kayitlari(vt) == []
    hizmet.sorumluluk_onayla(vt, ozet.aktarim_id)
    kayitlar = hizmet.sorumluluk_kayitlari(vt)
    assert len(kayitlar) == 6
    assert {d[1] for d in hizmet.dersleri_listele(vt)} == {"MATEMATİK", "FİZİK", "İNGİLİZCE"}


def test_kismi_liste_onayinda_eskiler_pasife_alinmaz(vt: Veritabani, tmp_path: Path) -> None:
    hizmet.sorumluluk_onayla(vt, hizmet.sorumluluk_onizle(vt, _sorumluluk_csv(tmp_path)).aktarim_id)
    kismi = sorumluluk_csv_yaz(tmp_path / "kismi.csv", {
        "9/A": [("101", "Uydurma Öğrenci Bir", [(9, "MATEMATİK")])]})
    ozet = hizmet.sorumluluk_onizle(vt, kismi)
    hizmet.sorumluluk_onayla(vt, ozet.aktarim_id, tam_liste=False)
    assert len(hizmet.sorumluluk_kayitlari(vt)) == 6      # hiçbiri düşmedi


def test_tam_liste_onayinda_dosyada_olmayanlar_pasife_alinir(vt: Veritabani, tmp_path: Path) -> None:
    hizmet.sorumluluk_onayla(vt, hizmet.sorumluluk_onizle(vt, _sorumluluk_csv(tmp_path)).aktarim_id)
    kismi = sorumluluk_csv_yaz(tmp_path / "kismi.csv", {
        "9/A": [("101", "Uydurma Öğrenci Bir", [(9, "MATEMATİK")])]})
    ozet = hizmet.sorumluluk_onizle(vt, kismi)
    hizmet.sorumluluk_onayla(vt, ozet.aktarim_id, tam_liste=True)
    assert len(hizmet.sorumluluk_kayitlari(vt)) == 1


def test_onizleme_okunmayan_sutunu_bildirir(vt: Veritabani, tmp_path: Path) -> None:
    """SG-05: nakil kaynağı sütunu var mı, ilk gerçek aktarımda görülsün diye."""
    import csv
    yol = tmp_path / "sutunlu.csv"
    with yol.open("w", encoding="utf-8-sig", newline="") as akim:
        csv.writer(akim).writerows([
            ["Uydurma Anadolu Lisesi - 9. Sınıf / A Şubesi"] + [""] * 9,
            ["", "Öğrenci No", "Adı Soyadı", "", "", "Açıklama", "", "", "Sınıfı", "Dersi"],
            ["", "101", "Uydurma Öğrenci Bir", "", "", "", "", "", "9", "MATEMATİK"],
        ])
    ozet = hizmet.sorumluluk_onizle(vt, yol)
    assert len(ozet.uyarilar) == 1
    assert "Açıklama" in ozet.uyarilar[0] and "SG-05" in ozet.uyarilar[0]
    # Olumsuz senaryo: bilinen düzendeki rapor uyarı üretmez.
    assert hizmet.sorumluluk_onizle(vt, _sorumluluk_csv(tmp_path)).uyarilar == []


def test_onizleme_atlanan_satiri_ve_bos_basligi_bildirir(vt: Veritabani, tmp_path: Path) -> None:
    """Atlanan satır plana girmeyen öğrenci demektir; kişisel veri yazılmadan bildirilir."""
    import csv
    yol = tmp_path / "eksik.csv"
    with yol.open("w", encoding="utf-8-sig", newline="") as akim:
        csv.writer(akim).writerows([
            ["Uydurma Anadolu Lisesi - 9. Sınıf / A Şubesi"] + [""] * 9,
            ["", "Öğrenci No", "", "", "", "", "", "", "Sınıfı", "Dersi"],
            ["", "101", "Uydurma Öğrenci Bir", "", "", "", "", "", "9", "MATEMATİK"],
            ["", "102", "Uydurma Öğrenci İki", "", "", "", "", "", "9", ""],
        ])
    atlanan, basliksiz = hizmet.sorumluluk_onizle(vt, yol).uyarilar
    assert "1 satır" in atlanan and "satır 4" in atlanan
    assert "Uydurma" not in atlanan
    assert "Adı Soyadı" in basliksiz


# ================================================================ ders/branş

def test_havuzda_olmayan_brans_eslenemez(vt: Veritabani, tmp_path: Path) -> None:
    hizmet.sorumluluk_onayla(vt, hizmet.sorumluluk_onizle(vt, _sorumluluk_csv(tmp_path)).aktarim_id)
    ders_id = hizmet.dersleri_listele(vt)[0][0]
    with pytest.raises(HizmetHatasi, match="branş havuzunda yok"):
        hizmet.ders_brans_esle(vt, ders_id, "Uydurma Branş", "Karar")


def test_esleme_gerekcesi_zorunludur(vt: Veritabani, tmp_path: Path) -> None:
    hizmet.sorumluluk_onayla(vt, hizmet.sorumluluk_onizle(vt, _sorumluluk_csv(tmp_path)).aktarim_id)
    hizmet.brans_havuzu_ekle(vt, "Matematik")
    ders_id = hizmet.dersleri_listele(vt)[0][0]
    with pytest.raises(HizmetHatasi, match="gerekçesi zorunludur"):
        hizmet.ders_brans_esle(vt, ders_id, "Matematik", "   ")


def test_esdeger_brans_ayara_yansir(vt: Veritabani, tmp_path: Path) -> None:
    hizmet.sorumluluk_onayla(vt, hizmet.sorumluluk_onizle(vt, _sorumluluk_csv(tmp_path)).aktarim_id)
    for ad in ("Görsel Sanatlar", "Müzik"):
        hizmet.brans_havuzu_ekle(vt, ad)
    ders_id = hizmet.dersleri_listele(vt)[0][0]
    ders_adi = hizmet.dersleri_listele(vt)[0][1]
    hizmet.ders_brans_esle(vt, ders_id, "Görsel Sanatlar", "Zümre kararı", ("Müzik",))
    ayar = hizmet.ders_ayarlari(vt)[ders_adi]
    assert ayar.brans == "Görsel Sanatlar"
    assert ayar.esdeger_branslar == ("Müzik",)
    assert ayar.alan_branslari == ("Görsel Sanatlar", "Müzik")


def test_iki_asamali_onerisi_mevzuata_uyar() -> None:
    assert hizmet.iki_asamali_onerisi("TÜRK DİLİ VE EDEBİYATI")
    assert hizmet.iki_asamali_onerisi("YABANCI DİL")
    assert hizmet.iki_asamali_onerisi("İKİNCİ YABANCI DİL")
    assert not hizmet.iki_asamali_onerisi("MATEMATİK")
    assert not hizmet.iki_asamali_onerisi("SEÇMELİ METİN TAHLİLLERİ")


# ==================================================================== plan

def test_uctan_uca_plan_uretilir_ve_kaydedilir(vt: Veritabani, tmp_path: Path) -> None:
    _kur(vt, tmp_path)
    sonuc = hizmet.plan_hazirla(vt, PlanParametreleri(pencere_kodu="P1"))
    assert engelleri_ayikla(sonuc.ihlaller) == []
    assert len(sonuc.plan.oturumlar) == 4      # MAT, FİZ, İNG yazılı + uygulama

    plan_id = hizmet.plan_kaydet(vt, sonuc)
    geri, bilgi = hizmet.plan_yukle(vt, plan_id)
    assert bilgi["kesin_mi"] == 0
    assert len(geri.oturumlar) == len(sonuc.plan.oturumlar)
    assert len(geri.gorevlendirmeler) == len(sonuc.plan.gorevlendirmeler)
    # Yüklenen plan da aynı kurallardan geçmelidir.
    assert engelleri_ayikla(hizmet.plani_dogrula(vt, geri)) == []


def test_plan_hazirla_veritabanina_yazmaz(vt: Veritabani, tmp_path: Path) -> None:
    """Plan bellekte düzenlenir; ancak Kaydet'te yazılır."""
    _kur(vt, tmp_path)
    hizmet.plan_hazirla(vt, PlanParametreleri(pencere_kodu="P1"))
    with vt.baglan() as b:
        assert b.execute("SELECT count(*) FROM plan").fetchone()[0] == 0
        assert b.execute("SELECT count(*) FROM oturum").fetchone()[0] == 0


def test_kaydedilen_plan_yuklenip_yeniden_dogrulanabilir(vt: Veritabani, tmp_path: Path) -> None:
    _kur(vt, tmp_path)
    sonuc = hizmet.plan_hazirla(vt, PlanParametreleri(pencere_kodu="P1"))
    plan_id = hizmet.plan_kaydet(vt, sonuc)
    geri, _ = hizmet.plan_yukle(vt, plan_id)
    # Elle bozulan plan doğrulamadan geçmemelidir.
    geri.oturumlar[0].tarih = geri.oturumlar[0].tarih.replace(year=2030)
    assert engelleri_ayikla(hizmet.plani_dogrula(vt, geri))


def test_yeni_taslak_oncekinin_yerine_gecer(vt: Veritabani, tmp_path: Path) -> None:
    _kur(vt, tmp_path)
    sonuc = hizmet.plan_hazirla(vt, PlanParametreleri(pencere_kodu="P1"))
    hizmet.plan_kaydet(vt, sonuc)
    ikinci_id = hizmet.plan_kaydet(vt, sonuc)
    with vt.baglan() as b:
        acik = [r[0] for r in b.execute("SELECT id FROM v_plan")]
    assert acik == [ikinci_id]


def test_plan_mudur_onayiyla_kesinlesir_ve_kilitlenir(vt: Veritabani, tmp_path: Path) -> None:
    _kur(vt, tmp_path)
    plan_id = hizmet.plan_kaydet(vt, hizmet.plan_hazirla(
        vt, PlanParametreleri(pencere_kodu="P1")))
    with pytest.raises(HizmetHatasi, match="müdür onay numarası"):
        hizmet.plan_kesinlestir(vt, plan_id, "  ")
    hizmet.plan_kesinlestir(vt, plan_id, "2026/144")
    _, bilgi = hizmet.plan_yukle(vt, plan_id)
    assert bilgi["kesin_mi"] == 1
    with pytest.raises(HizmetHatasi, match="Kesinleşmiş plan silinemez"):
        hizmet.plan_sil(vt, plan_id)


def test_iki_asamali_sayim_gunluk_yuku_degistirir(vt: Veritabani, tmp_path: Path) -> None:
    _kur(vt, tmp_path)
    tek = hizmet.yuk_ozetini_getir(vt, IkiAsamaliSayim.TEK, 2)
    ayri = hizmet.yuk_ozetini_getir(vt, IkiAsamaliSayim.AYRI, 2)
    assert ayri.azami_yuk > tek.azami_yuk


def test_salon_yokken_plan_uretilemez(vt: Veritabani, tmp_path: Path) -> None:
    hizmet.ayarlari_kaydet(vt, AYARLAR)
    hizmet.sorumluluk_onayla(vt, hizmet.sorumluluk_onizle(vt, _sorumluluk_csv(tmp_path)).aktarim_id)
    with pytest.raises(HizmetHatasi, match="sınav salonu tanımlayın"):
        hizmet.sinav_birimleri(vt)


def test_sorumluluk_kaydi_yokken_anlasilir_hata(vt: Veritabani, tmp_path: Path) -> None:
    hizmet.ayarlari_kaydet(vt, AYARLAR)
    hizmet.salon_ekle(vt, "D-01", 30)
    with pytest.raises(HizmetHatasi, match="sorumluluk raporunu içe aktarın"):
        hizmet.sinav_birimleri(vt)


def test_slot_saatleri_dogrulanir() -> None:
    assert len(hizmet.slot_saatlerini_coz("08:00, 09:00, 10:00")) == 3
    with pytest.raises(HizmetHatasi, match="artan sırada"):
        hizmet.slot_saatlerini_coz("10:00, 09:00")
    with pytest.raises(HizmetHatasi, match="yinelenemez"):
        hizmet.slot_saatlerini_coz("09:00, 09:00")
    with pytest.raises(HizmetHatasi, match="SS:DD"):
        hizmet.slot_saatlerini_coz("dokuz")


# ------------------------------------- branş adında eğik çizgi (regresyon)

def test_brans_adindaki_egik_cizgi_bolunmez(vt: Veritabani, tmp_path: Path) -> None:
    """e-Okul branş adlarının kendisinde eğik çizgi bulunabilir:
    "Kimya / Kimya Teknolojisi" tek branştır. Eşdeğer branşlar bir ayırıcıyla
    saklanırsa bu ad iki sahte branşa bölünür ve o branştaki öğretmenler
    görünmez olur."""
    hizmet.sorumluluk_onayla(vt, hizmet.sorumluluk_onizle(vt, _sorumluluk_csv(tmp_path)).aktarim_id)
    hizmet.brans_havuzu_ekle(vt, "Kimya / Kimya Teknolojisi")
    ders_id, ders_adi = hizmet.dersleri_listele(vt)[0][:2]
    hizmet.ders_brans_esle(vt, ders_id, "Kimya / Kimya Teknolojisi", "Zümre kararı")

    ayar = hizmet.ders_ayarlari(vt)[ders_adi]
    assert ayar.brans == "Kimya / Kimya Teknolojisi"
    assert ayar.esdeger_branslar == ()
    assert ayar.alan_branslari == ("Kimya / Kimya Teknolojisi",)


def test_egik_cizgili_brans_ile_plan_uretilir(vt: Veritabani, tmp_path: Path) -> None:
    """Branş adında eğik çizgi varken de öğretmen arzı doğru sayılmalıdır."""
    kisiler = [
        ("Uydurma Müdür", "Müdür", "Kadrolu", "Coğrafya"),
        ("Uydurma Kimyacı", "Öğretmen", "Kadrolu", "Kimya / Kimya Teknolojisi"),
        ("Uydurma Kimyacı İki", "Öğretmen", "Kadrolu", "Kimya / Kimya Teknolojisi"),
        ("Uydurma Tarihçi", "Öğretmen", "Kadrolu", "Tarih"),
    ]
    hizmet.ayarlari_kaydet(vt, AYARLAR)
    hizmet.salon_ekle(vt, "D-01", 30)
    hizmet.personel_onayla(
        vt, hizmet.personel_onizle(vt, _personel_xlsx(tmp_path / "kimya", kisiler)).aktarim_id)
    tek_ders = sorumluluk_csv_yaz(tmp_path / "kimya.csv", {
        "9/A": [("101", "Uydurma Öğrenci", [(9, "KİMYA")])]})
    hizmet.sorumluluk_onayla(vt, hizmet.sorumluluk_onizle(vt, tek_ders).aktarim_id)
    ders_id = hizmet.dersleri_listele(vt)[0][0]
    hizmet.ders_brans_esle(vt, ders_id, "Kimya / Kimya Teknolojisi", "Zümre kararı")

    sonuc = hizmet.plan_hazirla(vt, PlanParametreleri(pencere_kodu="P1"))
    assert engelleri_ayikla(sonuc.ihlaller) == []
    oturum = sonuc.plan.oturumlar[0]
    assert oturum.alan_bransi == "Kimya / Kimya Teknolojisi"


def test_birlesik_ders_esdeger_brans_ayri_sutunda_saklanir(vt: Veritabani, tmp_path: Path) -> None:
    hizmet.sorumluluk_onayla(vt, hizmet.sorumluluk_onizle(vt, _sorumluluk_csv(tmp_path)).aktarim_id)
    for ad in ("Görsel Sanatlar", "Müzik"):
        hizmet.brans_havuzu_ekle(vt, ad)
    ders_id, ders_adi = hizmet.dersleri_listele(vt)[0][:2]
    hizmet.ders_brans_esle(vt, ders_id, "Görsel Sanatlar", "Zümre kararı", ("Müzik",))
    with vt.baglan() as b:
        brans, ek = b.execute("SELECT brans,esdeger_branslar FROM v_ders WHERE id=?",
                              (ders_id,)).fetchone()
    assert brans == "Görsel Sanatlar"          # asıl alan bozulmadan saklanır
    assert ek == '["Müzik"]'
    ayar = hizmet.ders_ayarlari(vt)[ders_adi]
    assert ayar.alan_branslari == ("Görsel Sanatlar", "Müzik")


def test_kisisel_sinirlar_planla_birlikte_saklanir(vt: Veritabani, tmp_path: Path) -> None:
    """Yükseltilmiş günlük sınırlar saklanmazsa, kaydedilen plan yeniden
    açıldığında varsayılan sınırla doğrulanır ve kurallara uyan plan SP-11
    ihlalleriyle dolu görünür."""
    _kur(vt, tmp_path)
    sonuc = hizmet.plan_hazirla(vt, PlanParametreleri(pencere_kodu="P1"))
    sonuc.yukseltilen_sinirlar = {"101|9/A": 4}      # üretimde yükseltilmiş varsayalım
    plan_id = hizmet.plan_kaydet(vt, sonuc)
    _, bilgi = hizmet.plan_yukle(vt, plan_id)
    assert bilgi["kisisel_sinirlar"] == {"101|9/A": 4}


def test_kaydedilen_plan_geri_okununca_ayni_sonucu_verir(vt: Veritabani, tmp_path: Path) -> None:
    _kur(vt, tmp_path)
    sonuc = hizmet.plan_hazirla(vt, PlanParametreleri(pencere_kodu="P1"))
    plan_id = hizmet.plan_kaydet(vt, sonuc)
    geri, bilgi = hizmet.plan_yukle(vt, plan_id)
    uretim = len(engelleri_ayikla(sonuc.ihlaller))
    okuma = len(engelleri_ayikla(hizmet.plani_dogrula(vt, geri, bilgi["kisisel_sinirlar"])))
    assert uretim == okuma == 0


def test_havuzla_tutmayan_brans_eslemesi_onden_bildirilir(vt: Veritabani, tmp_path: Path) -> None:
    """Eski sürümden kalan bozuk eşleme sessizce "öğretmen yok" hatasına
    dönüşmemeli; hangi dersin yeniden eşlenmesi gerektiği söylenmeli."""
    _kur(vt, tmp_path)
    with vt.baglan() as b:
        b.execute("UPDATE ders SET brans='Görsel Sanatlar / Müzik' WHERE ad='MATEMATİK'")
    with pytest.raises(HizmetHatasi, match="Ders / Branş ekranından yeniden eşleyin"):
        hizmet.sinav_birimleri(vt)


# ================================================== aktarımın kişiyi tanıması

def _sicilli_xlsx(klasor: Path, kisiler: list[tuple]) -> Path:
    """Kurum sicil numarası sütunu olan personel raporu."""
    from openpyxl import Workbook
    klasor.mkdir(parents=True, exist_ok=True)
    kitap = Workbook()
    kitap.active.append(["Adı Soyadı", "Görevi", "Kadro Durumu", "Branşı", "Kurum Sicil No"])
    for kisi in kisiler:
        kitap.active.append(list(kisi))
    hedef = klasor / "sicilli.xlsx"
    kitap.save(hedef)
    return hedef


def _aktar(vt: Veritabani, dosya: Path):
    onizleme = hizmet.personel_onizle(vt, dosya)
    return onizleme, hizmet.personel_onayla(vt, onizleme.aktarim_id)


def _kisi(ad: str, brans: str = "Matematik", sicil: str = "") -> tuple:
    return (ad, "Öğretmen", "Kadrolu", brans, sicil)


def _durumlar(vt: Veritabani) -> dict[str, tuple[int, bool]]:
    return {k["ad"]: (k["kimlik"], k["aktif_mi"]) for k in hizmet.personel_ayrintili_liste(vt)}


def test_soyadi_degisen_ogretmen_sicille_taninir(vt: Veritabani, tmp_path: Path) -> None:
    """Eski sürümde aktarım "UNIQUE constraint failed" ile duruyordu; müsaitlik ve
    görev geçmişi aynı kişide kalmalıdır."""
    _aktar(vt, _sicilli_xlsx(tmp_path / "1", [_kisi("Uydurma Eskisoyad", sicil="501")]))
    kimlik = _durumlar(vt)["Uydurma Eskisoyad"][0]
    onizleme, sonuc = _aktar(
        vt, _sicilli_xlsx(tmp_path / "2", [_kisi("Uydurma Yenisoyad", sicil="501")]))
    assert (onizleme.eklenen, onizleme.guncellenen, onizleme.cikan) == (0, 1, 0)
    assert any("Uydurma Eskisoyad → Uydurma Yenisoyad" in u for u in onizleme.uyarilar)
    assert (sonuc.eklenen, sonuc.guncellenen, sonuc.cikan) == (0, 1, 0)
    assert _durumlar(vt) == {"Uydurma Yenisoyad": (kimlik, True)}


def test_farkli_sicilli_yeni_ad_yeni_kisidir(vt: Veritabani, tmp_path: Path) -> None:
    """Olumsuz senaryo: sicil tutmuyorsa kişiler birleştirilmez."""
    _aktar(vt, _sicilli_xlsx(tmp_path / "1", [_kisi("Uydurma Birinci", sicil="501")]))
    onizleme, _ = _aktar(vt, _sicilli_xlsx(tmp_path / "2", [_kisi("Uydurma İkinci", sicil="502")]))
    assert (onizleme.eklenen, onizleme.cikan) == (1, 1) and not onizleme.uyarilar
    durumlar = _durumlar(vt)
    assert not durumlar["Uydurma Birinci"][1] and durumlar["Uydurma İkinci"][1]


def test_yinelenen_ve_el_degistiren_sicil_aktarimi_durdurmaz(vt: Veritabani,
                                                             tmp_path: Path) -> None:
    """Ücretlilerde aynı "0" sicili kimseyi tanımlamaz; iki kişinin sicili yer
    değiştirse de satırlar tek tek yazılırken tekil dizin bozulmaz."""
    _aktar(vt, _sicilli_xlsx(tmp_path / "1", [
        _kisi("Uydurma Bir", sicil="1"), _kisi("Uydurma İki", sicil="2"),
        _kisi("Uydurma Üç", sicil="0"), _kisi("Uydurma Dört", sicil="0")]))
    onceki = _durumlar(vt)
    _aktar(vt, _sicilli_xlsx(tmp_path / "2", [
        _kisi("Uydurma Bir", sicil="2"), _kisi("Uydurma İki", sicil="1"),
        _kisi("Uydurma Üç", sicil="0"), _kisi("Uydurma Dört", sicil="0")]))
    assert _durumlar(vt) == onceki and len(onceki) == 4


def test_elle_eklenen_kisi_raporda_yoksa_aktif_kalir(vt: Veritabani, tmp_path: Path) -> None:
    """Elle ekleme penceresi "raporda yoksa pasife alınmaz" der."""
    hizmet.personel_ekle(vt, "Uydurma Görevlendirme", "Almanca", "Öğretmen")
    onizleme, sonuc = _aktar(vt, _sicilli_xlsx(tmp_path, [_kisi("Uydurma Bir")]))
    assert onizleme.cikan == sonuc.cikan == 0
    assert _durumlar(vt)["Uydurma Görevlendirme"][1]


def test_elle_eklenen_kisi_rapora_girince_raporla_yonetilir(vt: Veritabani,
                                                            tmp_path: Path) -> None:
    """Olumsuz senaryo: rapora bir kez giren kişi rapordan düşünce pasife alınır."""
    hizmet.personel_ekle(vt, "Uydurma Yeni", "Almanca", "Öğretmen")
    _aktar(vt, _sicilli_xlsx(tmp_path / "1", [_kisi("Uydurma Yeni", "Almanca", "9"),
                                              _kisi("Uydurma Bir")]))
    _aktar(vt, _sicilli_xlsx(tmp_path / "2", [_kisi("Uydurma Bir")]))
    assert not _durumlar(vt)["Uydurma Yeni"][1]


def test_yeniden_etkinlesecek_kisi_onizlemede_soylenir(vt: Veritabani, tmp_path: Path) -> None:
    _aktar(vt, _sicilli_xlsx(tmp_path / "1", [_kisi("Uydurma Bir")]))
    hizmet.personel_durumu_degistir(vt, _durumlar(vt)["Uydurma Bir"][0], False)
    onizleme, _ = _aktar(vt, _sicilli_xlsx(tmp_path / "2", [_kisi("Uydurma Bir"),
                                                             _kisi("Uydurma İki")]))
    assert len(onizleme.uyarilar) == 1 and "Uydurma Bir" in onizleme.uyarilar[0]
    assert "Uydurma İki" not in onizleme.uyarilar[0]


def test_silinip_raporla_donen_kisi_elle_eklenirken_anlasilir_hata(vt: Veritabani,
                                                                   tmp_path: Path) -> None:
    """Eski sürüm silinmiş kaydı diriltmeye çalışıp veritabanı hatası veriyordu."""
    hizmet.personel_sil(vt, hizmet.personel_ekle(vt, "Uydurma Bir", "Fizik", "Öğretmen"))
    _aktar(vt, _sicilli_xlsx(tmp_path, [_kisi("Uydurma Bir", "Fizik")]))
    with pytest.raises(HizmetHatasi, match="zaten kayıtlı"):
        hizmet.personel_ekle(vt, "Uydurma Bir", "Fizik", "Öğretmen")


# ============================================ salon ve kişi silme, pasif salon

def _taslak(vt: Veritabani):
    sonuc = hizmet.plan_hazirla(vt, PlanParametreleri(pencere_kodu="P1"))
    return sonuc, hizmet.plan_kaydet(vt, sonuc)


def test_yerine_yenisi_kaydedilen_taslak_silmeyi_engellemez(vt: Veritabani,
                                                            tmp_path: Path) -> None:
    """Eski sürüm bir daha açılamayacak taslaktaki kullanımı da sayıyordu."""
    _kur(vt, tmp_path)
    ilk, _ = _taslak(vt)
    kullanilan = {s for o in ilk.plan.oturumlar for s in o.salon_kimlikleri}
    gorevli = ilk.plan.gorevlendirmeler[0].personel_kimligi
    yeni = hizmet.salon_ekle(vt, "D-99", 30)
    for salon in kullanilan:
        with pytest.raises(HizmetHatasi, match="pasife alın"):
            hizmet.salon_sil(vt, salon)                     # taslak hâlâ geçerli
        hizmet.salon_durumu_degistir(vt, salon, False)
    hizmet.personel_durumu_degistir(vt, gorevli, False)
    ikinci, _ = _taslak(vt)
    assert {s for o in ikinci.plan.oturumlar for s in o.salon_kimlikleri}.isdisjoint(kullanilan)
    assert yeni in {s.kimlik for s in hizmet.salonlari_getir(vt)}
    for salon in kullanilan:
        hizmet.salon_sil(vt, salon)
    hizmet.personel_sil(vt, gorevli)
    assert not kullanilan & {s["kimlik"] for s in hizmet.salon_listesi(vt)}


def test_pasif_salon_kayitli_planda_adini_korur(vt: Veritabani, tmp_path: Path) -> None:
    _kur(vt, tmp_path)
    sonuc, plan_id = _taslak(vt)
    hizmet.plan_kesinlestir(vt, plan_id, "Uydurma 1")
    salon = sonuc.plan.oturumlar[0].salon_kimlikleri[0]
    with pytest.raises(HizmetHatasi, match="silinemez"):
        hizmet.salon_sil(vt, salon)
    hizmet.salon_durumu_degistir(vt, salon, False)
    assert salon not in {s.kimlik for s in hizmet.salonlari_getir(vt)}
    assert salon in {s.kimlik for s in hizmet.salonlari_getir(vt, yalniz_aktif=False)}
    plan, _ = hizmet.plan_yukle(vt, plan_id)
    assert engelleri_ayikla(hizmet.plani_dogrula(vt, plan)) == []
    # Kapasite düzeltmek pasif salonu geri açmaz.
    ad = next(s["ad"] for s in hizmet.salon_listesi(vt) if s["kimlik"] == salon)
    hizmet.salon_ekle(vt, ad, 24)
    assert salon not in {s.kimlik for s in hizmet.salonlari_getir(vt)}


def test_salon_sonradan_kucultulunce_uyari_cikar(vt: Veritabani, tmp_path: Path) -> None:
    """SP-03 (okul kararı): kapasite aşımı uyarıdır, kesinleştirmeyi engellemez."""
    _kur(vt, tmp_path)
    sonuc, plan_id = _taslak(vt)
    plan, _ = hizmet.plan_yukle(vt, plan_id)

    def kapasite_uyarilari():
        return [i for i in hizmet.plani_dogrula(vt, plan) if "öğrenci alır" in i.aciklama]

    assert kapasite_uyarilari() == []
    for salon in hizmet.salonlari_getir(vt):
        hizmet.salon_ekle(vt, salon.ad, 1)
    uyarilar = kapasite_uyarilari()
    assert uyarilar and not any(i.engel_mi for i in uyarilar)
    assert {i.kural_kimligi for i in uyarilar} == {"SP-03"}
    hizmet.plan_kesinlestir(vt, plan_id, "Uydurma 1")
