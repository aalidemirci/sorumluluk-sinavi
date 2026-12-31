# -*- coding: utf-8 -*-
"""
MERKEZÎ ATIF DENETÇİSİ — belgelerdeki mevzuat atıflarını mevzuat/ korpusuna karşı sınar (30.12.2026).

Neden: her motor kendi `atif_kilidi()` işlevini taşıyordu; kilidi olmayan motorlar ve elle düzeltilen Word nüshaları
hiç denetlenmiyordu. Bu araç motora değil ÇIKAN BELGEYE bakar; motor da kullanıcı düzeltmesi de aynı süzgeçten geçer.

  py -3.11 arac/mevzuat_atif.py <belge ya da klasör> …     belirtilenler
  py -3.11 arac/mevzuat_atif.py --hepsi                    bütün iş klasörleri (~10 sn)
  py -3.11 arac/mevzuat_atif.py --degisen                  git'te değişmiş/yeni belgeler
  py -3.11 arac/mevzuat_atif.py --hazirlanan               commit'e hazırlananlar (kanca bunu çağırır)
  py -3.11 arac/mevzuat_atif.py --dokum <belge>            her atfı hükmün METNİYLE yan yana döker (imza öncesi okunur)
      --json <dosya>   bulguları yazar     --uyari   uyarıları ve adsız atıfları da listeler

Motor içinden:  import mevzuat_atif as MA;  MA.kilit([cikti_yolu, …])   → hata varsa SystemExit

HATA  (üretim/commit durur): madde, fıkra ya da bent korpusta yok · hüküm mülga · mevzuat yürürlükte değil
UYARI (durdurmaz)          : kaynağı belirsiz ("Yön. md. 5") · mevzuat korpusta yok · kısmi dosyada madde alınmamış
ADSIZ (durdurmaz)          : "md. 21/4-b" — mevzuat adı yazılmamış; belgede anılan mevzuatlardan birinde karşılığı var

Aracın göremediği tek hata: madde VAR ama cümle başka maddeyi anlatıyor. Onun denetimi `--dokum` çıktısını okumaktır.

Kısaltmaların tek kaynağı `mevzuat_kutugu.py`. Yeni kısaltma önce oraya yazılır. Çıkış kodu: hata varsa 1.
"""
from __future__ import annotations

import atexit
import collections
import concurrent.futures as cf
import functools
import html
import json
import os
import re
import subprocess
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mevzuat_kutugu as KT  # noqa: E402

PROJE = KT.PROJE
ATLA = {".git", ".claude", "_eski_surumler", "_kaynak", "node_modules", "__pycache__"} | KT.ATLA
BENT = "a-zçğıöşü"
BT = "(?:" + "|".join(x * 2 for x in "abcçdefgğhıijklmnoöprsştuüvyz") + "|[%s])" % BENT      # bent: "a" … "z", sonra "aa", "bb"


# ————————————————————————————————————————————————————————————————— belge metni
def kod_metni(t: str) -> list[str]:
    """Kod ve düz metin: satırlara bölünmüş dizge, yorum ve paragraf birleştirilir ("… Yönetmeliği " ⏎ "md. 36" tek atıftır)."""
    t = t.replace("\r\n", "\n").replace("\xa0", " ").replace("‑", "-")
    t = re.sub(r"""(["'`])\s*\+?\s*\n\s*\+?\s*[rfbuRFBU]{0,2}\1""", "", t)                     # yan yana dizgeler
    t = re.sub(r"\n[ \t]*(?:#(?![#!])|//+|\*(?![*/ ]*\*))[: ]*(?=\S)(?![-•*|]|\d+[.)] )", " ", t)   # süren yorum satırı
    t = re.sub(r"(?<=[\w,;)’'])\n[ \t]*(?=[a-zçğıöşü(\d])(?!\d+[.)] )", " ", t)                    # bölünmüş cümle
    t = re.sub(r"(?<=[\wçğıöşü])\n[ \t]*(?=(?:(?:[A-ZÇĞİÖŞÜ][\w'’-]*|ve|ile|için)(?:[ \t]+|[ \t]*\n[ \t]*)){0,8}(?:Yönetmeli|Yönerge|Kanun|Tebliğ|Usul ve Esas))", " ", t)   # bölünmüş mevzuat adı
    t = re.sub(r"</?[A-Za-z][^<>\n]{0,200}>", " ", t)
    return [s for s in (re.sub(r"\s+", " ", x.replace("**", "").replace("`", "")).strip() for x in t.split("\n")) if s]


def belge_metni(yol: str) -> list[str]:
    """docx/pptx paragrafları (gövde, tablo, üst/alt bilgi, dipnot, konuşmacı notu); md/txt satırları."""
    if not yol.lower().endswith((".docx", ".pptx")):
        return kod_metni(open(yol, encoding="utf-8", errors="replace").read())
    cikti = []
    with zipfile.ZipFile(yol) as z:
        for n in sorted(z.namelist()):
            if not re.match(r"word/(document|header\d*|footer\d*|footnotes)\.xml$|ppt/(?:slides/slide|notesSlides/notesSlide)\d+\.xml$", n):
                continue
            x = z.read(n).decode("utf-8", "replace")
            x = x.replace("<w:noBreakHyphen/>", "<w:t>-</w:t>")
            x = re.sub(r"<w:(?:tab|br)(?: [^>]*)?/>", "<w:t> </w:t>", x)
            for par in re.split(r"</(?:w|a):p>", x):
                s = html.unescape("".join(re.findall(r"<(?:w|a):t(?: [^>]*)?>([^<]*)</(?:w|a):t>", par)))
                s = re.sub(r"\s+", " ", s.replace("\xad", "").replace("‑", "-")).strip()
                if s:
                    cikti.append(s)
    return cikti


