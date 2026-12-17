import os
import textwrap
from PIL import Image, ImageDraw, ImageFont, ImageOps

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FONT_PATH_BOLD = os.path.join(BASE_DIR, "fonts", "DejaVuSans-Bold.ttf")
FONT_PATH_REGULAR = os.path.join(BASE_DIR, "fonts", "DejaVuSans.ttf")


def _load_font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def _fit_text(draw, text, font_path, max_width, start_size=62, min_size=36):
    """Подбирает размер шрифта, чтобы текст влез в max_width."""
    size = start_size
    while size >= min_size:
        font = _load_font(font_path, size)
        lines = textwrap.wrap(text, width=22)
        if all(draw.textlength(line, font=font) <= max_width for line in lines):
            return font, lines, size
        size -= 4
    return _load_font(font_path, min_size), textwrap.wrap(text, width=22), min_size


def generate_image(text: str, output_path: str):
    W, H = 1080, 1920
    img = Image.new("RGBA", (W, H), (16, 20, 36, 255))
    draw = ImageDraw.Draw(img)

    # Быстрый вертикальный градиент (без попиксельного цикла)
    grad = Image.linear_gradient("L").resize((W, H))
    grad_color = ImageOps.colorize(grad, black="#101424", white="#2a3358")
    img.paste(grad_color, (0, 0))

    # Рамка
    draw.rectangle([(40, 40), (W - 40, H - 40)], outline=(255, 220, 120, 180), width=4)

    font_title = _load_font(FONT_PATH_BOLD, 54)
    font_small = _load_font(FONT_PATH_REGULAR, 26)

    draw.text((W // 2, 170), "ПРЕДСКАЗАНИЕ", font=font_title, fill=(255, 220, 120), anchor="mm")
    draw.text((W // 2, 250), "на 2027 год 🚗", font=font_title, fill=(255, 255, 255), anchor="mm")

    # Декоративная линия
    draw.line([(W // 2 - 120, 310), (W // 2 + 120, 310)], fill=(255, 220, 120, 160), width=3)

    # Подбираем шрифт под текст
    font_text, lines, _ = _fit_text(draw, text, FONT_PATH_BOLD, W - 160)

    line_height = font_text.size + 26
    total_height = len(lines) * line_height
    y = (H - total_height) // 2

    for line in lines:
        draw.text((W // 2, y), line, font=font_text, fill=(255, 255, 255), anchor="mm")
        y += line_height

    # Полупрозрачная плашка + дисклеймер
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)
    odraw.rectangle([(0, H - 130), (W, H)], fill=(0, 0, 0, 140))
    odraw.text((W // 2, H - 70), "Это шутка. Не принимайте за абсолютную действительность.",
               font=font_small, fill=(255, 255, 255, 200), anchor="mm")
    img = Image.alpha_composite(img, overlay)

    img.convert("RGB").save(output_path, "PNG")
    return output_path
