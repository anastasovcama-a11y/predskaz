import os
import random
import textwrap
from PIL import Image, ImageDraw, ImageFont, ImageOps

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FONT_PATH_BOLD = os.path.join(BASE_DIR, "fonts", "DejaVuSans-Bold.ttf")
FONT_PATH_REGULAR = os.path.join(BASE_DIR, "fonts", "DejaVuSans.ttf")
BG_DIR = os.path.join(BASE_DIR, "backgrounds")


def _load_font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def _fit_text(draw, text, font_path, max_width, start_size=62, min_size=36):
    size = start_size
    while size >= min_size:
        font = _load_font(font_path, size)
        lines = textwrap.wrap(text, width=22)
        if all(draw.textlength(line, font=font) <= max_width for line in lines):
            return font, lines, size
        size -= 4
    return _load_font(font_path, min_size), textwrap.wrap(text, width=22), min_size


def _pick_background():
    if not os.path.isdir(BG_DIR):
        return None
    files = [
        f for f in os.listdir(BG_DIR)
        if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))
    ]
    if not files:
        return None
    return os.path.join(BG_DIR, random.choice(files))


def generate_image(text: str, output_path: str):
    W, H = 1080, 1920

    bg_path = _pick_background()
    if bg_path:
        base = Image.open(bg_path).convert("RGB")
        base = ImageOps.fit(base, (W, H), method=Image.LANCZOS)
        img = base.convert("RGBA")
        dark = Image.new("RGBA", (W, H), (0, 0, 0, 120))
        img = Image.alpha_composite(img, dark)
    else:
        img = Image.new("RGBA", (W, H), (16, 20, 36, 255))

    draw = ImageDraw.Draw(img)

    font_title = _load_font(FONT_PATH_BOLD, 54)
    font_small = _load_font(FONT_PATH_REGULAR, 22)

    title1 = "ПРЕДСКАЗАНИЕ"
       title2 = "на 2027 год ⚑"
    for dx, dy in [(-2, -2), (2, 2), (-2, 2), (2, -2)]:
        draw.text((W // 2 + dx, 170 + dy), title1, font=font_title, fill=(0, 0, 0), anchor="mm")
    draw.text((W // 2, 170), title1, font=font_title, fill=(255, 220, 120), anchor="mm")

    for dx, dy in [(-2, -2), (2, 2), (-2, 2), (2, -2)]:
        draw.text((W // 2 + dx, 250 + dy), title2, font=font_title, fill=(0, 0, 0), anchor="mm")
    draw.text((W // 2, 250), title2, font=font_title, fill=(255, 255, 255), anchor="mm")

    font_text, lines, _ = _fit_text(draw, text, FONT_PATH_BOLD, W - 160)
    line_height = font_text.size + 26
    total_height = len(lines) * line_height
    y = (H - total_height) // 2

    for line in lines:
        for dx, dy in [(-2, -2), (2, 2), (-2, 2), (2, -2)]:
            draw.text((W // 2 + dx, y + dy), line, font=font_text, fill=(0, 0, 0), anchor="mm")
        draw.text((W // 2, y), line, font=font_text, fill=(255, 255, 255), anchor="mm")
        y += line_height

    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)

    disclaimer_lines = [
        "Информация носит развлекательный характер",
        "и не должна использоваться для принятия важных жизненных решений.",
    ]

    plate_height = 170
    odraw.rectangle([(0, H - plate_height), (W, H)], fill=(0, 0, 0, 150))

    line_spacing = 44
    start_y = H - plate_height // 2 - (len(disclaimer_lines) - 1) * line_spacing // 2

    for i, line in enumerate(disclaimer_lines):
        odraw.text(
            (W // 2, start_y + i * line_spacing),
            line,
            font=font_small,
            fill=(255, 255, 255, 210),
            anchor="mm",
        )

    img = Image.alpha_composite(img, overlay)

    # Основная версия для Mini App и чата — JPEG 720x1280
    final = img.convert("RGB").resize((720, 1280), Image.LANCZOS)
    final.save(output_path, "JPEG", quality=85, optimize=True)

    # Версия для истории — PNG 512x910, лёгкий
    png_path = output_path.replace(".jpg", ".png")
    final.resize((512, 910), Image.LANCZOS).save(png_path, "PNG", optimize=True)

    # Thumbnail для превью в чате — JPEG 320x568
    thumb_path = os.path.join(
        os.path.dirname(output_path),
        "thumb_" + os.path.basename(output_path),
    )
    final.resize((320, 568), Image.LANCZOS).save(thumb_path, "JPEG", quality=70, optimize=True)

    return output_path
