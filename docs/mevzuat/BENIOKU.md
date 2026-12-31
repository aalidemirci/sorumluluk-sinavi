# Mevzuat metinleri

Programın dayandığı hükümlerin metinleri. Atıf ezberden yazılmaz, buradan okunur.
Denetçi (`araclar/mevzuat/`) depodaki her atfı bu metinlere karşı sınar.

| Dosya | Kısaltma | Kaynak |
|---|---|---|
| `ortaogretim-kurumlari-yonetmeligi.md` | OKY | kanonik kopya, korpus notları çıkarıldı |
| `meb-olcme-ve-degerlendirme-yonetmeligi.md` | ÖDY | kanonik kopya, korpus notları çıkarıldı |
| `meb-yonetici-ve-ogretmenlerinin-ders-ve-ek-ders-saatlerine-iliskin-karar.md` | Karar | kanonik kopya |
| `resmi-yazismalarda-uygulanacak-usul-ve-esaslar-hakkinda-yonetmelik.md` | Resmî Yazışma Yönetmeliği | kanonik kopya |
| `2429-…`, `6698-kvkk.md` | 2429, 6698 sayılı Kanun | kanonik kopya |
| `7-donem-…`, `8-donem-…` | Toplu Sözleşme, hizmet kolu | Resmî Gazete ve MEB metni; yalnız md. 4 ve md. 17 |

Kanonik nüsha yan klondaki `evrakmotoru/mevzuat`tadır. Buradaki kopya elle
düzeltilmez; hata kanonikte düzeltilir. OKY ve ÖDY yenilenince `>` ile başlayan
notlar silinir, çünkü depo herkese açıktır (test bunu denetler).

## Komutlar

```powershell
.venv\Scripts\python araclar\mevzuat\mevzuat_atif.py --hepsi --uyari
```

```powershell
.venv\Scripts\python araclar\mevzuat\mevzuat_atif.py --dokum arayuz\yardim_metni.py
```

```powershell
.venv\Scripts\python araclar\mevzuat\mevzuat_esitle.py
```

İlki depodaki bütün atıfları sınar, ikincisi bir dosyadaki her atfı hükmün
metniyle yan yana döker, üçüncüsü kopyaların kanonikle aynı olup olmadığını söyler.

## Yeni atıf yazarken

1. Mevzuatın adı ya da kısaltması atfın hemen önüne yazılır: `OKY md.58/2-d`.
2. Hükmün birebir alıntısı `araclar/mevzuat/mevzuat_proje.py` → `DAYANAKLAR`a eklenir.
3. Hüküm sayı taşıyorsa (süre, sınır) alıntı kodda sabitin yanına ve
   `KURAL_SAYILARI`na da yazılır.
4. `pytest testler/test_mevzuat_atiflari.py` koşulur.

Denetçi maddenin var olduğunu sınar, doğru madde olduğunu sınamaz; onu alıntı
tablosu ve `--dokum` çıktısını okumak sağlar.
