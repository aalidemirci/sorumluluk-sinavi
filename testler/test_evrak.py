"""Evrak üretimi ve teslim takibi testleri."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import pytest

from cekirdek.modeller import PlanParametreleri, gozcu_yeri
from evrak import uretici
from evrak.belge import Belge, tr_tarih
from veri import hizmet
from veri.hizmet import HizmetHatasi
from veri.veritabani import Veritabani
from testler.test_hizmet import AYARLAR, _kur


@pytest.fixture()
def hazir(tmp_path: Path):
    """Kaydedilmiş planı olan bir veritabanı."""
    vt = Veritabani(tmp_path / "sorumluluk.db")
    vt.gocleri_uygula()
    _kur(vt, tmp_path)
    plan_id = hizmet.plan_kaydet(vt, hizmet.plan_hazirla(
        vt, PlanParametreleri(pencere_kodu="P1")))
    return vt, plan_id, tmp_path


def _metin(yol: Path) -> str:
    """Belgenin görünen metnini üstbilgi ve altbilgi dâhil toplar."""
    from docx import Document
    belge = Document(yol)
    parcalar = []
    for bolum in belge.sections:
        for parca in (bolum.header, bolum.footer):
            parcalar.extend(p.text for p in parca.paragraphs)
    parcalar.extend(p.text for p in belge.paragraphs)
    for tablo in belge.tables:
        for satir in tablo.rows:
            parcalar.extend(h.text for h in satir.cells)
    return "\n".join(parcalar)


# =============================================================== belge katmanı

def test_tarih_turkce_bicimde_yazilir() -> None:
    assert tr_tarih(date(2026, 9, 14)) == "14.09.2026"
    assert tr_tarih("2026-09-14") == "14.09.2026"
    assert tr_tarih(None) == ""


def test_ayni_icerik_ayni_ozeti_verir(tmp_path: Path) -> None:
    """Sürüm numarası içerik özetine bağlıdır; .docx bayt karşılaştırması
    güvenilir bir ölçüt değildir."""
    def kur():
        b = Belge("Deneme Lisesi", "Deneme", "alt")
        b.paragraf("Bir paragraf.")
        b.tablo(["A", "B"], [("1", "2")])
        return b
    assert kur().kaydet(tmp_path / "a.docx") == kur().kaydet(tmp_path / "b.docx")
    farkli = kur()
    farkli.paragraf("fazladan")
    assert farkli.kaydet(tmp_path / "c.docx") != kur().kaydet(tmp_path / "d.docx")


def test_bos_tablo_kayit_yok_yazar(tmp_path: Path) -> None:
    b = Belge("Deneme", "Deneme")
    b.tablo(["A", "B"], [])
    b.kaydet(tmp_path / "bos.docx")
    assert "Kayıt yok" in _metin(tmp_path / "bos.docx")


def test_ust_veri_uygulamayi_gosterir_sablondan_iz_tasimaz(tmp_path: Path) -> None:
    """0.6.2'ye kadar dosya özellikleri python-docx şablonundan kalıyordu
    (yazar "python-docx", oluşturma 2013, program "Microsoft Macintosh Word")."""
    import zipfile
    from datetime import datetime

    from docx import Document

    from cekirdek.surum import SURUM
    yol = tmp_path / "belge.docx"
    b = Belge("Deneme Lisesi", "Sınav Programı")
    b.paragraf("Bir paragraf.")
    b.kaydet(yol)
    ozellik = Document(yol).core_properties
    assert ozellik.author == f"Sorumluluk Sınavı {SURUM}"
    assert ozellik.title == "Sınav Programı"
    assert ozellik.comments == ""
    assert ozellik.created.year == datetime.now().year
    with zipfile.ZipFile(yol) as arsiv:
        tum = b"".join(arsiv.read(ad) for ad in ("docProps/core.xml", "docProps/app.xml"))
    assert b"python-docx" not in tum and b"Macintosh" not in tum
    assert f"<Application>Sorumluluk Sınavı {SURUM}</Application>".encode("utf-8") in tum
    assert _metin(yol).count("Bir paragraf.") == 1      # gövde bozulmadı


# ============================================================== evrak üretimi

def test_tum_evraklar_uretilir(hazir) -> None:
    vt, plan_id, tmp_path = hazir
    uretilenler = uretici.evrak_uret(vt, plan_id, tmp_path / "evrak")
    assert len(uretilenler) == len(uretici.EVRAKLAR)
    for yol, ozet in uretilenler:
        assert yol.exists() and yol.stat().st_size > 0
        assert len(ozet) == 64


def test_secili_evrak_uretilir(hazir) -> None:
    vt, plan_id, tmp_path = hazir
    uretilenler = uretici.evrak_uret(vt, plan_id, tmp_path / "evrak",
                                     ["01_sinav_programi", "03_gorevlendirme_cizelgesi"])
    assert [y.name for y, _ in uretilenler] == ["01_sinav_programi.docx",
                                                "03_gorevlendirme_cizelgesi.docx"]


def test_bilinmeyen_evrak_turu_reddedilir(hazir) -> None:
    vt, plan_id, tmp_path = hazir
    with pytest.raises(HizmetHatasi, match="Bilinmeyen evrak türü"):
        uretici.evrak_uret(vt, plan_id, tmp_path / "evrak", ["99_olmayan"])


def test_sinav_programi_oturumlari_ve_kurumu_icerir(hazir) -> None:
    vt, plan_id, tmp_path = hazir
    yol = tmp_path / "program.docx"
    uretici.sinav_programi(vt, plan_id, yol)
    metin = _metin(yol)
    assert AYARLAR["okul_adi"] in metin
    assert "MATEMATİK" in metin
    assert "TASLAK" in metin           # plan henüz kesinleşmedi
    assert "Eylül" in metin            # dönem adı P1 değil


def test_kesinlesen_planin_programinda_onay_no_yazar(hazir) -> None:
    vt, plan_id, tmp_path = hazir
    hizmet.plan_kesinlestir(vt, plan_id, "2026/144")
    yol = tmp_path / "program.docx"
    uretici.sinav_programi(vt, plan_id, yol)
    metin = _metin(yol)
    assert "2026/144" in metin
    assert "TASLAK" not in metin


def test_gorevli_nushasi_gorevlileri_icerir(hazir) -> None:
    vt, plan_id, tmp_path = hazir
    ogrenci_nushasi = tmp_path / "ogrenci.docx"
    gorevli_nushasi = tmp_path / "gorevli.docx"
    uretici.sinav_programi(vt, plan_id, ogrenci_nushasi, gorevli_nushasi=False)
    uretici.sinav_programi(vt, plan_id, gorevli_nushasi, gorevli_nushasi=True)
    assert "Komisyon üyesi" in _metin(gorevli_nushasi)
    assert "Komisyon üyesi" not in _metin(ogrenci_nushasi)


def test_gorevlendirme_oluru_dayanagi_tasir(hazir) -> None:
    vt, plan_id, tmp_path = hazir
    yol = tmp_path / "olur.docx"
    uretici.gorevlendirme_cizelgesi(vt, plan_id, yol)
    metin = _metin(yol)
    assert "OKY md.58/2-a" in metin
    assert "Karar md.12/2-b" in metin
    assert AYARLAR["mudur_adi"] in metin


def test_gorev_sayac_raporu_ucret_hesaplamaz(hazir) -> None:
    """Kapsam gereği tutar hesaplanmaz; yalnız sayaç tutulur."""
    vt, plan_id, tmp_path = hazir
    yol = tmp_path / "sayac.docx"
    uretici.gorev_sayac_raporu(vt, plan_id, yol)
    metin = _metin(yol)
    assert "Komisyon" in metin and "Gözcülük" in metin
    assert "Karar md.12/2-a" in metin
    assert "TL" not in metin and "brüt" not in metin.lower()


# ============================================================ sürüm takibi

def test_ayni_icerik_yeni_surum_acmaz(hazir) -> None:
    vt, plan_id, tmp_path = hazir
    uretici.evrak_uret(vt, plan_id, tmp_path / "evrak")
    ilk = len(hizmet.evrak_gecmisi(vt, str(plan_id)))
    uretici.evrak_uret(vt, plan_id, tmp_path / "evrak")
    assert len(hizmet.evrak_gecmisi(vt, str(plan_id))) == ilk


def test_icerik_degisince_yeni_surum_acilir(hazir) -> None:
    vt, plan_id, tmp_path = hazir
    uretici.evrak_uret(vt, plan_id, tmp_path / "evrak", ["01_sinav_programi"])
    with vt.baglan() as b:
        b.execute("UPDATE oturum SET saat='15:30' WHERE plan_id=?", (plan_id,))
    uretici.evrak_uret(vt, plan_id, tmp_path / "evrak", ["01_sinav_programi"])
    surumler = [s for t, s, _, _ in hizmet.evrak_gecmisi(vt, str(plan_id))
                if t == "01_sinav_programi"]
    assert surumler == [1, 2]


# ============================================== onaylı sürüm ve değişiklik föyü

def _surumler(vt: Veritabani, plan_id: int, tur: str) -> list[tuple]:
    """(sürüm, onaylı mı, föy var mı) üçlüleri."""
    with vt.baglan() as b:
        return [tuple(r) for r in b.execute(
            "SELECT surum, onaylandi_mi, degisiklik_foyu IS NOT NULL FROM belge_surumu"
            " WHERE kayit_anahtari=? AND tur=? ORDER BY surum", (str(plan_id), tur))]


def test_taslak_plandan_uretilen_belge_onayli_sayilmaz(hazir) -> None:
    """Olumsuz senaryo: müdür onayı yoksa sürüm onaylı değildir, föy oluşmaz."""
    vt, plan_id, tmp_path = hazir
    uretici.evrak_uret(vt, plan_id, tmp_path / "evrak", ["03_gorevlendirme_cizelgesi"])
    assert _surumler(vt, plan_id, "03_gorevlendirme_cizelgesi") == [(1, 0, 0)]
    assert hizmet.onayli_belge_degisiklikleri(vt, str(plan_id)) == []


def test_kesin_plandan_uretilen_belge_onayli_surumdur(hazir) -> None:
    vt, plan_id, tmp_path = hazir
    hizmet.plan_kesinlestir(vt, plan_id, "2026/17")
    uretici.evrak_uret(vt, plan_id, tmp_path / "evrak", ["03_gorevlendirme_cizelgesi"])
    assert _surumler(vt, plan_id, "03_gorevlendirme_cizelgesi") == [(1, 1, 0)]


def test_onayli_belge_degisince_foy_kaydedilir(hazir) -> None:
    """Kesin planda görevli değişince imzalanmış çizelge geçerliliğini yitirir.

    0.6.2'ye kadar hiçbir sürüm onaylı işaretlenmediği için föy hiç oluşmuyordu.
    """
    from cekirdek.modeller import GorevRolu
    vt, plan_id, tmp_path = hazir
    hizmet.plan_kesinlestir(vt, plan_id, "2026/17")
    uretici.evrak_uret(vt, plan_id, tmp_path / "evrak", ["03_gorevlendirme_cizelgesi"])
    plan, _ = hizmet.plan_yukle(vt, plan_id)
    oturum = next(o for o in plan.oturumlar if not o.birim_anahtari)
    gozcu = next(g for g in plan.oturum_gorevleri(oturum.anahtar) if g.rol is GorevRolu.GOZCU)
    aday = next(a for a in hizmet.gorevli_adaylari(vt, plan, oturum.anahtar, GorevRolu.GOZCU,
                                                     gozcu.personel_kimligi) if a["uygun_mu"])
    hizmet.kesin_plan_gorevli_degistir(vt, plan_id, oturum.anahtar, gozcu.personel_kimligi,
                                       aday["kimlik"], "2026/18", "Başka görevde")
    uretici.evrak_uret(vt, plan_id, tmp_path / "evrak", ["03_gorevlendirme_cizelgesi"])
    assert _surumler(vt, plan_id, "03_gorevlendirme_cizelgesi") == [(1, 1, 0), (2, 1, 1)]
    foyler = hizmet.onayli_belge_degisiklikleri(vt, str(plan_id))
    assert [(f["tur"], f["surum"]) for f in foyler] == [("03_gorevlendirme_cizelgesi", 2)]
    assert "önceki sürüm 1" in foyler[0]["foy"]


def test_ayni_icerik_onaylaninca_surum_artmaz_onayli_isaretlenir(tmp_path: Path) -> None:
    """Taslakken üretilen içerik kesinleşmeden sonra aynı çıkarsa yeni sürüm açılmaz."""
    vt = Veritabani(tmp_path / "s.db")
    vt.gocleri_uygula()
    yol = tmp_path / "belge.docx"
    ilk = hizmet.evrak_surumu_kaydet(vt, "01_sinav_programi", "7", yol, "abc")
    ikinci = hizmet.evrak_surumu_kaydet(vt, "01_sinav_programi", "7", yol, "abc", onayli=True)
    assert ilk == ikinci
    with vt.baglan() as b:
        assert [tuple(r) for r in b.execute(
            "SELECT surum, onaylandi_mi FROM belge_surumu")] == [(1, 1)]


# ============================================================ teslim takibi

def test_cizelge_her_oturum_icin_beklenen_evraki_listeler(hazir) -> None:
    vt, plan_id, _ = hazir
    cizelge = hizmet.teslim_cizelgesi(vt, plan_id)
    oturum_sayisi = len(hizmet.plan_oturumlari(vt, plan_id))
    assert len(cizelge) == oturum_sayisi * len(hizmet.BEKLENEN_EVRAK)
    assert all(not s.teslim_edildi_mi for s in cizelge)


def test_teslim_kaydedilir_ve_cizelgeye_yansir(hazir) -> None:
    vt, plan_id, _ = hazir
    oturum = hizmet.plan_oturumlari(vt, plan_id)[0]
    personel = [p for p in hizmet.personelleri_getir(vt) if p.gorev_alabilir_mi]
    hizmet.teslim_kaydet(vt, oturum["id"], "sinav_kagitlari",
                         personel[0].kimlik, personel[1].kimlik, adet=12,
                         aciklama="Zarf içinde")
    satir = next(s for s in hizmet.teslim_cizelgesi(vt, plan_id)
                 if s.oturum_id == oturum["id"] and s.evrak_turu == "sinav_kagitlari")
    assert satir.teslim_edildi_mi
    assert satir.adet == 12
    assert satir.teslim_eden == personel[0].ad
    assert satir.durum() == "teslim alındı"


def test_ts03_teslim_eden_ve_alan_ayni_kisi_olamaz(hazir) -> None:
    vt, plan_id, _ = hazir
    oturum = hizmet.plan_oturumlari(vt, plan_id)[0]
    kisi = hizmet.personelleri_getir(vt)[0]
    with pytest.raises(HizmetHatasi, match="aynı kişi olamaz"):
        hizmet.teslim_kaydet(vt, oturum["id"], "sinav_kagitlari",
                             kisi.kimlik, kisi.kimlik)


def test_ts02_suresi_gecen_evrak_gecikmis_sayilir(hazir) -> None:
    vt, plan_id, _ = hazir
    cizelge = hizmet.teslim_cizelgesi(vt, plan_id)
    satir = cizelge[0]
    # Teslim süresi sınav tarihini izleyen ilk iş günüdür.
    assert not satir.gecikti_mi(satir.tarih)
    assert satir.gecikti_mi(satir.son_gun() + timedelta(days=1))
    assert satir.durum(satir.son_gun() + timedelta(days=1)) == "gecikti"


def test_teslim_edilen_evrak_gecikmis_sayilmaz(hazir) -> None:
    vt, plan_id, _ = hazir
    oturum = hizmet.plan_oturumlari(vt, plan_id)[0]
    personel = [p for p in hizmet.personelleri_getir(vt) if p.gorev_alabilir_mi]
    hizmet.teslim_kaydet(vt, oturum["id"], "komisyon_tutanagi",
                         personel[0].kimlik, personel[1].kimlik)
    satir = next(s for s in hizmet.teslim_cizelgesi(vt, plan_id)
                 if s.oturum_id == oturum["id"] and s.evrak_turu == "komisyon_tutanagi")
    assert not satir.gecikti_mi(date(2099, 1, 1))


def test_teslim_geri_alinabilir(hazir) -> None:
    vt, plan_id, _ = hazir
    oturum = hizmet.plan_oturumlari(vt, plan_id)[0]
    personel = [p for p in hizmet.personelleri_getir(vt) if p.gorev_alabilir_mi]
    hizmet.teslim_kaydet(vt, oturum["id"], "sinav_kagitlari",
                         personel[0].kimlik, personel[1].kimlik)
    hizmet.teslim_geri_al(vt, oturum["id"], "sinav_kagitlari")
    satir = next(s for s in hizmet.teslim_cizelgesi(vt, plan_id)
                 if s.oturum_id == oturum["id"] and s.evrak_turu == "sinav_kagitlari")
    assert not satir.teslim_edildi_mi


def test_teslim_ozeti_sayilari_toplar(hazir) -> None:
    vt, plan_id, _ = hazir
    oturum = hizmet.plan_oturumlari(vt, plan_id)[0]
    personel = [p for p in hizmet.personelleri_getir(vt) if p.gorev_alabilir_mi]
    hizmet.teslim_kaydet(vt, oturum["id"], "sinav_kagitlari",
                         personel[0].kimlik, personel[1].kimlik)
    ozet = hizmet.teslim_ozeti(vt, plan_id, bugun=date(2026, 9, 1))
    assert ozet["teslim"] == 1
    assert ozet["toplam"] == ozet["teslim"] + ozet["bekliyor"] + ozet["gecikti"]


def test_gecersiz_evrak_turu_reddedilir(hazir) -> None:
    vt, plan_id, _ = hazir
    oturum = hizmet.plan_oturumlari(vt, plan_id)[0]
    personel = hizmet.personelleri_getir(vt)
    with pytest.raises(HizmetHatasi, match="Geçersiz evrak türü"):
        hizmet.teslim_kaydet(vt, oturum["id"], "olmayan_evrak",
                             personel[0].kimlik, personel[1].kimlik)





def test_baslik_turkce_buyutulur(tmp_path: Path) -> None:
    """Yerleşik upper() 'i' harfini bozar: LISTESI yazardı."""
    b = Belge("Deneme", "Sınav Yoklama ve Salon Listesi")
    b.kaydet(tmp_path / "baslik.docx")
    metin = _metin(tmp_path / "baslik.docx")
    assert "SINAV YOKLAMA VE SALON LİSTESİ" in metin


# ============================================ komisyon bazlı görevlendirme

def test_gorevlendirme_cizelgesi_komisyon_bazlidir(hazir) -> None:
    """Her satır bir sınav komisyonudur; kişi başına satır açılmaz."""
    vt, plan_id, tmp_path = hazir
    yol = tmp_path / "cizelge.docx"
    uretici.gorevlendirme_cizelgesi(vt, plan_id, yol)
    from docx import Document
    tablolar = Document(yol).tables
    basliklar = [h.text for h in tablolar[0].rows[0].cells]
    assert basliklar == ["Sınav Yapılacak Ders veya Dersler", "Öğrenci\nSayısı",
                         "Sınav\nTarihi", "Sınav\nSaati", "Sınav Salonu",
                         "Komisyon Üyeleri", "Gözcü / Gözcüler"]
    # Başlık dışında satır sayısı oturum sayısına eşit olmalı.
    assert len(tablolar[0].rows) - 1 == len(hizmet.plan_oturumlari(vt, plan_id))


def test_gorevlendirme_cizelgesinde_teblig_tebellug_bolumu_var(hazir) -> None:
    vt, plan_id, tmp_path = hazir
    yol = tmp_path / "cizelge.docx"
    uretici.gorevlendirme_cizelgesi(vt, plan_id, yol)
    from docx import Document
    belge = Document(yol)
    metin = _metin(yol)
    assert "TEBLİĞ - TEBELLÜĞ BELGESİ" in metin
    assert "Tebliğ Tarihi" in metin and "İmza" in metin
    # Tebliğ tablosunda görevli her personel bir kez yer alır.
    gorevliler = hizmet.gorevli_listesi(vt, plan_id)
    assert len(belge.tables[1].rows) - 1 == len(gorevliler)


def test_birlestirilmis_dersler_cizelgede_belirtilir(hazir) -> None:
    vt, plan_id, tmp_path = hazir
    yol = tmp_path / "cizelge.docx"
    uretici.gorevlendirme_cizelgesi(vt, plan_id, yol)
    metin = _metin(yol)
    birlesik = [o for o in hizmet.plan_oturumlari(vt, plan_id) if "/" in o["duzey"]]
    if birlesik:
        assert "birleştirilmiştir" in metin


def test_komisyon_uyeleri_ayri_satirlarda_yazilir(hazir) -> None:
    vt, plan_id, tmp_path = hazir
    yol = tmp_path / "cizelge.docx"
    uretici.gorevlendirme_cizelgesi(vt, plan_id, yol)
    from docx import Document
    hucre = Document(yol).tables[0].rows[1].cells[5]
    assert len(hucre.paragraphs) == 2          # iki komisyon üyesi, iki paragraf


# ==================================================== KVKK ilan çizelgeleri

def test_ilan_belgelerinde_hicbir_kisi_adi_gecmez(hazir) -> None:
    """İlan çıktıları herkese açık bir sayfada yayımlanır: ne öğrenci, ne
    görevli öğretmen, ne de imzalayan müdürün adı yazılır. Belgeyi çıkaran
    makam kişi adı olmadan gösterilir."""
    vt, plan_id, tmp_path = hazir
    takvim = tmp_path / "ilan_takvim.docx"
    cizelge = tmp_path / "ilan_ogrenci.docx"
    uretici.ilan_sinav_takvimi(vt, plan_id, takvim)
    uretici.ilan_ogrenci_cizelgesi(vt, plan_id, cizelge)
    for yol in (takvim, cizelge):
        metin = _metin(yol)
        for kisi in hizmet.personelleri_getir(vt, yalniz_aktif=False):
            assert kisi.ad not in metin, f"{yol.name} içinde {kisi.ad} geçiyor"
        assert AYARLAR["mudur_adi"] not in metin
        assert "Okul Müdürlüğü" in metin
        assert "6698" in metin


def test_ilan_takviminde_ogrenci_verisi_yok(hazir) -> None:
    vt, plan_id, tmp_path = hazir
    yol = tmp_path / "ilan_takvim.docx"
    uretici.ilan_sinav_takvimi(vt, plan_id, yol)
    metin = _metin(yol)
    for ogrenci in hizmet.sorumluluk_kayitlari(vt):
        assert ogrenci.ad_soyad not in metin
        assert ogrenci.okul_no not in metin
    assert "MATEMATİK" in metin


def test_ilan_ogrenci_cizelgesinde_acik_ad_yazmaz(hazir) -> None:
    vt, plan_id, tmp_path = hazir
    yol = tmp_path / "ilan_ogrenci.docx"
    uretici.ilan_ogrenci_cizelgesi(vt, plan_id, yol)
    metin = _metin(yol)
    for ogrenci in hizmet.sorumluluk_kayitlari(vt):
        assert ogrenci.ad_soyad not in metin
    assert "U****** Ö****** B**" in metin      # maskeli ad
    assert "101" in metin                      # okul numarası
    assert "6698" in metin


def test_ilan_cizelgesinde_gosterim_secenegi_uygulanir(hazir) -> None:
    vt, plan_id, tmp_path = hazir
    yalniz_no = tmp_path / "no.docx"
    yalniz_ad = tmp_path / "ad.docx"
    uretici.ilan_ogrenci_cizelgesi(vt, plan_id, yalniz_no, "yalniz_no")
    uretici.ilan_ogrenci_cizelgesi(vt, plan_id, yalniz_ad, "yalniz_maskeli_ad")
    assert "U******" not in _metin(yalniz_no)
    assert "U******" in _metin(yalniz_ad)


def test_gecersiz_gosterim_bicimi_reddedilir(hazir) -> None:
    vt, plan_id, _ = hazir
    with pytest.raises(HizmetHatasi, match="Geçersiz öğrenci gösterim"):
        hizmet.ilan_ogrenci_cizelgesi(vt, plan_id, "acik_ad")


def test_ilan_ogrenci_cizelgesi_ogrenci_basina_gruplanir(hazir) -> None:
    vt, plan_id, _ = hazir
    cizelge = hizmet.ilan_ogrenci_cizelgesi(vt, plan_id)
    assert len(cizelge) == 3                   # üç öğrenci
    ilk = next(o for o in cizelge if o["okul_no"] == "101")
    assert len(ilk["sinavlar"]) == 2           # matematik + fizik


def test_taslak_plan_ilan_belgelerinde_uyari_tasir(hazir) -> None:
    vt, plan_id, tmp_path = hazir
    for uretici_fn, ad in ((uretici.ilan_sinav_takvimi, "takvim"),
                           (uretici.ilan_ogrenci_cizelgesi, "cizelge")):
        yol = tmp_path / f"{ad}.docx"
        uretici_fn(vt, plan_id, yol)
        assert "TASLAK" in _metin(yol)


def test_kesinlesen_planin_ilaninda_uyari_yok(hazir) -> None:
    vt, plan_id, tmp_path = hazir
    hizmet.plan_kesinlestir(vt, plan_id, "2026/144")
    yol = tmp_path / "takvim.docx"
    uretici.ilan_sinav_takvimi(vt, plan_id, yol)
    assert "TASLAK" not in _metin(yol)


# ============================================ son düzenlemeler (regresyon)

def test_evrakta_program_logosu_yok(hazir) -> None:
    """Belge okulun evrakıdır; yazılımın tanıtımı değildir."""
    vt, plan_id, tmp_path = hazir
    yol = tmp_path / "program.docx"
    uretici.sinav_programi(vt, plan_id, yol)
    from docx import Document
    belge = Document(yol)
    gorseller = [p for p in belge.part.package.parts
                 if p.partname.startswith("/word/media/")]
    assert gorseller == []


def test_imza_blogunda_kontrol_eden_yok(hazir) -> None:
    vt, plan_id, tmp_path = hazir
    yol = tmp_path / "program.docx"
    uretici.sinav_programi(vt, plan_id, yol)
    metin = _metin(yol)
    assert "Düzenleyen" in metin
    assert "OLUR" in metin
    assert "Kontrol eden" not in metin


def test_donem_adlari_ay_olarak_yazilir(hazir) -> None:
    """Ekranda ve evrakta P1/P2/P3 değil ay adı görünür."""
    vt, plan_id, tmp_path = hazir
    yol = tmp_path / "takvim.docx"
    uretici.ilan_sinav_takvimi(vt, plan_id, yol)
    metin = _metin(yol)
    assert "Eylül dönemi" in metin
    assert "P1" not in metin


def test_sayac_raporu_taslak_plandan_da_uretilir(hazir) -> None:
    """Görev yükü kesinleştirmeden önce görülebilmelidir."""
    vt, plan_id, tmp_path = hazir
    yol = tmp_path / "sayac.docx"
    uretici.gorev_sayac_raporu(vt, plan_id, yol)
    metin = _metin(yol)
    assert "TASLAK VERİ" in metin
    assert "Eylül" in metin
    gorevliler = hizmet.gorevli_listesi(vt, plan_id)
    assert gorevliler
    assert gorevliler[0]["ad"] in metin      # taslakta da satırlar dolu


def test_kesinlesen_planda_taslak_uyarisi_yok(hazir) -> None:
    vt, plan_id, tmp_path = hazir
    hizmet.plan_kesinlestir(vt, plan_id, "2026/144")
    yol = tmp_path / "sayac.docx"
    uretici.gorev_sayac_raporu(vt, plan_id, yol)
    assert "TASLAK VERİ" not in _metin(yol)


def test_teslim_tutanagi_belge_setinden_cikti() -> None:
    anahtarlar = {e.anahtar for e in uretici.EVRAKLAR}
    assert "05_evrak_teslim_tutanagi" not in anahtarlar
    assert "09_kisi_bazli_gorev_cizelgesi" in anahtarlar
    assert len(uretici.EVRAKLAR) == 7


# ======================================== Resmî Yazışma Yönetmeliği biçimi

def test_antet_tc_idare_ve_birimden_olusur(hazir) -> None:
    """Yönetmelik md.10: T.C. / idarenin adı büyük harfle / birimin adı."""
    vt, plan_id, tmp_path = hazir
    yol = tmp_path / "program.docx"
    uretici.sinav_programi(vt, plan_id, yol)
    from docx import Document
    ilk_uc = [p.text for p in Document(yol).paragraphs[:3]]
    assert ilk_uc == ["T.C.", "UYDURMA İLÇE KAYMAKAMLIĞI", "Uydurma Anadolu Lisesi Müdürlüğü"]


def test_merkez_ilcede_antet_valiliktir() -> None:
    assert uretici.ust_idare("Uydurma", "Merkez") == "UYDURMA VALİLİĞİ"
    assert uretici.ust_idare("Uydurma", "Kırıkkale") == "KIRIKKALE KAYMAKAMLIĞI"


def test_ust_idare_ayardan_yazilabilir(hazir) -> None:
    vt, plan_id, tmp_path = hazir
    hizmet.ayarlari_kaydet(vt, dict(AYARLAR, ust_idare="UYDURMA BÜYÜKŞEHİR KAYMAKAMLIĞI"))
    yol = tmp_path / "program.docx"
    uretici.sinav_programi(vt, plan_id, yol)
    assert "UYDURMA BÜYÜKŞEHİR KAYMAKAMLIĞI" in _metin(yol)


def test_yazi_tipi_times_new_roman_ve_renksizdir(hazir) -> None:
    """Yönetmelik md.7: Times New Roman; evrak siyah-beyaz yazıcıda çıkar."""
    vt, plan_id, tmp_path = hazir
    yol = tmp_path / "olur.docx"
    uretici.gorevlendirme_cizelgesi(vt, plan_id, yol)
    from docx import Document
    belge = Document(yol)
    assert belge.styles["Normal"].font.name == "Times New Roman"
    renkler = {str(r.font.color.rgb) for p in belge.paragraphs for r in p.runs
               if r.font.color is not None and r.font.color.rgb is not None}
    assert renkler <= {"000000", "404040"}


def test_imza_blogunda_unvan_ve_olur_tarihi_var(hazir) -> None:
    vt, plan_id, tmp_path = hazir
    hizmet.ayarlari_kaydet(vt, dict(AYARLAR, duzenleyen_adi="Uydurma Yardımcı",
                                    duzenleyen_unvani="Müdür Yardımcısı"))
    yol = tmp_path / "program.docx"
    uretici.sinav_programi(vt, plan_id, yol)
    metin = _metin(yol)
    assert "Okul Müdürü" in metin and "…/…/20…" in metin
    assert "Uydurma Yardımcı" in metin and "Müdür Yardımcısı" in metin


# ================================================ kişi bazlı görev çizelgesi

def test_kisi_bazli_cizelge_her_gorevliyi_gorevleriyle_yazar(hazir) -> None:
    vt, plan_id, tmp_path = hazir
    yol = tmp_path / "kisi.docx"
    uretici.kisi_bazli_gorev_cizelgesi(vt, plan_id, yol)
    from docx import Document
    tablo = Document(yol).tables[0]
    gorevliler = hizmet.kisi_bazli_gorevler(vt, plan_id)
    assert len(tablo.rows) - 1 == len(gorevliler)
    ilk = gorevliler[0]
    satir = tablo.rows[1].cells
    assert ilk["ad"] in satir[1].text
    assert len(satir[2].paragraphs) == len(ilk["gorevler"])
    assert "Tebliğ Tarihi" in _metin(yol)


def test_salonsuz_gozcunun_yeri_yalniz_yeni_planda_yazilir() -> None:
    """Eski planda gözcülerin salonu hiç yazılı değildir; oradan yer uydurulmaz."""
    assert gozcu_yeri("", ["D-01", "D-02", ""]) == "bütün salonlar"
    assert gozcu_yeri("D-01", ["D-01", "D-02", ""]) == "D-01"
    assert gozcu_yeri("", ["", ""]) == ""


def test_gozcunun_salonu_cizelgede_yazar(hazir) -> None:
    """OKY md.58/2-b: her salon için bir gözcü; hangisi nerede yazılmalı."""
    vt, plan_id, tmp_path = hazir
    yol = tmp_path / "cizelge.docx"
    uretici.gorevlendirme_cizelgesi(vt, plan_id, yol)
    from docx import Document
    gozcu_hucresi = Document(yol).tables[0].rows[1].cells[6].text
    assert "(D-0" in gozcu_hucresi


def test_kesin_planda_gorevli_degisikligi_cizelgeye_islenir(hazir) -> None:
    from cekirdek.modeller import GorevRolu
    vt, plan_id, tmp_path = hazir
    hizmet.plan_kesinlestir(vt, plan_id, "Uydurma 2026/7")
    plan, _ = hizmet.plan_yukle(vt, plan_id)
    oturum = next(o for o in plan.oturumlar if not o.birim_anahtari)
    gozcu = next(g for g in plan.oturum_gorevleri(oturum.anahtar) if g.rol is GorevRolu.GOZCU)
    aday = next(a for a in hizmet.gorevli_adaylari(vt, plan, oturum.anahtar, GorevRolu.GOZCU,
                                                     gozcu.personel_kimligi) if a["uygun_mu"])
    hizmet.kesin_plan_gorevli_degistir(vt, plan_id, oturum.anahtar, gozcu.personel_kimligi,
                                       aday["kimlik"], "Uydurma 2026/9", "Başka görevde")
    yol = tmp_path / "cizelge.docx"
    uretici.gorevlendirme_cizelgesi(vt, plan_id, yol)
    metin = _metin(yol)
    assert "görevli değişiklikleri" in metin and "Uydurma 2026/9" in metin


def test_sayac_raporu_toplu_sozlesme_tarih_araligini_yazar(hazir) -> None:
    vt, plan_id, tmp_path = hazir
    yol = tmp_path / "sayac.docx"
    uretici.gorev_sayac_raporu(vt, plan_id, yol)
    metin = _metin(yol)
    assert "01.01.2024 – 31.12.2027" in metin and "RG 27.08.2025" in metin


# ================================================ başvuru kapısı belgeleri

def _basvuru_hazir(tmp_path: Path):
    """Duyurusu kaydedilmiş, bir öğrencisi işaretlenmiş veritabanı."""
    vt = Veritabani(tmp_path / "basvuru.db")
    vt.gocleri_uygula()
    _kur(vt, tmp_path)
    with vt.baglan() as b:
        ogrenci_id = b.execute("SELECT id FROM v_ogrenci ORDER BY okul_no").fetchone()[0]
    hizmet.ogrenci_bayrak_guncelle(vt, ogrenci_id, True, False)
    hizmet.duyuru_kaydet(vt, "P1", date(2026, 8, 28), date(2026, 9, 7),
                         "Duyuru 2026/1", "Okul web sayfası ve pano")
    return vt, ogrenci_id, tmp_path


def test_basvuru_duyurusu_ilan_metnini_ve_son_gunu_tasir(tmp_path: Path) -> None:
    vt, _, klasor = _basvuru_hazir(tmp_path)
    yol = klasor / "duyuru.docx"
    uretici.basvuru_duyurusu(vt, "P1", yol)
    metin = _metin(yol)
    assert "07.09.2026" in metin                      # başvuru son günü
    assert "mezun olamayan 12. sınıf" in metin.lower()
    assert "devamsızlık tebligatı" in metin.lower()
    assert "Ortaöğretim Kurumları Yönetmeliği'nin 58 inci maddesinin" in metin              # dayanak
    assert "Okul Müdürlüğü" in metin


def test_basvuru_duyurusu_gec_basvuruyu_takdire_baglamaz(tmp_path: Path) -> None:
    """OKY md.58/2-d: süresinde bildiren öğrenci plana "dâhil edilir"."""
    vt, _, klasor = _basvuru_hazir(tmp_path)
    yol = klasor / "duyuru.docx"
    uretici.basvuru_duyurusu(vt, "P1", yol)
    metin = _metin(yol)
    assert "beş iş günü önce ulaşmış olmak kaydıyla plana dâhil edilir" in metin
    assert "onayıyla" not in metin and "değerlendirilir" not in metin


def test_basvuru_duyurusunda_kisi_adi_gecmez(tmp_path: Path) -> None:
    """İlan belgesidir: ne öğrenci ne müdür adı yayımlanır."""
    vt, _, klasor = _basvuru_hazir(tmp_path)
    yol = klasor / "duyuru.docx"
    uretici.basvuru_duyurusu(vt, "P1", yol)
    metin = _metin(yol)
    assert AYARLAR["mudur_adi"] not in metin
    for satir in hizmet.basvuru_tablosu(vt, "P1"):
        assert satir["ad_soyad"] not in metin
    assert "07_ilan_basvuru_duyurusu" in uretici.ILAN_EVRAKLARI


def test_duyuru_yoksa_ilan_uretilemez(tmp_path: Path) -> None:
    vt = Veritabani(tmp_path / "bos.db")
    vt.gocleri_uygula()
    _kur(vt, tmp_path)
    with pytest.raises(HizmetHatasi, match="duyuru kaydedilmemiş"):
        uretici.basvuru_duyurusu(vt, "P1", tmp_path / "duyuru.docx")


def test_plan_disi_tutanagi_ogrenciyi_ve_duyuru_dayanagini_yazar(tmp_path: Path) -> None:
    """Tutanak ilan değildir; öğrenci adını ve duyuru referansını taşır."""
    vt, ogrenci_id, klasor = _basvuru_hazir(tmp_path)
    hizmet.basvuru_kaydet(vt, ogrenci_id, "P1", "basvurmadi")
    yol = klasor / "tutanak.docx"
    uretici.plan_disi_tutanagi(vt, "P1", yol)
    metin = _metin(yol)
    with vt.baglan() as b:
        ad = b.execute("SELECT ad_soyad FROM v_ogrenci WHERE id=?", (ogrenci_id,)).fetchone()[0]
    assert ad in metin
    assert "Duyuru 2026/1" in metin
    assert "Başvurmadı" in metin
    assert "ilan edilmez" in metin
    assert "08_basvuru_plan_disi_tutanagi" not in uretici.ILAN_EVRAKLARI


def test_plan_disi_tutanagi_bos_donemde_de_uretilir(tmp_path: Path) -> None:
    vt, ogrenci_id, klasor = _basvuru_hazir(tmp_path)
    hizmet.basvuru_kaydet(vt, ogrenci_id, "P1", "basvurdu", date(2026, 9, 3), "Dilekçe")
    yol = klasor / "tutanak.docx"
    uretici.plan_disi_tutanagi(vt, "P1", yol)
    metin = _metin(yol)
    assert "plan dışı bırakılan öğrenci bulunmamaktadır" in metin
    assert "Toplam 0" not in metin


def test_plan_disi_tutanagi_karar_bekleyeni_sayar(tmp_path: Path) -> None:
    """Kararı girilmemiş öğrenci varsa tutanak kaç öğrenci olduğunu söyler."""
    vt, _, klasor = _basvuru_hazir(tmp_path)
    yol = klasor / "tutanak.docx"
    uretici.plan_disi_tutanagi(vt, "P1", yol)
    metin = _metin(yol)
    assert "KARAR BEKLİYOR" in metin
    assert "Bunlardan 1 öğrencinin başvuru kararı henüz girilmemiştir" in metin


def test_plan_disi_tutanagi_karar_bekleyen_yoksa_uyari_yazmaz(tmp_path: Path) -> None:
    """Olumsuz senaryo: bütün kararlar girilmişse eksikten söz eden cümle basılmaz.

    0.6.1'e kadar cümle koşulsuz basılıyordu; kesinleşmiş dönemin tutanağı
    olmayan bir eksikten söz ediyordu.
    """
    vt, ogrenci_id, klasor = _basvuru_hazir(tmp_path)
    hizmet.basvuru_kaydet(vt, ogrenci_id, "P1", "basvurmadi")
    yol = klasor / "tutanak.docx"
    uretici.plan_disi_tutanagi(vt, "P1", yol)
    metin = _metin(yol)
    assert "Toplam 1 öğrenci plan dışında bırakılmıştır." in metin
    assert "henüz girilmemiştir" not in metin
    assert "Karar bekliyor" not in metin


def test_pencere_evraki_uret_ikisini_de_uretir_ve_surumler(tmp_path: Path) -> None:
    vt, _, klasor = _basvuru_hazir(tmp_path)
    hedef = klasor / "cikti"
    uretilen = uretici.pencere_evraki_uret(vt, "P1", hedef)
    assert len(uretilen) == 2
    assert all(yol.exists() for yol, _ in uretilen)
    # Aynı içerik yeniden üretilirse yeni sürüm açılmaz.
    ilk = hizmet.evrak_gecmisi(vt, "2026-2027|P1")
    uretici.pencere_evraki_uret(vt, "P1", hedef)
    assert len(hizmet.evrak_gecmisi(vt, "2026-2027|P1")) == len(ilk)
