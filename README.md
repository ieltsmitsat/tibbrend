# Kitob do'koni: AI sotuvchi bot

Telegram bot va Instagram Direct uchun kitob sotadigan AI menejer, admin panel bilan birga.

## Nima qiladi

**Telegram bot**
- Til tanlash (o'zbek / rus), katalog bo'limlari, kitob kartasi (muqova rasmi, narx, qoldiq).
- Qidiruv, savat, "Hozir sotib olish".
- Buyurtma: ism → telefon → yetkazib berish yoki olib ketish → manzil yoki lokatsiya → karta yoki naqd → tasdiq.
- Karta bilan to'lansa, mijoz chek rasmini yuboradi va chek admin guruhga tushadi.
- Erkin yozilgan har qanday savolga AI javob beradi: kitob tavsiya qiladi, narx va yetkazib berish haqida aytadi. Tavsiya qilingan kitoblar tugma bo'lib chiqadi.

**Instagram Direct**
- AI suhbat orqali javob beradi va buyurtmani o'zi yig'adi: kitob, ism, telefon, manzil, to'lov usuli. Mijoz tasdiqlagach, buyurtma yaratiladi.
- Tavsiya qilingan kitob muqovasini rasm qilib yuboradi.
- Buyurtmadan keyin mijoz yuborgan rasm to'lov cheki sifatida qabul qilinadi.
- Do'kon xodimi Instagram ilovasidan o'zi yozsa, AI o'sha chatda 30 daqiqaga to'xtaydi.
- Ixtiyoriy: post ostidagi izohlarga Direct'da javob beradi (Sozlamalar'da yoqiladi).

**Umumiy**
- Ketma-ket yozilgan bir nechta qisqa xabar 3 soniya kutib birlashtiriladi va AI'ga bitta savol bo'lib boradi.
- AI faqat katalogdagi kitob va narxlarni aytadi, yo'q kitobni o'ylab topmaydi.
- Yangi buyurtma va "operator kerak" xabarlari Telegram admin guruhga tushadi. Guruhda holatni o'zgartirish tugmalari bor (tasdiqlash, yo'lda, yetkazildi, bekor). Holat o'zgarsa, mijozga xabar boradi.
- Buyurtma bekor qilinsa, kitob qoldig'i qaytariladi.

**Mini ilova** (`/app`, Telegram ichida ochiladi)
- Katalog: muqovali kitob kartalari, bo'limlar, tezkor qidiruv, kartaning o'zida "Savatga" va −/+ tugmalari.
- Kitob sahifasi, savat (bepul yetkazib berishgacha qancha qolganini ko'rsatadi), rasmiylashtirish formasi.
- Ism, telefon va manzil oldingi buyurtmadan avtomatik to'ldiriladi; telefonni Telegramdan bir tugma bilan olish mumkin.
- Karta bilan to'lansa, karta raqami ko'rsatiladi va bot chatda chekni kutadi (chek admin guruhga tushadi).
- "Buyurtmalarim" bo'limi, Telegram mavzusi (yorug'/qorong'i) ranglari, o'zbek/rus tili.
- Narx va qoldiq har doim serverda tekshiriladi; so'rovlar Telegram `initData` imzosi bilan himoyalangan.
- Yoqish: `.env` da `WEBAPP_URL=https://<domen>/app/`. Bot menyu tugmasi va "🛍 Do'konni ochish" tugmasi o'zi paydo bo'ladi.

**Admin panel** (`/admin`)
- Bosh sahifada statistika va kam qolgan kitoblar.
- Buyurtmalar: holatini o'zgartirish.
- Kitoblar va bo'limlar: qo'shish, tahrirlash, sotuvdan olish.
- Chatlar: Telegram va Instagram bitta joyda. Operator javob yozsa, AI to'xtaydi; AI'ni yoqish va o'chirish tugmasi bor.
- Sozlamalar: do'kon nomi, menejer ismi, karta, yetkazib berish narxi va bepul chegarasi, manzil, ish vaqti, AI uchun qo'shimcha ko'rsatmalar.

## Texnologiyalar

Python 3.12+, FastAPI, aiogram 3, SQLAlchemy async (lokalda SQLite, serverda PostgreSQL), Gemini (OpenAI zaxira). Admin panel FastAPI'ning o'zidan beriladi, alohida deploy kerak emas.

## Lokal ishga tushirish

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env   # BOT_TOKEN va GEMINI_API_KEY ni yozing
python run.py
```

Admin panel: http://localhost:8000/admin (login `admin` / `admin123`). Lokalda namuna kitoblar avtomatik qo'shiladi.

Testlar: `pytest`, lint: `ruff check app tests run.py`.

## Railway'ga deploy

1. Repo'ni Railway'ga ulang va PostgreSQL qo'shing; `DATABASE_URL` avtomatik beriladi.
2. Variables bo'limiga `.env.example` dagi qiymatlarni kiriting. Albatta: `ENVIRONMENT=production`, `ADMIN_PASSWORD`, `ADMIN_SESSION_SECRET`. Production'da standart `admin123` paroli qabul qilinmaydi.
3. Settings → Networking bo'limida public domen yarating.

## Instagram ulash

1. Meta Developer App'da Instagram mahsulotini qo'shing va Instagram Professional akkauntni ulang.
2. Webhook callback URL: `https://<domen>/api/instagram/webhook`, verify token: `INSTAGRAM_VERIFY_TOKEN`.
3. `messages` maydoniga obuna bo'ling; izohlarga javob kerak bo'lsa, `comments` ga ham.
4. `INSTAGRAM_ACCESS_TOKEN` va `INSTAGRAM_APP_SECRET` ni kiriting. `IG...` bilan boshlanadigan Instagram Login tokeni `graph.instagram.com` ga, `EAA...` Page tokeni `graph.facebook.com` ga avtomatik yo'naltiriladi.
5. Tekshirish: `https://<domen>/api/health/instagram`.

## Tuzilma

```
app/
  bot/            Telegram: handlers (shop, checkout, ai_chat, admin), keyboards, texts
  services/       catalog, orders, customers, shop_settings, notify, debounce, state
  services/ai/    llm.py (Gemini → OpenAI), sales_agent.py (prompt va javob tahlili)
  services/instagram/  client.py (Graph API, imzo), handler.py (DM, buyurtma, chek, izoh)
  api/            FastAPI: public (health, login, webhook), admin API
  admin/          index.html — admin panel
run.py            web server va botni birga ishga tushiradi
```
