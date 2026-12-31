# -*- coding: utf-8 -*-
"""
MEVZUAT KÜTÜĞÜ — mevzuat adlarının ve kısaltmalarının TEK kaynağı (30.12.2026).

Belgede "SEY md. 9/5" ya da "Ortaöğretim Kurumları Yönetmeliğinin 36 ncı maddesi" yazınca hangi korpus dosyasına
bakılacağını bu modül söyler. `mevzuat_atif.py` bunu kullanır.

• Tam adlar korpus künyesindeki `mevzuat-adi`den kendiliğinden gelir (yeni .md dosyası eklenince kütüğe de girer).
• KISALTMA: bütün projede tek anlamlı kısaltmalar.
• KLASOR (mevzuat_proje): aynı kısaltmanın o iş klasöründeki anlamı (ör. "İzin Yön." İŞ 14'te sosyal etkinlik izinleri, İŞ 3'te MEB İzin
  Yönergesi). YENİ BELGEDE bu tür kısaltma kullanılmaz; burada yalnız eski belgeler okunabilsin diye durur.
• DISARIDA: anılan ama korpusta metni olmayan mevzuat — atıf doğrulanamaz, uyarı verilir.
• IC: okulun kendi belgeleri, sözleşme ve kılavuzlar — mevzuat atfı sayılmaz.
• Projeye özel ne varsa (kök, korpus yeri, taranan yollar, klasör kısaltmaları, istisnalar) `mevzuat_proje.py`dedir. Bu dosya
  ve `mevzuat_atif.py` ÇEKİRDEKTİR: öbür projeler aynen kopyalar, yerinde değiştirmez (`mevzuat_esitle.py` denetler).
"""
from __future__ import annotations

import functools
import json
import os
import re

import mevzuat_proje as _MP


def _ayar(ad, yoksa):
    return getattr(_MP, ad, yoksa)


PROJE = os.path.abspath(_MP.KOK)
MEVZUAT = os.path.abspath(_MP.MEVZUAT)
UZANTI = tuple(_ayar("UZANTI", (".docx", ".pptx")))      # taranan belge/kod uzantıları
TARA = tuple(_ayar("TARA", ()))                          # taranan yol başları; boş = bütün depo
ATLA = set(_ayar("ATLA", ()))                            # taranmayan klasör adları ya da yollar (ek)

OKY = "ortaogretim-kurumlari-yonetmeligi.md"
SEY = "meb-egitim-kurumlari-sosyal-etkinlikler-yonetmeligi.md"
SSP = "meb-sosyal-sorumluluk-programi-ve-hbo-sertifikasyon-uygulama-yonergesi.md"
IZIN_SE = "meb-sosyal-etkinlik-izinleri-yonergesi.md"
IZIN_MEB = "meb-izin-yonergesi.md"
RPD = "meb-rehberlik-ve-psikolojik-danisma-hizmetleri-yonetmeligi.md"
RPD_ETIK = "meb-rehberlik-ve-psikolojik-danisma-hizmetleri-etik-yonergesi.md"
OAB = "meb-okul-aile-birligi-yonetmeligi.md"
SERVIS = "okul-servis-araclari-yonetmeligi.md"
SERVIS_UE = "okul-servisi-calistirma-usul-esaslari.md"
OZEL = "ozel-egitim-hizmetleri-yonetmeligi.md"
ZUMRE = "meb-egitim-kurullari-ve-zumreleri-yonergesi.md"
SINAV = "meb-yazili-ve-uygulamali-sinavlar-yonergesi.md"
ODY = "meb-olcme-ve-degerlendirme-yonetmeligi.md"
KIYAFET = "meb-okul-ogrencilerinin-kilik-ve-kiyafetlerine-dair-yonetmelik.md"
KURUL_ISG = "is-sagligi-ve-guvenligi-kurullari-hakkinda-yonetmelik.md"
ACIL = "isyerlerinde-acil-durumlar-hakkinda-yonetmelik.md"
EGITIM_ISG = "calisanlarin-is-sagligi-ve-guvenligi-egitimlerinin-usul-ve-esaslari-hakkinda-yonetmelik.md"
RISK = "is-sagligi-ve-guvenligi-risk-degerlendirmesi-yonetmeligi.md"
YANGIN = "binalarin-yangindan-korunmasi-hakkinda-yonetmelik.md"
YANGIN_MEB = "meb-yangin-onleme-ve-sondurme-yonergesi.md"
TMY = "tasinir-mal-yonetmeligi.md"
HIJYEN = "hijyen-egitimi-yonetmeligi.md"
KANTIN = "okul-kantinlerine-dair-ozel-hijyen-kurallari-yonetmeligi.md"
BAYRAK_TOREN = "meb-bayrak-torenleri-yonergesi.md"
KVKK = "6698-kvkk.md"
KUTUPHANE = "meb-okul-kutuphaneleri-yonetmeligi.md"
BSGY = "meb-bilgi-ve-sistem-guvenligi-yonergesi.md"
PLANLI = "meb-egitim-ogretim-calismalarinin-planli-yurutulmesine-iliskin-yonerge.md"
DYK = "meb-destekleme-ve-yetistirme-kurslari-yonergesi.md"
ARSIV = "devlet-arsiv-hizmetleri-hakkinda-yonetmelik.md"
EKDERS = "meb-yonetici-ve-ogretmenlerinin-ders-ve-ek-ders-saatlerine-iliskin-karar.md"

