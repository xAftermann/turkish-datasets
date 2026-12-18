# Discord: Ticket Akışı

Katkı, onay ve dosya teslimi sadece **ticket** üzerinden olur. Kanalda serbest mesajla onay kabul edilmez.
Sözleşme avukat tarafından incelenmeden ve hak sahibinin tam adı yazılmadan açma.

## Ticket paneli mesajı (sabit mesaj)

```
**Veriseti katkısı**
Türkçe veriseti hazırlıyoruz. Katkı yapmak için aşağıdaki butondan ticket aç.
Ticket'ta sözleşmeyi onaylayıp dosyanı yüklersin, gerisini biz hallederiz.

Önce şunlara bak:
Sözleşme: <link>
Format ve kurallar: <link>
```

## Ticket açılış formu (kullanıcıdan istenenler)

```
Kullanıcı adın:
Anonim kalmak ister misin? (evet/hayır)
Sözleşmeyi okudum ve kabul ediyorum (v0.1): evet
Yazdıklarım bana ait, kopya veya yapay zekâ çıktısı değil: evet
Dosya: .jsonl olarak ticket'a yükle
```

## Yetkili yanıtı (kabul)

```
Onayın kaydedildi. Dosyana bakıp döneceğiz.
```

## Yetkili yanıtı (red)

```
Bu sefer alamadık: <neden>
Düzeltip aynı ticket'a tekrar yükleyebilirsin.
```

## Kayıt

- Ticket kapanınca transkripti kaydet (ticket botunun transcript özelliği).
- `acceptances.csv` dosyasına satır ekle (dosya GİZLİ kalır, yayınlanmaz):

```
handle,discord_id,date,agreement_version,anonymous,ticket_id
```

---

Prepared by xafterman · woldan · xaeonn · wno91x
Community: https://discord.gg/6dAdB9UCun
