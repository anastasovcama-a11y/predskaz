import os
import textwrap
from PIL import Image, ImageDraw, ImageFont

FONT_PATH_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_PATH_REGULAR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def _load_font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def generate_image(text: str, output_path: str):
    W, H = 1080, 1920
    img = Image.new("RGBA", (W, H), (18, 22, 35, 255))
    draw = ImageDraw.Draw(img)

    # Мягкий вертикальный градиент
    for y in range(H):
        r = int(18 + (y / H) * 30)
        g = int(22 + (y / H) * 35)
        b = int(35 + (y / H) * 60)
        draw.line([(0, y), (W, y)], fill=(r, g, b, 255))

    font_title = _load_font(FONT_PATH_BOLD, 54)
    font_text = _load_font(FONT_PATH_BOLD, 62)
    font_small = _load_font(FONT_PATH_REGULAR, 26)

    draw.text((W // 2, 180), "Предсказание на 2027 год", font=font_title,
              fill=(255, 255, 255), anchor="mm")
    draw.text((W // 2, 250), "для водителей 🚗", font=font_title,
              fill=(255, 220, 120), anchor="mm")

    # Перенос текста
    max_width = W - 160
    lines = textwrap.wrap(text, width=22)
    y = 520
    line_height = 88
    for line in lines:
        draw.text((W // 2, y), line, font=font_text,
                  fill=(255, 255, 255), anchor="mm")
        y += line_height

    # Полупрозрачный дисклеймер внизу
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)
    disclaimer = "Это шутка. Не принимайте за абсолютную действительность."
    odraw.text((W // 2, H - 90), disclaimer, font=font_small,
               fill=(255, 255, 255, 90), anchor="mm")
    img = Image.alpha_composite(img, overlay)

    img.convert("RGB").save(output_path, "PNG")
    return output_path