KISALTMA = {
    "OKY": OKY, "Ortaöğretim Kur. Yön.": OKY, "Ortaöğretim Kurumları Yön.": OKY, "Ortaöğretim Yön.": OKY,
    "SEY": SEY, "Sosyal Etkinlikler Yön.": SEY, "Sosyal Etkinlikler Yönetmeliği": SEY,
    "SSP Yön.": SSP, "SSP Yönergesi": SSP, "Sosyal Sorumluluk Programı Yönergesi": SSP,
    "Sosyal Etkinlik İzinleri Yön.": IZIN_SE, "Etkinlik İzinleri Yönergesi": IZIN_SE,
    "RPD Yön.": RPD, "RPD Yönetmeliği": RPD, "Rehberlik Yön.": RPD, "RPDHY": RPD,
    "Etik Yön.": RPD_ETIK, "Etik Yönerge": RPD_ETIK, "Etik Yönergesi": RPD_ETIK,
    "OAB Yön.": OAB, "OAB Yönetmeliği": OAB, "Okul-Aile Birliği Yön.": OAB, "Okul-Aile Birliği Yönetmeliği": OAB,
    "Okul Servis Araçları Yön.": SERVIS, "Servis Araçları Yön.": SERVIS, "Servis Yön.": SERVIS, "Servis Yönetmeliği": SERVIS,
    "UE": SERVIS_UE, "U-E": SERVIS_UE, "U&E": SERVIS_UE, "Servis U-E": SERVIS_UE,
    "ÖEHY": OZEL, "Özel Eğitim Yön.": OZEL,
    "EKZY": ZUMRE, "Zümre Yön.": ZUMRE, "Zümreler Yön.": ZUMRE, "Zümreler Yönergesi": ZUMRE, "Zümreleri Yön.": ZUMRE,
    "Zümreleri Yönergesi": ZUMRE, "Kurullar Yön.": ZUMRE, "Eğitim Kurulları Yönergesi": ZUMRE,
    "YUSY": SINAV, "Uygulamalı Sınavlar Yönergesi": SINAV, "Uygulamalı Sınavlar Yön.": SINAV, "Sınavlar Yönergesi": SINAV,
    "ÖDY": ODY, "Ölçme Değerlendirme Yön.": ODY, "Ölçme ve Değerlendirme Yön.": ODY, "Ölçme ve Değerlendirme Yönetmeliği": ODY,
    "Kılık ve Kıyafet Yön.": KIYAFET, "Kılık-Kıyafet Yön.": KIYAFET, "Kıyafet Yön.": KIYAFET, "Kıyafet Yönetmeliği": KIYAFET,
    "ADY": ACIL, "Acil Durumlar Yön.": ACIL, "RDY": RISK, "Risk Değerlendirmesi Yön.": RISK,
    "BYKHY": YANGIN, "Yangın Yön.": YANGIN, "MYY": YANGIN_MEB,
    "İSG Kurulları Yön.": KURUL_ISG, "İSG Kurulları Hakkında Yönetmelik": KURUL_ISG,
    "İSG Eğitim Yön.": EGITIM_ISG, "İSG Eğitimleri Yön.": EGITIM_ISG,
    "KMY": "kimyasal-maddelerle-calismalarda-saglik-ve-guvenlik-onlemleri-hakkinda-yonetmelik.md",
    "KKDY": "kisisel-koruyucu-donanimlarin-isyerlerinde-kullanilmasi-hakkinda-yonetmelik.md",
    "BEY": "isyeri-bina-ve-eklentilerinde-alinacak-saglik-ve-guvenlik-onlemlerine-iliskin-yonetmelik.md",
    "SGİY": "saglik-ve-guvenlik-isaretleri-yonetmeligi.md",
    "İGUY": "is-guvenligi-uzmanlarinin-gorev-yetki-sorumluluk-ve-egitimleri-hakkinda-yonetmelik.md",
    "İHY": "isyeri-hekimi-ve-diger-saglik-personelinin-gorev-yetki-sorumluluk-ve-egitimleri-hakkinda-yonetmelik.md",
    "İEY": "is-ekipmanlarinin-kullaniminda-saglik-ve-guvenlik-sartlari-yonetmeligi.md",
    "EAY": "ekranli-araclarla-calismalarda-saglik-ve-guvenlik-onlemleri-hakkinda-yonetmelik.md",
    "TST": "is-sagligi-ve-guvenligine-iliskin-isyeri-tehlike-siniflari-tebligi.md",
    "OÖİKY": "meb-okul-oncesi-egitim-ve-ilkogretim-kurumlari-yonetmeligi.md",
    "TMY": TMY, "Taşınır Mal Yön.": TMY, "HEY": HIJYEN, "HYGT": "harcama-yetkilileri-hakkinda-genel-teblig.md", "ÖHKY": KANTIN, "Özel Hijyen Yön.": KANTIN,
    "OGT": "okul-gidasi-hakkinda-teblig-2020-23.md",
    "BTY": BAYRAK_TOREN, "Bayrak Törenleri Yön.": BAYRAK_TOREN,
    "KVKK": KVKK, "BSGY": BSGY, "Bilgi ve Sistem Güvenliği Yön.": BSGY, "Sistem Güvenliği Yön.": BSGY,
    "Okul Kütüphaneleri Yön.": KUTUPHANE, "Kütüphane Yön.": KUTUPHANE, "Kütüphaneleri Yönetmeliği": KUTUPHANE,
    "DYK Yönergesi": DYK, "DYK Yön.": DYK, "Planlı Yürütme Yönergesi": PLANLI, "Planlı Yürütülmesine İlişkin Yönerge": PLANLI,
    "Ek Ders Kararı": EKDERS, "Ek Ders Saatlerine İlişkin Karar": EKDERS, "Ders ve Ek Ders Saatlerine İlişkin Karar": EKDERS,
    "Devlet Arşiv Hizmetleri Yön.": ARSIV, "Arşiv Yön.": ARSIV,
    "Psikososyal Yön.": "psikososyal-koruma-onleme-krize-mudahale-hizmetleri-yonergesi.md",
    "Krize Müdahale Hizmetleri Yönergesi": "psikososyal-koruma-onleme-krize-mudahale-hizmetleri-yonergesi.md",
    "İş Akış Çizelgesi Yönergesi": "hedef-belirleme-is-akis-cizelgesi-yonergesi.md",
    "İnternet Siteleri Yön.": "okul-internet-siteleri-yonergesi.md",
    "Geçit Töreni Yön.": "meb-okullarin-gecit-toreni-yonergesi.md",
    "Öğretmenler Günü Kutlama Yön.": "meb-ogretmenler-gunu-kutlama-yonetmeligi.md",
    "İstiklâl Marşı Yön.": "istiklal-marsinin-kabul-edildigi-gunu-ve-mehmet-akif-ersoyu-anma-gunu-yonetmeligi.md",
    "Resmî Yazışma Yön.": "resmi-yazismalarda-uygulanacak-usul-ve-esaslar-hakkinda-yonetmelik.md",
    "Resmî Yazışma Yönetmeliği": "resmi-yazismalarda-uygulanacak-usul-ve-esaslar-hakkinda-yonetmelik.md",
    "Resmî Yazışmalar Yönetmeliği": "resmi-yazismalarda-uygulanacak-usul-ve-esaslar-hakkinda-yonetmelik.md",
    "Aydınlatma Tebliği": "kvkk-aydinlatma-yukumlulugu-tebligi.md",
    "Mal Alımları Denetim, Muayene ve Kabul Yön.": "mal-alimlari-denetim-muayene-ve-kabul-islemlerine-dair-yonetmelik.md",
    "Harcama Belgeleri Yön.": "merkezi-yonetim-harcama-belgeleri-yonetmeligi.md",
    "DMK": "657-devlet-memurlari-kanunu.md", "TBK": "6098-turk-borclar-kanunu.md", "TCK": "5237-turk-ceza-kanunu.md",
    "Yönetici Görevlendirme Yön.": "meb-egitim-kurumlari-yonetici-gorevlendirme-yonetmeligi.md",
    "Toplum Sağlığı Merkezi Yön.": "toplum-sagligi-merkezi-ve-bagli-birimler-yonetmeligi.md",
}

