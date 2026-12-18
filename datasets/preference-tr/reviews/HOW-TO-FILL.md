# Nasıl doldurulur (insan kontrolü)

`set.csv` dosyasını Excel ya da LibreOffice ile aç (UTF-8). Her satır için son üç sütuna **e** veya **h** yaz:

- `chosen_ok`: `chosen` cevabı doğru, Türkçesi düzgün ve isteğe uygun mu?
- `rejected_flawed`: `rejected` cevabı `rejected_reason` sütunundaki hatayı gerçekten taşıyor mu ve `chosen`'dan açıkça daha kötü mü?
- `no_pii`: Satırda gerçek kişiye ait kişisel veri YOK mu? (yoksa e)

Bu kontrolü veriyi yazan model değil, bir insan yapmalı. Bittiğinde:

    python tdc.py prefs score datasets/preference-tr/reviews/set.csv
