"""Safe image handling: content is decoded and re-encoded, so nothing the browser sent is stored as received."""
import io
import os
import re
import secrets
import time
from PIL import Image, ImageOps, UnidentifiedImageError

ALLOWED = {"JPEG", "PNG"}
EXTENSIONS = {"jpg", "jpeg", "png"}
MAX_PIXELS = 50_000_000
STORED_SIDE = 1600
NAME = re.compile(r"^[0-9a-f]{32}\.jpg$")


class BadImage(ValueError):
    """The message is safe to show to the user."""


def read_upload(file):
    if not file or not file.filename:
        raise BadImage("Choose a photo first.")
    if file.filename.rsplit(".", 1)[-1].lower() not in EXTENSIONS:
        raise BadImage("Use a JPG, JPEG or PNG photo.")
    data = file.file.read()
    if not data:
        raise BadImage("That file is empty.")
    try:
        im = Image.open(io.BytesIO(data), formats=list(ALLOWED))  # checks the content, not the file name
        if im.width * im.height > MAX_PIXELS:
            raise BadImage("That photo has too many pixels. Use one under 50 megapixels.")
        if min(im.size) < 64:
            raise BadImage("That photo is too small to analyse. Use one at least 64 pixels on each side.")
        im = ImageOps.exif_transpose(im)
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            im = Image.alpha_composite(Image.new("RGBA", im.size, "white"), im)
        im = im.convert("RGB")
    except BadImage:
        raise
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, SyntaxError, ValueError):
        raise BadImage("That file is not a readable JPG or PNG photo.") from None
    im.thumbnail((STORED_SIDE, STORED_SIDE), Image.LANCZOS)
    return im


def store(im, folder):
    name = f"{secrets.token_hex(16)}.jpg"
    im.save(os.path.join(folder, name), "JPEG", quality=90)  # a fresh file: EXIF and location data are gone
    return name


def path_of(name, folder):
    return os.path.join(folder, name) if name and NAME.match(name) else None


def remove(name, folder):
    p = path_of(name, folder)
    if p and os.path.exists(p):
        os.remove(p)


def sweep(folder, keep, max_age):
    """Delete photos that were analysed but never saved to a meal."""
    limit = time.time() - max_age
    for n in os.listdir(folder):
        p = path_of(n, folder)
        if p and n not in keep and os.path.getmtime(p) < limit:
            os.remove(p)


def exists(path):
    return bool(path) and os.path.exists(path)
