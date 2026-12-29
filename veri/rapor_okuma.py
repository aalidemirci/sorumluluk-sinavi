"""e-Okul rapor ayrıştırıcıları.

İki rapor okunur:
  * OOK12001R010 — Sorumluluk sınavına girecek öğrenci listesi
  * OOK01001R1   — Kurum personel listesi

Bu modül veritabanına dokunmaz; dosyadan kayıt üretir ve doğrular. Böylece
gerçek rapor düzenine karşı bağımsız test edilebilir.
"""

from __future__ import annotations

import csv
import hashlib
import io
import re
from dataclasses import dataclass
from pathlib import Path

from cekirdek.metin import esitle, sadelestir
from cekirdek.modeller import SorumlulukKaydi, mudur_mu


# "... Anadolu Lisesi - 9. Sınıf / A Şubesi" biçimindeki grup başlığı.
SUBE_DESENI = re.compile(r"^.+-\s*(\d+)\.\s*Sınıf\s*/\s*(.+?)\s*Şubesi", re.IGNORECASE)

# OOK12001R010'da sabit sütun yerleşimi (0 tabanlı).
SUT_OGRENCI_NO = 1
SUT_AD_SOYAD = 2
SUT_SINIF = 8
SUT_DERS = 9
OKUNAN_SUTUNLAR = frozenset({SUT_OGRENCI_NO, SUT_AD_SOYAD, SUT_SINIF, SUT_DERS})

# Okunan sütunların başlıkları: (kullanıcıya yazılan ad, kabul edilen yazımlar).
# Küçük yazım farkı raporu reddettirmesin diye yakın biçimler de tanınır;
# "Baba Adı" gibi başka bir alan tanınmaz. Desenler `esitle` çıktısına uygulanır.
_SORUMLULUK_BASLIKLARI = {
    SUT_OGRENCI_NO: ("Öğrenci No", re.compile(r"(öğrenci|okul)( okul)? ?(no|numarası)\.?")),
    SUT_AD_SOYAD: ("Adı Soyadı", re.compile(r"(öğrenci(nin)? )?adı?( ve)? ?soyadı?")),
    SUT_SINIF: ("Sınıfı", re.compile(r"sınıfı?( düzeyi| seviyesi)?")),
    SUT_DERS: ("Dersi", re.compile(r"ders(i|in adı| adı)?")),
}


class RaporHatasi(ValueError):
    """Rapor okunamadığında kullanıcıya gösterilecek hata."""


def dosya_ozeti(yol: Path) -> str:
    return hashlib.sha256(Path(yol).read_bytes()).hexdigest()


def _sayiyi_temizle(deger: str) -> str:
    """Excel sayısal hücrelerinin '123.0' biçimini '123' yapar."""
    return deger[:-2] if deger.endswith(".0") else deger


# ------------------------------------------------------------- tablo okuma

def _xlsx_satirlari(yol: Path) -> list[list[object]]:
    try:
        from openpyxl import load_workbook
    except ImportError as hata:  # pragma: no cover - kurulum hatası
        raise RaporHatasi(".xlsx raporu için openpyxl paketi kurulmalıdır.") from hata
    # Dosya açılıp akım verilir: openpyxl uzantıya da bakar ve içi .xlsx olan
    # .xls dosyasını reddeder.
    with Path(yol).open("rb") as akim:
        kitap = load_workbook(akim, read_only=True, data_only=True)
        try:
            return [list(satir) for satir in kitap.active.iter_rows(values_only=True)]
        finally:
            kitap.close()


def _xls_satirlari(yol: Path) -> list[list[object]]:
    try:
        import xlrd
    except ImportError as hata:  # pragma: no cover - kurulum hatası
        raise RaporHatasi(".xls raporu için xlrd paketi kurulmalıdır.") from hata
    kitap = xlrd.open_workbook(str(yol))
    sayfa = kitap.sheet_by_index(0)
    return [sayfa.row_values(sira) for sira in range(sayfa.nrows)]