# ————————————————————————————————————————————————————————————————— korpus dizini
class Mevzuat:
    def __init__(self, dosya: str):
        t = open(os.path.join(KT.MEVZUAT, dosya), encoding="utf-8").read().replace("\r\n", "\n")
        m = re.match(r"---\n(.*?)\n---\n", t, re.S)
        self.dosya, self.kunye = dosya, m[1] if m else ""
        self.yururlukte = not re.search(r"^yururlukte:\s*false", self.kunye, re.M)
        kap = re.search(r"^kapsam:\s*[\"']?([^\n]*)", self.kunye, re.M)
        self.kismi = bool(kap and re.match(r"k[ıi]smi", kap[1].strip(), re.I))
        govde = t[m.end():] if m else t
        # yalnız korpusun kendi notları ('>' satırları) çıkarılır
        govde = "\n".join(s for s in govde.split("\n") if not s.startswith(">"))
        yer = [(x.start(), x[1]) for x in re.finditer(r'<a id="([^"]+)"></a>', govde)]
        self.maddeler = {}
        for i, (b, ad) in enumerate(yer):
            k = re.match(r"(gecici-madde|ek-madde|madde)-(\d+)(?:-([a-z]+))?$", ad)
            if not k:
                continue
            son = next((p for p, a in yer[i + 1:] if re.match(r"(gecici-|ek-)?madde-|bolum-|ek-", a)), len(govde))
            tur = {"madde": "", "ek-madde": "Ek ", "gecici-madde": "Geçici "}[k[1]]
            no = tur + k[2] + ("/" + k[3].upper() if k[3] else "")
            self.maddeler.setdefault(no, re.sub(r"<[^>]+>", "", govde[b:son]).strip())
        # çapası unutulmuş madde de bulunur (korpus kusuru `capasiz`da raporlanır)
        self.capasiz = []
        if self.maddeler:
            duz = re.sub(r"<[^>]+>", "", govde)
            bas = [(x.start(), {"E": "Ek ", "G": "Geçici "}.get((x[1] or " ")[0], "") + x[2] + (("/" + x[3]) if x[3] else ""))
                   for x in re.finditer(r"(?m)^[ \t*#]*((?:EK|GEÇİCİ|Ek|Geçici)[ \t]+)?(?:MADDE|Madde)\s+(\d+)\s?(?:/\s?([A-ZÇ]))?\s*\**\s*[-–—:(]", duz)]
            for i, (b, no) in enumerate(bas):
                if no not in self.maddeler:
                    son = bas[i + 1][0] if i + 1 < len(bas) else len(duz)
                    self.maddeler[no] = duz[b:son].strip()
                    self.capasiz.append(no)

    @functools.lru_cache(maxsize=None)
    def fikralar(self, no: str) -> dict[int, str]:
        """Numaralı fıkralar; numara yoksa boş sözlük (o zaman fıkra denetlenemez)."""
        t = self.maddeler[no]
        yer, bekle = [], 1
        for m in re.finditer(r"\(\s?(\d{1,2})\s?\)(?!\s*(?:ve|veya|ila|numaralı|no.lu|nolu)\b)(?=\s|\(|-\s|[A-ZÇĞİÖŞÜ“\"])", t):
            n = int(m[1])
            if bekle < n <= bekle + 2 and re.search(r"(?m)^[ \t]*\(%d\)" % bekle, t[m.end():]):
                continue                           # "(Ek:RG-…)(4)": dipnot numarası; beklenen fıkra ileride duruyor
            if n >= bekle and n <= bekle + 2:      # mülga fıkra numarası atlanmış olabilir
                yer.append((n, m.start()))
                bekle = n + 1
            elif yer and n == yer[-1][0] and mulga(t[yer[-1][1]: m.start()]):
                yer[-1] = (n, m.start())           # mülga fıkranın yerine aynı numarayla eklenen yeni fıkra
        return {n: t[b: yer[i + 1][1] if i + 1 < len(yer) else len(t)] for i, (n, b) in enumerate(yer)}


def mulga(parca: str) -> bool:
    """Parçanın bütünü mülga mı (numara/başlık atlandıktan sonra şerhle başlıyor ve metin kalmıyor)."""
    s = re.sub(r"^\s*(?:(?:GEÇİCİ |EK |Geçici |Ek )?(?:MADDE|Madde)\s+\d+(?:/[A-ZÇ])?\s*[.–—-]*\s*[–—-]*)?\s*(?:\(\d+\))?\s*"
               r"(?:[%s]{1,2}\))?\s*" % BENT, "", parca)
    s = re.sub(r"^\((?:Ek|Değişik)[^)]*\)\s*", "", s)
    m = re.match(r"\(\s*Mülga(?!\s*(?:ibare|cümle|birinci|ikinci|üçüncü|son|bent|fıkra|paragraf))[^)]*\)", s)
    return bool(m and len(re.sub(r"\W", "", s[m.end():].split("\n\n")[0])) < 25)


@functools.lru_cache(maxsize=None)
def yukle(dosya: str) -> Mevzuat:
    return Mevzuat(dosya)