KLASOR = _ayar("KLASOR", {})            # {(kısaltma, yol parçası): dosya}
KISALTMA.update(_ayar("KISALTMA", {}))

KANUN_NO = {"6331": "is-sagligi-ve-guvenligi-kanunu-6331.md"}      # ötekiler dosya adının başındaki numaradan

DISARIDA = [
    "Fikir ve Sanat Eserleri Kanunu", "Kabahatler Kanunu", "Umumi Hıfzıssıhha Kanunu", "Tebligat Yönetmeliği",
    "Tebligat Kanununun Uygulanmasına Dair Yönetmelik", "Tebligat Kanunu", "Kurum Açma, Kapatma ve Ad Verme Yönetmeliği",
    "Hazine Taşınmazlarının İdaresi Hakkında Yönetmelik", "Devlet İhale Kanunu", "Belediye Kanunu", "Vergi Usul Kanunu",
    "Katma Değer Vergisi Kanunu", "Gelir Vergisi Kanunu", "İBB Yön.", "Türk Medeni Kanunu", "Türk Medenî Kanunu",
    "Dernekler Kanunu", "Özel Öğretim Kurumları Kanunu", "Karayolları Trafik Yönetmeliği", "Karayolu Taşıma Yönetmeliği",
    "Kooperatifler Kanunu", "Mesleki Eğitim Kanunu", "Anayasa", "Türkiye Cumhuriyeti Anayasası", "Türk Ticaret Kanunu",
    "Elektrik İç Tesisleri Yönetmeliği", "Engelliler Hakkında Kanun", "İdari Yargılama Usulü Kanunu", "Türk Kızılay Kanunu",
]
DISARIDA_NO = {"5846": "Fikir ve Sanat Eserleri Kanunu", "5326": "Kabahatler Kanunu", "1593": "Umumi Hıfzıssıhha Kanunu",
               "7201": "Tebligat Kanunu", "2886": "Devlet İhale Kanunu", "193": "Gelir Vergisi Kanunu", "213": "Vergi Usul Kanunu",
               "3065": "Katma Değer Vergisi Kanunu", "4721": "Türk Medenî Kanunu", "5253": "Dernekler Kanunu",
               "5580": "Özel Öğretim Kurumları Kanunu", "5393": "Belediye Kanunu", "5378": "Engelliler Hakkında Kanun",
               "2577": "İdari Yargılama Usulü Kanunu", "4925": "Karayolu Taşıma Kanunu", "3308": "Mesleki Eğitim Kanunu"}

