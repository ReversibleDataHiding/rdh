"""The Python side of the browser demo. Runs in a web worker with Pyodide."""

import io

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

import rdh

LONGEST_SIDE = 1024

METHODS = {
    "PredictionErrorExpansion": rdh.PredictionErrorExpansion(),
    "PixelValueOrdering": rdh.PixelValueOrdering(),
    "DifferenceExpansion": rdh.DifferenceExpansion(),
    "HistogramShifting": rdh.HistogramShifting(),
}

covers = {}


def _pixels(image):
    return {
        "width": image.shape[1],
        "height": image.shape[0],
        "pixels": image.tobytes(),
    }


def load(data):
    """Read any image as the cover, converted to 8-bit grayscale if necessary."""
    with Image.open(io.BytesIO(data)) as image:
        changes = []
        upright = ImageOps.exif_transpose(image)
        if upright.mode != "L":
            if "A" in upright.getbands() or "transparency" in upright.info:
                rgba = upright.convert("RGBA")
                upright = Image.new("RGBA", rgba.size, "white")
                upright.alpha_composite(rgba)
            upright = upright.convert("L")
            changes.append("converted to grayscale")
        if max(upright.size) > LONGEST_SIDE:
            upright.thumbnail((LONGEST_SIDE, LONGEST_SIDE))
            changes.append(f"reduced to {upright.width} × {upright.height}")
        covers["current"] = np.array(upright, dtype=np.uint8)
    return {**_pixels(covers["current"]), "changes": changes}


def capacity(method):
    return METHODS[method].capacity(covers["current"])


def hide(method, message, share):
    """Hide a message, or random data that fills a share of the capacity."""
    cover, method = covers["current"], METHODS[method]
    if message is None:
        size = int(method.capacity(cover) * share) // 8
        payload = np.random.default_rng(0).bytes(size)
    else:
        payload = message.encode("utf-8")
    marked = method.embed(cover, payload)

    rdh.io.write("marked.png", marked)
    change = marked.astype(np.int16) - cover
    psnr = rdh.metrics.psnr(cover, marked)
    with open("marked.png", "rb") as file:
        png = file.read()
    return {
        "marked": _pixels(marked),
        "png": png,
        "bits": 8 * len(payload),
        "rate": rdh.metrics.bits_per_pixel(8 * len(payload), cover),
        "psnr": None if psnr == float("inf") else psnr,
        "changed": int(np.count_nonzero(change)),
        "largest": int(np.abs(change).max()),
    }


def recover(method):
    """Read the shared PNG and compare its recovered pixels with the input."""
    original = covers["current"]
    return _extract(method, rdh.io.read("marked.png"), original)


def reveal(method, data):
    """Extract the payload of an uploaded marked image."""
    with open("received", "wb") as file:
        file.write(data)
    marked = rdh.io.read("received")
    return {**_extract(method, marked), "marked": _pixels(marked)}


def _extract(method, marked, original=None):
    payload, restored = METHODS[method].extract(marked)
    try:
        message = payload.decode("utf-8")
    except UnicodeDecodeError:
        message = None
    result = {
        "restored": _pixels(restored),
        "message": message,
        "bytes": len(payload),
    }
    if original is not None:
        result["identical"] = np.array_equal(original, restored)
        result["psnr"] = rdh.metrics.psnr(original, restored)
    return result


def call(name, *arguments):
    """Run one of the functions above and report expected problems as text."""
    try:
        return {"value": globals()[name](*arguments)}
    except rdh.CapacityError as error:
        return {"problem": f"This does not fit: {error}."}
    except rdh.ExtractionError as error:
        return {"problem": f"No readable payload was found with this method: {error}."}
    except UnidentifiedImageError:
        return {"problem": "This file cannot be used: it is not a readable image."}
    except (OSError, ValueError, Image.DecompressionBombError) as error:
        return {"problem": f"This image cannot be used: {error}."}