def bent_parcasi(bolum: str, b: str) -> str | None:
    m = re.search(r"(?<![\w(])(?:%s|%s)\s?\)" % (b, "".join({"i": "İ", "ı": "I"}.get(x, x.upper()) for x in b)), bolum)
    if not m:
        return None
    son = re.search(r"(?:\n|\s{2,})[%s]{1,2}\s?\)" % BENT, bolum[m.end():])
    return bolum[m.start(): m.end() + (son.start() if son else len(bolum))]


def sina(dosya: str, no: str, fikra=None, bent=None):
    """Bir atfı sınar. Dönüş: (düzey, ileti) — düzey 'TAMAM' | 'HATA' | 'UYARI'."""
    M = yukle(dosya)
    if not M.maddeler:
        return "UYARI", "korpus dosyasında madde çapası yok"
    if no not in M.maddeler:
        if M.kismi:
            return "UYARI", "korpus dosyası kısmi, madde alınmamış"
        return "HATA", "madde yok (en büyük madde: %d)" % max([int(x) for x in M.maddeler if x.isdigit()] or [0])
    parca = M.maddeler[no]
    if mulga(parca):
        return "HATA", "madde MÜLGA"
    F = M.fikralar(no)
    if fikra is not None:
        if F and fikra not in F:
            return "HATA", "fıkra yok (son fıkra: %d)" % max(F)
        if not F:
            if fikra > 1 and re.search(r"(?:MADDE|Madde)\s+\d+(?:/[A-Z])?\s*[–—-]+\s*\S", parca) and "\n\n" not in parca.strip():
                return "UYARI", "maddede numaralı fıkra yok; fıkra elle denetlenir"
        else:
            parca = F[fikra]
            if mulga(parca):
                return "HATA", "fıkra MÜLGA"
    if bent:
        p = bent_parcasi(parca, bent)
        if p is None:
            yerler = [n for n, x in F.items() if bent_parcasi(x, bent)]
            if fikra is None and yerler:
                return "TAMAM", ""
            return "HATA", "bent yok" + (f" ({bent} bendi şu fıkralarda: {', '.join(map(str, yerler))})" if yerler else "")
        if mulga(p):
            return "HATA", "bent MÜLGA"
    if not M.yururlukte:
        return "HATA", "mevzuat YÜRÜRLÜKTE DEĞİL"
    return "TAMAM", ""


# ————————————————————————————————————————————————————————————————— atıf ayrıştırma
_SIRA = r"(?:'?\s?(?:inci|ıncı|nci|ncı|üncü|uncu|ncü|ncu|[iıuü]nci))"
_SAYI_AD = {a: i for i, a in enumerate(
    "birinci ikinci üçüncü dördüncü beşinci altıncı yedinci sekizinci dokuzuncu onuncu on_birinci on_ikinci "
    "on_üçüncü on_dördüncü on_beşinci on_altıncı on_yedinci on_sekizinci on_dokuzuncu yirminci".split(), 1)}
_FIKRA_AD = r"((?:on )?(?:%s)|\d{1,2}(?:%s|\.))" % ("|".join(k for k in _SAYI_AD if "_" not in k), _SIRA)
_KISA = re.compile(r"(?<!\w)((?:[Gg]eçici |GEÇİCİ |[Ee]k )?)(?:[Mm]d\.|[Mm]adde(?:ler)?|mad\.|MADDE(?=\s*\d{1,3}/))\s*(?=\d)")
_UZUN = re.compile(
    r"(?<![\d/.])((?:[Gg]eçici |[Ee]k )?)(\d{1,3})(?:/([A-ZÇ]))?(?:" + _SIRA + r"|(\.))\s+madde(?:si|nin|sinin|sinde|sine|sini|de|ye)?\b"
    r"(?:\s+" + _FIKRA_AD + r"\s+fıkra(?:sı|sının|sında|sına|nın|yı|ya|da|dan)?\b)?"
    r"(?:\s+\(([%s]{1,2})\)\s+ben[dt])?" % BENT, re.I)
_ITEM = re.compile(r"(\d{1,3})(?!\d)(?:/([A-ZÇ])(?![a-zçğıöşü]))?(?:/(\d{1,2})(?!\d))?(?:\s?-\s?(\d{1,3})(?![\d/.]))?"
                   r"(?:[/-](%s)(?!\w)|-\((%s)\)|(?:(?<=/\d)|(?<=/\d\d))-([A-ZÇĞİÖŞÜ])(?!\w))?" % (BT, BT))
_BENT_DEVAM = re.compile(r"\s*(?:,|ve|-|/)\s*(%s)(?!\w|\)|\.(?!\s*$|\s+[A-ZÇĞİÖŞÜ(]))" % BT)
_CIPLAK = re.compile(r"\((?=(\d{1,3}/\d{1,2}-%s(?!\w)))" % BT)
_KISA_AD_SONRASI = re.compile(r"\s+(?=\d{1,3}/\d{1,2}(?![\d/.]|\s*(?:%%|TL|puan|oran)))(?:(?=\S*-%s(?!\w))|(?!\S*-\w))" % BT)      # "TMY 32/3"
_SONDA_MADDE = re.compile(r"(?<![\d/.-])(?=\d{1,3}/\d{1,2}(?:-%s)?\s+madde(?:si|de|ye)?)" % BT)                            # "Kanunun 5/2-ç maddesi"
_BAGLANTI = re.compile(r"[^\[\]()]{0,40}(?:\([^()]{0,60}\))?[^\[\]()]{0,20}\]\([^)\s]*?([\w.-]+\.md)(?:#[\w-]*)?\)")
_AYRAC = re.compile(r"\s*(?:,|ve|ile|;|·|/)\s*(?:[Mm]d\.\s*)?(?=\d)")