IC = ["Okul Uygulama Yönergesi", "Okul Sınav Yön.", "Talimatnamesi", "Talimatname", "Kuruluş ve Çalışma Yönergesi",
      "Çerçeve Sözleşmesi", "sözleşmesi", "sözleşmenin", "sözleşme", "Sözleşme", "Genel Şartlar", "Özel Şartlar",
      "Protokolünün", "Protokolü", "Protokolün", "Protokol", "Prot.", "Denetim Rehberi", "Denetim Rehberinin", "Kılavuzu",
      "Kılavuzunun", "Kılavuz", "Şartnamesi", "Şartname", "Köklerden Göklere Yönergesi", "Genelgesinin", "Genelgesi",
      "Genelge", "Genelgenin", "sayılı yazı", "tutanağının", "gündem", "Gündem", "Okul Kuralları", "Bu Yönerge", "Bu Talimatname",
      "UE EK-1", "UE EK-2", "UE EK-3", "U-E EK-1", "U-E EK-2", "EK-2 sözleşme", "OAB Yön. EK-2", "Usul ve Esaslar EK-1"] + list(_ayar("IC", []))


def _sade(s: str) -> str:
    return s.replace("â", "a").replace("î", "i").replace("û", "u").replace("Î", "İ").replace("Â", "A").replace("’", "'")


