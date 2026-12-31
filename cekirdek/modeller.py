"""Alan modelleri. Bu modül veritabanı ve arayüz bilmez."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, time
from enum import Enum

from .metin import kucult


class Ciddiyet(str, Enum):
    ENGEL = "ENGEL"
    UYARI = "UYARI"
    BILGI = "BILGI"


class IhlalKonusu(str, Enum):
    """İhlalin hangi kaynağı ilgilendirdiği; sürükle-bırak engellerini
    iletideki metne bakmadan gruplamak için kullanılır."""

    OGRENCI = "ogrenci"
    OGRETMEN = "ogretmen"
    SALON = "salon"
    DIGER = "diger"


class GorevRolu(str, Enum):
    KOMISYON_UYESI = "komisyon_uyesi"
    GOZCU = "gozcu"


class OturumTuru(str, Enum):
    YAZILI = "yazili"
    UYGULAMA = "uygulama"


class IkiAsamaliSayim(str, Enum):
    """İki aşamalı derste yazılı+uygulama oturumlarının öğrencinin günlük
    sınav sayacına nasıl gireceği."""

    TEK = "tek"    # iki oturum birlikte tek sınav sayılır (varsayılan)
    AYRI = "ayri"  # her oturum ayrı sınav sayılır


# Unvan sınıflandırması. e-Okul personel raporundaki "Görevi" sütunu esas alınır.
_MUDUR_UNVANLARI = frozenset({"müdür", "okul müdürü"})
_YONETICI_UNVANLARI = _MUDUR_UNVANLARI | {"müdür yardımcısı", "müdür başyardımcısı"}


def mudur_mu(unvan: str) -> bool:
    return kucult(unvan or "").strip() in _MUDUR_UNVANLARI


def yonetici_mi(unvan: str) -> bool:
    return kucult(unvan or "").strip() in _YONETICI_UNVANLARI


def rehber_mi(unvan: str, brans: str) -> bool:
    metin = kucult(f"{unvan or ''} {brans or ''}")
    return "rehber" in metin or "psikolojik danışman" in metin


@dataclass(frozen=True)
class Ihlal:
    kural_kimligi: str
    dayanak_metni: str
    etkilenen_kayit: str
    ciddiyet: Ciddiyet
    aciklama: str
    konu: IhlalKonusu = IhlalKonusu.DIGER

    @property
    def engel_mi(self) -> bool:
        return self.ciddiyet is Ciddiyet.ENGEL


@dataclass(frozen=True)
class SorumlulukKaydi:
    okul_no: str
    ad_soyad: str
    sube: str
    sinif_duzeyi: int
    ders_adi: str
    kaynak: str = "basarisizlik"  # basarisizlik | nakil_gecis (OKY md.58/1 son cümle)

    @property
    def ogrenci_anahtari(self) -> str:
        """Öğrenciyi düzeyden bağımsız tanımlayan anahtar."""
        return f"{self.okul_no}|{self.sube}"


@dataclass(frozen=True)
class Personel:
    kimlik: int
    ad: str
    brans: str
    unvan: str
    aktif_mi: bool = True

    @property
    def yonetici_mi(self) -> bool:
        return yonetici_mi(self.unvan)

    @property
    def mudur_mu(self) -> bool:
        return mudur_mu(self.unvan)

    @property
    def rehber_mi(self) -> bool:
        return rehber_mi(self.unvan, self.brans)

    @property
    def gorev_alabilir_mi(self) -> bool:
        """Müdür ve rehber öğretmen sınav görevi almaz; yönetici son çaredir."""
        return self.aktif_mi and not self.mudur_mu and not self.rehber_mi


@dataclass(frozen=True)
class Musaitsizlik:
    """Öğretmenin sınav görevi alamayacağı zaman.

    OKY md.58/2-ç sınavların "dersleri aksatmayacak şekilde" planlanmasını
    ister; program öğretmenin ders programını e-Okul'dan okuyamaz, bu yüzden
    dolu saatler buradan verilir. Kayıt ya haftalık tekrar eden bir gündür
    (`hafta_gunu`) ya da bir tarih aralığıdır (izin, görevlendirme); saat
    verilmezse bütün gün kapsanır.
    """

    personel_kimligi: int
    hafta_gunu: int | None = None      # 0 = pazartesi … 6 = pazar
    bas_saat: time | None = None
    bit_saat: time | None = None
    bas_tarih: date | None = None
    bit_tarih: date | None = None

    def kapsar_mi(self, tarih: date, bas: time, bit: time) -> bool:
        """[bas, bit) aralığındaki bir görev bu kayıtla çakışıyor mu?"""
        if self.bas_tarih is not None:
            if not self.bas_tarih <= tarih <= (self.bit_tarih or self.bas_tarih):
                return False
        elif self.hafta_gunu is not None and tarih.weekday() != self.hafta_gunu:
            return False
        if self.bas_saat is None or self.bit_saat is None:
            return True
        return bas < self.bit_saat and self.bas_saat < bit


@dataclass(frozen=True)
class Salon:
    kimlik: int
    ad: str
    kapasite: int


@dataclass(frozen=True)
class DersAyari:
    """Bir dersin planlamayı etkileyen özellikleri.

    `iki_asamali_mi` OKY md.58/2-e kapsamındaki Türk dili ve edebiyatı ile
    yabancı dil derslerini işaretler; bu dersler yazılı ve uygulama olmak
    üzere iki oturumla planlanır.

    `esdeger_branslar`, dersin alanı tek bir branşa karşılık gelmediğinde
    kullanılır. "Görsel Sanatlar/Müzik" gibi birleşik derslerde komisyon iki
    alandan da kurulabilir; mümkünse her alandan bir üye alınır.
    """

    brans: str
    iki_asamali_mi: bool = False
    yabanci_dil_mi: bool = False
    esdeger_branslar: tuple[str, ...] = ()

    @property
    def alan_branslari(self) -> tuple[str, ...]:
        """Komisyon üyeliği için kabul edilen branşlar; ilki asıl alandır."""
        return (self.brans, *self.esdeger_branslar)


class PlanTuru(str, Enum):
    """Planın hangi sınav için yapıldığı.

    OKY md.58/6, sorumluluk sınavı sonunda tek dersten başarısızlığı kalan
    son sınıf öğrencileri için "aynı usulle takip eden hafta içinde" bir
    sınav daha ister. Bu sınav ayrı bir plandır: penceresi ve öğrencileri
    farklıdır, kuralları aynıdır.
    """

    OLAGAN = "olagan"
    TEK_DERS = "tek_ders"


@dataclass(frozen=True)
class PlanParametreleri:
    """Kullanıcının plan üretmeden önce yanıtladığı sorular."""

    pencere_kodu: str
    hafta_sonu_kullan: bool = False
    ogrenci_gunluk_sinav_siniri: int = 2
    iki_asamali_sayim: IkiAsamaliSayim = IkiAsamaliSayim.TEK
    slot_saatleri: tuple[time, ...] = (
        time(8, 0), time(9, 0), time(10, 0), time(11, 0), time(13, 30), time(14, 30),
    )
    oturum_suresi_dakika: int = 40  # ÖDY md.5/1-l: yazılı sınav bir ders saatini aşamaz
    hedef_gun_sayisi: int | None = None  # None ise yükten otomatik belirlenir
    # Uygulamalı sınavın süresini zümre belirler, okul müdürü onaylar
    # (OKY md.45/1-f, ÖDY md.5/1-ğ); yazılı sınavın bir ders saati sınırı ona uygulanmaz.
    uygulama_suresi_dakika: int = 40
    plan_turu: PlanTuru = PlanTuru.OLAGAN

    def oturum_suresi(self, tur: OturumTuru) -> int:
        return (self.uygulama_suresi_dakika if tur is OturumTuru.UYGULAMA
                else self.oturum_suresi_dakika)

    def dogrula(self) -> None:
        # Döngüsel içe aktarmayı önlemek için yerel: kurallar bu modülü içe aktarır.
        from .kurallar import GUNLUK_SINAV_TAVANI
        if self.ogrenci_gunluk_sinav_siniri < 1:
            raise ValueError("Öğrenci günlük sınav sınırı en az 1 olmalıdır.")
        if self.ogrenci_gunluk_sinav_siniri > GUNLUK_SINAV_TAVANI:
            raise ValueError(
                f"Öğrenci günlük sınav sınırı en çok {GUNLUK_SINAV_TAVANI} olabilir: bir günde "
                "yapılacak sınavların ikiyi geçmemesi esastır, zorunlu hâllerde bir sınav "
                "daha yapılabilir (ÖDY md.5/1-k).")
        if self.uygulama_suresi_dakika < 1:
            raise ValueError("Uygulama sınavı süresi sıfırdan büyük olmalıdır.")
        if not self.slot_saatleri:
            raise ValueError("En az bir oturum saati tanımlanmalıdır.")
        if len(set(self.slot_saatleri)) != len(self.slot_saatleri):
            raise ValueError("Oturum saatleri yinelenemez.")
        if any(onceki >= sonraki for onceki, sonraki in zip(self.slot_saatleri, self.slot_saatleri[1:])):
            raise ValueError("Oturum saatleri artan sırada girilmelidir.")
        if self.oturum_suresi_dakika < 1:
            raise ValueError("Oturum süresi sıfırdan büyük olmalıdır.")
        if self.hedef_gun_sayisi is not None and self.hedef_gun_sayisi < 1:
            raise ValueError("Hedef gün sayısı sıfırdan büyük olmalıdır.")


@dataclass
class Oturum:
    anahtar: str
    ders_adi: str
    duzeyler: tuple[int, ...]
    ogrenci_anahtarlari: tuple[str, ...]
    oturum_turu: OturumTuru
    tarih: date
    saat: time
    sure_dakika: int
    salon_kimlikleri: tuple[int, ...] = ()
    alan_bransi: str = ""
    esdeger_branslar: tuple[str, ...] = ()
    birim_anahtari: str = ""   # iki aşamalı dersin iki oturumunu birbirine bağlar
    hafta_sonu_gerekcesi: str = ""
    kilitli_mi: bool = False

    @property
    def alan_branslari(self) -> tuple[str, ...]:
        return (self.alan_bransi, *self.esdeger_branslar)

    @property
    def salon_sayisi(self) -> int:
        return len(self.salon_kimlikleri)

    @property
    def ogrenci_sayisi(self) -> int:
        return len(self.ogrenci_anahtarlari)


@dataclass(frozen=True)
class Gorevlendirme:
    oturum_anahtari: str
    personel_kimligi: int
    rol: GorevRolu
    gerekce: str = ""
    kilitli_mi: bool = False
    # Gözcünün bulunduğu salon. OKY md.58/2-b her salon için ayrı gözcü
    # ister; hangi gözcünün hangi salonda olduğu evrakta yazılmalıdır. Sınav
    # birden çok salondaysa OKY md.58/2-a'daki gözcünün salonu boştur: o,
    # bütün salonlar içindir (bkz. `gozcu_yeri`).
    salon_kimligi: int | None = None


BUTUN_SALONLAR = "bütün salonlar"


def gozcu_yeri(salon_adi: str, oteki_salon_adlari: list[str]) -> str:
    """Gözcünün ekranda ve evrakta yazılacak yeri.

    Salonu boş gözcü iki durumda olur: yeni planda bütün salonlara bakan
    gözcü, salon kaydı tutulmayan eski planda ise herhangi bir gözcü. Aynı
    oturumda salonu yazılı başka gözcü varsa ilkidir; yoksa bir şey yazılmaz,
    çünkü eski kayıttan yer uydurulmaz.
    """
    if salon_adi or not any(oteki_salon_adlari):
        return salon_adi
    return BUTUN_SALONLAR


@dataclass
class Plan:
    """Bir pencere için üretilmiş oturum ve görevlendirme kümesi."""

    parametreler: PlanParametreleri
    oturumlar: list[Oturum] = field(default_factory=list)
    gorevlendirmeler: list[Gorevlendirme] = field(default_factory=list)
    notlar: list[str] = field(default_factory=list)

    def oturum_bul(self, anahtar: str) -> Oturum | None:
        return next((o for o in self.oturumlar if o.anahtar == anahtar), None)

    def oturum_gorevleri(self, anahtar: str) -> list[Gorevlendirme]:
        return [g for g in self.gorevlendirmeler if g.oturum_anahtari == anahtar]

    @property
    def gun_sayisi(self) -> int:
        return len({o.tarih for o in self.oturumlar})
