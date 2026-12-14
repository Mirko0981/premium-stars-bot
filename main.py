import os, json, hmac, hashlib, logging
from urllib.parse import parse_qsl
from datetime import datetime, timezone
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, WebAppInfo, InlineKeyboardMarkup, InlineKeyboardButton, Update
from aiogram.filters import CommandStart
from motor.motor_asyncio import AsyncIOMotorClient

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("premium-stars")

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
MONGO_URI = os.getenv("MONGO_URI", "")
MONGO_DB = os.getenv("MONGO_DB", "premium_stars")
ADMIN_IDS = {int(x.strip()) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip().isdigit()}
WEBHOOK_BASE_URL = os.getenv("WEBHOOK_BASE_URL", "").rstrip("/")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "")
FOYDALI_API_BASE = os.getenv("FOYDALI_API_BASE", "https://6a9fbfddbacda.myxvest1.ru/")
MINIAPP_URL = os.getenv("MINIAPP_URL", WEBHOOK_BASE_URL)

bot = Bot(BOT_TOKEN) if BOT_TOKEN else None
dp = Dispatcher()
mongo = None
db = None

GAMES = [
    {"slug":"pubg","name":"PUBG Mobile","emoji":"🎯","fields":["Player ID","Server"]},
    {"slug":"freefire","name":"Free Fire","emoji":"🔥","fields":["Player ID","Region"]},
    {"slug":"ml","name":"Mobile Legends","emoji":"⚔️","fields":["User ID","Zone ID"]},
    {"slug":"roblox","name":"Roblox","emoji":"🧱","fields":["Username"]},
]
DIGITAL = [
    {"slug":"stars","name":"Telegram Stars","emoji":"⭐"},
    {"slug":"premium","name":"Telegram Premium","emoji":"💎"},
    {"slug":"gifts","name":"Telegram Gifts","emoji":"🎁"},
]

def validate_init_data(init_data: str) -> dict:
    if not BOT_TOKEN or not init_data:
        raise HTTPException(401, "Telegram tasdiqlashi topilmadi")
    data = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = data.pop("hash", None)
    if not received_hash:
        raise HTTPException(401, "Telegram ma'lumotlari noto'g'ri")
    check_string = "\n".join(f"{k}={v}" for k, v in sorted(data.items()))
    secret_key = hmac.new(b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256).digest()
    calculated = hmac.new(secret_key, check_string.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(calculated, received_hash):
        raise HTTPException(401, "Telegram tasdiqlashi muvaffaqiyatsiz")
    try:
        user = json.loads(data.get("user", "{}"))
    except json.JSONDecodeError:
        raise HTTPException(401, "Foydalanuvchi ma'lumoti noto'g'ri")
    if not user.get("id"):
        raise HTTPException(401, "Telegram ID topilmadi")
    return user

async def current_user(request: Request):
    return validate_init_data(request.headers.get("X-Telegram-Init-Data", ""))

def is_admin(user):
    return int(user["id"]) in ADMIN_IDS

async def require_admin(request: Request):
    user = await current_user(request)
    if not is_admin(user):
        raise HTTPException(403, "Admin uchun ruxsat kerak")
    return user

async def market_get(action: str, params=None):
    # Endpoint nomlari berilgan, lekin har bir action parametrlari API hujjatidan tekshirilishi shart.
    # Shu sababli bu funksiya faqat xavfsiz GET so'rovlarini yuboradi; xaridni taxminiy parametr bilan bajarmaydi.
    query = {"api":"v1", "action":action}
    if params:
        query.update(params)
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.get(FOYDALI_API_BASE, params=query)
        response.raise_for_status()
        return response.json()

@dp.message(CommandStart())
async def start(message: Message):
    if not MINIAPP_URL:
        await message.answer("Mini App manzili sozlanmagan. Render ENV ichida MINIAPP_URL yoki WEBHOOK_BASE_URL kiriting.")
        return
    keyboard = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="🛍 Do‘konni ochish", web_app=WebAppInfo(url=MINIAPP_URL))
    ]])
    await message.answer("Premium_Stars do‘koniga xush kelibsiz!", reply_markup=keyboard)

@asynccontextmanager
async def lifespan(app: FastAPI):
    global mongo, db
    if MONGO_URI:
        mongo = AsyncIOMotorClient(MONGO_URI)
        db = mongo[MONGO_DB]
        await db.command("ping")
        log.info("MongoDB ulandi")
    else:
        log.warning("MONGO_URI kiritilmagan — DB funksiyalari ishlamaydi")
    if bot and WEBHOOK_BASE_URL and WEBHOOK_SECRET:
        await bot.set_webhook(f"{WEBHOOK_BASE_URL}/telegram/{WEBHOOK_SECRET}")
    yield
    if bot:
        await bot.session.close()
    if mongo:
        mongo.close()

