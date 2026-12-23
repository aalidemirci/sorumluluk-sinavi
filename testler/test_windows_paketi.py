"""Windows paket betiğinin saf parçaları (yapim/windows_paketi.py).

Gerçek derleme GitHub Actions'ta Windows'ta yapılır. Burada güncelleme
denetiminin sözleşmesi olan adlar, özet dosyasının biçimi, taşınabilir
paketin düzeni ve eksik dosyanın yakalanması sınanır.
"""

from __future__ import annotations

import hashlib
import importlib.util
import zipfile
from pathlib import Path

import pytest

from cekirdek.surum import SURUM

KOK = Path(__file__).resolve().parents[1]


def _betik():
    tanim = importlib.util.spec_from_file_location(
        "windows_paketi", KOK / "yapim" / "windows_paketi.py")
    modul = importlib.util.module_from_spec(tanim)
    tanim.loader.exec_module(modul)
    return modul


win = _betik()


def _dist(klasor: Path) -> Path:
    dist = klasor / "SorumlulukSinavi"
    for ad in win.ZORUNLU_DOSYALAR:
        (dist / ad).parent.mkdir(parents=True, exist_ok=True)
        (dist / ad).write_bytes(ad.encode())
    return dist


def test_adlar_guncelleme_denetiminin_bekledigi_gibidir() -> None:
    """Karar 0015: ad değişirse kurulu program yeni sürümü bulur ama indiremez."""
    assert win.KURULUM_ADI == f"SorumlulukSinavi-Kurulum-{SURUM}.exe"
    assert win.OZET_ADI == f"SHA256SUMS-{SURUM}.txt"
    betik = (KOK / "yapim" / "sorumluluk_sinavi.iss").read_text(encoding="utf-8")
    assert "OutputBaseFilename=SorumlulukSinavi-Kurulum-{#Surum}" in betik


def test_ozet_dosyasi_sha256sum_bicimindedir(tmp_path: Path) -> None:
    paket = tmp_path / win.KURULUM_ADI
    paket.write_bytes(b"uydurma paket")
    ozet = win.ozet_yaz([paket], tmp_path / win.OZET_ADI)
    beklenen = f"{hashlib.sha256(b'uydurma paket').hexdigest()} *{win.KURULUM_ADI}\n"
    assert ozet.read_bytes() == beklenen.encode()        # CRLF değil


def test_tasinabilir_paket_tek_klasordur(tmp_path: Path) -> None:
    hedef = win.zip_uret(_dist(tmp_path), tmp_path)
    with zipfile.ZipFile(hedef) as arsiv:
        adlar = arsiv.namelist()
    assert len(adlar) == len(set(adlar))
    assert all(ad.startswith("SorumlulukSinavi/") for ad in adlar)
    for ad in ("SorumlulukSinavi.exe", "LICENSE", "NOTICE", "LICENSES/LGPL-3.0-only.txt"):
        assert f"SorumlulukSinavi/{ad}" in adlar


def test_eksik_dosya_yakalanir(tmp_path: Path) -> None:
    """Olumsuz senaryo: göç dosyası girmeyen paket açılır ama veritabanını kuramaz."""
    dist = _dist(tmp_path)
    assert win.eksik_dosyalar(dist) == []
    (dist / "_internal/veri/gocler/001_temel_sema.sql").unlink()
    assert win.eksik_dosyalar(dist) == ["_internal/veri/gocler/001_temel_sema.sql"]


@pytest.mark.skipif(win.sys.platform == "win32", reason="yalnız Windows dışında")
def test_baska_platformda_derlenmez() -> None:
    with pytest.raises(SystemExit, match="yalnız Windows"):
        win.main()
