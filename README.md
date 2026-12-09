# Oylik Hisob

Xodimlar davomati, avans va oylik hisob-kitobi uchun mobil veb-ilova (Firebase Firestore).

## Imkoniyatlar
- Xodimlar (kunlik / oylik / **ishbay**), umumiy statistika
- Ishbay xodim: har bir bajarilgan ish (nomi, narxi, soni) alohida kiritiladi; oylik = ishlar yig'indisi − avans
- Keldi-ketdi: to'liq / yarim / kelmadi, "hammasini keldi qilish", kunlarni ‹ › bilan almashtirish
- Avans, pul qaytarish, oylik yopish (avans oshib ketsa qarz keyingi davrga o'tadi)
- Tarix: filtr, jami summalar, Excel (CSV) ga yuklab olish
- Xodim kalendari: yopilgan davrlar, oylik statistika
- Offline rejim (internet qaytganda avtomatik sinxronlanadi)

## ⚠️ Xavfsizlik (muhim)
Hozir bazaga **login talab qilinmaydi** — `script.js` dagi Firebase kalitini bilgan
har kim ma'lumotlarni o'qishi va o'chirishi mumkin. `1234` paroli faqat tasodifiy
o'chirishdan himoya qiladi, chunki u brauzer kodida ochiq turadi.

Tavsiya: Firebase Console → Authentication'da Email/Google login yoqing va
Firestore Rules'ni quyidagicha o'rnating:

```
rules_version = '2';
service cloud.firestore {
  match /databases/{db}/documents {
    match /appData/{doc} {
      allow read, write: if request.auth != null
        && request.auth.token.email in ['sizning@email.com'];
    }
  }
}
```

## Kunlik zaxira (Telegram)
`.github/workflows/backup.yml` har kuni Toshkent vaqti bilan 07:00 da bazani JSON fayl qilib
Telegram botga yuboradi (`scripts/backup_to_telegram.py`). Zaxira olinmasa, botga ogohlantirish keladi.

**Sozlash** (GitHub → repo → Settings → Secrets and variables → Actions → New repository secret):
- `TELEGRAM_BOT_TOKEN` — @BotFather bergan token
- `TELEGRAM_CHAT_ID` — zaxira yuboriladigan chat ID (botga biror xabar yozib, `https://api.telegram.org/bot<TOKEN>/getUpdates` dan `chat.id` ni oling)

Qo'lda sinash: GitHub → Actions → "Kunlik zaxira (Telegram)" → Run workflow.

Fayl tuzilmasi: `{ backupDate, source, data: { employees, historyList, attendanceRecords, workRecords } }`.
Yangi serverga ko'chirishda `data` ichidagi to'rtta maydon aynan ilova ishlatadigan ma'lumotlar.

Eslatma: bazaga Firebase Auth bilan himoya qo'yilsa, skript (hozir ochiq o'qish ishlatadi)
service account bilan ishlashga o'zgartirilishi kerak.