app = FastAPI(title="Premium_Stars Mini App", lifespan=lifespan)
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/", response_class=HTMLResponse)
async def index():
    with open("static/index.html", encoding="utf-8") as f:
        return f.read()

@app.get("/api/catalog")
async def catalog():
    return {"digital": DIGITAL, "games": GAMES}

@app.get("/api/me")
async def me(request: Request):
    user = await current_user(request)
    return {"user": user, "admin": is_admin(user)}

@app.post("/api/orders")
async def create_order(request: Request):
    user = await current_user(request)
    if db is None:
        raise HTTPException(503, "MongoDB ulanmagan")
    body = await request.json()
    category = str(body.get("category", ""))
    product = str(body.get("product", "")).strip()
    player_data = body.get("player_data", {})
    quantity = int(body.get("quantity", 1))
    if quantity < 1 or quantity > 100000:
        raise HTTPException(400, "Miqdor noto'g'ri")
    allowed = {x["slug"] for x in DIGITAL + GAMES}
    if category not in allowed:
        raise HTTPException(400, "Mahsulot turi noto'g'ri")
    if category in {x["slug"] for x in GAMES} and not product:
        raise HTTPException(400, "Paket nomini kiriting")
    order = {
        "user_id": int(user["id"]),
        "username": user.get("username"),
        "category": category,
        "product": product,
        "player_data": player_data if isinstance(player_data, dict) else {},
        "quantity": quantity,
        "status": "awaiting_telegram_stars_payment",
        "created_at": datetime.now(timezone.utc),
        "payment_method": "telegram_stars"
    }
    result = await db.orders.insert_one(order)
    return {"ok": True, "order_id": str(result.inserted_id),
            "message": "Buyurtma yaratildi. To'lov Telegram Stars orqali ulanishi kerak; hozircha buyurtma bajarishga yuborilmadi."}

@app.get("/api/my-orders")
async def my_orders(request: Request):
    user = await current_user(request)
    if db is None:
        raise HTTPException(503, "MongoDB ulanmagan")
    rows = await db.orders.find({"user_id": int(user["id"])}).sort("created_at", -1).limit(30).to_list(30)
    for row in rows:
        row["_id"] = str(row["_id"])
        row["created_at"] = row["created_at"].isoformat()
    return {"orders": rows}

@app.get("/api/admin/orders")
async def admin_orders(request: Request):
    await require_admin(request)
    if db is None:
        raise HTTPException(503, "MongoDB ulanmagan")
    rows = await db.orders.find().sort("created_at", -1).limit(100).to_list(100)
    for row in rows:
        row["_id"] = str(row["_id"])
        row["created_at"] = row["created_at"].isoformat()
    return {"orders": rows}

@app.patch("/api/admin/orders/{order_id}")
async def update_order(order_id: str, request: Request):
    await require_admin(request)
    if db is None:
        raise HTTPException(503, "MongoDB ulanmagan")
    from bson import ObjectId
    body = await request.json()
    status = body.get("status")
    if status not in {"paid", "processing", "completed", "cancelled"}:
        raise HTTPException(400, "Status noto'g'ri")
    try:
        result = await db.orders.update_one({"_id": ObjectId(order_id)}, {"$set":{"status":status,"updated_at":datetime.now(timezone.utc)}})
    except Exception:
        raise HTTPException(400, "Buyurtma ID noto'g'ri")
    if not result.matched_count:
        raise HTTPException(404, "Buyurtma topilmadi")
    return {"ok": True}

@app.get("/api/admin/market/{action}")
async def market_action(action: str, request: Request):
    await require_admin(request)
    allowed = {"balance", "games", "packages", "stars_price", "premium_prices", "gifts"}
    if action not in allowed:
        raise HTTPException(400, "Bu API amaliga ruxsat yo'q")
    try:
        return await market_get(action)
    except Exception as e:
        log.exception("Foydali Market API xatosi")
        raise HTTPException(502, f"API so'rovi bajarilmadi: {type(e).__name__}")

@app.post("/telegram/{secret}")
async def telegram_webhook(secret: str, request: Request):
    if not WEBHOOK_SECRET or not hmac.compare_digest(secret, WEBHOOK_SECRET):
        raise HTTPException(403, "Forbidden")
    if not bot:
        raise HTTPException(503, "BOT_TOKEN sozlanmagan")
    update = Update.model_validate(await request.json(), context={"bot": bot})
    await dp.feed_update(bot, update)
    return JSONResponse({"ok": True})