def _bent(m):
    """_ITEM eşleşmesinin bendi; "200/1-Ç" ve "157/7-(a)" yazımları da aynı benttir."""
    return m[5] or m[6] or (m[7] and {"İ": "i", "I": "ı"}.get(m[7], m[7].lower()))


def _fikra_no(s):
    if not s:
        return None
    s = s.lower().strip()
    m = re.match(r"\d+", s)
    return int(m[0]) if m else _SAYI_AD.get(s.replace(" ", "_"))


def _kisa_liste(metin, i):
    """`md.` sonrasındaki listeyi çözer: 36/1-a, b, 37/2, 40-42 … → (madde, fıkra, bent) ve bitiş konumu."""
    cikti, md_var = [], False
    while True:
        m = _ITEM.match(metin, i)
        if not m:
            break
        if re.match(r"\.\d", metin[m.end():]):                       # "madde 4.5": başka numara düzeni
            break
        h = re.match(r"(\d{1,3}/[A-ZÇ])-(\d{1,2})(?:-(%s)(?!\w))?" % BT, metin[i:])
        if h:                                                       # 59/A-2-b
            cikti.append((h[1], int(h[2]), h[3]))
            i += h.end()
            while h[3]:
                b = _BENT_DEVAM.match(metin, i)
                if not b:
                    break
                cikti.append((h[1], int(h[2]), b[1]))
                i = b.end()
            a = _AYRAC.match(metin, i)
            if not a or a[0].strip() in (";", "·", "/"):
                break
            i, md_var = a.end(), "md." in a[0].lower()
            continue
        if cikti and not md_var and cikti[-1][1] is not None and not m[2] and not m[3] and \
                int(m[1]) < int(re.match(r"(?:\D*)(\d+)", cikti[-1][0])[1]) and int(m[1]) <= 25:
            f = int(m[1])                                           # 50/1, 6, 7 ve 126/1,3-5: fıkra sürüyor
            son = int(m[4]) if m[4] and int(m[4]) > f else f
            cikti += [(cikti[-1][0], k, _bent(m), str(k)) for k in range(f, son + 1)]   # 4. öğe: belki de madde
            i = m.end()
            while _bent(m):
                b = _BENT_DEVAM.match(metin, i)
                if not b:
                    break
                cikti.append((cikti[-1][0], cikti[-1][1], b[1]))
                i = b.end()
            a = _AYRAC.match(metin, i)
            if not a or a[0].strip() in (";", "·", "/"):
                break
            i, md_var = a.end(), "md." in a[0].lower()
            continue
        sonrasi = metin[m.end(): m.end() + 14]
        # tarih, saat, sayı, "3 ders saati", "36 ncı" madde numarası değildir
        if cikti and (re.match(r"\s?[.:]\d|\d|\s*(?:%|gün|saat|ders|öğrenci|kişi|yıl|ay\b|sayılı|TL|inci|nci|ncı|ıncı|üncü|uncu|sınıf|[A-ZÇĞİÖŞÜ][a-zçğıöşü])",
                               sonrasi) or int(m[1]) > 700):
            break
        no = m[1] + ("/" + m[2] if m[2] else "")
        fikra = int(m[3]) if m[3] else None
        if m[4] and fikra is None and int(m[4]) > int(m[1]):          # 5-27: madde aralığı
            cikti += [(str(k), None, None) for k in range(int(m[1]), min(int(m[4]), int(m[1]) + 60) + 1)]
        elif m[4] and fikra is not None and int(m[4]) > fikra:        # 5/1-3: fıkra aralığı
            cikti += [(no, k, None) for k in range(fikra, min(int(m[4]), 40) + 1)]
        elif cikti and not md_var and fikra is None and not m[2] and cikti[-1][1] is not None and int(m[1]) <= 40:
            cikti.append((no, None, _bent(m), (cikti[-1][0], int(m[1]))))     # "11/23, 25": madde 25 mi, 11/25 mi — ikisi de sınanır
        else:
            cikti.append((no, fikra, _bent(m)))
        i = m.end()
        if _bent(m):
            while True:
                b = _BENT_DEVAM.match(metin, i)
                if not b:
                    break
                cikti.append((no, fikra, b[1]))
                i = b.end()
        a = _AYRAC.match(metin, i)
        if not a:
            break
        # "md. 5; 2026…" ya da "md. 5 · 12 öğrenci": noktalı virgül/nokta sonrası yalnız fıkralı numara sayılır
        if a[0].strip() in (";", "·", "/") and not re.match(r"\d{1,3}/\d", metin[a.end():]) and "md." not in a[0].lower():
            break
        i, md_var = a.end(), "md." in a[0].lower()
    return [(*x, None)[:4] for x in cikti], i


