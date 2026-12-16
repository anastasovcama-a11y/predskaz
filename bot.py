import asyncio
import os
import random
import uuid

from fastapi import FastAPI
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

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

GENERATED_DIR = "generated"
os.makedirs(GENERATED_DIR, exist_ok=True)

app = FastAPI()

# Раздача статики и сгенерированных изображений
app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/generated", StaticFiles(directory=GENERATED_DIR), name="generated")


@app.get("/")
async def index():
    return FileResponse("static/index.html")


from fastapi.concurrency import run_in_threadpool

@app.get("/api/prediction")
async def get_prediction():
    text = random.choice(PREDICTIONS)
    filename = f"{uuid.uuid4().hex}.png"
    path = os.path.join(GENERATED_DIR, filename)
    await run_in_threadpool(generate_image, text, path)
    return {"text": text, "image_url": f"/generated/{filename}"}


@app.get("/health")
async def health():
    return {"ok": True}


@dp.message(Command("start"))
async def start(message):
    kb = InlineKeyboardBuilder()
    url = WEBAPP_URL or "https://example.com"
    kb.button(text="🔮 Получить предсказание", web_app=WebAppInfo(url=url))
    await message.answer(
        "Привет! Нажми кнопку, чтобы получить предсказание на 2027 год 🚗",
        reply_markup=kb.as_markup()
    )


async def main():
    config = uvicorn.Config(app, host="0.0.0.0", port=PORT)
    server = uvicorn.Server(config)
    await asyncio.gather(
        dp.start_polling(bot),
        server.serve(),
    )


if __name__ == "__main__":
    asyncio.run(main())
