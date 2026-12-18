# İnsan kontrolü: nasıl doldurulur

Dosya: `set.csv` (100 kayıt, Excel ya da herhangi bir tablo programıyla açılır, UTF-8).

Her satır için üç sütuna **y** (evet) ya da **n** (hayır) yaz:

| Sütun | y ne demek |
|---|---|
| `correct` | Cevap bilgi ve hesap olarak doğru, talimata uygun |
| `turkish_ok` | Türkçe doğal, yazım ve dil bilgisi hatası yok |
| `no_pii` | Gerçek kişiye ait kişisel veri yok |

- Üç sütunun üçü de `y` ise kayıt geçer. Birinde bile `n` varsa kayıt kalır.
- `notes` sütununa kısa not düşebilirsin, zorunlu değil.
- Emin olmadığın bilgiyi bir kaynaktan kontrol et, tahminle `y` yazma.
- Satır silme, ekleme ya da sıra değiştirme yapma, puanlama bunu reddeder.
- Kontrolü verinin yazarı olan model değil, bir insan yapmalı.

Bitince, boş hücre kalmadığından emin ol ve çalıştır:

```
python tdc.py review-score datasets/synthetic-instruct-tr/reviews/set.csv --meta datasets/synthetic-instruct-tr/meta.json
```

Yüzde 90 ve üzeri geçer. Sonuç `set.result.json` dosyasına yazılır ve `build` bunu ister. Veri dosyalarından biri sonradan değişirse kontrol geçersiz olur, yeni örneklem çıkarmak gerekir: `python tdc.py review-set datasets/synthetic-instruct-tr --n 100`.

Prepared by xafterman · woldan · xaeonn · wno91x
