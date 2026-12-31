-- Tatil gününün türü: resmî tatil mi, idari izin mi (sürüm 10)
--
-- 2429 sayılı Kanun md.2, (D) bendi: bu Kanunda sayılan tatiller "Cuma günü akşamı sona
-- erdiğinde müteakip Cumartesi gününün tamamı tatil yapılır". İdari izin bu
-- Kanunda sayılmaz, cumartesiyi kapatmaz. Tür açıklama metninden tahmin
-- edilmez, kullanıcı seçer; tahmin yalnız burada, eski kayıtlar için bir kez
-- yapılır. Açıklamasında "idari" geçmeyen eski kayıt resmî tatil sayılır:
-- yanlışsa en kötü sonuç bir cumartesinin boş kalmasıdır, tersi tatil gününe
-- sınav koyardı. Türü listede görünür, yanlış kayıt silinip yeniden eklenir.
-- LIKE yalnız ASCII harflerde büyük/küçük ayırmaz; "İ" bu yüzden ayrı aranır.

ALTER TABLE tatil_gunu ADD COLUMN idari_izin_mi INTEGER NOT NULL DEFAULT 0;
UPDATE tatil_gunu SET idari_izin_mi = 1
 WHERE aciklama LIKE '%idari%' OR aciklama LIKE '%İdari%' OR aciklama LIKE '%İDARİ%';

DROP VIEW v_tatil_gunu;
CREATE VIEW v_tatil_gunu AS SELECT * FROM tatil_gunu WHERE silindi_mi = 0;
