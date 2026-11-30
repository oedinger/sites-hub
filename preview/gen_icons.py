#!/usr/bin/env python3
"""PWA icons for the Personal Hub preview: navy rounded square, white O."""
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))


def font(size):
    for path in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                 "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def make(size, out):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, size - 1, size - 1], radius=size // 5, fill=(23, 32, 51, 255))
    f = font(int(size * 0.62))
    d.text((size / 2, size / 2), "O", font=f, fill=(255, 255, 255, 255),
           anchor="mm")
    img.convert("RGB").save(out, "PNG")
    print(out, size)


make(512, os.path.join(HERE, "icon-512.png"))
make(192, os.path.join(HERE, "icon-192.png"))
make(180, os.path.join(HERE, "icon-180.png"))