def _csv_satirlari(yol: Path) -> list[list[object]]:
    """Türkçe Windows'ta Excel CSV'yi cp1254 ve noktalı virgülle yazar."""
    ham = Path(yol).read_bytes()
    try:
        metin = ham.decode("utf-8-sig")
    except UnicodeDecodeError:
        metin = ham.decode("cp1254", errors="replace")
    ayirac = ";" if metin.count(";") > metin.count(",") else ","
    return [list(satir) for satir in csv.reader(io.StringIO(metin, newline=""),
                                                delimiter=ayirac)]


# Dosyanın gerçek biçimini uzantısı değil ilk baytları söyler.
_XLSX_IMZASI = b"PK\x03\x04"
_XLS_IMZASI = b"\xd0\xcf\x11\xe0"
SADECE_VERI_IPUCU = ("Raporu e-Okul'da HTML5 görüntüleyiciden Excel → SADECE VERİ seçeneğiyle "
                     "yeniden indirin.")


def tablo_oku(yol: Path) -> list[list[object]]:
    """Desteklenen biçimlerden ham satır listesi üretir."""
    yol = Path(yol)
    if not yol.exists():
        raise RaporHatasi(f"Dosya bulunamadı: {yol.name}")
    okuyucular = {".xlsx": _xlsx_satirlari, ".xls": _xls_satirlari, ".csv": _csv_satirlari}
    okuyucu = okuyucular.get(yol.suffix.lower())
    if okuyucu is None:
        raise RaporHatasi("Yalnız .xls, .xlsx ve .csv dosyaları desteklenir.")
    try:
        if okuyucu is not _csv_satirlari:
            with yol.open("rb") as akim:
                imza = akim.read(4)
            okuyucu = {_XLSX_IMZASI: _xlsx_satirlari, _XLS_IMZASI: _xls_satirlari}.get(imza)
            if okuyucu is None:
                raise RaporHatasi(f"{yol.name} bir Excel dosyası değil ya da bozuk. "
                                  + SADECE_VERI_IPUCU)
        return okuyucu(yol)
    except RaporHatasi:
        raise
    except OSError as hata:
        raise RaporHatasi(f"{yol.name} açılamadı. Dosya Excel'de açıksa kapatıp yeniden "
                          "deneyin.") from hata
    except Exception as hata:
        # openpyxl ve xlrd bozuk ya da parolalı dosyada kendi iç hatalarını
        # verir (BadZipFile, XLRDError, KeyError …); kullanıcı "Beklenmeyen
        # hata" değil ne yapacağını görmelidir. Asıl hata zincirde kalır.
        raise RaporHatasi(f"{yol.name} okunamadı; dosya bozuk ya da parolalı olabilir. "
                          + SADECE_VERI_IPUCU) from hata


# ================================================ OOK12001R010 — sorumluluk

@dataclass(frozen=True)
class SorumlulukRaporu:
    kayitlar: tuple[SorumlulukKaydi, ...]
    dosya_ozeti: str
    subeler: tuple[str, ...]
    # Başlık satırında okunan dört sütunun dışında dolu görülen başlıklar.
    # Raporun nakil/geçiş kaynağını gösteren bir sütunu olup olmadığı gerçek
    # bir dosyada henüz görülmedi (SG-05); önizleme bunları kullanıcıya
    # gösterir ki soru ilk gerçek aktarımda cevaplansın. Yalnız başlık adı
    # tutulur, hücre içeriği değil.
    okunmayan_basliklar: tuple[str, ...] = ()
    # Başlığı boş olduğu için doğrulanamayan okunan sütunlar.
    dogrulanamayan_basliklar: tuple[str, ...] = ()
    # Bilgisi eksik olduğu için kayda dönüşmeyen satırların dosyadaki sırası.
    atlanan_satirlar: tuple[int, ...] = ()

    @property
    def ogrenci_sayisi(self) -> int:
        return len({(k.okul_no, k.sube) for k in self.kayitlar})

    @property
    def sube_sayisi(self) -> int:
        return len(self.subeler)

    @property
    def ders_duzey_sayisi(self) -> int:
        return len({(k.ders_adi, k.sinif_duzeyi) for k in self.kayitlar})

    def ogrenci_yukleri(self) -> dict[str, int]:
        """Öğrenci anahtarı -> sorumlu olduğu ders sayısı."""
        yukler: dict[str, int] = {}
        for kayit in self.kayitlar:
            yukler[kayit.ogrenci_anahtari] = yukler.get(kayit.ogrenci_anahtari, 0) + 1
        return yukler

    @property
    def azami_ogrenci_yuku(self) -> int:
        return max(self.ogrenci_yukleri().values(), default=0)


