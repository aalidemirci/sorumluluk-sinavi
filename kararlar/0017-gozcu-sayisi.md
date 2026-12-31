# 0017 — Çok salonlu sınavda gözcü sayısı salon sayısı + 1'dir

**Durum:** Kabul — 31.12.2026

## Bağlam

OKY md.58/2-a sınavın iki öğretmen "ve bir gözcü öğretmen tarafından"
yapılacağını söyler. OKY md.58/2-b, öğrenci sayısı otuzu aşınca ve/veya birden
fazla salon kullanılınca "her sınav salonu için ayrıca bir gözcü öğretmen daha
görevlendirilir" der. Program salon başına bir gözcü sayıyor, bunu okul kararı
diye etiketliyordu; görevlendirme çizelgesinin dayanak notu ise aynı sayıyı
doğrudan mevzuata bağlıyordu.

## Karar

Kullanıcı kararıyla (31.12.2026) hüküm sözüne göre uygulanır:

- Tek salonda ve en çok otuz öğrencide 1 gözcü.
- Öğrenci otuzu aşarsa ve/veya salon birden çoksa salon sayısı + 1 gözcü.

Salon gözcüleri salonlarıyla yazılır. Fazladan gözcünün salonu boş saklanır,
ekranda ve evrakta "bütün salonlar" diye görünür. Sayıyı planlayıcı da
doğrulayıcı da `cekirdek/kurallar.py::gereken_gozcu_sayisi`ndan alır.

## Gerekçe

"Ayrıca" ve "daha" sözcükleri 2-b'deki gözcüleri 2-a'daki gözcüye ekler.
Elenen seçenek sayıyı olduğu gibi bırakıp evraka "okul kararı" yazmaktı.

Salon başına iki gözcü diye de okunmaz: 2-a gözcüyü salona değil sınava bağlar.

## Sonuçlar

- Çok salonlu her oturum bir öğretmen daha ister; kadrosu dar okulda plan daha
  çok güne yayılabilir ya da görevli yetersizliği bildirilebilir.
- Eski taslakta çok salonlu sınav SP-03 engeli verir; taslak yeniden
  üretilmeden kesinleştirilemez. Ekranda gözcü eklenemez, yalnız değiştirilir.
- Kesinleşmiş eski planda da engel görünür, ama evrak alınır ve müdür onayıyla
  görevli değiştirilir: bu işlem yalnız yeni doğan engele bakar.
- Şema değişmedi. Eski planda salonu hiç yazılmamış gözcülere yer yazılmaz.
- Fazladan gözcülük yıllık 15 görev sayacına girer (Karar md.12/2-a).
