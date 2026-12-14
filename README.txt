PREMIUM_STARS — Telegram Mini App (boshlang‘ich ishlaydigan loyiha)

TARKIBI
- Telegram bot: /start va Mini App tugmasi
- Mini App: Stars, Premium, Gifts va 4 ta o‘yin katalogi
- O‘yinlar: PUBG Mobile, Free Fire, Mobile Legends, Roblox
- MongoDB: buyurtmalarni saqlash
- Admin: buyurtmalarni ko‘rish/statusini o‘zgartirish, API balansini so‘rash
- Foydali Market API: berilgan endpoint nomlari bo‘yicha xavfsiz GET ko‘rinishidagi balans/katalog tekshiruvlari

MUHIM CHEKLOV
Bu birinchi versiyada haqiqiy Telegram Stars invoice/to‘lov oqimi va Foydali Market xarid API parametrlari ulanmagan.
API hujjatidagi aniq parametrlar, metodlar va autentifikatsiya tekshirilmagani sababli avtomatik xarid so‘rovi yuborilmaydi. Buyurtma faqat kutish holatida saqlanadi. Ishga tushirishdan oldin Telegram Stars to‘lovini va Foydali Market buyurtma parametrlarini ulash zarur. Bot haqiqiy to‘lovni olgan deb ko‘rsatmaydi.

RENDER
- New Web Service
- Runtime: Python
- Build Command: pip install -r requirements.txt
- Start Command: uvicorn main:app --host 0.0.0.0 --port $PORT

ENV
BOT_TOKEN=Telegram bot tokeni
MONGO_URI=MongoDB Atlas connection string
MONGO_DB=premium_stars
ADMIN_IDS=Telegram_ID_1,Telegram_ID_2
WEBHOOK_BASE_URL=https://SIZNING-RENDER-MANZILINGIZ
WEBHOOK_SECRET=uzun_maxfiy_random_matn
MINIAPP_URL=https://SIZNING-RENDER-MANZILINGIZ
FOYDALI_API_BASE=https://6a9fbfddbacda.myxvest1.ru/

TELEGRAM
1. BotFather orqali bot yarating va BOT_TOKEN ni ENV ga kiriting.
2. Render deploy qiling.
3. Render URL ni WEBHOOK_BASE_URL va MINIAPP_URL ga kiriting.
4. BotFather -> Bot Settings -> Menu Button / Configure Mini App orqali Mini App URL ni ham ko‘rsating (ixtiyoriy, /start tugmasi ham bor).
5. ADMIN_IDS ga o‘zingizning Telegram raqamingizni emas, Telegram user ID raqamingizni yozing.

ESLATMA
- MONGO_URI faqat Render ENV ga kiritiladi; kodga yozmang.
- API maxfiy kalitini chatga yubormang.
- Telegram ichidagi raqamli mahsulotlar uchun Telegram Stars to‘lov talablarini bajarish lozim.
- O‘yinlar admin tomonidan bajarilishi uchun admin paneldagi statuslar mavjud; paket/narx boshqaruvi keyingi bosqichda qo‘shiladi.