def atiflar(paragraflar, is_klasoru=""):
    """Belgedeki atıfları üretir: sözlük(kaynak, madde, fikra, bent, baglam, yazim, guven)."""
    yerel = tuple(sorted(KT.yerel_kisaltmalar(paragraflar).items()))
    ilgili = [p for p in paragraflar if _TETIK.search(p) or _CIPLAK.search(p)]
    cozum = [_paragraf(p, is_klasoru, yerel) for p in ilgili]
    anilan = collections.Counter(f for ad, _ in cozum for f in ad if not f.startswith(("?", "#")))
    son = {}                                    # tür → son anılan mevzuat ("aynı Yönetmelik" için)
    for sira, (ad, liste) in enumerate(cozum):
        for a in liste:
            a = dict(a, sira=sira)
            if a["guven"] == "zamir":
                if not a["kaynak"] or sina(a["kaynak"], a["madde"], a["fikra"], a["bent"])[0] != "TAMAM":
                    a["kaynak"] = son.get(a["zamir"])
            a["adaylar"] = [f for f, _ in anilan.most_common()]
            a["yakinlar"] = [f for f in a["paragraf"] if not f.startswith(("?", "#"))]
            yield a
        for f in ad:
            son[KT.tur(f)[:6]] = f


_TETIK = re.compile(r"[Mm]d\.|[Mm]adde|MADDE|Yön|Kanun|KANUN|Tebli|Karar|Esas|OKY|SEY|[A-ZÇĞİÖŞÜ]{2,6}\s+\d{1,3}/\d")
_BOS_ARA = re.compile(r"(?:'?\s?(?:n?[iıuü]n|[iıuü]|e|a|de|da|nde|nda|ye|ya|sı|si|nci|s)\b|geçici|ek|ile|ve|\W)*", re.I)


@functools.lru_cache(maxsize=1)
def _korpus():
    return {f for f in os.listdir(KT.MEVZUAT) if f.endswith(".md")}


@functools.lru_cache(maxsize=60000)
def _paragraf(p, is_klasoru, yerel):
    """Tek paragraf: (anılan mevzuat dosyaları, atıflar). Aynı paragraf çok belgede geçtiğinden önbelleklenir."""
    adlar = KT.adlari_bul(p, is_klasoru, dict(yerel))          # [(başlangıç, bitiş, dosya, yazım)]
    bulunan, cikti = [], []
    for m in _KISA.finditer(p):
        liste, bit = _kisa_liste(p, m.end())
        if liste:
            on = {"g": "Geçici ", "e": "Ek "}.get(m[1][:1].lower(), "")
            bulunan.append((m.start(), bit, [(on + a, b, c, e) for a, b, c, e in liste], "md." if "." in m[0] else "madde"))
    for m in _CIPLAK.finditer(p):                                  # "(12/1-u)": md. bile yazılmamış
        liste, bit = _kisa_liste(p, m.start(1))
        if liste:
            bulunan.append((m.start(1), bit, liste, "md."))
    for m in _UZUN.finditer(p):
        on = {"g": "Geçici ", "e": "Ek "}.get(m[1][:1].lower(), "")
        # "3. maddesi" gündem ya da karar maddesi de olabilir: yalnız hemen önünde mevzuat adı varsa atıftır
        bulunan.append((m.start(), m.end(), [(on + m[2] + ("/" + m[3] if m[3] else ""), _fikra_no(m[5]), m[6], None)], "madde" if m[4] else "uzun"))
    ek = [(m.start(), m.start(), "madde") for m in _SONDA_MADDE.finditer(p)]
    ek += [(a[1], m.end(), "md.") for a in adlar if not a[2].startswith("#") for m in [_KISA_AD_SONRASI.match(p, a[1])] if m]
    for bas, sayi, bicim in ek:
        liste, bit = _kisa_liste(p, sayi)
        if liste and not any(b[0] < bit and sayi < b[1] for b in bulunan):
            bulunan.append((sayi, bit, liste, bicim))
    bulunan.sort()
    onceki_bit, onceki_kaynak = 0, None
    for bas, bit, liste, bicim in bulunan:
        kaynak, yazim, guven, zamir = None, "", "yok", None
        aday = [a for a in adlar if a[1] <= bas and a[0] >= onceki_bit - 1]
        if aday:
            a = aday[-1]
            sade = re.sub(r"\([^)]*\)", "", p[a[1]: bas])
            if re.search(r"\b[Ee][Kk][ -]*(?:\d|[IVX])", sade):    # "… Ek-1 md. 38": ek maddesi, gövde maddesi değil
                kaynak, yazim, guven = "#ek", a[3], "kesin"
            elif _BOS_ARA.fullmatch(sade) and not re.search(r"[;·]", sade):
                kaynak, yazim, guven = a[2], a[3], "kesin"
            elif bicim == "uzun" and len(sade) < 60 and not re.search(r"[;·]|\.\s", sade):
                kaynak, yazim, guven = a[2], a[3], "kesin"
        if guven == "yok":
            ara = p[onceki_bit: bas]
            z = re.search(r"(?:[Aa]ynı |[Bb]u |[Ss]öz konusu |[Aa]nılan )?(Yönetmeli[kğ]|Yönerge|Kanun|Tebliğ|Usul ve Esas)\w*[^.;·()\w]*$", ara)
            if onceki_kaynak is not None and (re.fullmatch(r"[\s,ve]*", ara) or bicim == "uzun" and re.fullmatch(
                    r"[\s,;]*(?:ve|ile|yla|[%s]*)?\s*" % BENT, ara) and len(ara) < 14):
                kaynak, yazim, guven = onceki_kaynak, "(önceki kaynak)", "zincir"
            elif (b := _BAGLANTI.match(p, bit)) and b[1] in _korpus():    # [md. 9/2](mevzuat/….md#madde-9)
                kaynak, yazim, guven = b[1], "(bağlantı)", "kesin"
            elif z:
                yazim, guven, zamir = z[0].strip(), "zamir", z[1][:6]
                kaynak = next((a[2] for a in reversed(adlar) if a[1] <= bas and a[2][0] not in "?#" and KT.tur(a[2])[:6] == zamir), None)     # aynı paragrafta anılan
            elif onceki_kaynak and onceki_kaynak[0] not in "?#" and re.fullmatch(r"\s*(?:\([^()]{0,150}\))?[\s,;·]*(?:ve\s+)?", ara):
                kaynak, yazim, guven = onceki_kaynak, "(önceki kaynak)", "olasi"            # "OKY md. 36/1 (…) · md. 40/2": tutuyorsa odur
            else:
                s = re.search(r"(\S+(?: \S+){0,3})\s*$", ara)
                yazim = s[1] if s else ""
        if bicim == "madde" and kaynak is None:                    # "her 4 madde", "madde 2" — sınav/anket maddesi
            onceki_bit = bit
            continue
        for no, f, b, belki in liste:
            cikti.append(dict(kaynak=kaynak, madde=no, fikra=f, bent=b, belki=belki, yazim=yazim, guven=guven, zamir=zamir, bicim=bicim,
                              yakin=p[max(0, bas - 45): bit + 70], paragraf=tuple(a[2] for a in adlar),
                              baglam=p[max(0, bas - 150): bit + 150]))
        onceki_bit, onceki_kaynak = bit, kaynak
    return [a[2] for a in adlar], cikti


