"""Mevzuat atıflarının kilidi: her atıf `docs/mevzuat/` metnine karşı sınanır.

Dört kilit vardır, çünkü yanlış atıf dört ayrı yoldan giriyor:

1. **Var mı** — çekirdek denetçi (`araclar/mevzuat/mevzuat_atif.py`) depoyu
   tarar; madde, fıkra ya da bent yoksa, mülgaysa veya mevzuatın adı
   yazılmamışsa test düşer.
2. **Doğru hüküm mü** — denetçi, bendin var olup BAŞKA şey söylediğini göremez
   (ÖDY md.5/1-ı yerine md.5/1-ğ yazılmıştı; ikisi de vardır). Bu yüzden
   kullanıcının gördüğü ve yazdırdığı her atıf `mevzuat_proje.DAYANAKLAR`da
   hükümden birebir bir alıntıyla durur.
3. **Sayı tutuyor mu** — programın uyguladığı süre ve sınırların yanındaki
   alıntı hem kaynak kodda hem hükümde aranır (`KURAL_SAYILARI`).
4. **Künye güncel mi** — yardım metnindeki Resmî Gazete bilgisi metnin
   künyesiyle karşılaştırılır (OKY'nin son değişikliği eski kalmıştı).

Denetçi geliştirme aracıdır; programın kendisi onu içe aktarmaz.
"""

from __future__ import annotations

import ast
import functools
import importlib
import re
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "araclar" / "mevzuat"))

import mevzuat_atif as MA  # noqa: E402
import mevzuat_kutugu as KT  # noqa: E402
import mevzuat_proje as MP  # noqa: E402

GORUNEN_KLASORLER = ("arayuz/", "cekirdek/", "evrak/", "veri/")
GORUNEN_BELGELER = ("BENIOKU.md", "KURULUM.md")


# ------------------------------------------------------------ yardımcılar

@functools.lru_cache(maxsize=1)
def _depo_dosyalari() -> tuple[str, ...]:
    yollar = tuple(sorted(Path(y).relative_to(KOK).as_posix() for y in MA._git_belgeleri(None)))
    assert len(yollar) > 80, "taranacak dosya listesi üretilemedi"
    return yollar


@functools.lru_cache(maxsize=1)
def _bulgular() -> tuple[tuple[str, dict], ...]:
    return tuple((yol, b) for yol in _depo_dosyalari()
                 for b in MA.denetle(str(KOK / yol))["bulgu"])


def _dizgeler(kaynak: str) -> Iterator[str]:
    """Docstring dışındaki dizgeler; yan yana yazılanlar ve f-dizgeler birleşik gelir."""
    agac = ast.parse(kaynak)
    disi: set[int] = set()
    for dugum in ast.walk(agac):
        if isinstance(dugum, ast.Expr) and isinstance(dugum.value, ast.Constant):
            disi.add(id(dugum.value))
        elif isinstance(dugum, ast.JoinedStr):
            disi.update(id(p) for p in dugum.values)
            yield "".join(str(p.value) for p in dugum.values if isinstance(p, ast.Constant))
    for dugum in ast.walk(agac):
        if (isinstance(dugum, ast.Constant) and isinstance(dugum.value, str)
                and id(dugum) not in disi):
            yield dugum.value


@functools.lru_cache(maxsize=1)
def _gorunen_atiflar() -> frozenset[tuple[str, str | None, str]]:
    """(dosya, mevzuat, atıf): ekranda, evrakta, iletide ve kullanım kılavuzunda geçenler."""
    cikti = set()
    for yol in _depo_dosyalari():
        if yol in GORUNEN_BELGELER:
            parcalar = [MA.belge_metni(str(KOK / yol))]
        elif yol.startswith(GORUNEN_KLASORLER) and yol.endswith(".py"):
            parcalar = [[re.sub(r"\s+", " ", s)] for s in
                        _dizgeler((KOK / yol).read_text(encoding="utf-8"))]
        else:
            continue
        for parca in parcalar:
            for a in MA.atiflar(parca, yol.split("/")[0]):
                if a["kaynak"] and a["kaynak"].startswith("#"):
                    continue
                atif = (a["madde"] + (f"/{a['fikra']}" if a["fikra"] else "")
                        + (f"-{a['bent']}" if a["bent"] else ""))
                cikti.add((yol, a["kaynak"], atif))
    return frozenset(cikti)