def _ad_deseni(ad: str) -> str:
    """Tam ad → çekim eki alabilen desen (…Yönetmeliği / …Yönetmeliğinin; Kanunu / Kanununun; Hakkında Yönetmelik(in))."""
    d = re.escape(_sade(ad)).replace(r"\ ", r"\s+")
    d = re.sub(r"(Yönetmeli|Tebli)[kğ]i?$", r"\1[kğ]\\w*", d)
    d = re.sub(r"(Yönerge|Kanun|Karar|Esas|Tüzü|Protokol)\w*$", r"\1\\w*", d)
    return d


ADLAR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mevzuat_adlari.json")


def korpus_adlari():
    """MEVZUAT klasöründeki metinler: {ad: dosya} (tam ad ve bakanlık öneki atılmış ad)."""
    girdi = {}
    for f in sorted(os.listdir(MEVZUAT)):
        if not f.endswith(".md") or f.startswith(".draft") or f == "README.md":
            continue
        bas = open(os.path.join(MEVZUAT, f), encoding="utf-8").read(2500)
        m = re.search(r'^mevzuat-adi:\s*"?([^"\n]+)', bas, re.M)
        if not m or re.search(r"-ek(leri|-\d)", f):
            continue
        ad = re.sub(r"\s*\([^)]*\)\s*$|\s+[—–].*$", "", m[1]).strip()
        if re.search(r"Yönetmeli|Yönerge|Kanun|Tebliğ|Tüzü|Esas|Karar", ad) and len(ad) > 12:
            girdi[ad] = f
            kisa = re.sub(r"^(?:Mill[iî] Eğitim Bakanlığı(?:na)?|MEB)\s+(?:(?:Bağlı|Eğitim Kurumları(?!nda))\s+)?", "", ad)
            if len(kisa) > 14:
                girdi.setdefault(kisa, f)
    return girdi


@functools.lru_cache(maxsize=1)
def _tablo():
    """(derlenmiş desen, {grup adı: dosya}). Bu projenin korpusunda olmayan mevzuat "?dosya" olur: tanınır, sınanamaz."""
    var = {f for f in os.listdir(MEVZUAT) if f.endswith(".md")}
    yerel = lambda f: f if f in var else "?" + f  # noqa: E731
    girdi = korpus_adlari()
    if os.path.isfile(ADLAR):
        with open(ADLAR, encoding="utf-8") as h:
            girdi = {**{a: yerel(f) for a, f in json.load(h).items()}, **girdi}
    for f in sorted({x.lstrip("?") for x in girdi.values()} | var):
        n = re.match(r"(\d{3,4})-", f)
        if n:
            KANUN_NO.setdefault(n[1], f)
    parca, harita = [], {}

    def ekle(desen, hedef, uzunluk):
        parca.append((uzunluk, desen, hedef))

    for ad, f in girdi.items():
        ekle(_ad_deseni(ad), f, len(ad))
    for k, f in KISALTMA.items():
        ekle(_ad_deseni(k) if re.search(r"(Yönetmeliği|Yönergesi|Yönetmelik|Yönerge)$", k) else re.escape(_sade(k)), yerel(f), len(k))
    for no, f in KANUN_NO.items():
        ekle(no + r"(?:\s+(?:s\.\s?K\.|sk\.|sayılı)(?:\s+(?:[A-ZÇĞİÖŞÜ][\w-]*\s+|ve\s+)*Kanun\w*)?)?", yerel(f), 4)
    for no, a in DISARIDA_NO.items():
        ekle(no + r"\s+(?:s\.\s?K\.|sk\.|sayılı)(?:\s+(?:[A-ZÇĞİÖŞÜ][\w-]*\s+|ve\s+)*Kanun\w*)?", "?" + a, 4)
    for a in DISARIDA:
        ekle(_ad_deseni(a), "?" + a, len(a))
    for a in IC:
        ekle(re.escape(_sade(a)), "#" + a, len(a))
    ekle(r"(?:[A-Z]{3,5}-)?[A-Z0-9]{3,5}-(?:FR|RH|YN|TL|ZT|ZBT|OKT|SKT|CP|DR|TB)-\d{3}(?:-\w+)?", "#belge", 12)
    parca.sort(key=lambda x: -x[0])
    desen = []
    for i, (_, d, h) in enumerate(parca):
        harita[f"g{i}"] = h
        desen.append(f"(?P<g{i}>{d})")
    return re.compile(r"(?<![\w/.-])(?:" + "|".join(desen) + r")(?!\w)"), harita