def _baslik_satiri_mi(metinler: list[str]) -> bool:
    """Başlık satırını sütunların yerinden bağımsız tanır.

    Yalnız beklenen konuma bakılsaydı sütunları kaymış bir raporun başlığı
    veri satırı sanılır, kayma fark edilmezdi. Kaymış satırda iki eşleşme
    aranır ki tek bir hücresi başlığa benzeyen veri satırı başlık sayılmasın.
    """
    if any(desen.fullmatch(metinler[sutun])
           for sutun, (_, desen) in _SORUMLULUK_BASLIKLARI.items() if sutun != SUT_AD_SOYAD):
        return True
    return sum(any(desen.fullmatch(metin) for metin in metinler)
               for _, desen in _SORUMLULUK_BASLIKLARI.values()) >= 2


def _basliklari_denetle(metinler: list[str], sira: int) -> list[str]:
    """Okunan sütunların başlıklarını denetler; başlığı boş olanların adını verir.

    Sütunlar sabit konumdan okunduğu için, o konumda başka bir başlık varsa ya
    da beklenen başlık başka sütundaysa devam etmek yanlış alanı öğrenci adı
    diye yazmak olur; okuma durur. Başlığı yalnız boş olan sütunda durulmaz:
    dışa aktarma başlığı düşürmüş ama veri yerinde olabilir, kullanıcı uyarılır.
    """
    bulunamayan: list[str] = []
    bos: list[str] = []
    for sutun, (ad, desen) in _SORUMLULUK_BASLIKLARI.items():
        if desen.fullmatch(metinler[sutun]):
            continue
        if metinler[sutun] or any(desen.fullmatch(metin) for metin in metinler):
            bulunamayan.append(ad)
        else:
            bos.append(ad)
    if bulunamayan:
        raise RaporHatasi(
            f"{sira}. satırda şu başlıklar beklenen sütunda bulunamadı: "
            f"{', '.join(bulunamayan)}. Raporun sütun düzeni değişmiş ya da dosya "
            "biçimlendirilmiş indirilmiş olabilir; yanlış okumamak için hiçbir kayıt "
            "alınmadı. " + SADECE_VERI_IPUCU)
    return bos


