import asyncio
import os
import random
import uuid

from fastapi import FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
import uvicorn

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import (
    WebAppInfo,
    InlineQueryResultPhoto,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    FSInputFile,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.exceptions import TelegramBadRequest

from predictions import PREDICTIONS
from image_gen import generate_image

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
WEBAPP_URL = os.environ.get("WEBAPP_URL", "")
PORT = int(os.environ.get("PORT", "8000"))

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
GENERATED_DIR = os.path.join(BASE_DIR, "generated")
os.makedirs(STATIC_DIR, exist_ok=True)
os.makedirs(GENERATED_DIR, exist_ok=True)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

app = FastAPI()


@app.middleware("http")
async def log_requests(request: Request, call_next):
    print(f"INCOMING: {request.method} {request.url.path}", flush=True)
    response = await call_next(request)
    print(f"RESPONSE: {response.status_code}", flush=True)
    return response


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
async def index():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


@app.get("/health")
async def health():
    return {"ok": True}


@app.get("/api/prediction")
async def get_prediction():
    text = random.choice(PREDICTIONS)
    filename = f"{uuid.uuid4().hex}.jpg"
    path = os.path.join(GENERATED_DIR, filename)
    await run_in_threadpool(generate_image, text, path)

    png_filename = filename.replace(".jpg", ".png")

    return {
        "text": text,
        "image_url": f"/generated/{filename}",
        "image_url_png": f"/generated/{png_filename}",
    }


@app.get("/generated/{filename}")
async def get_generated(filename: str):
    path = os.path.join(GENERATED_DIR, filename)
    if not os.path.exists(path):
        return {"error": "not found", "path": path}

    if filename.lower().endswith(".png"):
        media_type = "image/png"
    else:
        media_type = "image/jpeg"

    return FileResponse(
        path,
        media_type=media_type,
        headers={"Cache-Control": "public, max-age=86400"},
    )


@app.post("/api/prepare_share")
async def prepare_share(payload: dict):
    image_url = payload.get("image_url", "")
    user_id = payload.get("user_id")

    if not image_url or not user_id:
        return {"error": "missing image_url or user_id"}

    filename = image_url.rsplit("/", 1)[-1]
    thumb_url = f"{str(image_url).rsplit('/', 1)[0]}/thumb_{filename}"

    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🔮 Получить своё предсказание",
                    url="https://t.me/Predskazcordiant_bot",
                )
            ]
        ]
    )

    result = InlineQueryResultPhoto(
        id="1",
        photo_url=image_url,
        thumbnail_url=thumb_url,
        caption="Моё предсказание на 2027 год 🚗",
        reply_markup=kb,
    )

    try:
        prepared = await bot.save_prepared_inline_message(
            user_id=int(user_id),
            result=result,
            allow_user_chats=True,
            allow_group_chats=True,
            allow_bot_chats=False,
        )
        return {"prepared_message_id": prepared.id}
    except TelegramBadRequest as e:
        if "USER_ID_INVALID" in str(e):
            return {"error": "need_bot", "detail": "Сначала нажмите /start в боте"}
        return {"error": "telegram_error", "detail": str(e)}
    except Exception as e:
        return {"error": "unknown", "detail": str(e)}


@app.post("/api/send_story")
async def send_story(payload: dict):
    image_url = payload.get("image_url", "")
    user_id = payload.get("user_id")

    if not image_url or not user_id:
        return {"error": "missing image_url or user_id"}

    filename = image_url.rsplit("/", 1)[-1]
    path = os.path.join(GENERATED_DIR, filename)

    if not os.path.exists(path):
        return {"error": "file_not_found", "detail": path}

    try:
        await bot.send_photo(
            chat_id=int(user_id),
            photo=FSInputFile(path),
            caption=(
                "📤 Нажми на фото → «Поделиться» → «История»\n"
                "Моё предсказание на 2027 год 🚗"
            ),
        )
        return {"ok": True}
    except TelegramBadRequest as e:
        return {"error": "telegram_error", "detail": str(e)}
    except Exception as e:
        return {"error": "unknown", "detail": str(e)}


@dp.message(Command("start"))
async def start(message: types.Message):
    kb = InlineKeyboardBuilder()
    url = WEBAPP_URL or "https://example.com"
    kb.button(text="🔮 Получить предсказание", web_app=WebAppInfo(url=url))
    await message.answer(
        "Привет! Нажми кнопку, чтобы получить предсказание на 2027 год 🚗",
        reply_markup=kb.as_markup(),
    )


@dp.message()
async def fallback_handler(message: types.Message):
    await message.answer(
        "Не понял команду. Нажми /start или кнопку меню, чтобы получить предсказание 🚗"
    )


async def main():
    print("BOT.PY STARTED", flush=True)
    print("aiogram version:", __import__("aiogram").__version__, flush=True)

    await bot.delete_webhook(drop_pending_updates=True)

    config = uvicorn.Config(app, host="0.0.0.0", port=PORT, log_level="info")
    server = uvicorn.Server(config)
    await asyncio.gather(
        server.serve(),
        dp.start_polling(bot),
    )


if __name__ == "__main__":
    asyncio.run(main())