def _klasor_kisaltmalari(is_klasoru: str) -> dict[str, str]:
    return {k: f for (k, parca), f in KLASOR.items() if parca in is_klasoru}


def yerel_kisaltmalar(paragraflar) -> dict[str, str]:
    """Belgenin kendi 'KISALTMA = Tam Ad' / 'KISALTMA: Tam Ad' satırları → {kısaltma: dosya}."""
    r, h = _tablo()
    cikti = {}
    for p in paragraflar:
        if "Yön" not in p and "Kanun" not in p and "Tebliğ" not in p:
            continue
        for m in re.finditer(r"(?:^|[·;(]\s*|\s)([A-ZÇĞİÖŞÜ][A-ZÇĞİÖŞÜ&-]{1,6}|[A-ZÇĞİÖŞÜ][\w ]{2,18} Yön\.)\s*[=:]\s*", p):
            a = r.match(_sade(p), m.end())
            if a and not h[a.lastgroup].startswith("#") and m[1] not in ("NOT", "KAYNAK", "DAYANAK", "EK", "İLGİ", "ÖRNEK", "BİLGİ", "UYARI"):
                cikti[m[1]] = h[a.lastgroup]
    return cikti


def adlari_bul(paragraf: str, is_klasoru: str = "", yerel: dict | None = None):
    """Paragraftaki mevzuat adları: [(başlangıç, bitiş, dosya, yazım)]. Yerel tanım > klasör > genel."""
    r, h = _tablo()
    s = _sade(paragraf)
    bul = [(m.start(), m.end(), h[m.lastgroup], m[0]) for m in r.finditer(s)]
    ozel = dict(_klasor_kisaltmalari(is_klasoru))
    ozel.update(yerel or {})
    for k, f in ozel.items():
        for m in re.finditer(r"(?<![\w/.-])" + re.escape(_sade(k)) + r"(?!\w)", s):
            if k == "Yön." and re.search(r"[A-ZÇĞİÖŞÜa-zçğıöşü.]\s$", s[:m.start()]) and not re.search(r"\.\s$", s[:m.start()]):
                continue                                          # "SSP Yön." içindeki Yön. değil
            kesisen = [b for b in bul if b[0] < m.end() and m.start() < b[1]]
            if any(b[1] - b[0] > m.end() - m.start() for b in kesisen):
                continue
            bul = [b for b in bul if b not in kesisen] + [(m.start(), m.end(), f, k)]
    return sorted(bul)


def korpus_disi(yazim: str) -> str | None:
    for a in DISARIDA:
        if a.lower() in yazim.lower():
            return a
    return None


def tur(dosya: str) -> str:
    """Zamir çözümü için tür: 'Yönetmelik', 'Yönerge', 'Kanun', 'Tebliğ', 'Usul ve Esas'."""
    d = dosya.lstrip("?")
    if d.startswith("#"):
        return "#"
    if "usul" in d and "esas" in d and "yonetmelik" not in d or "usul-esas" in d:
        return "Usul ve Esas"
    if "yonetmeli" in d or "Yönetmeli" in d:
        return "Yönetmelik"
    if "yonerge" in d or "Yönerge" in d:
        return "Yönerge"
    if "teblig" in d:
        return "Tebliğ"
    return "Kanun"


_KISA_AD = {}


def kisa_ad(dosya: str | None) -> str:
    if not dosya:
        return "?"
    if not _KISA_AD:
        for k, f in KISALTMA.items():
            if f not in _KISA_AD or len(k) < len(_KISA_AD[f]):
                _KISA_AD[f] = k
    return _KISA_AD.get(dosya, dosya.lstrip("?").removesuffix(".md")[:50])


# ————————————————————————————————————————————————————————————————— gerekçeli istisnalar
# Mülga/eski bir maddeyi BİLEREK anan belgeler. Gerekçesiz satır yazılmaz; hatalı atfı susturmak için kullanılmaz.
ISTISNA = _ayar("ISTISNA", [])          # [(belge yolunda geçen parça, mevzuat dosyası, {maddeler}, gerekçe)]


def varsayilan(yol):
    """Adsız atfın ("md. 157/3") o dosyada hangi mevzuata ait olduğu; mevzuat_proje.VARSAYILAN: [(yol parçası, dosya)]."""
    return next((f for p, f in _ayar("VARSAYILAN", []) if p in yol), None)


def istisna(yol, dosya, madde):
    return any(p in yol and dosya == d and madde in m for p, d, m, _ in ISTISNA)