def sorumluluk_raporu_coz(satirlar: list[list[object]], dosya_ozeti: str) -> SorumlulukRaporu:
    """OOK12001R010 satırlarından sorumluluk kayıtları üretir.

    Rapor şube başlıklarıyla bölünmüştür; öğrenci no ve ad yalnız ilk satırda
    yazılıp izleyen ders satırlarında boş bırakılır, bu yüzden son görülen
    değerler taşınır. Kayda dönüşmeyen satırlar sessizce geçilmez, sıraları
    bildirilir: atlanan satır plana girmeyen bir öğrenci demektir.
    """
    kayitlar: list[SorumlulukKaydi] = []
    subeler: list[str] = []
    okunmayan: list[str] = []
    dogrulanamayan: list[str] = []
    atlanan: list[int] = []
    baslik_goruldu = False
    etkin_sube = ""
    okul_no = ""
    ad_soyad = ""

    for satir_no, satir in enumerate(satirlar, 1):
        hucreler = list(satir) + [None] * max(0, 10 - len(satir))
        basligi = sadelestir(hucreler[0])
        eslesme = SUBE_DESENI.search(basligi)
        if eslesme:
            etkin_sube = f"{eslesme.group(1)}/{eslesme.group(2).strip()}"
            if etkin_sube not in subeler:
                subeler.append(etkin_sube)
            okul_no = ad_soyad = ""
            continue

        no_hucresi = sadelestir(hucreler[SUT_OGRENCI_NO])
        ad_hucresi = sadelestir(hucreler[SUT_AD_SOYAD])
        sinif_hucresi = sadelestir(hucreler[SUT_SINIF])
        ders_hucresi = sadelestir(hucreler[SUT_DERS])

        # Tablo başlığı satırları
        metinler = [esitle(sadelestir(hucre)) for hucre in hucreler]
        if _baslik_satiri_mi(metinler):
            baslik_goruldu = True
            for ad in _basliklari_denetle(metinler, satir_no):
                if ad not in dogrulanamayan:
                    dogrulanamayan.append(ad)
            for sira, hucre in enumerate(hucreler):
                baslik = sadelestir(hucre)
                if baslik and sira not in OKUNAN_SUTUNLAR and baslik not in okunmayan:
                    okunmayan.append(baslik)
            continue
        if no_hucresi:
            yeni_no = _sayiyi_temizle(no_hucresi)
            if yeni_no != okul_no:
                # Yeni öğrencinin adı boşsa önceki öğrencinin adı ona yazılmaz.
                ad_soyad = ""
            okul_no = yeni_no
        if ad_hucresi:
            ad_soyad = ad_hucresi
        if not (etkin_sube and okul_no and ad_soyad and sinif_hucresi and ders_hucresi):
            if etkin_sube and (no_hucresi or sinif_hucresi or ders_hucresi):
                atlanan.append(satir_no)
            continue
        try:
            duzey = int(float(sinif_hucresi))
        except ValueError:
            atlanan.append(satir_no)
            continue
        kayitlar.append(SorumlulukKaydi(okul_no, ad_soyad, etkin_sube, duzey, ders_hucresi))

    if not kayitlar:
        raise RaporHatasi(
            "Dosyada sorumluluk kaydı bulunamadı. e-Okul'dan OOK12001R010 raporunu "
            "biçimlendirmeden dışa aktardığınızdan emin olun."
        )
    if not baslik_goruldu:
        dogrulanamayan = [ad for ad, _ in _SORUMLULUK_BASLIKLARI.values()]
    return SorumlulukRaporu(tuple(kayitlar), dosya_ozeti, tuple(subeler), tuple(okunmayan),
                            tuple(dogrulanamayan), tuple(atlanan))


def sorumluluk_raporu_oku(yol: Path) -> SorumlulukRaporu:
    return sorumluluk_raporu_coz(tablo_oku(yol), dosya_ozeti(yol))


# ==================================================== OOK01001R1 — personel

@dataclass(frozen=True)
class PersonelKaydi:
    satir_no: int
    ad: str
    unvan: str
    kadro_durumu: str
    brans: str
    personel_tipi: str
    kurum_sicil_no: str = ""


@dataclass(frozen=True)
class PersonelRaporu:
    kayitlar: tuple[PersonelKaydi, ...]
    dosya_ozeti: str

    @property
    def yonetici_sayisi(self) -> int:
        return sum(1 for k in self.kayitlar if "müdür" in esitle(k.unvan))

    @property
    def ogretmen_sayisi(self) -> int:
        return len(self.kayitlar) - self.yonetici_sayisi

    def branslar(self) -> tuple[str, ...]:
        gorulen: dict[str, str] = {}
        for kayit in self.kayitlar:
            gorulen.setdefault(esitle(kayit.brans), kayit.brans)
        return tuple(gorulen.values())


