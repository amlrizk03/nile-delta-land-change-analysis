from PIL import Image, ImageDraw, ImageFont, ImageColor
import numpy as np
import rasterio as rio
from preprocess import BANDS, OUT, ROOT
from validate import CODES

DEST = ROOT / "outputs/previews"
INK = "#163344"
GROUPS = [
    ("Tarım", "#71ae62", [10, 11, 12, 20]),
    ("Geçirimsiz yüzeyler / yapılaşma", "#c33932", [190]),
    ("Su", "#216ba1", [210]),
    ("Sulak alanlar", "#56c5c5", range(181, 188)),
    ("Çıplak alanlar", "#e6c891", [200, 201, 202]),
    ("Diğer örtü türleri", "#726988", [])
]


def label(draw, x, y, text, size, bold=False):
    from matplotlib.font_manager import findfont, FontProperties
    font = ImageFont.truetype(findfont(FontProperties(family="DejaVu Sans", weight="bold" if bold else "normal")), size)
    draw.text((x, y), text, font=font, fill=INK)


def panel(year, width):
    palette = np.full(256, 6, dtype=np.uint8)
    palette[list(CODES)] = 5
    for i, (_, _, codes) in enumerate(GROUPS):
        if codes:
            palette[list(codes)] = i
    with rio.open(OUT / f"nile_delta_{year}.tif") as ds:
        height = round(width * ds.height / ds.width)
        pixels = ds.read(1, out_shape=(height, width))
        scale = round(width * 50000 / (ds.width * 30))
    colors = [ImageColor.getrgb(c) for _, c, _ in GROUPS] + [(255, 255, 255)]
    img = Image.fromarray(np.array(colors, dtype=np.uint8)[palette[pixels]])
    d = ImageDraw.Draw(img)
    s = width // 30
    label(d, 8, 0, str(year), s * 2, True)
    x = width - s
    label(d, x - s//3, 0, "K", s, True)
    d.polygon([(x, s), (x-s//3, 2*s), (x, 2*s-s//4), (x+s//3, 2*s)], fill=INK)
    y = height - 10
    d.line((8, y, 8+scale, y), fill=INK, width=4)
    for x in (8, 8+scale):
        d.line((x, y-8, x, y+5), fill=INK, width=3)
    label(d, 8, y-s-8, "50 km", s)
    return img


def render(years, name):
    multi = len(years) > 1
    w = 690 if multi else 1200
    img = Image.new("RGB", (2230 if multi else 1840, 1310 if multi else 1130), "white")
    d = ImageDraw.Draw(img)
    label(d, 50, 25, "Nil Deltası   /   Arazi örtüsü" + ("   1985–2022" if multi else ""), 48, True)
    d.line((50, 100, img.width-50, 100), fill=INK, width=3)
    for i, year in enumerate(years):
        img.paste(panel(year, w), (50 + (i % 3)*720, 130 + (i // 3)*550))
    x, y = (1530, 720) if multi else (1300, 325)
    label(d, x, y, "Arazi örtüsü sınıfları", 32, True)
    for title, color, _ in GROUPS:
        y += 56
        d.rectangle((x, y+4, x+36, y+31), fill=color)
        label(d, x+54, y, title, 27)
    label(d, x, y+60, "Beyaz alanlar sınır dışı veya verisizdir.", 22)
    label(d, 50, img.height-55, "GLC_FCS30D  •  30 m   |   Sınır: Bennett vd. (2026)   |   Lambert Azimutal Eş Alan   •   31° K, 31° D", 24)
    img.save(DEST / name, optimize=True)


if __name__ == "__main__":
    DEST.mkdir(exist_ok=True, parents=True)
    for year in BANDS:
        render([year], f"nile_delta_{year}.png")
    render(list(BANDS), "comparison.png")

