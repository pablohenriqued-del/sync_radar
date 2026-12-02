"""Gera o wordmark Sony Music como PNG com fundo transparente, pronto para ser
usado no topo dos PDFs e do deck PPTX. Usa PIL para garantir transparência."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).parent / "static" / "sony_music_wordmark.png"
WIDTH, HEIGHT = 900, 180

img = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
d = ImageDraw.Draw(img)

# Font selection
try:
    font_title = ImageFont.truetype("/usr/share/fonts/truetype/freefont/FreeSansBold.ttf", 90)
    font_small = ImageFont.truetype("/usr/share/fonts/truetype/freefont/FreeSansBold.ttf", 22)
except Exception:
    font_title = ImageFont.load_default()
    font_small = ImageFont.load_default()

# Red bar on top-left as "brand mark"
RED = (217, 22, 39, 255)
WHITE = (255, 255, 255, 255)
GREY = (170, 170, 170, 255)

# Vertical red rule left of the wordmark
d.rectangle([(0, 20), (12, HEIGHT - 20)], fill=RED)

# "SONY MUSIC" (uppercase, wide-tracking)
d.text((36, 10), "SONY MUSIC", font=font_title, fill=WHITE)

# Subtitle "BRASIL · SYNC RADAR"
d.text((38, 120), "BRASIL   ·   SYNC RADAR", font=font_small, fill=GREY)

# Red underline under "BRASIL" segment, mirroring the Sony Music identity
d.rectangle([(36, 115), (36 + 170, 118)], fill=RED)

img.save(OUT, "PNG")
print(f"Wrote {OUT} {WIDTH}x{HEIGHT}")