_ARANAN_BASLIKLAR = {
    "adı soyadı": "ad",
    "görevi": "unvan",
    "kadro durumu": "kadro",
    "branşı": "brans",
}
_ISTEGE_BAGLI_BASLIKLAR = {"kurum sicil no": "sicil", "t.c. kimlik no": None}


def _personel_tipi(kadro: str, unvan: str) -> str:
    anahtar = esitle(kadro)
    if "sözleşmeli" in anahtar:
        return "sozlesmeli"
    if "ücretli" in anahtar:
        return "ucretli"
    if "kadrolu" in anahtar:
        return "kadrolu"
    return "yonetici" if mudur_mu(unvan) or "müdür" in esitle(unvan) else "diger"


def personel_raporu_coz(satirlar: list[list[object]], dosya_ozeti: str) -> PersonelRaporu:
    """OOK01001R1 satırlarından personel kayıtları üretir.

    Sütun sırası raporda değişebildiği için başlık satırı aranarak eşleme
    kurulur; T.C. kimlik numarası sütunu varsa okunmaz ve saklanmaz.
    """
    baslik_sirasi = -1
    kolonlar: dict[str, int] = {}
    for sira, satir in enumerate(satirlar[:20]):
        bulunan = {esitle(str(deger)): indis for indis, deger in enumerate(satir)}
        if all(baslik in bulunan for baslik in _ARANAN_BASLIKLAR):
            baslik_sirasi = sira
            kolonlar = {hedef: bulunan[kaynak] for kaynak, hedef in _ARANAN_BASLIKLAR.items()}
            for kaynak, hedef in _ISTEGE_BAGLI_BASLIKLAR.items():
                if hedef and kaynak in bulunan:
                    kolonlar[hedef] = bulunan[kaynak]
            break
    if baslik_sirasi < 0:
        raise RaporHatasi(
            "e-Okul Personel Listesi başlıkları bulunamadı "
            "(ADI SOYADI, GÖREVİ, KADRO DURUMU, BRANŞI)."
        )

    def hucre(satir: list[object], ad: str) -> str:
        indis = kolonlar.get(ad, -1)
        return sadelestir(satir[indis]) if 0 <= indis < len(satir) else ""

    kayitlar: list[PersonelKaydi] = []
    gorulen: dict[str, int] = {}
    for sira, satir in enumerate(satirlar[baslik_sirasi + 1:], baslik_sirasi + 2):
        ad = hucre(satir, "ad")
        if not ad or esitle(ad).startswith("toplam personel sayısı"):
            continue
        unvan, kadro, brans = hucre(satir, "unvan"), hucre(satir, "kadro"), hucre(satir, "brans")
        if not (unvan and kadro and brans):
            raise RaporHatasi(f"{sira}. satırda zorunlu personel alanı eksik (görev/kadro/branş).")
        anahtar = esitle(ad)
        if anahtar in gorulen:
            raise RaporHatasi(
                f"{sira}. satırdaki personel {gorulen[anahtar]}. satırda da geçiyor. "
                "Program aynı adlı iki kişiyi ayırt edemez: evrakta ve listelerde yalnız ad "
                "görünür. İkisi ayrı kişiyse rapor dosyasında birinin adına branşını ekleyin, "
                "ör. 'Adı Soyadı (Kimya)'."
            )
        gorulen[anahtar] = sira
        kayitlar.append(PersonelKaydi(
            sira, ad, unvan, kadro, brans,
            _personel_tipi(kadro, unvan), _sayiyi_temizle(hucre(satir, "sicil")),
        ))

    if not kayitlar:
        raise RaporHatasi("Raporda içe alınabilir personel bulunamadı.")
    return PersonelRaporu(tuple(kayitlar), dosya_ozeti)


def personel_raporu_oku(yol: Path) -> PersonelRaporu:
    yol = Path(yol)
    if yol.suffix.lower() not in {".xls", ".xlsx"}:
        raise RaporHatasi("Personel raporu .xls veya .xlsx olmalıdır.")
    return personel_raporu_coz(tablo_oku(yol), dosya_ozeti(yol))