def _sade(metin: str) -> str:
    """Boşluk, tırnak ve satır sonunda bölünen Resmî Gazete numarası karşılaştırmaya girmez."""
    metin = re.sub(r"[“”\"'’‘]", "", metin.replace("­", ""))
    metin = re.sub(r"(?<=[\w])-\s*\n\s*(?=[\w])", "-", metin)
    return re.sub(r"\s+", " ", metin).strip()


def _hukum(dosya: str, atif: str) -> str:
    """Atfın gösterdiği parça: maddenin, varsa fıkranın ya da bendin metni."""
    m = re.fullmatch(r"(\d+)(?:/(\d+))?(?:-([a-zçğıöşü]{1,2}))?", atif)
    assert m, f"okunamayan atıf: {atif}"
    fikra = int(m[2]) if m[2] else None
    duzey, ileti = MA.sina(dosya, m[1], fikra, m[3])
    assert duzey == "TAMAM", f"{dosya} md.{atif}: {ileti}"
    parca = MA.yukle(dosya).maddeler[m[1]]
    if fikra:
        parca = MA.yukle(dosya).fikralar(m[1]).get(fikra, parca)
    return _sade(MA.bent_parcasi(parca, m[3]) if m[3] else parca)


# ----------------------------------------------------------------- 1. var mı

def test_depoda_hatali_atif_yok() -> None:
    hatalar = [f"{yol}: {MA.kisa(b)}" for yol, b in _bulgular() if b["duzey"] == "HATA"]
    assert not hatalar, "\n".join(hatalar)


def test_adi_yazilmamis_atif_yok() -> None:
    """Hangi mevzuat olduğu belli olmayan "md.58/2" denetlenemez; OKY mi ÖDY mi yazılır.

    CHANGELOG tarihî kayıttır: eski yanlışı ("md.5/1-ğ yazıyordu") anlatır, yeniden
    yazılmaz; orada yalnız HATA aranır.
    """
    adsiz = [f"{yol}: md.{b['atif']} — {b['baglam'][-160:]}"
             for yol, b in _bulgular() if b["duzey"] == "ADSIZ" and yol != "CHANGELOG.md"]
    assert not adsiz, "\n".join(adsiz)


@pytest.mark.parametrize(("metin", "beklenen"), [
    ("OKY md.999", ["999"]),                      # madde yok
    ("OKY md.58/9", ["58/9"]),                    # fıkra yok
    ("OKY md.58/2-z", ["58/2-z"]),                # bent yok
    ("ÖDY md.5/1-b", ["5/1-b"]),                  # 14.11.2026'da mülga
    ("Karar md.12/2-d", ["12/2-d"]),
    ("8. Dönem Toplu Sözleşme, eğitim hizmet kolu md.4/3", ["4/3"]),
    ("OKY md.58/2-d", []),
    ("ÖDY md.5/1-k", []),
])
def test_denetci_kasitli_hatayi_yakalar(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                        metin: str, beklenen: list[str]) -> None:
    """Kilidin kendisi sınanır: yanlış atıf HATA verir, doğru atıf vermez."""
    # Denetçi belge yolunu depo köküne göre yazar; Windows'ta geçici klasör başka
    # sürücüdeyse (GitHub koşucusu: depo D:, geçici C:) göreli yol hesaplanamaz.
    monkeypatch.setattr(MA, "PROJE", str(tmp_path))
    belge = tmp_path / "deneme.md"
    belge.write_text(f"Dayanak: {metin} uyarınca.\n", encoding="utf-8")
    assert [b["atif"] for b in MA.denetle(str(belge))["bulgu"] if b["duzey"] == "HATA"] == beklenen


# --------------------------------------------------------- 2. doğru hüküm mü

def test_gorunen_her_atif_dayanak_tablosunda() -> None:
    """Yeni bir atıf, hükümden alıntısı DAYANAKLAR'a yazılmadan kullanıcıya gösterilemez."""
    eksik = sorted((yol, str(k), a) for yol, k, a in _gorunen_atiflar()
                   if (k, a) not in MP.DAYANAKLAR)
    assert not eksik, "\n".join(map(str, eksik))


def test_dayanak_tablosunda_olu_satir_yok() -> None:
    kullanilan = {(k, a) for _, k, a in _gorunen_atiflar()}
    assert set(MP.DAYANAKLAR) - kullanilan == set()


