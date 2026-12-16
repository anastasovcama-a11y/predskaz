import asyncio
import os
import random
import threading
import uuid

from fastapi import FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
import uvicorn

from aiogram import Bot, Dispatcher
from aiogram.filters import Command
from aiogram.types import WebAppInfo
from aiogram.utils.keyboard import InlineKeyboardBuilder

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

# Логирование входящих запросов — чтобы видеть, доходят ли они до FastAPI
@app.middleware("http")
async def log_requests(request: Request, call_next):
    print(f"INCOMING: {request.method} {request.url.path}", flush=True)
    response = await call_next(request)
    print(f"RESPONSE: {response.status_code}", flush=True)
    return response

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.mount("/generated", StaticFiles(directory=GENERATED_DIR), name="generated")


@app.get("/")
async def index():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


@app.get("/health")
async def health():
    return {"ok": True}


@app.get("/api/prediction")
async def get_prediction():
    text = random.choice(PREDICTIONS)
    filename = f"{uuid.uuid4().hex}.png"
    path = os.path.join(GENERATED_DIR, filename)
    await run_in_threadpool(generate_image, text, path)
    return {"text": text, "image_url": f"/generated/{filename}"}


@dp.message(Command("start"))
async def start(message):
    kb = InlineKeyboardBuilder()
    url = WEBAPP_URL or "https://example.com"
    kb.button(text="🔮 Получить предсказание", web_app=WebAppInfo(url=url))
    await message.answer(
        "Привет! Нажми кнопку, чтобы получить предсказание на 2027 год 🚗",
        reply_markup=kb.as_markup()
    )


def run_server():
    uvicorn.run(app, host="0.0.0.0", port=PORT, log_level="info")


async def main():
    # HTTP-сервер в отдельном потоке — BotHost точно увидит открытый порт
    threading.Thread(target=run_server, daemon=True).start()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