# ————————————————————————————————————————————————————————————————— çalıştırma
def denetle(yol):
    goreli = os.path.relpath(os.path.abspath(yol), PROJE).replace("\\", "/")
    R = dict(yol=goreli, sayi=0, tamam=0, kaynaksiz=0, bulgu=[])
    try:
        par = belge_metni(yol)
    except Exception as e:  # noqa: BLE001 — bozuk dosya da bulgudur
        R["bulgu"].append(dict(duzey="UYARI", ileti=f"belge okunamadı: {e!r}"[:120], atif="", kaynak=None, baglam=""))
        return R
    gor, grup = set(), collections.defaultdict(dict)
    for a in atiflar(par, goreli.split("/")[0]):
        R["sayi"] += 1
        ad = a["madde"] + (f"/{a['fikra']}" if a["fikra"] else "") + (f"-{a['bent']}" if a["bent"] else "")
        if a["kaynak"] and a["kaynak"].startswith("#"):        # okulun kendi belgesi, sözleşme, kılavuz
            R["sayi"] -= 1
            continue
        if a["guven"] == "olasi" and sina(a["kaynak"], a["madde"], a["fikra"], a["bent"])[0] != "TAMAM":
            a["kaynak"], a["guven"] = None, "yok"
        if not a["kaynak"] and (v := KT.varsayilan(goreli)) and (not a["zamir"] or KT.tur(v)[:6] == a["zamir"]):
            a["kaynak"], a["guven"] = v, "varsayilan"
        if a["belki"] and a["kaynak"] and not a["kaynak"].startswith("?") and \
                sina(a["kaynak"], a["madde"], a["fikra"], a["bent"])[0] != "TAMAM" and sina(
                a["kaynak"], *(a["belki"] if isinstance(a["belki"], tuple) else (a["belki"], None)), a["bent"])[0] == "TAMAM":
            a["madde"], a["fikra"] = a["belki"] if isinstance(a["belki"], tuple) else (a["belki"], None)  # "md. 22/1, 20": 20 fıkra değil, madde
        varsayilan = a["guven"] == "varsayilan"
        gecerli = lambda f: sina(f, a["madde"], a["fikra"], a["bent"])[0] == "TAMAM"  # noqa: E731
        if a["kaynak"] and a["kaynak"].startswith("?"):
            duzey, ileti = "UYARI", "mevzuat bu projenin korpusunda yok: " + a["kaynak"][1:]
        elif a["kaynak"] and (a["guven"] != "zamir" or gecerli(a["kaynak"])):
            duzey, ileti = sina(a["kaynak"], a["madde"], a["fikra"], a["bent"])
            uyan = [f for f in a["adaylar"] if duzey == "HATA" and varsayilan and gecerli(f)]
            if uyan:                                               # varsayılan mevzuat değil, dosyada adı geçen başka mevzuat
                duzey, ileti = "UYARI", "ad yazılmamış; varsayılan mevzuatta yok, karşılığı olabilecek: " + ", ".join(map(KT.kisa_ad, uyan[:4]))
        else:                                                      # "md. 21/4-b", "Yönetmelik md. 5": ad yazılmamış
            ay = [f for f in a["adaylar"] if not a["zamir"] or KT.tur(f)[:6] == a["zamir"]]
            uyan = [f for f in ay if gecerli(f)]
            R["kaynaksiz"] += 1
            if uyan and not a["zamir"] and (a["fikra"] or a["bent"]):
                grup[a["sira"]][ad] = (set(uyan), a["baglam"])
            yakin = [f for f in a["yakinlar"] if not a["zamir"] or f in ay]
            if yakin and uyan and (a["fikra"] or a["bent"]) and not any(f in uyan for f in yakin):
                duzey, ileti = "UYARI", "ad yazılmamış; aynı paragrafta anılan mevzuatta (" + ", ".join(
                    dict.fromkeys(KT.kisa_ad(f) for f in yakin)) + ") böyle bir hüküm yok"
            elif uyan or not ay:
                duzey, ileti = "ADSIZ", "mevzuat adı yazılmamış" + ("" if uyan else ", belgede aday da yok")
            else:
                duzey, ileti = "UYARI", "ad yazılmamış ve belgede anılan hiçbir mevzuatta karşılığı yok"
        if duzey == "HATA" and KT.istisna(goreli, a["kaynak"], a["madde"]):
            duzey, ileti = "TAMAM", "kütükte gerekçeli istisna"
        if duzey == "HATA" and re.search(r"[Mm]ülga|MÜLGA|yürürlükten kal", a["yakin"]):
            duzey, ileti = "TAMAM", "mülga olduğu belgede belirtilmiş"
        if duzey == "TAMAM":
            R["tamam"] += 1
            continue
        anahtar = (duzey, a["kaynak"], ad, ileti)
        if anahtar in gor:
            continue
        gor.add(anahtar)
        R["bulgu"].append(dict(duzey=duzey, kaynak=a["kaynak"], atif=ad, ileti=ileti, yazim=a["yazim"], baglam=a["baglam"]))
    for g in grup.values():                                        # yan yana adsız atıflar tek mevzuata ait olmalı
        say = collections.Counter(f for u, _ in g.values() for f in sorted(u))
        if len(g) < 2 or max(say.values()) == len(g):
            continue
        en, k = say.most_common(1)[0]
        for ad, (u, baglam) in g.items():
            if en not in u and k * 2 >= len(g):
                R["bulgu"].append(dict(duzey="UYARI", kaynak=None, atif=ad, yazim="", baglam=baglam,
                                       ileti=f"ad yazılmamış; paragraftaki öteki atıflar {KT.kisa_ad(en)} ile uyuşuyor, bu uyuşmuyor"))
    return R