@pytest.mark.parametrize("anahtar", sorted(MP.DAYANAKLAR), ids=lambda a: f"{a[0][:12]}-{a[1]}")
def test_alinti_gosterilen_hukumde_birebir_gecer(anahtar: tuple[str, str]) -> None:
    hukum = _hukum(*anahtar)
    assert MP.DAYANAKLAR[anahtar]
    assert [a for a in MP.DAYANAKLAR[anahtar] if _sade(a) not in hukum] == []


def test_kaymis_bent_yakalanir() -> None:
    """Olumsuz senaryo: ÖDY md.5/1-ğ VARDIR ama dinleme ve konuşma hükmü ı bendindedir."""
    alinti = _sade(MP.DAYANAKLAR[(MP.ODY, "5/1-ı")][0])
    assert alinti in _hukum(MP.ODY, "5/1-ı")
    assert alinti not in _hukum(MP.ODY, "5/1-ğ")


def test_iki_donem_toplu_sozlesme_hukmu_ayni() -> None:
    """Ekran ve evrak "7. ve 8. Dönem … md.4, md.17" diye ikisini birlikte anar."""
    for madde in ("4", "17"):
        assert _hukum(MP.TS7, madde) == _hukum(MP.TS8, madde)


# ----------------------------------------------------------- 3. sayı tutuyor mu

@pytest.mark.parametrize("satir", MP.KURAL_SAYILARI, ids=lambda s: s[1])
def test_kural_sayisinin_alintisi_kodda_ve_hukumde(satir: tuple) -> None:
    modul, ad, deger, dosya, atif, alinti = satir
    assert getattr(importlib.import_module(modul), ad) == deger
    kaynak = (KOK / (modul.replace(".", "/") + ".py")).read_text(encoding="utf-8")
    assert _sade(alinti) in _sade(re.sub(r"\n\s*#\s*", " ", kaynak)), "alıntı sabitin yanında yok"
    assert _sade(alinti) in _hukum(dosya, atif), "alıntı hükümde yok"


def test_sinir_askisi_araligi_toplu_sozlesmenin_uygulama_araligidir() -> None:
    from cekirdek.kurallar import SINIR_ASKILARI
    assert len(SINIR_ASKILARI) == 2
    for aski, dosya in zip(SINIR_ASKILARI, (MP.TS7, MP.TS8), strict=True):
        kunye = MA.yukle(dosya).kunye
        assert f"{aski.baslangic:%d.%m.%Y} - {aski.bitis:%d.%m.%Y}" in kunye
        assert _rg(kunye, "resmi-gazete") in aski.dayanak


# ------------------------------------------------------------- 4. künye güncel mi

def _rg(kunye: str, alan: str) -> str:
    """Künyedeki "03.07.2026 / 33299" → "03.07.2026/33299"."""
    m = re.search(rf"^{alan}:.*?(\d\d\.\d\d\.\d{{4}}) / (\d{{5}})", kunye, re.M)
    assert m, alan
    return f"{m[1]}/{m[2]}"


def test_yardim_metnindeki_resmi_gazete_bilgisi_kunyeyle_ayni() -> None:
    from arayuz import yardim_metni
    metin = " ".join(_dizgeler(Path(yardim_metni.__file__).read_text(encoding="utf-8")))
    oky, ody = MA.yukle(MP.OKY).kunye, MA.yukle(MP.ODY).kunye
    ody_son = re.search(r"son değişiklik: ([\d.]+) / (\d+)", ody)
    assert ody_son
    assert (f"(RG {_rg(oky, 'resmi-gazete')}; son değişiklik RG "
            f"{_rg(oky, 'son-degisiklik-rg')})") in metin
    assert (f"(RG {_rg(ody, 'resmi-gazete')}; son değişiklik RG "
            f"{ody_son[1]}/{ody_son[2]})") in metin
    for dosya in (MP.RYY, MP.TS7, MP.TS8):
        assert f"RG {_rg(MA.yukle(dosya).kunye, 'resmi-gazete')}" in metin


# ------------------------------------------------------------------ açık depo

def test_mevzuat_klasorunde_korpus_notu_yok() -> None:
    """Depo herkese açıktır: kanonik nüshanın kurum içi notları ('>' satırları) alınmaz."""
    for yol in Path(KT.MEVZUAT).glob("*.md"):
        notlar = [s for s in yol.read_text(encoding="utf-8").splitlines() if s.startswith(">")]
        assert not notlar, f"{yol.name}: {notlar[:2]}"
