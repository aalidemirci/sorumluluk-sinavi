# -*- coding: utf-8 -*-
"""
EŞİTLEYİCİ — bu projedeki mevzuat metinleri ve denetçi çekirdeği kanonik nüshayla aynı mı (30.12.2026).

Kanonik kaynak TEKTİR: yan klasördeki `evrakmotoru` deposu (`mevzuat/*.md` ve `arac/` çekirdeği). Projedeki kopya elle
düzeltilmez; hata kanonikte düzeltilir, buraya yeniden alınır. Kanonik depo bu bilgisayarda yoksa denetim atlanır (çıkış 0).

  python mevzuat_esitle.py            yalnız raporlar (fark varsa çıkış 1)
  python mevzuat_esitle.py --yaz      farklı dosyaları kanonikten alır (sonra `git diff` okunur, testler koşulur)
  python mevzuat_esitle.py --al <ad>  korpusa yeni mevzuat ekler (ör. --al 6698-kvkk.md)
"""
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mevzuat_proje as MP  # noqa: E402

BURASI = os.path.dirname(os.path.abspath(__file__))
KOK = os.path.abspath(MP.KOK)
CEKIRDEK = ("mevzuat_atif.py", "mevzuat_kutugu.py", "mevzuat_esitle.py", "mevzuat_adlari.json")


def kanonik():
    """Depo başka bir çalışma ağacında (worktree) da olabilir: üst klasörlerde `evrakmotoru` aranır."""
    adaylar = [getattr(MP, "KANONIK", ""), os.environ.get("EVRAKMOTORU", "")]
    d = KOK
    while os.path.dirname(d) != d:
        d = os.path.dirname(d)
        adaylar.append(os.path.join(d, "evrakmotoru"))
    adaylar.append(os.path.join(os.path.expanduser("~"), ".claude", "apps", "evrakmotoru"))
    return next((a for a in adaylar if a and os.path.isfile(os.path.join(a, "arac", "mevzuat_atif.py"))), None)


def oku(yol):
    with open(yol, "rb") as f:
        return f.read().replace(b"\r\n", b"\n")


def hukum(yol):
    """Yalnız hüküm metni: künye, korpus notu ('>'), çapa ve boşluk farkı sayılmaz."""
    t = re.sub(r"\A---\n.*?\n---\n", "", oku(yol).decode("utf-8"), flags=re.S)
    return re.sub(r"\s+", "", re.sub(r"(?m)^>.*$|<a id=[^>]*></a>", "", t))


def yerel_durumu(asil, kopya):
    if not os.path.exists(asil):
        return ""
    return "  (kanonikte de var, hüküm metni aynı)" if hukum(asil) == hukum(kopya) else "  ⚠ kanonikte de var, hüküm metni FARKLI: farkı okuyun"


def ciftler(k):
    for a in CEKIRDEK:
        yield os.path.join(k, "arac", a), os.path.join(BURASI, a)
    for a in sorted(os.listdir(MP.MEVZUAT)):
        if a.endswith(".md") and not a.startswith(".") and a.upper() not in ("README.MD", "BENIOKU.MD"):
            yield os.path.join(k, "mevzuat", a), os.path.join(MP.MEVZUAT, a)


def main(argv):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    k = kanonik()
    if not k:
        print("Kanonik depo (evrakmotoru) bulunamadı; eşitlik denetimi atlandı.")
        return 0
    if os.path.normcase(os.path.abspath(k)) == os.path.normcase(KOK):
        print("Burası kanonik deponun kendisi.")
        return 0
    if "--al" in argv:
        for a in argv[argv.index("--al") + 1:]:
            shutil.copyfile(os.path.join(k, "mevzuat", os.path.basename(a)), os.path.join(MP.MEVZUAT, os.path.basename(a)))
            print("alındı:", a)
        return 0
    fark = karsiliksiz = 0
    for asil, kopya in ciftler(k):
        ad = os.path.basename(kopya)
        if ad in getattr(MP, "YEREL", {}):                     # kanonikte bulunmayan mevzuat: gerekçesi mevzuat_proje.YEREL'de
            print(f"YEREL          {ad} — {MP.YEREL[ad]}" + yerel_durumu(asil, kopya))
        elif not os.path.exists(asil):
            karsiliksiz += 1
            print(f"KARŞILIĞI YOK  {ad} — kanonikte bu adla dosya yok (kısmi/eski adlı kopya: tam metinle değiştirilir)")
        elif not os.path.exists(kopya) or oku(asil) != oku(kopya):
            fark += 1
            if "--yaz" in argv:
                shutil.copyfile(asil, kopya)
            print(("GÜNCELLENDİ    " if "--yaz" in argv else "FARKLI         ") + ad)
    print(f"{fark} farklı, {karsiliksiz} karşılıksız dosya")
    return 1 if karsiliksiz or (fark and "--yaz" not in argv) else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
