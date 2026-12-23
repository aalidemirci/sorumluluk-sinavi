r"""Windows paketlerini üretir: kurulum dosyası, taşınabilir zip ve özetleri.

0.8.5'e kadar bu adımlar geliştiricinin bilgisayarında elle yapılıyordu: iki
derleme komutu, elle hazırlanan zip ve özet dosyası. Dosya adları programın
güncelleme denetiminin sözleşmesi olduğundan (karar 0015) elle yazılan tek
harf hatası, kurulu programların yeni sürümü bulup indirememesi demekti.
Adlar artık burada ``SURUM``'dan üretilir; aynı betik hem GitHub Actions'ta
(``.github/workflows/windows-paketi.yml``) hem Windows makinede çalışır.

PyInstaller ve Inno Setup çapraz derleme yapmaz, betik yalnız Windows'ta
çalışır. Kullanım (depo kökünde):

    python -m venv .venv
    .venv\Scripts\pip install -e . pyinstaller
    .venv\Scripts\python yapim\windows_paketi.py

Çıktı ``dist-kurulum/`` altına düşer.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK))

from cekirdek.surum import SURUM  # noqa: E402  (sürüm tek kaynaktan gelir)

UYGULAMA = "SorumlulukSinavi"
KURULUM_ADI = f"{UYGULAMA}-Kurulum-{SURUM}.exe"
TASINABILIR_ADI = f"{UYGULAMA}-Tasinabilir-{SURUM}.zip"
OZET_ADI = f"SHA256SUMS-{SURUM}.txt"

# Biri eksikse program ya açılmaz ya saat dilimini çözemez ya da Qt'nin lisans
# koşulu bozulur (bkz. SorumlulukSinavi.spec). PyInstaller eksik veriyi yalnız
# uyarı olarak yazar; paket okula gitmeden burada durulur.
ZORUNLU_DOSYALAR = (
    f"{UYGULAMA}.exe",
    "_internal/veri/gocler/001_temel_sema.sql",
    "_internal/tzdata/zoneinfo/Europe/Istanbul",
    "_internal/LICENSES/LGPL-3.0-only.txt",
    "_internal/PySide6/plugins/platforms/qwindows.dll",
)


def eksik_dosyalar(dist: Path) -> list[str]:
    """Pakette bulunması gereken ama bulunmayan dosyalar."""
    return [ad for ad in ZORUNLU_DOSYALAR if not (dist / ad).is_file()]


def pyinstaller_calistir() -> Path:
    subprocess.run(
        [sys.executable, "-m", "PyInstaller", f"{UYGULAMA}.spec", "--noconfirm"],
        cwd=KOK, check=True)
    dist = KOK / "dist" / UYGULAMA
    eksik = eksik_dosyalar(dist)
    if eksik:
        raise SystemExit("pakette eksik dosya var: " + ", ".join(eksik))
    return dist


def zip_uret(dist: Path, cikti: Path) -> Path:
    """Taşınabilir paket: tek klasör, lisans metinleri klasörün başında.

    Kurulum dosyası lisansları {app}'e ayrıca kopyalar; taşınabilir kopyada da
    kullanıcı onları _internal içinde aramak zorunda kalmamalıdır.
    """
    hedef = cikti / TASINABILIR_ADI
    with zipfile.ZipFile(hedef, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as arsiv:
        for yol in sorted(dist.rglob("*")):
            if yol.is_file():
                arsiv.write(yol, f"{UYGULAMA}/{yol.relative_to(dist).as_posix()}")
        for yol in (KOK / "LICENSE", KOK / "NOTICE", *sorted((KOK / "LICENSES").glob("*.txt"))):
            arsiv.write(yol, f"{UYGULAMA}/{yol.relative_to(KOK).as_posix()}")
    return hedef


def iscc_bul() -> str:
    """Inno Setup derleyicisi; kullanıcı başına kurulumda PATH'te olmayabilir."""
    adaylar = [shutil.which("iscc")]
    for degisken, klasor in (("LOCALAPPDATA", "Programs"), ("ProgramFiles(x86)", ""),
                             ("ProgramFiles", "")):
        if os.environ.get(degisken):
            adaylar.append(str(Path(os.environ[degisken]) / klasor / "Inno Setup 6" / "ISCC.exe"))
    for aday in adaylar:
        if aday and Path(aday).is_file():
            return aday
    raise SystemExit("Inno Setup 6 bulunamadı (winget install JRSoftware.InnoSetup).")


def kurulum_uret(cikti: Path) -> Path:
    subprocess.run([iscc_bul(), "/Qp", str(KOK / "yapim" / "sorumluluk_sinavi.iss")],
                   cwd=KOK, check=True)
    hedef = cikti / KURULUM_ADI
    if not hedef.is_file():
        raise SystemExit(f"kurulum dosyası beklenen adla çıkmadı: {KURULUM_ADI}")
    return hedef


def ozet_yaz(dosyalar: list[Path], hedef: Path) -> Path:
    """``sha256sum`` biçimi; güncelleme denetimi de bunu okur (veri/guncelleme.py).

    Satır sonu her platformda LF'dir: CRLF'li dosyada ``sha256sum -c`` adın
    sonuna eklenen görünmez karakter yüzünden dosyayı bulamaz.
    """
    satirlar = [f"{hashlib.sha256(d.read_bytes()).hexdigest()} *{d.name}\n" for d in dosyalar]
    hedef.write_text("".join(satirlar), encoding="ascii", newline="\n")
    return hedef


def main() -> int:
    if sys.platform != "win32":
        raise SystemExit("Windows paketi yalnız Windows'ta derlenir.")
    cikti = KOK / "dist-kurulum"
    cikti.mkdir(exist_ok=True)
    dist = pyinstaller_calistir()
    paketler = [kurulum_uret(cikti), zip_uret(dist, cikti)]
    ozet = ozet_yaz(paketler, cikti / OZET_ADI)
    for yol in (*paketler, ozet):
        print(f"{yol.name}: {yol.stat().st_size:,} bayt")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