def belgeler(koklar):
    for k in koklar:
        if os.path.isfile(k):
            yield k
            continue
        for d, alt, dosya in os.walk(k):
            alt[:] = [x for x in alt if x not in ATLA]
            for f in dosya:
                if f.lower().endswith(KT.UZANTI) and not f.startswith("~$"):
                    yield os.path.join(d, f)


def _kapsamda(goreli):
    """Depo içi yol taranır mı: uzantı, TARA, ATLA; korpusun kendisi taranmaz."""
    korpus = os.path.relpath(KT.MEVZUAT, PROJE).replace("\\", "/") + "/"
    return (goreli.lower().endswith(KT.UZANTI) and (not KT.TARA or goreli.startswith(KT.TARA)) and not goreli.startswith(korpus)
            and not (set(goreli.split("/")) & ATLA) and not any("/" in x and goreli.startswith(x) for x in ATLA)
            and os.path.isfile(os.path.join(PROJE, goreli)))


def _git_belgeleri(hazirlanan):
    arg = ["ls-files", "-c", "-o", "--exclude-standard", "-z"] if hazirlanan is None else ["diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z"] if hazirlanan else \
          ["ls-files", "-m", "-o", "--exclude-standard", "-z"]
    try:
        c = subprocess.run(["git", "-C", PROJE] + arg, capture_output=True, check=True).stdout.decode("utf-8", "replace").split("\0")
    except (OSError, subprocess.CalledProcessError):
        if hazirlanan is not None:
            raise SystemExit("git çalışmadı; değişen belgeler bulunamıyor.") from None
        c = [os.path.relpath(y, PROJE).replace("\\", "/") for y in belgeler([PROJE])]       # git'siz kapsayıcı: dizin yürünür
    for g in filter(None, c):
        if _kapsamda(g):
            yield os.path.join(PROJE, g)


def _korpus_degisikligi():
    """Commit'e hazırlanan mevzuat dosyaları ve bunlardan silinen çapalar (çapa değişmez: belge ve notlar ona bağlıdır)."""
    git = lambda *a: subprocess.run(["git", "-C", PROJE, *a], capture_output=True).stdout.decode("utf-8", "replace")  # noqa: E731
    kor = os.path.relpath(KT.MEVZUAT, PROJE).replace("\\", "/")
    F = [g for g in git("diff", "--cached", "--name-only", "-z", "--", kor).split("\0")
         if re.fullmatch(re.escape(kor) + r"/[^/.][^/]*\.md", g) and not g.endswith("README.md")]
    capa = lambda t: set(re.findall(r'<a id="([^"]+)"></a>', t))  # noqa: E731
    return F, [(g, x) for g in F for x in sorted(capa(git("show", "HEAD:" + g)) - capa(git("show", ":" + g)))]


def calistir(yollar):
    yollar = list(yollar)
    if len(yollar) < 25:
        return [denetle(y) for y in yollar]
    with cf.ProcessPoolExecutor(max_workers=min(6, (os.cpu_count() or 4) - 1 or 1)) as ex:
        return list(ex.map(denetle, yollar, chunksize=30))


def kilit(yollar):
    """Motor sonunda çağrılır: üretilen belgede HATA varsa durdurur. Dönüş: sınanan atıf sayısı."""
    S = calistir(belgeler([yollar] if isinstance(yollar, str) else yollar))
    h = [f"{os.path.basename(r['yol'])}: {kisa(b)}"
         for r in S for b in r["bulgu"] if b["duzey"] == "HATA"]
    if h:
        raise SystemExit("ATIF DENETİMİ BAŞARISIZ:\n  " + "\n  ".join(h))
    return sum(r["sayi"] for r in S)


_IZLENEN = []


def izle(doc):
    """`sal_docx_tablo.dili_turkce_yap()` çağırır: motorun kaydettiği belgeler, motor bitince kendiliğinden sınanır."""
    asil = doc.save

    def save(hedef, *a, **k):
        sonuc = asil(hedef, *a, **k)
        if isinstance(hedef, (str, os.PathLike)):
            _IZLENEN.append(os.path.abspath(hedef))
        return sonuc
    doc.save = save


def _motor_sonu():
    Y = [y for y in dict.fromkeys(_IZLENEN) if os.path.exists(y) and os.path.normcase(y).startswith(os.path.normcase(PROJE))]
    if not Y:
        return
    try:
        S = [denetle(y) for y in Y[:150]]                       # yorumlayıcı kapanırken yeni süreç açılamaz
    except Exception as e:  # noqa: BLE001 — denetçi arızası motoru bozmaz ama sessiz de kalmaz
        print(f"ATIF DENETİMİ YAPILAMADI: {e!r}", file=sys.stderr)
        return
    for r in S:
        for b in r["bulgu"]:
            if b["duzey"] == "HATA":
                print(f"!! HATALI ATIF — {os.path.basename(r['yol'])}: {kisa(b)}", file=sys.stderr)


def kisa(b):
    return f"{KT.kisa_ad(b['kaynak'])} md. {b['atif']} — {b['ileti']}"


atexit.register(_motor_sonu)


def dokum(yol):
    """Her atıf bir kez, yanında hükmün korpustaki metni: 'madde var ama yanlış madde' hatası ancak okuyarak görülür."""
    goreli, gor = os.path.relpath(os.path.abspath(yol), PROJE).replace("\\", "/"), set()
    print("=== " + goreli)
    for a in atiflar(belge_metni(yol), goreli.split("/")[0]):
        k = a["kaynak"]
        if k and k.startswith("#"):
            continue
        ad = a["madde"] + (f"/{a['fikra']}" if a["fikra"] else "") + (f"-{a['bent']}" if a["bent"] else "")
        if (k, ad) in gor:
            continue
        gor.add((k, ad))
        hukum = "(mevzuat adı yazılmamış)" if not k else "(korpusta yok)" if k.startswith("?") else None
        if hukum is None:
            M = yukle(k)
            t = M.maddeler.get(a["madde"], "(madde yok)")
            t = M.fikralar(a["madde"]).get(a["fikra"], t) if a["madde"] in M.maddeler and a["fikra"] else t
            t = (bent_parcasi(t, a["bent"]) or t) if a["bent"] else t
            hukum = re.sub(r"\s+", " ", t)[:320]
        print(f"\n• {KT.kisa_ad(k)} md. {ad}\n  BELGE: …{a['baglam'][-260:]}…\n  HÜKÜM: {hukum}")
    return 0


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8")
    if "--dokum" in argv:
        return max([dokum(y) for y in belgeler([a for a in argv if not a.startswith("--")])] or [2])
    json_yol = argv[argv.index("--json") + 1] if "--json" in argv else None
    dis = [a for a in argv if not a.startswith("--") and a != json_yol]
    if "--hepsi" in argv:
        Y = belgeler([os.path.join(PROJE, d) for d in sorted(os.listdir(PROJE)) if d.startswith(KT.TARA)]) \
            if KT.UZANTI == (".docx", ".pptx") else dict.fromkeys(_git_belgeleri(None))
    elif "--degisen" in argv or "--hazirlanan" in argv:
        Y = _git_belgeleri("--hazirlanan" in argv)
    elif dis:
        Y = belgeler(dis)
    else:
        print(__doc__)
        return 2
    S = calistir(Y)
    if json_yol:
        json.dump(S, open(json_yol, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    goster = {"HATA"} | ({"UYARI"} if "--uyari" in argv else set())
    say = collections.Counter(b["duzey"] for r in S for b in r["bulgu"])
    grup = collections.defaultdict(list)
    for r in S:
        for b in r["bulgu"]:
            if b["duzey"] in goster:
                grup[(b["duzey"], b["kaynak"] or "", b["atif"], b["ileti"])].append((r["yol"], b["baglam"]))
    for (d, k, a, i), v in sorted(grup.items(), key=lambda x: (x[0][0], -len(x[1]))):
        print(f"[{d}] {KT.kisa_ad(k)} md. {a} — {i}  ({len(v)} belge)")
        print(f"       {v[0][0]}\n       “{v[0][1][:230]}”")
    print(f"\n{len(S)} belge · {sum(r['sayi'] for r in S)} atıf · {sum(r['tamam'] for r in S)} doğrulandı · "
          + " · ".join(f"{say[x]} {x}" for x in ("HATA", "UYARI"))
          + f" · {sum(r['kaynaksiz'] for r in S)} atıfta mevzuat adı yazılmamış")
    if "--hazirlanan" in argv:
        degisen, silinen = _korpus_degisikligi()
        for g, x in silinen:
            print(f"[HATA] {g}: `{x}` çapası silinmiş — çapa değişmez (.claude/rules/mevzuat-bicimi.md)")
        if degisen:                                             # mevzuat değişti: eski belgeler geriye dönük taranır, commit durmaz
            print(f"\nKorpusta {len(degisen)} dosya değişti; bütün belgeler taranıyor:")
            main(["--hepsi"])
        if silinen or say["HATA"]:
            print("\nCOMMIT DURDU: atfı düzeltin. Bilerek anılan mülga madde ise mevzuat_kutugu.ISTISNA'ya gerekçesiyle yazın.")
            return 1
    return 1 if say["HATA"] else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
